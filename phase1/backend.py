"""Native inference server owned by exactly one local Pi invocation."""
import contextlib
import ctypes
import fcntl
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time

DEFAULT_GGUF = Path("/var/lib/pi-local/models/Qwen4-35B-A3B-Unbound-IQ3_XXS-00001-of-00002.gguf")
DEFAULT_IDLE_SECONDS = 120
DEFAULT_POLL = 0
DEFAULT_VRAM_RESERVE = 2048
DEFAULT_MEMORY_PROFILE = "direct"
STARTUP_TIMEOUT = 180


class Unavailable(Exception):
    """The local backend or selected model is unavailable."""


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, path, timeout):
        super().__init__("localhost", timeout=timeout)
        self.path = os.fspath(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        try:
            self.sock.connect(self.path)
        except OSError:
            self.sock.close()
            raise


def connection(endpoint, timeout):
    if isinstance(endpoint, int):
        return http.client.HTTPConnection("127.0.0.1", endpoint, timeout=timeout)
    return UnixHTTPConnection(endpoint, timeout)


def runtime_directory():
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    root = Path(runtime) / "pi-local" if runtime else Path("/tmp") / f"pi-local-{os.getuid()}"
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077):
        raise Unavailable("Pi needs a private runtime directory")
    return root


def healthy(endpoint):
    try:
        with contextlib.closing(connection(endpoint, timeout=1)) as conn:
            conn.request("GET", "/health")
            with conn.getresponse() as response:
                return response.status == 200 and json.load(response).get("status") == "ok"
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return False


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def configured_gguf(args):
    return Path(args.gguf or os.environ.get("PI_LOCAL_GGUF") or DEFAULT_GGUF).expanduser()


def speculation_mode(args):
    if args.speculation is not None:
        return args.speculation
    return "draft-mtp" if configured_gguf(args).resolve() == DEFAULT_GGUF else "none"


def memory_options(args):
    profile = getattr(args, "memory_profile", DEFAULT_MEMORY_PROFILE)
    if profile == "baseline":
        return ["--cache-ram", "256"]
    if profile in ("compact", "direct"):
        return ["--cache-ram", "0", "--batch-size", "512", "--ubatch-size", "128",
                "--threads", "4", "--threads-batch", "4"]
    raise ValueError("Invalid memory profile")


def loading_options(args):
    if getattr(args, "memory_profile", DEFAULT_MEMORY_PROFILE) == "direct":
        return ["--load-mode", "dio", "--lazy-mode", "on"]
    return ["--lazy-mode", "auto"]


def startup_log_signals(log):
    # Count fixed engine messages without retaining model paths in the resource report.
    size = os.fstat(log.fileno()).st_size
    limit = 1024 * 1024
    text = os.pread(log.fileno(), min(size, limit), 0)
    return {"direct_io_open_messages": text.count(b"opened with direct I/O"),
            "buffered_fallback_messages": text.count(b"Falling back to buffered I/O"),
            "lazy_tensor_messages": text.count(b"lazy read enabled"),
            "direct_load_mode_messages": text.count(b"(load_mode = dio)"),
            "log_prefix_truncated": size > limit}


def backend_flags(args, endpoint):
    configured = configured_gguf(args)
    try:
        model = configured.resolve(strict=True)
    except OSError as exc:
        raise Unavailable(f"GGUF is unavailable at {configured}") from exc
    if not model.is_file() or not os.access(model, os.R_OK):
        raise Unavailable(f"GGUF is not a readable file: {model}")
    flags = [
        os.environ["PHASE1_LLAMA"], "--model", str(model), "--host", str(endpoint),
        "--ctx-size", "8192", "--parallel", "1", "--n-gpu-layers", "-1",
        "--fit-target", str(args.vram_reserve), *loading_options(args), *memory_options(args),
        "--offline", "--poll", str(args.poll), "--sleep-idle-seconds", str(args.idle_seconds),
        "--spec-type", speculation_mode(args),
    ]
    if args.no_warmup:
        flags.append("--no-warmup")
    return flags


@contextlib.contextmanager
def managed_backend(args, *, announce=False, log_path=None):
    from runtime_resources import sample_resources
    root = runtime_directory()
    fd = os.open(root / "backend.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+") as lock, (
        log_path.open("x+b") if log_path else tempfile.TemporaryFile()
    ) as log:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Unavailable("Another Pi session already owns the local model") from exc
        endpoint = root / "backend.sock"
        flags = backend_flags(args, endpoint)
        try:
            if not stat.S_ISSOCK(endpoint.lstat().st_mode):
                raise Unavailable("The Pi backend socket path is occupied")
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
                probe.settimeout(1)
                try:
                    probe.connect(str(endpoint))
                except ConnectionRefusedError:
                    endpoint.unlink()
                else:
                    raise Unavailable("The Pi backend socket is already serving requests")
        except FileNotFoundError:
            pass
        if announce:
            print("Loading the local model…", file=sys.stderr, flush=True)
        started = time.monotonic()
        env = {"HOME": str(root), "XDG_CACHE_HOME": str(root), "LANG": "C.UTF-8"}
        process = subprocess.Popen(
            [sys.executable, "-I", __file__, str(os.getpid()), *flags],
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env,
            start_new_session=True,
        )
        try:
            with sample_resources(args, process, memory_options(args),
                                  loading_flags=loading_options(args)) as ready:
                info = wait_for_backend(args, process, endpoint, log, started)
                if getattr(args, "command", None) in ("smoke", "benchmark"):
                    ready(startup_log_signals(log))
                yield info
        finally:
            stop(process)
            endpoint.unlink(missing_ok=True)


def wait_for_backend(args, process, endpoint, log, started):
    while not healthy(endpoint):
        code = process.poll()
        if code is not None:
            log.seek(max(0, log.seek(0, os.SEEK_END) - 4096))
            lines = log.read().decode(errors="replace").strip().splitlines()
            detail = lines[-1] if lines else f"exit {code}"
            raise Unavailable(f"Local llama.cpp failed to start: {detail}")
        if time.monotonic() - started >= STARTUP_TIMEOUT:
            raise Unavailable("Local llama.cpp did not become ready within 180 seconds")
        time.sleep(0.2)
    return endpoint, time.monotonic() - started


def exec_with_parent_death(parent, executable, arguments):
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:  # PR_SET_PDEATHSIG
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    # Cover the race where Pi exits before the child reaches prctl.
    if os.getppid() != parent:
        raise SystemExit(1)
    os.execv(executable, [executable, *arguments])


if __name__ == "__main__":
    exec_with_parent_death(int(sys.argv[1]), sys.argv[2], sys.argv[3:])

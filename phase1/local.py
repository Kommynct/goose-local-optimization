"""Pinned Pi launcher. All agent code and grading run inside Bubblewrap."""
import argparse
import contextlib
import fcntl
import http.client
import http.server
import json
import os
from pathlib import Path
import signal
import socketserver
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import threading

sys.path.insert(0, str(Path(__file__).parent))
from backend import (DEFAULT_IDLE_SECONDS, DEFAULT_POLL, DEFAULT_VRAM_RESERVE, DEFAULT_MEMORY_PROFILE,
                     Unavailable, connection,
                     managed_backend, runtime_directory, speculation_mode)
from trials import verify, smoke, benchmark, dry_run
from workspace import named_task, export_patch

ROOT = Path(__file__).parent
PORT = 11434
PROVIDER = "local-llama"
CONTEXT = 8192
OUTPUT = 2048
PI_REVISION = "867444aa64f64a5dd69efe74a620530fa5fd37ea"
TOOLS = "read,bash,edit,write"
MAX_BODY = 1024 * 1024
DEFAULT_EFFORT = "none"
DEFAULT_TEMPERATURE = 0.2
PROMPT = ("You are a coding assistant in /workspace. Follow the user's tool choices and step order. "
          "When the inputs for a requested tool call are known, call it immediately. Read only to get "
          "missing information. The edit tool checks whether the supplied old text matches. Use "
          "finalNewline=true when creating a file that needs a trailing newline. Trust the success receipt "
          "for an exact file change and finish the task. Use bash for searches, commands and tests. "
          "Run relevant tests when changing behavior. If the user asks for exact text, copy it verbatim "
          "into the final answer without any narration or formatting. For direct questions, answer directly.")


def models(port=None):
    endpoint = port if port is not None else runtime_directory() / "backend.sock"
    conn = connection(endpoint, timeout=5)
    try:
        conn.request("GET", "/v1/models")
        with conn.getresponse() as response:
            if response.status != 200:
                raise Unavailable(f"/v1/models returned HTTP {response.status}")
            data = json.loads(response.read(MAX_BODY))
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise Unavailable("Cannot read the local /v1/models endpoint") from exc
    finally:
        conn.close()
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise Unavailable("Invalid /v1/models response")
    return sorted({
        item["id"] for item in data["data"]
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]
    })


def model_id(requested, port=None):
    ids = models(port)
    if not ids:
        raise Unavailable("Load a GGUF into the local llama.cpp service first")
    if requested is not None:
        if requested not in ids:
            raise Unavailable("The requested model ID is absent from /v1/models")
        return requested
    if len(ids) != 1:
        raise Unavailable("Select one advertised model with --model-id")
    return ids[0]


def configure(directory, model, compact=True):
    directory.mkdir(mode=0o700)
    provider = {
        "baseUrl": f"http://127.0.0.1:{PORT}/v1",
        "api": "openai-completions",
        "apiKey": "local-only",
        "compat": {
            "supportsStore": False, "supportsDeveloperRole": False,
            "supportsReasoningEffort": False, "maxTokensField": "max_tokens",
            "supportsUsageInStreaming": True,
        },
        "models": [{
            "id": model, "input": ["text"], "reasoning": False,
            "contextWindow": CONTEXT, "maxTokens": OUTPUT,
            "cost": dict(input=0, output=0, cacheRead=0, cacheWrite=0),
        }],
    }
    limits = {"reserveTokens": OUTPUT, "keepRecentTokens": 3072}
    settings = {
        "defaultProvider": PROVIDER, "defaultModel": model,
        "defaultTools": TOOLS.split(","), "cacheWarming": "off",
        "enabledModels": [f"{PROVIDER}/{model}"],
        "compaction": {
            "enabled": compact, **limits,
            "modelOverrides": {f"{PROVIDER}/{model}": limits},
        },
        "retry": {"enabled": False},
    }
    (directory / "models.json").write_text(json.dumps({"providers": {PROVIDER: provider}}))
    (directory / "settings.json").write_text(json.dumps(settings))


class Relay(http.server.BaseHTTPRequestHandler):
    """Allow only model listing and bounded, text-only chat to one fixed host port."""
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def do_GET(self):
        if self.path != "/v1/models":
            self.send_error(403)
            return
        self.forward()

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            self.send_error(403)
            return
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or self.headers.get_all("Transfer-Encoding"):
                raise ValueError()
            length = int(lengths[0])
            if not 0 < length <= MAX_BODY:
                raise ValueError()
            request = json.loads(self.rfile.read(length))
            messages = request["messages"]
            if request["model"] != self.server.model or not isinstance(messages, list):
                raise ValueError()
            if any(not isinstance(msg, dict) or not text_message(msg) for msg in messages):
                raise ValueError()
            allowed = {
                "model", "messages", "tools", "tool_choice", "stream", "stream_options",
                "parallel_tool_calls", "temperature", "top_p", "stop", "seed",
            }
            payload = {key: value for key, value in request.items() if key in allowed}
            payload["reasoning_effort"] = self.server.effort
            payload["temperature"] = self.server.temperature
            if payload.get("tools"):
                payload["parallel_tool_calls"] = False
            if self.server.seed is not None:
                payload["seed"] = self.server.seed
            limit = request.get("max_tokens", OUTPUT)
            if type(limit) is not int or limit < 1:
                raise ValueError()
            payload["max_tokens"] = min(limit, OUTPUT)
            body = json.dumps(payload, allow_nan=False).encode()
        except (ValueError, KeyError, TypeError, OSError):
            self.send_error(400)
            return
        self.forward(body)

    def forward(self, body=None):
        if not self.server.active.acquire(blocking=False):
            self.send_error(429)
            return
        conn = connection(self.server.upstream, timeout=180)
        start = time.monotonic()
        timing = {"ttft_ms": None, "prompt_tps": None, "decode_tps": None}
        status = None
        try:
            headers = {"Content-Type": "application/json"} if body is not None else {}
            conn.request(self.command, self.path, body, headers)
            with conn.getresponse() as response:
                status = response.status
                media = response.getheader("Content-Type", "application/json")
                self.send_response(status)
                self.send_header("Content-Type", media)
                self.end_headers()
                if media.partition(";")[0] == "text/event-stream":
                    self.forward_events(response, start, timing)
                else:
                    while chunk := response.read1(65536):
                        self.wfile.write(chunk)
        except (OSError, http.client.HTTPException):
            if not self.wfile.closed:
                self.close_connection = True
        finally:
            conn.close()
            if body is not None and self.server.timings is not None and len(self.server.timings) < 256:
                self.server.timings.append({"http_status": status, "wall_s": time.monotonic() - start,
                                            **timing})
            self.server.active.release()

    def forward_events(self, response, start, timing):
        while line := response.readline(65536):
            self.wfile.write(line)
            if not line.startswith(b"data: {"):
                continue
            try:
                data = json.loads(line[6:])
                deltas = [choice.get("delta") or {} for choice in data.get("choices", [])]
                if timing["ttft_ms"] is None and any(
                    delta.get(key) for delta in deltas
                    for key in ("content", "reasoning_content", "tool_calls")
                ):
                    timing["ttft_ms"] = (time.monotonic() - start) * 1000
                reported = data.get("timings") or {}
                for source, target in (("prompt_per_second", "prompt_tps"),
                                       ("predicted_per_second", "decode_tps")):
                    value = reported.get(source)
                    if type(value) in (int, float) and value > 0:
                        timing[target] = value
            except (AttributeError, TypeError, ValueError):
                # The SDK still receives the original SSE bytes.
                pass


def text_message(message):
    if message.get("role") not in ("system", "user", "assistant", "tool"):
        return False
    fields = {"role", "content", "name", "tool_calls", "tool_call_id"}
    if message["role"] == "assistant" and isinstance(message.get("reasoning_content"), str):
        fields.add("reasoning_content")
    if message.keys() - fields:
        return False
    content = message.get("content")
    return content is None or isinstance(content, str) or (
        isinstance(content, list) and all(
            isinstance(part, dict) and set(part) == {"type", "text"}
            and part["type"] == "text" and isinstance(part["text"], str)
            for part in content
        )
    )


class UnixRelay(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def __init__(self, *args):
        self.connections = threading.BoundedSemaphore(8)
        super().__init__(*args)

    def process_request(self, request, address):
        if not self.connections.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.connections.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.connections.release()

    def get_request(self):
        request, _ = super().get_request()
        return request, ("sandbox", 0)


@contextlib.contextmanager
def relay(root, model, port, timings=None, seed=None, *, effort=DEFAULT_EFFORT,
          temperature=DEFAULT_TEMPERATURE):
    socket = root / "relay"
    with UnixRelay(str(socket), Relay) as server:
        server.model = model
        server.upstream = port
        server.active = threading.BoundedSemaphore(1)
        server.timings = timings
        server.seed = seed
        server.effort = effort
        server.temperature = temperature
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield socket
        finally:
            server.shutdown()
            thread.join()


def box(workspace, command, *, agent=None, broker=None, grade=None, readonly_git=False, sessions=None):
    closure = Path(os.environ["PHASE1_CLOSURE"]).read_text().splitlines()
    args = [os.environ["PHASE1_BWRAP"], "--unshare-all", "--unshare-user", "--disable-userns",
            "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--clearenv",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/home/agent",
            "--size", str(256 * 1024 * 1024), "--tmpfs", "/tmp",
            "--dir", "/nix/store", "--dir", "/etc", "--bind", str(workspace), "/workspace"]
    for path in closure:
        args += ["--ro-bind", path, path]
    for name, value in {
        "HOME": "/home/agent", "USER": "agent", "LANG": "C.UTF-8",
        "PATH": os.environ["PHASE1_PATH"], "SHELL": "/bin/bash",
        "TERM": os.environ.get("TERM", "dumb"), "XDG_CONFIG_HOME": "/home/agent/.config",
        "XDG_CACHE_HOME": "/home/agent/.cache", "GIT_CONFIG_NOSYSTEM": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "PI_CODING_AGENT_DIR": "/agent", "PI_OFFLINE": "1", "NO_COLOR": "1",
    }.items():
        args += ["--setenv", name, value]
    shell = os.environ["PHASE1_BASH"]
    args += ["--symlink", shell, "/bin/bash", "--symlink", shell, "/bin/sh",
             "--symlink", os.environ["PHASE1_SHELL_TOOLS"] + "/env", "/usr/bin/env"]
    if agent:
        args += ["--tmpfs", "/agent"]
        for config in ("settings.json", "models.json"):
            args += ["--ro-bind", str(agent / config), "/agent/" + config]
        args += ["--ro-bind", str(ROOT / "context-budget.mjs"), "/agent/context-budget.mjs"]
    if sessions is not None:
        args += ["--bind", str(sessions), "/sessions"]
    if readonly_git:
        metadata = workspace / ".git"
        if metadata.is_symlink() or not metadata.is_dir():
            raise ValueError("Invalid scratch Git metadata")
        args += ["--ro-bind", str(metadata), "/workspace/.git"]
    if grade:
        args += ["--ro-bind", str(grade), "/grade"]
    if broker:
        args += ["--ro-bind", str(broker), "/relay"]
        command = [shell, "-c", '''
            socat TCP4-LISTEN:11434,bind=127.0.0.1,reuseaddr,fork,max-children=8 UNIX-CONNECT:/relay &
            exec "$@"
        ''', "phase1", *command]
    return [*args, "--remount-ro", "/", "--chdir", "/workspace", "--", shell, "-ec", """
        ulimit -c 0
        ulimit -f 32768
        ulimit -n 256
        ulimit -t 300
        exec "$@"
    """, "phase1", *command]


def pi_args(model, tools, *, persistent=False):
    cli = [os.environ["PHASE1_PI"], "--offline", "--no-approve",
           "--no-extensions", "--extension", "/agent/context-budget.mjs",
           "--no-mcp", "--no-skills", "--no-prompt-templates",
           "--no-themes", "--no-context-files", "--agent-dir", "/agent",
           *(["--session-dir", "/sessions", "--session-id", "local"] if persistent else ["--no-session"]),
           "--provider", PROVIDER, "--model", model, "--thinking", "off", "--system-prompt", PROMPT]
    return cli + (["--tools", tools] if tools else ["--no-tools"])


def private_directory(path):
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077):
        raise ValueError(f"Expected a private directory owned by this user: {path}")
    return path


@contextlib.contextmanager
def launch_workspace(repo):
    if repo is None:
        state_home = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
        state = private_directory(state_home / "pi-local")
        fd = os.open(state / "workspace.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError("The Pi workspace is already in use") from exc
            yield private_directory(state / "workspace"), False
        return

    git = os.environ["PHASE1_GIT"]
    source = Path(repo).resolve()
    # Git archive includes only tracked data and honors export-ignore.
    with tempfile.TemporaryFile() as archive:
        subprocess.run([git, "-C", source, "archive", "--format=tar", "HEAD"],
                       stdout=archive, check=True)
        archive.seek(0)
        root = Path(tempfile.mkdtemp(prefix="pi-local-checkout-", dir="/tmp"))
        workspace = root / "workspace"
        workspace.mkdir()
        with tarfile.open(fileobj=archive, mode="r:") as tar:
            tar.extractall(workspace, filter="data")
    subprocess.run(box(workspace, [git, "init", "-q", "--template="]), check=True)
    subprocess.run(box(workspace, [git, "add", "-f", "--", "."]), check=True)
    yield workspace, True


@contextlib.contextmanager
def launch_context(args):
    if args.task is not None:
        with named_task(args.task, args.repo, box, private_directory) as task:
            yield task.workspace, True, task.sessions
    else:
        with launch_workspace(args.repo) as (workspace, snapshot):
            yield workspace, snapshot, None


def launch(args):
    with launch_context(args) as (workspace, snapshot, sessions), tempfile.TemporaryDirectory(
        prefix="pi-local-session-", dir="/tmp"
    ) as temp, managed_backend(args, announce=True) as (endpoint, _):
        selected = model_id(args.model_id, endpoint)
        root = Path(temp)
        agent = root / "agent"
        configure(agent, selected)
        label = "Scratch checkout" if snapshot else "Pi workspace"
        print(f"{label}: {workspace}", file=sys.stderr, flush=True)
        with relay(root, selected, endpoint, effort=args.effort, temperature=args.temperature) as broker:
            cli = pi_args(selected, TOOLS, persistent=sessions is not None)
            if args.prompt is not None:
                cli += ["--print", "--", args.prompt]
            return subprocess.run(box(workspace, cli, agent=agent, broker=broker,
                                      readonly_git=snapshot, sessions=sessions)).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("launch")
    run.add_argument("--repo", help="Copy a Git checkout into a separate scratch directory")
    run.add_argument("--task", help="Create a named private task with --repo, or reopen it without --repo")
    run.add_argument("--prompt")
    run.add_argument("--model-id")
    sampling_options(run)
    inference_options(run)
    review = commands.add_parser("review", help="Export a named task as a patch without model inference")
    review.add_argument("task")
    review.add_argument("--output", type=Path, required=True)
    workflow_check = commands.add_parser("verify-workflow")
    workflow_check.add_argument("--output", type=Path, required=True)
    model_check = commands.add_parser("models")
    model_check.add_argument("--model-id")
    for name in ("verify", "dry-run", "smoke", "benchmark"):
        check = commands.add_parser(name)
        check.add_argument("--output", type=Path, required=True)
        if name == "smoke":
            check.add_argument("--preliminary", action="store_true")
        if name in ("smoke", "benchmark"):
            check.add_argument("--case", action="append", metavar="FIXTURE_ID")
            sampling_options(check)
            inference_options(check)
            check.add_argument("--model-id")
            check.add_argument("--project", default=None)
            check.add_argument("--provenance", type=Path)
            check.add_argument("--timeout", type=int, default=180)
            check.add_argument("--no-compaction", action="store_true")
            check.add_argument("--seed", type=int)
            check.add_argument("--traces", type=Path)
    args = parser.parse_args()
    api = sys.modules[__name__]
    try:
        temperature = getattr(args, "temperature", DEFAULT_TEMPERATURE)
        if not 0 <= temperature <= 2:
            raise ValueError("--temperature must be between 0 and 2")
        if getattr(args, "vram_reserve", DEFAULT_VRAM_RESERVE) < 0:
            raise ValueError("--vram-reserve must be nonnegative")
        if args.command == "launch":
            return launch(args)
        if args.command == "review":
            with named_task(args.task, None, box, private_directory) as task:
                size = export_patch(task, args.output, box)
                print(f"Patch: {size} bytes; source commit {task.source}")
            return 0
        if args.command == "verify-workflow":
            from workflow_checks import verify_workflow
            return verify_workflow(api, args)
        if args.command == "models":
            print(json.dumps({"id": model_id(args.model_id)}))
            return 0
        return {"verify": verify, "dry-run": dry_run, "smoke": smoke,
                "benchmark": benchmark}[args.command](api, args)
    except Unavailable as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except subprocess.CalledProcessError as exc:
        print(f"Phase 1 setup command exited {exc.returncode}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError) as exc:
        print(f"Phase 1: {exc}", file=sys.stderr)
        return 2


def sampling_options(parser):
    parser.add_argument("--effort", choices=("none", "low", "high", "xhigh"),
                        default=DEFAULT_EFFORT, help="Model reasoning effort (default: %(default)s)")
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)


def inference_options(parser):
    parser.add_argument("--gguf", type=Path, help="Main shard of an installed GGUF")
    parser.add_argument("--idle-seconds", type=int, default=DEFAULT_IDLE_SECONDS,
                        help="Unload model after this many idle seconds while Pi is open")
    parser.add_argument("--poll", type=int, choices=range(0, 101), metavar="0..100", default=DEFAULT_POLL)
    parser.add_argument("--vram-reserve", type=int, metavar="MIB", default=DEFAULT_VRAM_RESERVE,
                        help="Target GPU memory margin in MiB (default: %(default)s)")
    parser.add_argument("--speculation", choices=("none", "ngram-simple", "draft-mtp"),
                        help="Decoding mode (default: embedded MTP with the installed Unbound model)")
    parser.add_argument("--memory-profile", choices=("direct", "compact", "baseline"), default=DEFAULT_MEMORY_PROFILE,
                        help="Inference loading, working-memory and thread profile (default: %(default)s)")
    parser.add_argument("--no-warmup", action="store_true", help="Skip llama.cpp's startup warmup")


def terminate(_signum, _frame):
    raise SystemExit(143)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    sys.exit(main())

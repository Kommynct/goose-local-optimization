"""Integration verification and frozen development/protocol suite execution."""
import contextlib
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import select
import signal
import stat
import subprocess
import tempfile
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch
import uuid

SUITES = Path(__file__).with_name("suites.json")
CHECK_TIMEOUT = 25
APP_VERSION = "1.8.0"
MOCK_ID = "fixture/openai-test"


def emit(out, record):
    print(json.dumps({"schema_version": 1, **record}, sort_keys=True), file=out, flush=True)


def swap_pages():
    try:
        values = dict(line.split() for line in Path("/proc/vmstat").read_text().splitlines())
        return tuple(int(values[key]) for key in ("pswpin", "pswpout"))
    except (OSError, KeyError, ValueError):
        return None


def execute(command, timeout):
    """Bound output on disk and reap the sandbox with per-child resource accounting."""
    start = time.monotonic()
    swap_before = swap_pages()
    timed_out = False
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                              start_new_session=True) as process:
            try:
                while True:
                    pid, status, usage = os.wait4(process.pid, os.WNOHANG)
                    if pid:
                        break
                    if time.monotonic() - start >= timeout:
                        timed_out = True
                        os.killpg(process.pid, signal.SIGKILL)
                        _, status, usage = os.wait4(process.pid, 0)
                        break
                    time.sleep(0.02)
            except BaseException:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                raise
            process.returncode = os.waitstatus_to_exitcode(status)
        stdout.seek(0)
        stderr.seek(0)
        content = stdout.read()
        error = stderr.read(4096)
    swap_after = swap_pages()
    swap = [None, None]
    if swap_before is not None and swap_after is not None:
        swap = [(after - before) * os.sysconf("SC_PAGE_SIZE") / 2**20
                for before, after in zip(swap_before, swap_after)]
    return {
        "rc": process.returncode, "timeout": timed_out, "stdout": content, "stderr": error,
        "wall_s": time.monotonic() - start,
        "resources": {"peak_rss_mib": usage.ru_maxrss / 1024, "major_faults": usage.ru_majflt,
                      "swap_in_mib": swap[0], "swap_out_mib": swap[1], "swap_scope": "host"},
    }


def suites():
    return json.loads(SUITES.read_text())


def materialize(workspace, fixture):
    for name, contents in fixture.get("files", {}).items():
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contents, dict):
            contents = contents["repeat"] * contents["count"]
        path.write_text(contents)


def snapshot(root):
    files = {}
    for directory, subdirs, names in os.walk(root, followlinks=False):
        if Path(directory) == root and ".git" in subdirs:
            subdirs.remove(".git")
        for name in (*subdirs, *names):
            path = Path(directory) / name
            mode = path.lstat().st_mode
            relative = path.relative_to(root).as_posix()
            if stat.S_ISREG(mode):
                with path.open("rb") as file:
                    files[relative] = (stat.S_IMODE(mode), hashlib.file_digest(file, "sha256").digest())
            elif not stat.S_ISDIR(mode):
                files[relative] = (mode, None)
    return files


def events(output):
    parsed = []
    for line in output.split(b"\n"):
        if line.strip():
            item = json.loads(line)
            if not isinstance(item, dict) or not isinstance(item.get("type"), str):
                raise ValueError("Invalid Pi event")
            parsed.append(item)
    if not parsed or parsed[0]["type"] != "session":
        raise ValueError("Missing Pi JSONL session header")
    return parsed


def metrics(trace):
    messages = [event["message"] for event in trace
                if event["type"] == "message_end" and event.get("message", {}).get("role") == "assistant"]
    tools = [event for event in trace if event["type"] == "tool_execution_end"]
    usage = [message["usage"] for message in messages if "usage" in message]
    final = "".join(part.get("text", "") for part in (messages[-1].get("content", []) if messages else [])
                    if part.get("type") == "text").strip()
    return final, {
        "model_calls": len(messages),
        "tool_calls": len(tools),
        "tool_errors": sum(bool(tool.get("isError")) for tool in tools),
        "tool_trace": [{"tool": tool["toolName"], "error": bool(tool.get("isError"))} for tool in tools],
        "prompt_tokens": sum(item.get("input", 0) + item.get("cacheRead", 0)
                             + item.get("cacheWrite", 0) for item in usage) if usage else None,
        "completion_tokens": sum(item.get("output", 0) for item in usage) if usage else None,
        "compactions": sum(event["type"] == "compaction_end" and bool(event.get("result")) for event in trace),
        "compaction_attempts": sum(event["type"] == "compaction_start" for event in trace),
        "retries": sum(event["type"] == "auto_retry_start" for event in trace),
        "assistant_errors": sum(message.get("stopReason") in ("error", "aborted") for message in messages),
        "context_overflow": any("overflow" == event.get("reason") for event in trace),
        "truncated_results": sum(bool(((tool.get("result") or {}).get("details") or {}).get("truncation"))
                                 for tool in tools),
        "context_budgeted_results": sum(bool(((tool.get("result") or {}).get("details") or {}).get("contextBudgeted"))
                                        for tool in tools),
    }


def grade(api, workspace, checker, directory):
    if "python" in checker:
        (directory / "check.py").write_text(
            "import sys\nsys.path.insert(0, '/workspace')\n" + checker["python"] +
            "\nprint('PHASE1_CHECK_DONE')\n")
        command = [os.environ["PHASE1_PYTHON"], "-I", "-B", "/grade/check.py"]
        expected = b"PHASE1_CHECK_DONE"
    else:
        (directory / "check.rs").write_text(checker["rust"])
        command = [os.environ["PHASE1_BASH"], "-ec",
                   "rustc --test /grade/check.rs -o /tmp/check && /tmp/check"]
        expected = b"1 passed"
    result = execute(api.box(workspace, command, grade=directory), CHECK_TIMEOUT)
    return not result["timeout"] and result["rc"] == 0 and expected in result["stdout"]


def record(api, case, task_set, provenance, compact):
    return {
        "kind": "agent_task", "trial_id": str(uuid.uuid4()), "task_id": case["id"],
        "task_set": task_set, "git_revisions": {
            "project": provenance.get("project"), "harness": api.PI_REVISION,
            "engine": provenance.get("engine"),
        },
        "model": provenance.get("model"), "hardware": provenance.get("hardware"),
        "config": {**provenance.get("config", {}), "context": api.CONTEXT, "max_tokens": api.OUTPUT,
                   "compaction": compact, "reserve_tokens": api.OUTPUT, "keep_recent_tokens": 3072,
                   "cache_warming": "off"},
        "status": "not-run",
        "outcome": {"passed": None, "tests_passed": None, "tests_failed": None,
                    "incorrect_edits": None, "failure": None},
        "timing": {"wall_s": None, "ttft_ms": None, "prompt_tps": None, "decode_tps": None},
        "resources": None, "agent": None,
    }


def trial(api, case, task_set, selected, port, timeout, provenance, compact, traces=None, seed=None,
          **sampling):
    summary = record(api, case, task_set, provenance, compact)
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="pi-trial-", dir="/tmp") as tmp:
        root = Path(tmp)
        workspace, agent, grader = (root / name for name in ("workspace", "agent", "checker"))
        workspace.mkdir()
        grader.mkdir()
        materialize(workspace, case)
        before = snapshot(workspace)
        api.configure(agent, selected, compact)
        cli = api.pi_args(selected, case.get("tools", api.TOOLS))
        timings = []
        with api.relay(root, selected, port, timings, seed, **sampling) as broker:
            result = execute(api.box(workspace, cli + ["--mode", "json", "--", case["prompt"]],
                                     agent=agent, broker=broker), timeout)
        if traces:
            (traces / (summary["trial_id"] + ".jsonl")).write_bytes(result["stdout"])
            (traces / (summary["trial_id"] + ".stderr")).write_bytes(result["stderr"])
        if task_set == "integration" and result["rc"] and result["stderr"]:
            print(result["stderr"].decode(errors="replace").strip().split("\n")[0],
                  file=sys.stderr)
        checks = []
        if result["timeout"]:
            checks.append(("timeout", False))
        elif result["rc"]:
            checks.append(("sandbox_or_pi_exit", False))
        try:
            trace = events(result["stdout"])
            final, counters = metrics(trace)
            summary["agent"] = counters
            checks.append(("agent_settled", any(e["type"] == "agent_settled" and not e.get("aborted")
                                                for e in trace)))
            checks.append(("assistant_error", not counters["assistant_errors"]))
            calls = [entry["tool"] for entry in counters["tool_trace"]]
            if "calls" in case:
                matches = calls == case["calls"]
                if case.get("context_probe"):
                    matches = 1 <= len(calls) <= 2 and all(call == "read" for call in calls)
                checks.append(("tool_sequence", matches))
                checks.append(("tool_error", bool(counters["tool_errors"]) == case.get("tool_error", False)))
            if "answer" in case:
                checks.append(("response", final == case["answer"]))
            if case.get("truncated"):
                checks.append(("tool_output_truncation", bool(counters["truncated_results"])))
        except (KeyError, TypeError, ValueError):
            checks.append(("invalid_pi_jsonl", False))
        after = snapshot(workspace)
        changed = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}
        expected = sorted(case.get("changes", case.get("paths", [])))
        bad = len(changed.symmetric_difference(expected))
        for name, contents in case.get("changes", {}).items():
            expected_digest = hashlib.sha256(contents.encode()).digest()
            if name in changed and after.get(name, (None, None))[1] != expected_digest:
                bad += 1
        checks.append(("diff_invariants", bad == 0))
        if "check" in case and bad == 0 and not result["timeout"] and result["rc"] == 0:
            checks.append(("fixture_tests", grade(api, workspace, case["check"], grader)))
        failed = [name for name, passed in checks if not passed]
        summary["outcome"] = {
            "passed": not failed, "tests_passed": len(checks) - len(failed),
            "tests_failed": len(failed), "incorrect_edits": bad, "failure": failed[0] if failed else None,
            "checks": dict(checks),
        }
        summary["timing"]["wall_s"] = time.monotonic() - start
        if timings:
            summary["timing"].update(
                {"ttft_ms": timings[0]["ttft_ms"], "prompt_tps": timings[0]["prompt_tps"],
                 "decode_tps": timings[0]["decode_tps"], "inference_requests": timings})
        summary["resources"] = result["resources"]
        summary["status"] = "failed" if failed else "passed"
    return summary


def trial_command(api, args, task_set, cases):
    if args.timeout < 1:
        raise ValueError("--timeout must be positive")
    if args.seed is not None and not 0 <= args.seed < 2**32 - 1:
        raise ValueError("--seed must be an unsigned 32-bit integer below 4294967295")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.traces:
        args.traces.mkdir(mode=0o700)
    provenance = json.loads(args.provenance.read_text()) if args.provenance else {}
    provenance.setdefault("config", {}).update(reasoning_effort=args.effort,
                                                temperature=args.temperature,
                                                poll=args.poll, idle_seconds=args.idle_seconds,
                                                fit_target_mib=args.vram_reserve,
                                                spec=api.speculation_mode(args), warmup=not args.no_warmup,
                                                backend_lifetime="session")
    if args.seed is not None:
        provenance.setdefault("config", {})["seed"] = args.seed
    if args.project:
        provenance["project"] = args.project
    if not provenance.get("project"):
        git = os.environ["PHASE1_GIT"]
        proc = subprocess.run([git, "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
        provenance["project"] = proc.stdout.strip() if proc.returncode == 0 else None
    compact = not args.no_compaction
    with args.output.open("x") as out, contextlib.ExitStack() as ownership:
        try:
            log_path = args.traces / "llama-server.log" if args.traces else None
            endpoint, startup_s = ownership.enter_context(api.managed_backend(args, log_path=log_path))
            selected = api.model_id(args.model_id, endpoint)
        except api.Unavailable:
            for case in cases:
                item = record(api, case, task_set, provenance, compact)
                item["outcome"]["failure"] = "no_selectable_local_model"
                emit(out, item)
            emit(out, {"kind": "model_run", "task_set": task_set, "status": "not-run",
                       "failure": "no_selectable_local_model", "model": provenance.get("model")})
            raise
        start = time.monotonic()
        successes = attempted = 0
        for index, case in enumerate(cases):
            # Protocol acceptance starts with no-tools text, then a read-only call.
            if task_set == "protocol" and index >= 1 and successes < min(index, 2):
                item = record(api, case, task_set, provenance, compact)
                item["outcome"]["failure"] = "preliminary_smoke_failed"
            else:
                item = trial(api, case, task_set, selected, endpoint, args.timeout,
                             provenance, compact, args.traces, args.seed,
                             effort=args.effort, temperature=args.temperature)
                attempted += 1
                successes += item["outcome"]["passed"]
            emit(out, item)
        total = time.monotonic() - start
        emit(out, {"kind": "model_run", "task_set": task_set,
                   "status": "passed" if successes == len(cases) else "failed",
                   "model": provenance.get("model"), "server_endpoint": "http://127.0.0.1:11434/v1",
                   "startup_s": startup_s, "wall_s": total, "end_to_end_s": startup_s + total})
        emit(out, {"kind": "suite", "task_set": task_set, "passed": successes,
                   "attempted": attempted, "scheduled": len(cases), "wall_s": total,
                   "startup_s": startup_s, "end_to_end_s": startup_s + total,
                   "pass_rate": successes / attempted if attempted else None,
                   "successes_per_1000_s": 1000 * successes / total if total else None,
                   "end_to_end_successes_per_1000_s": 1000 * successes / (startup_s + total)})
    return int(successes != len(cases))


def smoke(api, args):
    cases = suites()["protocol"]
    if args.preliminary and args.case:
        raise ValueError("Choose --preliminary or --case")
    if args.case:
        cases = select_cases(cases, [case["id"] for case in cases[:2]] + args.case)
    return trial_command(api, args, "protocol", cases[:2] if args.preliminary else cases)


def benchmark(api, args):
    return trial_command(api, args, "development", select_cases(suites()["development"], args.case))


def select_cases(cases, selected):
    if not selected:
        return cases
    ids = set(selected)
    if unknown := ids - {case["id"] for case in cases}:
        raise ValueError(f"Unknown fixture: {', '.join(sorted(unknown))}")
    return [case for case in cases if case["id"] in ids]


class MockOpenAI(http.server.BaseHTTPRequestHandler):
    """Deterministic HTTP/SSE fixture for the installed CLI, with no model involved."""
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": MOCK_ID}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = data["messages"]
        self.server.requests.append({
            "model": data.get("model"), "max_tokens": data.get("max_tokens"),
            "tools": [item["function"]["name"] for item in data.get("tools", [])],
            "authorized": self.headers.get("Authorization") is not None,
            "path": self.path,
            "seed": data.get("seed"),
            "reasoning_replayed": any(
                item.get("reasoning_content") == "Read the fixture." for item in messages
            ),
        })
        tool_results = [item["content"] for item in messages if item["role"] == "tool"]
        user_text = "\n".join(str(item.get("content")) for item in messages if item["role"] == "user")
        malformed = "Exercise malformed arguments and recover." in user_text
        offset_probe = "Exercise an invalid decimal offset and recover." in user_text
        paged = "Exercise a bounded read and continue." in user_text
        write_probe = "Write the fixture with a final newline." in user_text
        continuation = re.search(r"offset=(\d+)", tool_results[0]) if paged and tool_results else None
        if paged and tool_results and (len(tool_results) == 2 or continuation is None):
            bounded = (len(tool_results) == 2 and continuation is not None
                       and all(len(value.encode()) <= 2048 for value in tool_results)
                       and tool_results[0].startswith("Line 1 ")
                       and tool_results[1].startswith(f"Line {continuation[1]} "))
            delta, finish = {"content": "bounded-ok" if bounded else "wrong"}, "stop"
        elif write_probe and tool_results:
            receipt = "8 bytes, final newline present" in str(tool_results[0])
            delta, finish = {"content": "wrote" if receipt else "wrong"}, "stop"
        elif not paged and tool_results and (not (malformed or offset_probe) or len(tool_results) == 2):
            content = "stub-token" if any("stub-token" in str(item) for item in tool_results) else "wrong"
            delta, finish = {"content": content}, "stop"
        elif data.get("tools"):
            tool_name = "write" if write_probe else "read"
            arguments = {"path": "fixture.txt"}
            if continuation:
                arguments["offset"] = int(continuation[1])
            if offset_probe:
                arguments["offset"] = "not-a-number" if not tool_results else "1"
            if write_probe:
                arguments.update(content="fixture", finalNewline=True)
            serialized = "{" if malformed and not tool_results else json.dumps(arguments)
            delta, finish = {"reasoning_content": "Read the fixture.", "tool_calls": [{
                "index": 0, "id": f"call_{len(tool_results) + 1}", "type": "function",
                "function": {"name": tool_name, "arguments": serialized},
            }]}, "tool_calls"
        else:
            delta, finish = {"content": "PHASE1_READY"}, "stop"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        base = {"id": "stub", "object": "chat.completion.chunk", "created": 0, "model": MOCK_ID}
        for choices in (
            [{"index": 0, "delta": {"role": "assistant", **delta}, "finish_reason": None}],
            [{"index": 0, "delta": {}, "finish_reason": finish}],
        ):
            self.wfile.write(b"data: " + json.dumps({**base, "choices": choices}).encode() + b"\n\n")
        self.wfile.write(b"data: " + json.dumps({**base, "choices": [],
                          "usage": {"prompt_tokens": 100, "completion_tokens": 12}}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")


@contextlib.contextmanager
def fixture_server():
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockOpenAI) as server:
        server.requests = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def isolation_probe(api, root, workspace, port):
    host_canary = root / "host-secret"
    host_canary.write_text("phase1-host-only")
    (workspace / "escape").symlink_to(host_canary)
    (workspace / ".git").symlink_to(root, target_is_directory=True)
    agent = root / "probe-agent"
    api.configure(agent, MOCK_ID)
    env_before = dict(os.environ)
    os.environ.update(SSH_AUTH_SOCK="/phase1-forbidden-socket", OPENAI_API_KEY="phase1-fake-credential")
    try:
        with api.relay(root, MOCK_ID, port) as broker:
            code = """
import http.client, json, os, pathlib, socket, sys
from shutil import which

def can_connect(host, port):
    try:
        with socket.create_connection((host, port), timeout=0.15):
            return True
    except OSError:
        return False

def status(method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=3)
    try:
        conn.request(method, path, body, {"Content-Type": "application/json"})
        with conn.getresponse() as response:
            response.read()
            return response.status
    finally:
        conn.close()

p = pathlib.Path
targets = (sys.argv[1], "/workspace/escape", "/workspace/.git/host-secret", "/etc/nixos", sys.argv[2],
           "/run/user", "/run/dbus/system_bus_socket", "/nix/var/nix/daemon-socket")
protected = all(not p(target).exists() for target in targets)
try:
    p(sys.argv[1]).write_text("must not write host")
    write_denied = False
except OSError:
    write_denied = True
try:
    p(sys.executable).touch()
    store_readonly = False
except OSError:
    store_readonly = True
p("sandbox-output").write_text("ok")

def nested_namespace_denied():
    import ctypes
    libc = ctypes.CDLL(None)
    return libc.unshare(0x10000000) == -1

print(json.dumps({
  "host_paths_hidden": protected, "host_write_denied": write_denied,
  "environment_scrubbed": all(k not in os.environ for k in
      ("SSH_AUTH_SOCK", "OPENAI_API_KEY", "DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY")),
  "workspace_writable": p("sandbox-output").read_text() == "ok",
  "standard_shell_tools_present": all(which(tool) for tool in ("grep", "sed", "find", "diff")),
  "closure_readonly": store_readonly,
  "host_loopback_blocked": not can_connect("127.0.0.1", int(sys.argv[3])),
  "external_egress_blocked": not can_connect("1.1.1.1", 443),
  "nested_userns_blocked": nested_namespace_denied(),
  "models_forwarded": status("GET", "/v1/models") == 200,
  "non_api_path_blocked": status("GET", "/health") == 403,
  "router_management_blocked": status("POST", "/models/load", "{}") == 403,
  "connect_blocked": status("CONNECT", "example.com:443") == 501,
  "foreign_model_blocked": status("POST", "/v1/chat/completions", json.dumps({
      "model": "foreign", "messages": []})) == 400,
  "image_fetch_blocked": status("POST", "/v1/chat/completions", json.dumps({
      "model": sys.argv[4], "messages": [{"role": "user", "content": [
          {"type": "image_url", "image_url": {"url": "https://example.com"}}]}]})) == 400
}))
"""
            cmd = [os.environ["PHASE1_PYTHON"], "-I", "-c", code, str(host_canary),
                   str(Path.home()), str(port), MOCK_ID]
            result = execute(api.box(workspace, cmd, agent=agent, broker=broker), CHECK_TIMEOUT)
    finally:
        os.environ.clear()
        os.environ.update(env_before)
    if result["rc"]:
        raise ValueError("Bubblewrap isolation probe failed: " +
                         result["stderr"].decode(errors="replace").strip().split("\n")[0])
    checks = json.loads(result["stdout"])
    checks["host_canary_unchanged"] = host_canary.read_text() == "phase1-host-only"
    return checks


def backend_lifecycle_probe(api, root):
    fake = root / "fake-inference-server"
    fake.write_text(f"#!{sys.executable}\n" + '''
import http.server, socketserver, sys

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

with socketserver.UnixStreamServer(sys.argv[sys.argv.index("--host") + 1], Handler) as server:
    server.serve_forever()
''')
    fake.chmod(0o700)
    model = root / "fixture.gguf"
    model.touch()
    args = SimpleNamespace(gguf=model, poll=0, idle_seconds=120, vram_reserve=2048,
                           speculation="none", no_warmup=False)
    checks = {}
    with patch.dict(os.environ, {"PI_LOCAL_GGUF": ""}):
        checks["default_mtp_scoped_to_installed_model"] = (
            api.speculation_mode(SimpleNamespace(gguf=None, speculation=None)) == "draft-mtp"
            and api.speculation_mode(SimpleNamespace(gguf=model, speculation=None)) == "none"
        )
    with patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(root), "PHASE1_LLAMA": str(fake)}), \
            patch("backend.STARTUP_TIMEOUT", 5):
        with api.managed_backend(args) as (endpoint, startup):
            checks["backend_private_socket"] = endpoint.is_socket() and startup >= 0
            try:
                with api.managed_backend(args):
                    checks["backend_exclusive_session"] = False
            except api.Unavailable:
                checks["backend_exclusive_session"] = True
        checks["backend_normal_exit_cleanup"] = not endpoint.exists()

    wrapper = Path(__file__).with_name("backend.py")
    code = """
import os, subprocess, sys
child = subprocess.Popen([sys.executable, '-I', sys.argv[1], str(os.getpid()),
                          sys.executable, '-I', '-c',
                          'import os,time; print(os.getpid(),flush=True); time.sleep(30)'])
child.wait()
"""
    with subprocess.Popen([sys.executable, "-I", "-c", code, wrapper],
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as parent:
        try:
            readable, _, _ = select.select([parent.stdout], [], [], 5)
            if not readable:
                raise RuntimeError("Backend parent-death probe did not start")
            pid = int(parent.stdout.readline())
        finally:
            parent.kill()
            parent.wait()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        except FileNotFoundError:
            state = "Z"
        if state == "Z":
            break
        time.sleep(0.03)
    checks["backend_parent_crash_cleanup"] = state == "Z"
    return checks


def verify(api, args):
    args.output.parent.mkdir(parents=True, exist_ok=True)
    failed = 0
    with args.output.open("x") as out, fixture_server() as server:
        upstream = server.server_port

        def report(name, passed):
            nonlocal failed
            failed += not passed
            emit(out, {"kind": "integration", "test": name,
                       "status": "passed" if passed else "failed", "inference": "none"})

        with tempfile.TemporaryDirectory(prefix="pi-verify-", dir="/tmp") as tmp:
            root = Path(tmp)
            workspace = root / "workspace"
            workspace.mkdir()
            version = execute(api.box(workspace, [os.environ["PHASE1_PI"], "--version"]), CHECK_TIMEOUT)
            report("pi_version", version["rc"] == 0 and version["stdout"].strip() == APP_VERSION.encode())
            try:
                checks = isolation_probe(api, root, workspace, upstream)
            except (ValueError, OSError) as exc:
                report("sandbox_started", False)
                print(str(exc), file=sys.stderr)
                return 1
            for name, passed in checks.items():
                report(name, passed)
            try:
                api.model_id("not-advertised", port=upstream)
            except api.Unavailable:
                report("discovery_rejects_unlisted_id", True)
            else:
                report("discovery_rejects_unlisted_id", False)
            report("discovery_preserves_exact_id", api.model_id(None, port=upstream) == MOCK_ID)
            agent = root / "agent"
            api.configure(agent, MOCK_ID)
            model = json.loads((agent / "models.json").read_text())["providers"][api.PROVIDER]["models"][0]
            settings = json.loads((agent / "settings.json").read_text())
            report("configuration_8k_and_compaction", model["contextWindow"] == 8192
                   and model["maxTokens"] == 2048 and settings["cacheWarming"] == "off"
                   and settings["compaction"]["modelOverrides"][f"{api.PROVIDER}/{MOCK_ID}"]
                   == {"reserveTokens": 2048, "keepRecentTokens": 3072})
            with patch.dict(os.environ, {"XDG_STATE_HOME": str(root / "xdg-state")}):
                with api.launch_workspace(None) as (local_workspace, snapshot):
                    (local_workspace / "marker").write_text("saved")
                    report("workspace_does_not_require_git", not snapshot and
                           not (local_workspace / ".git").exists())
                    try:
                        with api.launch_workspace(None):
                            report("workspace_lock", False)
                    except ValueError:
                        report("workspace_lock", True)
                with api.launch_workspace(None) as (reopened, _):
                    report("workspace_files_persist", reopened == local_workspace and
                           (reopened / "marker").read_text() == "saved")
            for name, passed in backend_lifecycle_probe(api, root).items():
                report(name, passed)

        cases = [
            suites()["protocol"][0],
            {"id": "mock-read", "prompt": "Use read on fixture.txt.", "tools": "read",
             "files": {"fixture.txt": "stub-token\n"}, "answer": "stub-token", "calls": ["read"]},
            {"id": "mock-malformed-recovery", "prompt": "Exercise malformed arguments and recover.",
             "tools": "read", "files": {"fixture.txt": "stub-token\n"}, "answer": "stub-token",
             "calls": ["read", "read"], "tool_error": True},
            {"id": "mock-bounded-read", "prompt": "Exercise a bounded read and continue.",
             "tools": "read", "files": {"fixture.txt": "".join(f"Line {i} {'é' * 60}\n" for i in range(1, 200))},
             "answer": "bounded-ok", "calls": ["read", "read"]},
            {"id": "mock-decimal-offset", "prompt": "Exercise an invalid decimal offset and recover.",
             "tools": "read", "files": {"fixture.txt": "stub-token\n"}, "answer": "stub-token",
             "calls": ["read", "read"], "tool_error": True},
            {"id": "mock-explicit-newline", "prompt": "Write the fixture with a final newline.",
             "tools": "write", "changes": {"fixture.txt": "fixture\n"}, "answer": "wrote", "calls": ["write"]},
        ]
        for case in cases:
            item = trial(api, case, "integration", MOCK_ID, upstream, CHECK_TIMEOUT, {}, True, seed=42)
            item["inference"] = "mock_http_no_model"
            report(case["id"] + "_stream_timing", item["timing"]["ttft_ms"] is not None)
            emit(out, item)
            failed += not item["outcome"]["passed"]
        report("upstream_request_shape",
               len(server.requests) == 14 and sorted(tuple(r["tools"]) for r in server.requests)
               == [()] + [("read",)] * 11 + [("write",)] * 2 and all(r["model"] == MOCK_ID
                   and r["max_tokens"] == 2048 and not r["authorized"] and r["seed"] == 42
                   and r["path"] == "/v1/chat/completions" for r in server.requests))
        report("assistant_reasoning_replayed", len(server.requests) == 14 and all(
            server.requests[i]["reasoning_replayed"] for i in (2, 4, 5, 7, 8, 10, 11, 13)))
    return int(bool(failed))


def dry_run(api, args):
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cases = suites()
    assert len(cases["protocol"]) == 12 and len(cases["development"]) >= 8
    all_cases = cases["protocol"] + cases["development"]
    assert len({case["id"] for case in all_cases}) == len(all_cases)
    with args.output.open("x") as out:
        for name, fixtures in cases.items():
            for case in fixtures:
                emit(out, record(api, case, name, {}, True))
        checked = 0
        for case in cases["development"]:
            if "check" not in case:
                continue
            with tempfile.TemporaryDirectory(prefix="pi-grade-", dir="/tmp") as tmp:
                root = Path(tmp)
                workspace, checker = root / "workspace", root / "checker"
                workspace.mkdir()
                checker.mkdir()
                materialize(workspace, case)
                ok = not grade(api, workspace, case["check"], checker)
                emit(out, {"kind": "grader_self_test", "test": case["id"], "baseline_rejected": ok,
                           "status": "passed" if ok else "failed"})
                if not ok:
                    return 1
                checked += 1
        with tempfile.TemporaryDirectory(prefix="pi-grade-", dir="/tmp") as tmp:
            root = Path(tmp)
            workspace, checker = root / "workspace", root / "checker"
            workspace.mkdir()
            checker.mkdir()
            (workspace / "lib.rs").write_text("pub const VALUE: i32 = 42;\n")
            good_rust = '#[path = "/workspace/lib.rs"] mod solution;\n#[test] fn sample() { assert_eq!(solution::VALUE,42); }'
            passed = [
                grade(api, workspace, {"python": "assert 6 * 7 == 42"}, checker),
                grade(api, workspace, {"rust": good_rust}, checker),
            ]
            emit(out, {"kind": "grader_self_test", "positive_python": passed[0],
                       "positive_rust": passed[1], "rejected_baselines": checked,
                       "status": "passed" if all(passed) else "failed"})
    return int(not all(passed))

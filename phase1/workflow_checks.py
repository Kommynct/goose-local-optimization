"""Model-independent task and native-session regression checks."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

from trials import fixture_server, MOCK_ID
from workspace import named_task, export_patch


def verify_workflow(api, args):
    passed = True

    def git(workspace, *args, stdin=None):
        return subprocess.run(api.box(workspace, [os.environ["PHASE1_GIT"], *args]),
                              input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=True, timeout=60).stdout

    with args.output.open("x") as out, tempfile.TemporaryDirectory(prefix="pi-workflow-") as tmp:
        def report(test, result):
            nonlocal passed
            passed = passed and result
            out.write(json.dumps({"kind": "workflow", "test": test,
                                  "status": "passed" if result else "failed", "inference": "none"}) + "\n")
            out.flush()

        root = Path(tmp)
        source = root / "source"
        source.mkdir()
        (source / "tracked.txt").write_text("before\n")
        (source / "delete.txt").write_text("delete\n")
        (source / ".gitignore").write_text("ignored*\n")
        git(source, "init", "-q", "--template=")
        git(source, "add", "--", ".")
        git(source, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Fixture")
        (source / "tracked.txt").write_text("uncommitted\n")
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(root / "state")}):
            def task(name, repo=None):
                return named_task(name, repo, api.box, api.private_directory)

            for name in ("../escape", ".", "", "a/b"):
                try:
                    with task(name, source):
                        report("invalid_name_" + repr(name), False)
                except ValueError:
                    report("invalid_name_" + repr(name), True)
            with task("first", source) as first:
                report("committed_snapshot", (first.workspace / "tracked.txt").read_text() == "before\n")
                try:
                    with task("first"):
                        report("task_lock", False)
                except ValueError:
                    report("task_lock", True)
                (first.workspace / "tracked.txt").write_text("after\n")
                (first.workspace / "delete.txt").unlink()
                (first.workspace / "new.bin").write_bytes(b"\x00\xff\x01")
                (first.workspace / "ignored-build").write_text("ignored")
                agent = root / "agent"
                api.configure(agent, MOCK_ID)
                with fixture_server() as server, api.relay(root, MOCK_ID, server.server_port) as broker:
                    for text in ("resume-probe-first", "resume-probe-second"):
                        cli = api.pi_args(MOCK_ID, "", persistent=True) + ["--print", "--", text]
                        result = subprocess.run(api.box(first.workspace, cli, agent=agent, broker=broker,
                                                        readonly_git=True, sessions=first.sessions),
                                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
                        report(text, result.returncode == 0 and b"PHASE1_READY" in result.stdout)
                logs = list(first.sessions.rglob("*.jsonl"))
                report("native_session_continues", len(logs) == 1 and
                       all(text in logs[0].read_text() for text in ("resume-probe-first", "resume-probe-second")))
            with task("first") as reopened:
                report("workspace_persistence", reopened == first and
                       (reopened.workspace / "tracked.txt").read_text() == "after\n")
                output = root / "review.patch"
                export_patch(reopened, output, api.box)
                try:
                    export_patch(reopened, output, api.box)
                    report("no_overwrite", False)
                except FileExistsError:
                    report("no_overwrite", True)
            with task("second", source) as second:
                report("task_isolation", second.sessions != first.sessions and
                       not list(second.sessions.iterdir()) and
                       (second.workspace / "tracked.txt").read_text() == "before\n")
            report("original_unchanged", (source / "tracked.txt").read_text() == "uncommitted\n"
                   and (source / "delete.txt").exists() and not (source / "new.bin").exists())
            (source / "tracked.txt").write_text("before\n")
            git(source, "apply", "--check", stdin=output.read_bytes())
            git(source, "apply", stdin=output.read_bytes())
            report("patch_roundtrip", (source / "tracked.txt").read_text() == "after\n" and
                   not (source / "delete.txt").exists() and
                   (source / "new.bin").read_bytes() == b"\x00\xff\x01" and
                   not (source / "ignored-build").exists())
    return int(not passed)

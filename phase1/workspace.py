"""Explicit named tasks, isolated session storage and offline review."""
import contextlib
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile


@dataclass(frozen=True)
class Task:
    workspace: Path
    sessions: Path
    source: str
    base: str


def valid_name(name):
    return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name) is not None


def valid_object(value):
    return isinstance(value, str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value) is not None


def git_output(command, timeout=60):
    try:
        return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=timeout).stdout.decode("ascii").strip()
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Git operation timed out") from exc


def create_task(root, source, box):
    git = os.environ["PHASE1_GIT"]
    source = Path(source).resolve(strict=True)
    commit = git_output([git, "-C", str(source), "rev-parse", "--verify", "HEAD^{commit}"])
    if not valid_object(commit):
        raise ValueError("Invalid source commit")
    workspace = root / "workspace"
    workspace.mkdir(mode=0o700)
    (root / "sessions").mkdir(mode=0o700)
    with tempfile.TemporaryFile() as archive:
        try:
            subprocess.run([git, "-C", str(source), "archive", "--format=tar", commit],
                           stdout=archive, stderr=subprocess.DEVNULL, check=True, timeout=120)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Repository archive timed out") from exc
        archive.seek(0)
        try:
            with tarfile.open(fileobj=archive, mode="r:") as tar:
                tar.extractall(workspace, filter="data")
        except tarfile.TarError as exc:
            raise ValueError("Invalid repository archive") from exc
    for command in ([git, "init", "-q", "--template="], [git, "add", "-f", "--", "."]):
        git_output(box(workspace, command))
    base = git_output(box(workspace, [git, "write-tree"]))
    if not valid_object(base):
        raise ValueError("Invalid snapshot tree")
    (root / "metadata.json").write_text(json.dumps({"source": commit, "base": base}) + "\n")


@contextlib.contextmanager
def named_task(name, repo, box, private_directory):
    if not valid_name(name):
        raise ValueError("Task name must be 1–64 ASCII letters, digits, underscores or hyphens and start with a letter or digit")
    state_home = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    state = private_directory(state_home / "pi-local")
    tasks = private_directory(state / "tasks")
    locks = private_directory(state / "task-locks")
    root = tasks / name
    fd = os.open(locks / name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Task is already open") from exc
        if root.exists() or root.is_symlink():
            if repo is not None:
                raise ValueError("Task already exists; reopen without --repo")
        else:
            if repo is None:
                raise ValueError("Unknown task; create it with --repo")
            staging = Path(tempfile.mkdtemp(prefix=".new-", dir=tasks))
            try:
                create_task(staging, repo, box)
                staging.rename(root)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
        private_directory(root)
        metadata = json.loads((root / "metadata.json").read_text())
        if not isinstance(metadata, dict) or not all(valid_object(metadata.get(k)) for k in ("source", "base")):
            raise ValueError("Invalid task metadata")
        yield Task(private_directory(root / "workspace"), private_directory(root / "sessions"),
                   metadata["source"], metadata["base"])


# Stage only into disposable Git storage inside the same restricted namespace.
REVIEW = """
set -e
export GIT_INDEX_FILE=/tmp/review-index
export GIT_OBJECT_DIRECTORY=/tmp/review-objects
export GIT_ALTERNATE_OBJECT_DIRECTORIES=/workspace/.git/objects
export GIT_OPTIONAL_LOCKS=0
mkdir "$GIT_OBJECT_DIRECTORY"
git read-tree "$1"
git add -A -- .
git -c core.quotePath=true diff --cached --binary --full-index --no-ext-diff --no-textconv --no-renames "$1" --
"""


def export_patch(task, output, box):
    command = box(task.workspace, [os.environ["PHASE1_BASH"], "-ec", REVIEW, "review", task.base],
                  readonly_git=True)
    # The sandbox's file-size limit also bounds the redirected patch.
    with tempfile.NamedTemporaryFile(prefix=".pi-review-", dir=output.parent) as result:
        try:
            subprocess.run(command, stdout=result, stderr=subprocess.DEVNULL, check=True, timeout=60)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Patch export timed out") from exc
        result.flush()
        size = os.fstat(result.fileno()).st_size
        if not size:
            raise ValueError("Task has no exportable changes")
        os.link(result.name, output)
        return size

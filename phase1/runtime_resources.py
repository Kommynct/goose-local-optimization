"""Bounded, local-only host and backend memory measurements for live suites."""
import contextlib
import json
import os
from pathlib import Path
import threading
import time

INTERVAL = 5
MAX_SAMPLES = 720


def values(path, wanted):
    try:
        result = {}
        for line in Path(path).read_text().splitlines():
            fields = line.replace(":", " ", 1).split()
            if len(fields) >= 2 and fields[0] in wanted:
                result[fields[0]] = int(fields[1])
        return result
    except (OSError, ValueError):
        return {}


def read_counter(path):
    try:
        return int(Path(path).read_text().strip())
    except (OSError, ValueError):
        return None


def cgroup_snapshot(pid):
    try:
        line = next(line for line in Path(f"/proc/{pid}/cgroup").read_text().splitlines()
                    if line.startswith("0::"))
        directory = Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    except (OSError, StopIteration):
        return {}
    return {"current_bytes": read_counter(directory / "memory.current"),
            "swap_bytes": read_counter(directory / "memory.swap.current"),
            "stat": values(directory / "memory.stat",
                           {"anon", "file", "kernel", "shmem", "file_mapped", "swapcached",
                            "pgmajfault", "workingset_refault_anon", "workingset_refault_file"}),
            "events": values(directory / "memory.events", {"low", "high", "max", "oom", "oom_kill"})}


def process_faults(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return {"minor": int(fields[7]), "major": int(fields[9])}
    except (OSError, ValueError, IndexError):
        return {}


def memory_snapshot(pid):
    host = values("/proc/meminfo", {"MemTotal", "MemAvailable", "MemFree", "SwapTotal", "SwapFree",
                                   "Cached", "SwapCached", "AnonPages", "Shmem", "Active(file)",
                                   "Inactive(file)", "Active(anon)", "Inactive(anon)", "Unevictable"})
    backend = values(f"/proc/{pid}/status", {"VmRSS", "RssAnon", "RssFile", "RssShmem", "VmSwap",
                                            "VmLck", "VmPin"})
    pss = values(f"/proc/{pid}/smaps_rollup", {"Pss", "Pss_Anon", "Pss_File", "Pss_Shmem",
                                               "Swap", "SwapPss", "Locked"})
    io = values(f"/proc/{pid}/io", {"read_bytes", "write_bytes", "rchar", "syscr"})
    swap = values("/proc/vmstat", {"pswpin", "pswpout", "pgmajfault",
                                   "workingset_refault_anon", "workingset_refault_file"})
    pressure = {}
    try:
        for line in Path("/proc/pressure/memory").read_text().splitlines():
            category, *fields = line.split()
            for field in fields:
                if field.startswith("total=") and category in ("some", "full"):
                    pressure[category] = int(field.split("=")[1])
    except (OSError, ValueError):
        pass
    gpu = []
    for total_path in sorted(Path("/sys/class/drm").glob("card*/device/mem_info_vram_total")):
        try:
            total = int(total_path.read_text())
            used = int(total_path.with_name("mem_info_vram_used").read_text())
            gpu.append({"total_bytes": total, "used_bytes": used})
        except (OSError, ValueError):
            continue
    return {"host_kib": host, "backend_kib": backend, "host_vmstat_pages": swap,
            "page_bytes": os.sysconf("SC_PAGE_SIZE"), "host_memory_psi_total_us": pressure,
            "gpu_vram": gpu, "backend_pss_kib": pss, "backend_io": io,
            "backend_faults": process_faults(pid), "backend_cgroup": cgroup_snapshot(pid)}


@contextlib.contextmanager
def sample_resources(args, process, flags, *, loading_flags=()):
    output = getattr(args, "output", None)
    if getattr(args, "command", None) not in ("smoke", "benchmark") or output is None:
        yield lambda _signals: None
        return
    report = Path(output).with_suffix(".resources.jsonl")
    fd = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as out:
        lock = threading.Lock()

        def emit(record):
            with lock:
                out.write(json.dumps(record, sort_keys=True) + "\n")
                out.flush()

        emit({"kind": "runtime_config", "schema_version": 1,
              "memory_profile": getattr(args, "memory_profile", "direct"),
              "memory_flags": flags, "loading_flags": list(loading_flags), "fit_target_mib": args.vram_reserve,
              "context": 8192, "project": args.project,
              "interval_seconds": INTERVAL, "max_samples": MAX_SAMPLES})
        start = time.monotonic()
        done = threading.Event()

        def sample():
            emit({"kind": "memory_sample", "elapsed_s": round(time.monotonic() - start, 3),
                  **memory_snapshot(process.pid)})

        def ready(signals):
            emit({"kind": "backend_ready", "elapsed_s": round(time.monotonic() - start, 3),
                  "loader_signals": signals, **memory_snapshot(process.pid)})

        sample()

        def monitor():
            for _ in range(MAX_SAMPLES - 2):
                if done.wait(INTERVAL):
                    return
                try:
                    sample()
                except OSError:
                    return

        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        try:
            yield ready
        finally:
            done.set()
            thread.join()
            sample()

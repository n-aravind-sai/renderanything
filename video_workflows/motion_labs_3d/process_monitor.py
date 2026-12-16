"""Process stall watchdog and standalone monitor for Motion LAB GPU/render pipelines.

Detects:
  1. Repeated `gpu stall (render)` / `gpu stall (kgpu)` errors while output stalls.
  2. Runaway host RAM (`WorkingSetSize` >= threshold) paired with idle GPU/CPU.
  3. Zero-progress hangs (neither log nor output grows within the timeout).

Use either:
  - Embedded context manager `watch_managed_process(...)` inside pipeline runners.
  - Standalone CLI: `python process_monitor.py status|watch|kill-stalled`
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
from typing import Any

TARGET_PROCESS_NAMES = ("raea.exe", "blender.exe", "ffmpeg.exe", "python.exe")
RENDER_PYTHON_HINTS = (
    "comfyui",
    "three_pipeline.py",
    "raea_run",
    "mechanism_render",
    "blender_render",
    "main.py",
)
IGNORE_PYTHON_HINTS = ("process_monitor.py", "blender-mcp")
GPU_STALL_RE = re.compile(r"gpu stall \(([^)]+)\): .*? not done after (\d+) ms", re.IGNORECASE)
PROGRESS_LINE_RE = re.compile(
    r"(render(?:ed|ing)? frame|\bframe[:= ]\s*\d+|\[\d+/\d+\]|\d+%\|)",
    re.IGNORECASE,
)

DEFAULT_POLL_SEC = 2.0
DEFAULT_MAX_RAM_MIB = 4800.0
DEFAULT_STALL_TIMEOUT_SEC = 90.0
DEFAULT_GPU_STALL_LIMIT = 8
DEFAULT_MAX_WAIT_MS = 30000


@dataclass
class GpuSnapshot:
    utilization_gpu: int
    memory_used_mib: int
    memory_total_mib: int
    temperature_c: int
    compute_pids: dict[int, int]


@dataclass
class MonitoredProcessInfo:
    pid: int
    ppid: int
    name: str
    ram_mib: float
    cpu_seconds: float
    command_line: str
    gpu_vram_mib: int = 0


def query_gpu_snapshot() -> GpuSnapshot | None:
    """Return current NVIDIA GPU utilization, VRAM, temperature, and active compute PIDs."""
    try:
        gpu_out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).strip()
        first = gpu_out.splitlines()[0]
        util, used, total, temp = [int(part.strip()) for part in first.split(",")[:4]]
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None

    compute_pids: dict[int, int] = {}
    try:
        app_out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-compute-apps=pid,used_gpu_memory",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).strip()
        for line in app_out.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2 and parts[0].isdigit():
                vram = int(parts[1]) if parts[1].isdigit() else 0
                compute_pids[int(parts[0])] = vram
    except (OSError, subprocess.SubprocessError, ValueError):
        pass

    return GpuSnapshot(
        utilization_gpu=util,
        memory_used_mib=used,
        memory_total_mib=total,
        temperature_c=temp,
        compute_pids=compute_pids,
    )


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _psapi = ctypes.WinDLL("psapi", use_last_error=True)

    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _PROCESS_VM_READ = 0x0010
    _TH32CS_SNAPPROCESS = 0x00000002
    _INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value

    class _PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    def _win_descendant_pids(root_pid: int) -> list[int]:
        snap = _kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        if snap == _INVALID_HANDLE_VALUE:
            return [root_pid]
        children_by_parent: dict[int, list[int]] = {}
        try:
            entry = _PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            ok = _kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                children_by_parent.setdefault(int(entry.th32ParentProcessID), []).append(
                    int(entry.th32ProcessID)
                )
                ok = _kernel32.Process32NextW(snap, ctypes.byref(entry))
        finally:
            _kernel32.CloseHandle(snap)

        seen: list[int] = []
        queue = [root_pid]
        visited = set()
        while queue:
            pid = queue.pop(0)
            if pid in visited:
                continue
            visited.add(pid)
            seen.append(pid)
            queue.extend(children_by_parent.get(pid, ()))
        return seen

    def _win_pid_mem_cpu(pid: int) -> tuple[float, float] | None:
        handle = _kernel32.OpenProcess(
            _PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, False, pid
        )
        if not handle:
            handle = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None
        try:
            pmc = _PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
            mem_mib = 0.0
            if _psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
                mem_mib = pmc.WorkingSetSize / (1024.0 * 1024.0)

            ct = wintypes.FILETIME()
            et = wintypes.FILETIME()
            kt = wintypes.FILETIME()
            ut = wintypes.FILETIME()
            cpu_sec = 0.0
            if _kernel32.GetProcessTimes(
                handle, ctypes.byref(ct), ctypes.byref(et), ctypes.byref(kt), ctypes.byref(ut)
            ):
                k_ticks = (kt.dwHighDateTime << 32) | kt.dwLowDateTime
                u_ticks = (ut.dwHighDateTime << 32) | ut.dwLowDateTime
                cpu_sec = (k_ticks + u_ticks) / 1e7
            return mem_mib, cpu_sec
        finally:
            _kernel32.CloseHandle(handle)

    def get_process_tree_stats(root_pid: int) -> tuple[float, float, list[int]]:
        """Return (total_ram_mib, total_cpu_seconds, pids) for root_pid and descendants."""
        pids = _win_descendant_pids(root_pid)
        total_ram = 0.0
        total_cpu = 0.0
        alive_pids: list[int] = []
        for pid in pids:
            stats = _win_pid_mem_cpu(pid)
            if stats is not None:
                alive_pids.append(pid)
                total_ram += stats[0]
                total_cpu += stats[1]
        return round(total_ram, 1), round(total_cpu, 3), alive_pids

else:

    def get_process_tree_stats(root_pid: int) -> tuple[float, float, list[int]]:
        return 0.0, 0.0, [root_pid]


def terminate_process_tree(pid: int) -> None:
    """Force-terminate a stalled process and any spawned child processes."""
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
    else:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def _measure_output_bytes(output_path: Path | None) -> int:
    if output_path is None or not output_path.exists():
        return 0
    if output_path.is_file():
        return output_path.stat().st_size
    if output_path.is_dir():
        return sum(p.stat().st_size for p in output_path.rglob("*") if p.is_file())
    return 0


def _inspect_log_tail(log_path: Path | None, tail_bytes: int = 131072) -> dict[str, Any]:
    if log_path is None or not log_path.is_file():
        return {"log_bytes": 0, "stall_count": 0, "max_wait_ms": 0, "last_progress_offset": 0}
    size = log_path.stat().st_size
    start = max(0, size - tail_bytes)
    with log_path.open("rb") as fh:
        fh.seek(start)
        chunk = fh.read().decode("utf-8", errors="replace")

    stalls = GPU_STALL_RE.findall(chunk)
    max_wait_ms = max((int(ms) for _, ms in stalls), default=0)
    last_prog = 0
    for match in PROGRESS_LINE_RE.finditer(chunk):
        last_prog = start + match.end()
    return {
        "log_bytes": size,
        "stall_count": len(stalls),
        "max_wait_ms": max_wait_ms,
        "last_source": stalls[-1][0] if stalls else None,
        "last_progress_offset": last_prog,
    }


@contextmanager
def watch_managed_process(
    process: subprocess.Popen,
    log_dir: Path,
    log_path: Path | None = None,
    output_path: Path | None = None,
    poll_interval_sec: float = DEFAULT_POLL_SEC,
    max_ram_mib: float = DEFAULT_MAX_RAM_MIB,
    stall_timeout_sec: float = DEFAULT_STALL_TIMEOUT_SEC,
    gpu_stall_limit: int = DEFAULT_GPU_STALL_LIMIT,
    max_wait_ms: int = DEFAULT_MAX_WAIT_MS,
):
    """Monitor an active Popen render job for RAM spikes, GPU stall storms, and hangs."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    done = threading.Event()
    started = time.monotonic()

    state: dict[str, Any] = {
        "pid": process.pid,
        "log_path": str(log_path) if log_path else None,
        "output_path": str(output_path) if output_path else None,
        "poll_interval_sec": poll_interval_sec,
        "max_ram_mib": max_ram_mib,
        "stall_timeout_sec": stall_timeout_sec,
        "gpu_stall_limit": gpu_stall_limit,
        "max_wait_ms": max_wait_ms,
        "samples": 0,
        "peak_ram_mib": 0.0,
        "peak_gpu_stall_lines": 0,
        "peak_gpu_wait_ms": 0,
        "elapsed_sec": 0.0,
        "trip": None,
        "trip_code": None,
    }

    last_out_bytes = _measure_output_bytes(output_path)
    last_log_bytes = log_path.stat().st_size if log_path and log_path.is_file() else 0
    last_cpu_sec = 0.0
    last_progress_time = started
    high_ram_ticks = 0

    def _poll() -> None:
        nonlocal last_out_bytes, last_log_bytes, last_cpu_sec, last_progress_time, high_ram_ticks
        while not done.wait(poll_interval_sec):
            if process.poll() is not None:
                break
            now = time.monotonic()
            state["samples"] += 1
            state["elapsed_sec"] = round(now - started, 2)

            ram_mib, cpu_sec, alive_pids = get_process_tree_stats(process.pid)
            state["peak_ram_mib"] = max(state["peak_ram_mib"], ram_mib)

            gpu = query_gpu_snapshot()
            gpu_util = gpu.utilization_gpu if gpu else None

            out_bytes = _measure_output_bytes(output_path)
            log_info = _inspect_log_tail(log_path)
            state["peak_gpu_stall_lines"] = max(
                state["peak_gpu_stall_lines"], log_info["stall_count"]
            )
            state["peak_gpu_wait_ms"] = max(state["peak_gpu_wait_ms"], log_info["max_wait_ms"])

            out_grew = out_bytes > last_out_bytes
            log_grew = log_info["log_bytes"] > last_log_bytes
            cpu_delta = max(0.0, cpu_sec - last_cpu_sec)
            last_cpu_sec = cpu_sec

            if out_grew or (log_grew and log_info["stall_count"] == 0):
                last_progress_time = now
            elif log_info["last_progress_offset"] > last_log_bytes:
                last_progress_time = now

            last_out_bytes = out_bytes
            last_log_bytes = log_info["log_bytes"]

            # Rule 1: Severe or repeated GPU stall messages while output does not advance.
            if (log_info["max_wait_ms"] >= max_wait_ms and not out_grew) or (
                log_info["stall_count"] >= gpu_stall_limit and not out_grew
            ):
                state["trip_code"] = "GPU_STALL_LOG"
                state["trip"] = (
                    f"Process stalled in GPU command queue ({log_info['stall_count']} stall lines, "
                    f"max {log_info['max_wait_ms']} ms in {log_info.get('last_source') or 'gpu'})."
                )
            # Rule 2: Host RAM runaway paired with idle GPU or stagnant output.
            elif ram_mib >= max_ram_mib and (gpu_util == 0 or not out_grew):
                high_ram_ticks += 1
                if high_ram_ticks >= 2:
                    state["trip_code"] = "RAM_STALL"
                    state["trip"] = (
                        f"Host RAM reached {ram_mib:.0f} MiB (limit {max_ram_mib:.0f} MiB) "
                        f"with GPU util={gpu_util}% and stagnant output."
                    )
            else:
                high_ram_ticks = 0

            # Rule 3: Complete inactivity / deadlock beyond stall_timeout_sec.
            idle_sec = now - last_progress_time
            if (
                state["trip"] is None
                and idle_sec >= stall_timeout_sec
                and not out_grew
                and not log_grew
                and (gpu_util is None or gpu_util <= 2)
                and cpu_delta < 0.25
            ):
                state["trip_code"] = "NO_PROGRESS_TIMEOUT"
                state["trip"] = (
                    f"No output or log progress for {idle_sec:.1f}s "
                    f"(CPU delta {cpu_delta:.2f}s, GPU util={gpu_util}%, pids={alive_pids})."
                )

            if state["trip"]:
                (log_dir / "stall-monitor.json").write_text(
                    json.dumps(state, indent=2) + "\n", encoding="utf-8"
                )
                terminate_process_tree(process.pid)
                break

    thread = threading.Thread(target=_poll, name="motion-lab-stall-watch", daemon=True)
    thread.start()
    try:
        yield state
    finally:
        done.set()
        thread.join(timeout=5.0)
        state["elapsed_sec"] = round(time.monotonic() - started, 2)
        (log_dir / "stall-monitor.json").write_text(
            json.dumps(state, indent=2) + "\n", encoding="utf-8"
        )


def list_render_processes() -> list[MonitoredProcessInfo]:
    """Enumerate active Raea, Blender, FFmpeg, and render/ComfyUI Python processes."""
    if os.name != "nt":
        return []
    ps_script = (
        "$targets = @('raea.exe','blender.exe','ffmpeg.exe','python.exe');"
        "$procs = Get-CimInstance Win32_Process | Where-Object { $targets -contains $_.Name.ToLower() };"
        "$procs | Select-Object ProcessId,ParentProcessId,Name,WorkingSetSize,CommandLine,KernelModeTime,UserModeTime "
        "| ConvertTo-Json -Compress"
    )
    try:
        raw = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", ps_script],
            text=True,
            timeout=10,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return []
    if not raw:
        return []
    parsed = json.loads(raw)
    rows = parsed if isinstance(parsed, list) else [parsed]
    gpu = query_gpu_snapshot()
    gpu_pids = gpu.compute_pids if gpu else {}

    self_pid = os.getpid()
    results: list[MonitoredProcessInfo] = []
    for row in rows:
        pid = int(row.get("ProcessId") or 0)
        if pid == 0 or pid == self_pid:
            continue
        name = str(row.get("Name") or "")
        cmd = str(row.get("CommandLine") or "")
        if name.lower() == "python.exe":
            lower_cmd = cmd.lower()
            if any(skip in lower_cmd for skip in IGNORE_PYTHON_HINTS):
                continue
            if not any(hint in lower_cmd for hint in RENDER_PYTHON_HINTS):
                continue
        ram_mib = float(row.get("WorkingSetSize") or 0) / (1024.0 * 1024.0)
        cpu_ticks = float(row.get("KernelModeTime") or 0) + float(row.get("UserModeTime") or 0)
        cpu_sec = cpu_ticks / 1e7
        if ram_mib <= 0.1:
            direct = _win_pid_mem_cpu(pid)
            if direct is not None:
                ram_mib = max(ram_mib, direct[0])
                cpu_sec = max(cpu_sec, direct[1])
        results.append(
            MonitoredProcessInfo(
                pid=pid,
                ppid=int(row.get("ParentProcessId") or 0),
                name=name,
                ram_mib=round(ram_mib, 1),
                cpu_seconds=round(cpu_sec, 3),
                command_line=cmd,
                gpu_vram_mib=int(gpu_pids.get(pid, 0)),
            )
        )
    return results


def evaluate_processes(
    procs: list[MonitoredProcessInfo],
    gpu: GpuSnapshot | None,
    prev_cpu: dict[int, float] | None = None,
    idle_counts: dict[int, int] | None = None,
    max_ram_mib: float = DEFAULT_MAX_RAM_MIB,
    idle_poll_limit: int = 12,
) -> list[dict[str, Any]]:
    """Classify each monitored render process as OK, HIGH_RAM_STALL, or IDLE_STALL."""
    gpu_util = gpu.utilization_gpu if gpu else None
    assessments: list[dict[str, Any]] = []
    for proc in procs:
        cpu_delta = None
        if prev_cpu is not None and proc.pid in prev_cpu:
            cpu_delta = round(max(0.0, proc.cpu_seconds - prev_cpu[proc.pid]), 3)

        status = "OK"
        reason = None
        if proc.ram_mib >= max_ram_mib and (gpu_util == 0 or (cpu_delta is not None and cpu_delta < 0.3)):
            status = "HIGH_RAM_STALL"
            reason = f"RAM {proc.ram_mib:.0f} MiB >= {max_ram_mib:.0f} MiB with GPU util={gpu_util}%"
        elif (
            idle_counts is not None
            and cpu_delta is not None
            and cpu_delta < 0.05
            and (gpu_util is None or gpu_util <= 2)
            and proc.name.lower() in ("raea.exe", "blender.exe", "ffmpeg.exe")
        ):
            idle_counts[proc.pid] = idle_counts.get(proc.pid, 0) + 1
            if idle_counts[proc.pid] >= idle_poll_limit:
                status = "IDLE_STALL"
                reason = f"Zero CPU/GPU progress for {idle_counts[proc.pid]} polls"
        elif idle_counts is not None:
            idle_counts[proc.pid] = 0

        item = asdict(proc)
        item["cpu_delta_sec"] = cpu_delta
        item["status"] = status
        item["reason"] = reason
        assessments.append(item)
    return assessments


def _print_status_table(gpu: GpuSnapshot | None, items: list[dict[str, Any]]) -> None:
    if gpu:
        print(
            f"GPU: {gpu.utilization_gpu}% util | {gpu.memory_used_mib}/{gpu.memory_total_mib} MiB VRAM | {gpu.temperature_c} C"
        )
    else:
        print("GPU: nvidia-smi unavailable")
    if not items:
        print("No active Motion LAB render processes found.")
        return
    print(f"{'PID':>7} {'NAME':<12} {'RAM_MiB':>9} {'VRAM_MiB':>9} {'CPU_s':>9} {'STATUS':<15} CMD")
    for item in items:
        cmd_short = (item["command_line"] or "")[:72]
        print(
            f"{item['pid']:>7} {item['name']:<12} {item['ram_mib']:>9.1f} "
            f"{item['gpu_vram_mib']:>9} {item['cpu_seconds']:>9.2f} {item['status']:<15} {cmd_short}"
        )
        if item["reason"]:
            print(f"        -> {item['reason']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Motion LAB render process stall monitor.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="Inspect active render/GPU processes once.")
    p_status.add_argument("--max-ram-mib", type=float, default=DEFAULT_MAX_RAM_MIB)
    p_status.add_argument("--sample-sec", type=float, default=1.0, help="CPU delta window in seconds.")
    p_status.add_argument("--json", action="store_true", help="Print JSON output.")

    p_watch = sub.add_parser("watch", help="Continuously monitor render processes for stalls.")
    p_watch.add_argument("--interval", type=float, default=5.0)
    p_watch.add_argument("--max-ram-mib", type=float, default=DEFAULT_MAX_RAM_MIB)
    p_watch.add_argument("--stall-seconds", type=float, default=DEFAULT_STALL_TIMEOUT_SEC)
    p_watch.add_argument("--auto-kill", action="store_true", help="Terminate stalled processes.")
    p_watch.add_argument("--json-log", help="Optional JSONL telemetry file.")

    p_kill = sub.add_parser("kill-stalled", help="Kill stalled render processes (or explicit --pid).")
    p_kill.add_argument("--max-ram-mib", type=float, default=DEFAULT_MAX_RAM_MIB)
    p_kill.add_argument("--pid", type=int, action="append", default=[], help="Explicit PID to terminate.")
    p_kill.add_argument("--dry-run", action="store_true", help="Report matches without killing.")

    args = parser.parse_args(argv)

    if args.cmd == "status":
        first = list_render_processes()
        prev = {p.pid: p.cpu_seconds for p in first}
        if first and args.sample_sec > 0:
            time.sleep(args.sample_sec)
            second = list_render_processes()
        else:
            second = first
        gpu = query_gpu_snapshot()
        items = evaluate_processes(second, gpu, prev_cpu=prev, max_ram_mib=args.max_ram_mib)
        if args.json:
            print(json.dumps({"gpu": asdict(gpu) if gpu else None, "processes": items}, indent=2))
        else:
            _print_status_table(gpu, items)
        return 0

    if args.cmd == "kill-stalled":
        first = list_render_processes()
        prev = {p.pid: p.cpu_seconds for p in first}
        if first:
            time.sleep(1.0)
            second = list_render_processes()
        else:
            second = first
        gpu = query_gpu_snapshot()
        items = evaluate_processes(second, gpu, prev_cpu=prev, max_ram_mib=args.max_ram_mib)
        targets = [
            item
            for item in items
            if item["status"] != "OK" or (args.pid and item["pid"] in args.pid)
        ]
        # Also allow explicit PID kill even if not listed in render filter.
        listed_pids = {item["pid"] for item in targets}
        for explicit_pid in args.pid:
            if explicit_pid not in listed_pids:
                targets.append({"pid": explicit_pid, "name": "pid", "reason": "explicit --pid"})
        if not targets:
            print("No stalled render processes detected.")
            return 0
        for t in targets:
            action = "DRY-RUN" if args.dry_run else "KILLING"
            print(f"{action} PID {t['pid']} ({t['name']}): {t.get('reason')}")
            if not args.dry_run:
                terminate_process_tree(int(t["pid"]))
        return 0

    # Continuous watch loop
    prev_cpu: dict[int, float] = {}
    idle_counts: dict[int, int] = {}
    idle_poll_limit = max(2, int(round(args.stall_seconds / max(1.0, args.interval))))
    log_file = Path(args.json_log) if args.json_log else None
    print(
        f"Watching render processes every {args.interval}s "
        f"(max_ram={args.max_ram_mib:.0f} MiB, stall={args.stall_seconds:.0f}s, auto_kill={args.auto_kill})"
    )
    try:
        while True:
            procs = list_render_processes()
            gpu = query_gpu_snapshot()
            items = evaluate_processes(
                procs,
                gpu,
                prev_cpu=prev_cpu,
                idle_counts=idle_counts,
                max_ram_mib=args.max_ram_mib,
                idle_poll_limit=idle_poll_limit,
            )
            prev_cpu = {p.pid: p.cpu_seconds for p in procs}
            stalled = [item for item in items if item["status"] != "OK"]
            stamp = time.strftime("%H:%M:%S")
            if stalled:
                print(f"[{stamp}] STALL DETECTED ({len(stalled)}):")
                _print_status_table(gpu, stalled)
                if args.auto_kill:
                    for item in stalled:
                        print(f"[{stamp}] Terminating PID {item['pid']} ({item['reason']})")
                        terminate_process_tree(int(item["pid"]))
            elif items:
                summary = ", ".join(
                    f"{i['name']}#{i['pid']} {i['ram_mib']:.0f}MiB" for i in items
                )
                gtxt = f"GPU {gpu.utilization_gpu}% {gpu.memory_used_mib}MiB" if gpu else "GPU n/a"
                print(f"[{stamp}] {gtxt} | {summary}")
            if log_file:
                with log_file.open("a", encoding="utf-8") as fh:
                    fh.write(
                        json.dumps(
                            {
                                "ts": time.time(),
                                "gpu": asdict(gpu) if gpu else None,
                                "processes": items,
                            }
                        )
                        + "\n"
                    )
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped process monitor.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

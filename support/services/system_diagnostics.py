"""Read-only diagnostics of the host running Python."""

import json
import os
import platform
import time
from datetime import datetime, timezone

import psutil


def collect_snapshot():
    ram = psutil.virtual_memory()
    root = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
    disk = psutil.disk_usage(root)
    cpu = psutil.cpu_percent(interval=1)
    try:
        battery = psutil.sensors_battery()
    except (AttributeError, NotImplementedError, OSError):
        battery = None
    net = psutil.net_io_counters()
    processes = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            info = proc.info
            if info["memory_info"] is not None:
                processes.append(
                    {"name": info["name"], "rss_bytes": info["memory_info"].rss}
                )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda p: p["rss_bytes"], reverse=True)
    return {
        "scope": "backend_host",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "architecture": platform.machine(),
        },
        "cpu": {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(),
            "percent": cpu,
        },
        "ram": {
            "total_bytes": ram.total,
            "available_bytes": ram.available,
            "percent": ram.percent,
        },
        "disk": {
            "path": root,
            "total_bytes": disk.total,
            "free_bytes": disk.free,
            "percent": disk.percent,
        },
        "battery": (
            None
            if battery is None
            else {"percent": battery.percent, "plugged_in": battery.power_plugged}
        ),
        "network": (
            None
            if net is None
            else {"sent_bytes": net.bytes_sent, "received_bytes": net.bytes_recv}
        ),
        "uptime_seconds": max(0, int(time.time() - psutil.boot_time())),
        "top_memory_processes": processes[:5],
    }


def assess_snapshot(snapshot):
    """Heuristic observations, not confirmed faults."""
    findings = []
    for key, threshold, message in [
        ("cpu", 90, "CPU dang su dung cao; do lai khi may o trang thai nghi."),
        ("ram", 85, "RAM dang su dung cao; kiem tra ung dung chiem bo nho."),
        (
            "disk",
            90,
            "O he thong gan day; kiem tra dung luong trong truoc khi don dep.",
        ),
    ]:
        if snapshot[key]["percent"] >= threshold:
            findings.append({"component": key, "level": "warning", "message": message})
    battery = snapshot["battery"]
    if (
        battery is not None
        and battery["percent"] <= 15
        and battery["plugged_in"] is False
    ):
        findings.append(
            {
                "component": "battery",
                "level": "warning",
                "message": "Pin thap; nen cam sac neu an toan.",
            }
        )
    return findings


if __name__ == "__main__":
    snapshot = collect_snapshot()
    print(
        json.dumps(
            {"snapshot": snapshot, "findings": assess_snapshot(snapshot)},
            ensure_ascii=False,
            indent=2,
        )
    )

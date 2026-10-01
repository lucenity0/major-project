#!/usr/bin/env python3
"""Print a stable fingerprint of this machine (stdlib only, macOS/Linux/Windows).

The professor requires every prompt P00–P30 to run on ONE machine. P00 records this
fingerprint in distribution_preserving_counterfactual_msa/ENVIRONMENT.md; /run-prompt
compares against it before every later prompt.

The fingerprint hashes the OS-level hardware/machine ID + CPU architecture, so it
survives OS updates, Python env changes and hostname changes. The raw ID is never printed.

Usage:
  python3 scripts/machine_fingerprint.py            # JSON with fingerprint + descriptive info
  python3 scripts/machine_fingerprint.py --short    # fingerprint only
"""
import hashlib
import json
import os
import platform
import re
import socket
import subprocess
import sys


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def machine_id():
    system = platform.system()
    if system == "Darwin":
        m = re.search(r'"IOPlatformUUID" = "([^"]+)"', _run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"]))
        if m:
            return m.group(1), "IOPlatformUUID"
    elif system == "Linux":
        for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            try:
                value = open(path).read().strip()
                if value:
                    return value, path
            except OSError:
                pass
    elif system == "Windows":
        m = re.search(r"MachineGuid\s+REG_SZ\s+(\S+)", _run(["reg", "query", r"HKLM\SOFTWARE\Microsoft\Cryptography", "/v", "MachineGuid"]))
        if m:
            return m.group(1), "MachineGuid"
    return socket.gethostname(), "hostname (fallback)"


def cpu_name():
    system = platform.system()
    if system == "Darwin":
        return _run(["sysctl", "-n", "machdep.cpu.brand_string"]).strip() or platform.processor()
    if system == "Linux":
        try:
            for line in open("/proc/cpuinfo"):
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine()


def ram_gb():
    try:
        if platform.system() == "Darwin":
            return round(int(_run(["sysctl", "-n", "hw.memsize"]).strip()) / 2**30, 1)
        if platform.system() == "Linux":
            return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except Exception:
        pass
    return None


def gpu():
    system = platform.system()
    if system == "Darwin":
        names = re.findall(r"Chipset Model: (.+)", _run(["system_profiler", "SPDisplaysDataType"]))
        return ", ".join(n.strip() for n in names) or None
    out = _run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]).strip()
    return out.replace("\n", ", ") or None


def main():
    raw_id, id_source = machine_id()
    arch = platform.machine()
    fingerprint = hashlib.sha256(f"{raw_id}|{arch}".encode()).hexdigest()[:16]
    if "--short" in sys.argv:
        print(fingerprint)
        return
    info = {
        "fingerprint": fingerprint,
        "fingerprint_source": id_source,
        "os": f"{platform.system()} {platform.release()}",
        "os_version": platform.version(),
        "arch": arch,
        "cpu": cpu_name(),
        "cpu_count": os.cpu_count(),
        "ram_gb": ram_gb(),
        "gpu": gpu(),
        "python": platform.python_version(),
    }
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()

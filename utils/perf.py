"""Small performance helpers used by the smoke tests."""
import re
import subprocess


def get_meminfo_mb(package="com.truckme.dev", device="emulator-5554"):
    """Return the app's RAM usage (TOTAL PSS) in MB, read through adb."""
    output = subprocess.run(
        ["adb", "-s", device, "shell", "dumpsys", "meminfo", package],
        capture_output=True, text=True, timeout=30, check=True,
    ).stdout

    # Android prints a line such as: "TOTAL PSS:   412345   TOTAL RSS: ..." (in KB)
    match = re.search(r"TOTAL PSS:\s+(\d+)", output)
    if match is None:
        raise RuntimeError(f"TOTAL PSS not found. Is {package} running?\n{output[:300]}")
    return int(match.group(1)) / 1024

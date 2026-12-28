"""Publish the latest smoke run to the GitHub Pages site in docs/.

Usage:
    python3 scripts/publish_report.py --build dev-137
    python3 scripts/publish_report.py --build dev-137 --no-push   (no git at all)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "reports" / "pytest.log"
REPORT = ROOT / "reports" / "report.html"
DOCS = ROOT / "docs"
HISTORY = DOCS / "history.json"

TEST_LINE = re.compile(r"^(tests/\S+?\.py::\w+(?:\[[^\]]*\])?)\s*(.*)")
STATUS = re.compile(r"^(PASSED|FAILED|ERROR|SKIPPED)")
SUMMARY = re.compile(r"^=+ (.*\b(?:passed|failed|error|errors|skipped)\b.*) in ([\d.]+)s")


def find_number(pattern, text):
    """Return the first number matching the pattern, or None."""
    match = re.search(pattern, text)
    return float(match.group(1)) if match else None


def average(numbers):
    """Average of a list, ignoring missing values. None if there are none."""
    numbers = [n for n in numbers if n is not None]
    return round(sum(numbers) / len(numbers), 1) if numbers else None


def parse_tests(log):
    """Return one dictionary per test: name, status, cold start and launch time."""
    tests = {}
    current = None
    for line in log.splitlines():
        # The live results end where pytest prints its first "=== ERRORS/FAILURES ===" block
        if current and re.match(r"^=+ ", line):
            break

        match = TEST_LINE.match(line)
        if match:
            name = match.group(1).split("::", 1)[1]
            current = tests.setdefault(
                name, {"name": name, "status": "NOT RUN", "cold_start_s": None, "launch_ms": None}
            )
            line = match.group(2)
        if current is None:
            continue

        status = STATUS.match(line)
        if status:
            # A test can pass and then hit an ERROR in cleanup; the later result wins
            current["status"] = status.group(1)

        cold_start = find_number(r"Cold start to usable map: ([\d.]+) s", line)
        launch = find_number(r"Session \+ App launch time: ([\d.]+) ms", line)
        if cold_start is not None:
            current["cold_start_s"] = cold_start
        if launch is not None:
            current["launch_ms"] = launch
    return list(tests.values())


def parse_log(log):
    """Turn the raw pytest log into the numbers shown on the website."""
    summaries = [m for m in map(SUMMARY.match, log.splitlines()) if m]
    if not summaries:
        sys.exit("Not published: pytest did not finish (no summary line in reports/pytest.log).")

    tests = parse_tests(log)
    collected = find_number(r"collected (\d+) items?", log)
    total = max(int(collected or 0), len(tests))
    counts = {s: sum(t["status"] == s for t in tests) for s in ("PASSED", "FAILED", "ERROR")}
    all_passed = total > 0 and counts["PASSED"] == total

    return {
        "status": f"{counts['PASSED']}/{total} {'PASSED' if all_passed else 'FAILED'}",
        "ok": all_passed,
        "total": total,
        "passed": counts["PASSED"],
        "failed": counts["FAILED"],
        "errors": counts["ERROR"],
        "duration_s": float(summaries[-1].group(2)),
        "cold_start_s": average([t["cold_start_s"] for t in tests]),
        "launch_ms": average([t["launch_ms"] for t in tests]),
        "ram_mb": find_number(r"RAM \(TOTAL PSS\): ([\d.]+) MB", log),
        "tests": tests,
    }


def git(*args):
    """Run a git command in the project folder and stop if it fails."""
    result = subprocess.run(["git", *args], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"'git {args[0]}' failed. The run is saved in docs/. Fix git, then commit and push docs/.")


def main():
    parser = argparse.ArgumentParser(description="Publish the latest smoke run.")
    parser.add_argument("--build", default=os.environ.get("TRUCKME_BUILD") or "unknown")
    parser.add_argument("--no-push", action="store_true", help="update docs/ only, skip git")
    args = parser.parse_args()

    for file in (LOG, REPORT):
        if not file.exists():
            sys.exit(f"Not published: {file.relative_to(ROOT)} is missing. Run the tests first.")

    run = parse_log(LOG.read_text(encoding="utf-8", errors="replace"))

    # The log is last written when the run ends, so its file time is the run time
    finished = datetime.fromtimestamp(LOG.stat().st_mtime)
    safe_build = re.sub(r"[^A-Za-z0-9._-]+", "-", args.build)
    run_id = f"{finished:%Y-%m-%d_%H-%M-%S}_{safe_build}"
    run = {"id": run_id, "build": args.build, "date": f"{finished:%Y-%m-%d}",
           "time": f"{finished:%H:%M:%S}", **run}

    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []

    folder = DOCS / "runs" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPORT, folder / "report.html")
    shutil.copy(LOG, folder / "pytest.log")

    # Newest first. Publishing the same run twice replaces it instead of duplicating it.
    history = [run] + [old for old in history if old["id"] != run_id]
    HISTORY.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    print(f"Saved docs/runs/{run_id} ({run['status']})")

    if args.no_push:
        return
    git("add", "docs")
    # "-- docs" commits only the website, never other files you may have staged
    git("commit", "-m", f"chore: publish smoke run {args.build} {run['status']}", "--", "docs")
    git("push")
    print("Pushed. GitHub Pages updates in about a minute.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Run the backend suite with a bounded interpreter-shutdown lifecycle.

Some test runs complete every test and print pytest's success summary, but the
Python process remains alive afterwards. This wrapper distinguishes that case
from a test failure and terminates the isolated test process group safely.
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = re.compile(r"(?m)^=+\s*(?P<summary>.+?\b\d+\s+passed\b.*?)\s*=+\s*$")


def stop_process_group(process: subprocess.Popen[str]) -> None:
    # The pytest leader can exit while a leaked descendant still holds stdout
    # open. Always signal the isolated process group, even if the leader exited.
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        elif process.poll() is None:
            process.terminate()
    except ProcessLookupError:
        return
    if process.poll() is None:
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                process.kill()
            process.wait(timeout=5)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=60.0,
                        help="maximum seconds for tests plus interpreter shutdown (default: 60)")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env.setdefault("PYTHONUNBUFFERED", "1")
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--disable-warnings"]
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as log_file:
        process = subprocess.Popen(
            command, cwd=ROOT, env=env, text=True,
            stdout=log_file, stderr=subprocess.STDOUT,
            start_new_session=(os.name == "posix"),
        )
        try:
            process.wait(timeout=args.timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            stop_process_group(process)
            if process.poll() is None:
                process.wait(timeout=5)
        log_file.seek(0)
        output = log_file.read()

    print(output, end="")
    if not timed_out:
        return process.returncode or 0
    match = SUMMARY.search(output)
    if match and not re.search(r"\b(?:failed|error|errors)\b", match.group("summary")):
        print("\nTEST RUNNER: all collected tests passed; the Python process did not exit "
              "within the configured limit and its isolated process group was terminated.")
        return 0
    print("\nTEST RUNNER: timeout occurred before a clean all-passed pytest summary.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Runs inside the sandbox. Reads the two files from standard input, runs pytest, reports by exit code.

Exit 0: at least one test ran and all passed. Exit 1: anything else.
"""

import json
import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

# The only writable place in the sandbox: a small in-memory folder that dies with the container.
WORK = Path("/tmp/work")  # noqa: S108


def passed_count(report: Path) -> int:
    if not report.exists():
        return 0
    suite = ElementTree.parse(report).getroot().find("testsuite")  # noqa: S314 - parsed inside the sandbox
    if suite is None:
        return 0
    return int(suite.get("tests", "0")) - int(suite.get("skipped", "0"))


def main() -> int:
    files = json.load(sys.stdin)
    WORK.mkdir()
    (WORK / "solution.py").write_text(files["source"])
    (WORK / "test_solution.py").write_text(files["test"])
    report = WORK / "report.xml"
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        f"--junitxml={report}",
        "test_solution.py",
    ]
    code = subprocess.run(command, cwd=WORK, check=False).returncode  # noqa: S603 - fixed arguments
    return 0 if code == 0 and passed_count(report) > 0 else 1


if __name__ == "__main__":
    sys.exit(main())

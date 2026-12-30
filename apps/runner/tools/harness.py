"""Runs inside a tool sandbox. Starts a private copy of the practice app, then the tool against it.

Exit 0: the learner's work ran at least one check and all passed. Exit 1: anything else.
"""

import csv
import json
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

# The only writable place in the sandbox: an in-memory folder that dies with the container.
WORK = Path("/tmp/work")  # noqa: S108
ADDRESS = "http://127.0.0.1:8000"

# Learners write webdriver.Chrome() as on their laptops; here it must run without a window.
HEADLESS = """
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

_Chrome = webdriver.Chrome


def _headless(*args, **kwargs):
    options = kwargs.pop("options", None) or webdriver.ChromeOptions()
    for flag in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"):
        options.add_argument(flag)
    kwargs["options"] = options
    kwargs["service"] = Service("/usr/bin/chromedriver")
    return _Chrome(*args, **kwargs)


webdriver.Chrome = _headless
"""


def start_app(files: dict[str, str]) -> subprocess.Popen[bytes]:
    folder = WORK / "drive"
    folder.mkdir(parents=True)
    for name, content in files.items():
        (folder / name).write_text(content)
    command = [sys.executable, "-m", "uvicorn", "app:app", "--app-dir", str(folder), "--port", "8000"]
    server = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603
    for _ in range(100):
        try:
            urllib.request.urlopen(f"{ADDRESS}/api/health", timeout=1)  # noqa: S310 - fixed local address
            return server
        except OSError:
            time.sleep(0.1)
    raise SystemExit(125)  # the platform's fault, not the learner's


def run(command: list[str]) -> int:
    return subprocess.run(command, cwd=WORK, check=False).returncode  # noqa: S603


def use_sample_file(node: object) -> None:
    """Point every file field at sample.txt: Postman saves paths from the learner's laptop."""
    if isinstance(node, dict):
        if node.get("type") == "file" and "src" in node:
            node["src"] = "sample.txt"
        for child in node.values():
            use_sample_file(child)
    elif isinstance(node, list):
        for child in node:
            use_sample_file(child)


def newman(work: str, _: int) -> bool:
    try:
        collection = json.loads(work)
    except json.JSONDecodeError:
        print("This is not a JSON file. Export the collection from Postman (v2.1).")
        return False
    use_sample_file(collection)
    (WORK / "collection.json").write_text(json.dumps(collection))
    # The file a collection may upload, the same one learners have beside their starter.
    (WORK / "sample.txt").write_text("hello drive\n")
    report = WORK / "report.json"
    code = run(
        [
            "newman",
            "run",
            "collection.json",
            "--env-var",
            f"baseUrl={ADDRESS}",
            "--timeout-request",
            "5000",
            "--reporters",
            "cli,json",
            "--reporter-json-export",
            str(report),
            "--color",
            "off",
        ]
    )
    if code != 0 or not report.exists():
        return False
    return json.loads(report.read_text())["run"]["stats"]["assertions"]["total"] > 0


def selenium(work: str, _: int) -> bool:
    (WORK / "conftest.py").write_text(HEADLESS)
    (WORK / "test_web.py").write_text(work)
    report = WORK / "report.xml"
    code = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}", "test_web.py"])
    if code != 0 or not report.exists():
        return False
    suite = ElementTree.parse(report).getroot().find("testsuite")  # noqa: S314 - parsed inside the sandbox
    return suite is not None and int(suite.get("tests", "0")) > int(suite.get("skipped", "0"))


def jmeter(work: str, min_samples: int) -> bool:
    (WORK / "plan.jmx").write_text(work)
    results = WORK / "results.csv"
    run(["jmeter", "-n", "-t", "plan.jmx", "-l", str(results), "-j", str(WORK / "jmeter.log")])
    if not results.exists():
        return False
    with results.open() as handle:
        rows = list(csv.DictReader(handle))
    failed = [r for r in rows if r.get("success") != "true"]
    print(f"{len(rows)} requests, {len(failed)} failed.")
    for row in failed[:10]:
        print(f"  {row.get('label')}: {row.get('responseCode')} {row.get('failureMessage', '')[:200]}")
    if len(rows) < min_samples:
        print(f"At least {min_samples} requests are needed.")
    return not failed and len(rows) >= min_samples


TOOLS = {"newman": newman, "selenium": selenium, "jmeter": jmeter}


def main() -> int:
    job = json.load(sys.stdin)
    server = start_app(job["app"])
    try:
        sys.stdout.flush()
        passed = TOOLS[job["tool"]](job["work"], job["min_samples"])
    finally:
        server.kill()
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

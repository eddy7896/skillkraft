"""E-LOAD-1: thirty learners submit at once. Run only against a local or test copy: it creates accounts.

Usage: ADMIN_PASSWORD=... uv run python deploy/load_test.py https://localhost --insecure
"""

import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

LEARNERS = 30
LIMIT_SECONDS = 600
CODE = (Path(__file__).parent.parent / "content/python/first-test/reference_test.py").read_text()


def sign_in(client: httpx.Client, username: str, password: str) -> str:
    page = client.post("/login", data={"username": username, "password": password}, follow_redirects=True)
    page.raise_for_status()
    return re.search(r'name="csrf" value="([^"]+)"', page.text).group(1)  # type: ignore[union-attr]


def one_learner(base: str, verify: bool, account: tuple[str, str]) -> float:
    with httpx.Client(base_url=base, verify=verify, timeout=30) as client:
        csrf = sign_in(client, *account)
        started = time.monotonic()
        data = {"csrf": csrf, "code": CODE}
        page = client.post("/exercises/first-test/submit", data=data, headers={"HX-Request": "true"})
        page.raise_for_status()
        while path := re.search(r'hx-get="([^"]+)"', page.text):
            if time.monotonic() - started > LIMIT_SECONDS:
                raise TimeoutError(account[0])
            time.sleep(1)
            page = client.get(path.group(1), headers={"HX-Request": "true"})
        if "Score 100%" not in page.text:
            raise AssertionError(f"{account[0]} did not score 100: {page.text[:300]}")
        return time.monotonic() - started


def main(base: str, verify: bool) -> None:
    with httpx.Client(base_url=base, verify=verify, timeout=60) as admin:
        csrf = sign_in(admin, "admin", os.environ["ADMIN_PASSWORD"])
        page = admin.post("/admin/users", data={"csrf": csrf, "count": str(LEARNERS)})
        accounts = re.findall(r'data-username="([^"]+)" data-password="([^"]+)"', page.text)
    with ThreadPoolExecutor(LEARNERS) as pool:
        times = sorted(pool.map(lambda a: one_learner(base, verify, a), accounts))
    sys.stdout.write(f"{len(times)} finished; median {times[len(times) // 2]:.0f}s, slowest {times[-1]:.0f}s\n")


if __name__ == "__main__":
    main(sys.argv[1], "--insecure" not in sys.argv)

"""One throwaway container per run (ADR-0003). Files go in on standard input; no host folder is mounted."""

import json
import subprocess
import threading
import uuid
from dataclasses import dataclass
from typing import IO

from skillkraft_core.settings import Settings

OUTPUT_LIMIT = 8_000
CLEANUP_TIMEOUT_SECONDS = 30
# Docker's own exit codes: the daemon or the container could not be run.
INFRASTRUCTURE_EXITS = {125, 126, 127}
LIMITS = [
    "--network=none",
    "--user=65534:65534",
    "--read-only",
    "--tmpfs=/tmp:rw,size=16m,mode=1777",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--memory=256m",
    "--memory-swap=256m",
    "--cpus=0.5",
    "--pids-limit=64",
    "--ulimit=fsize=10000000",
    "--log-driver=none",
    "--label=skillkraft.sandbox",
]


class SandboxUnavailable(RuntimeError):
    """The run did not happen, so it says nothing about the learner's code."""


@dataclass(frozen=True)
class RunOutcome:
    status: str  # passed, failed or timeout
    output: str


def _keep_head(stream: IO[bytes], kept: bytearray) -> None:
    """Read everything so the container never blocks, but hold only the first part."""
    while chunk := stream.read(4096):
        kept.extend(chunk[: OUTPUT_LIMIT - len(kept)])


def _remove(name: str) -> None:
    command = ["docker", "rm", "-f", name]  # the name is generated here, never by a learner
    subprocess.run(command, capture_output=True, check=False, timeout=CLEANUP_TIMEOUT_SECONDS)  # noqa: S603


def run_tests(source: str, test: str, settings: Settings) -> RunOutcome:
    name = f"sk-{uuid.uuid4().hex}"
    command = ["docker", "run", "--rm", "-i", f"--name={name}", *LIMITS, settings.sandbox_image]
    process = subprocess.Popen(  # noqa: S603 - learner code goes in on standard input only
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    assert process.stdin and process.stdout  # noqa: S101 - both are pipes by construction
    kept = bytearray()
    reader = threading.Thread(target=_keep_head, args=(process.stdout, kept), daemon=True)
    reader.start()
    try:
        process.stdin.write(json.dumps({"source": source, "test": test}).encode())
        process.stdin.close()
        code = process.wait(timeout=settings.run_timeout_seconds)
    except subprocess.TimeoutExpired:
        _remove(name)
        process.kill()
        process.wait()
        code = None
    finally:
        reader.join(timeout=CLEANUP_TIMEOUT_SECONDS)
    output = kept.decode(errors="replace").replace("\x00", "")
    if code is None:
        return RunOutcome("timeout", output)
    if code in INFRASTRUCTURE_EXITS:
        raise SandboxUnavailable(output)
    return RunOutcome("passed" if code == 0 else "failed", output)

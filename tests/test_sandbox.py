"""E-SBX-1 and E-SBX-2: learner code runs offline, unprivileged, limited, and is removed."""

import subprocess

from conftest import settings_for

from skillkraft_runner.sandbox import run_tests

SOURCE = "def add(a, b):\n    return a + b\n"


def run(test: str, **changes):
    settings = settings_for("skillkraft_runner").model_copy(update=changes)
    return run_tests(SOURCE, test, settings)


def assert_no_container_left():
    listed = subprocess.run(
        ["docker", "ps", "-aq", "--filter", "label=skillkraft.sandbox"], capture_output=True, text=True, check=True
    )
    assert listed.stdout.strip() == ""


def test_a_good_test_passes_and_a_wrong_one_fails():
    assert run("from solution import add\ndef test_a():\n    assert add(1, 2) == 3\n").status == "passed"
    assert run("from solution import add\ndef test_a():\n    assert add(1, 2) == 4\n").status == "failed"


def test_a_file_with_no_tests_does_not_pass():
    assert run("x = 1\n").status == "failed"


def test_no_network_no_root_read_only_no_secrets():
    probe = """
import os, socket, pytest

def test_no_network():
    with pytest.raises(OSError):
        socket.create_connection(("1.1.1.1", 53), timeout=2)

def test_not_root():
    assert os.getuid() != 0

def test_read_only():
    with pytest.raises(OSError):
        open("/usr/x", "w")

def test_no_secrets():
    assert "DATABASE_URL" not in os.environ
    assert not os.path.exists("/var/run/docker.sock")
"""
    outcome = run(probe)
    assert outcome.status == "passed", outcome.output
    assert_no_container_left()


def test_an_infinite_loop_is_stopped():
    outcome = run("def test_a():\n    while True:\n        pass\n", run_timeout_seconds=4)
    assert outcome.status == "timeout"
    assert_no_container_left()


def test_a_memory_bomb_and_a_process_bomb_end_cleanly():
    memory = run("def test_a():\n    x = 'a' * (10**10)\n    assert x\n")
    forks = run(
        "import os, time\ndef test_a():\n    while True:\n        if os.fork() == 0:\n            time.sleep(60)\n",
        run_timeout_seconds=6,
    )
    assert memory.status in ("failed", "timeout")
    assert forks.status in ("failed", "timeout")
    assert_no_container_left()


def test_huge_output_is_cut():
    outcome = run(
        "def test_a():\n    import os\n    while True:\n        os.write(1, b'x' * 65536)\n", run_timeout_seconds=4
    )
    assert len(outcome.output) <= 8_000
    assert_no_container_left()

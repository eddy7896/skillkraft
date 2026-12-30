"""The server builds a new commit on main by itself, and holds back when told to (ADR-0015)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "deploy" / "auto-deploy.sh"
GIT = shutil.which("git") or "git"


def git(folder, *args):
    identity = {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    done = subprocess.run(
        [GIT, *args], cwd=folder, check=True, capture_output=True, text=True, env={**os.environ, **identity}
    )
    return done.stdout.strip()


class Server:
    def __init__(self, root: Path) -> None:
        self.source, self.clone, self.log = root / "source", root / "server", root / "docker.log"
        self.source.mkdir()
        git(self.source, "init", "-q", "-b", "main")
        (self.source / ".gitignore").write_text(".deploy/\n")
        self.commit("first")
        git(root, "clone", "-q", str(self.source), str(self.clone))
        fake = root / "bin" / "docker"
        fake.parent.mkdir()
        fake.write_text(
            '#!/bin/sh\necho "$@" >> "$DOCKER_LOG"\n'
            '[ -z "${DOCKER_HOST:-}" ] || echo "at $DOCKER_HOST: $*" >> "$DOCKER_LOG"\n'
            'case "$*" in *"up -d"*) exit "${BUILD_EXIT:-0}";; *" ps "*) echo "$DB_UP";;\n'
            '*"config --services"*) printf "db\\nweb\\nrunner\\ncaddy\\n";; esac\n'
        )
        fake.chmod(0o755)
        self.path = f"{fake.parent}{os.pathsep}{os.environ['PATH']}"

    def commit(self, text: str) -> str:
        (self.source / "file.txt").write_text(text)
        git(self.source, "add", "-A")
        git(self.source, "commit", "-qm", text)
        return git(self.source, "rev-parse", "HEAD")

    def run(self, **settings: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "PATH": self.path, "DOCKER_LOG": str(self.log), "APP_DIR": str(self.clone), **settings}
        return subprocess.run(["/bin/sh", str(SCRIPT)], env=env, capture_output=True, text=True, check=False)

    def builds(self) -> int:
        return self.log.read_text().count("up -d --build") if self.log.exists() else 0


@pytest.fixture
def server(tmp_path):
    return Server(tmp_path)


def test_builds_once_for_each_new_commit(server):
    assert server.run().returncode == 0 and server.builds() == 1
    assert server.run().returncode == 0 and server.builds() == 1
    wanted = server.commit("second")
    assert server.run().returncode == 0 and server.builds() == 2
    assert git(server.clone, "rev-parse", "HEAD") == wanted


def test_a_failed_build_is_reported_and_not_retried_until_a_new_commit(server):
    assert server.run(BUILD_EXIT="1").returncode != 0
    assert server.run().returncode == 0 and server.builds() == 1
    server.commit("fixed")
    assert server.run().returncode == 0 and server.builds() == 2


def test_nothing_is_built_while_held_or_in_quiet_hours(server):
    hold = server.clone / ".deploy" / "hold"
    hold.parent.mkdir()
    hold.touch()
    assert server.run().returncode == 0 and server.builds() == 0
    hold.unlink()
    assert server.run(DEPLOY_QUIET="00:00-23:59", NOW="18:30").returncode == 0 and server.builds() == 0
    assert server.run(DEPLOY_QUIET="17:00-21:00", NOW="21:00").returncode == 0 and server.builds() == 1


def test_the_database_is_backed_up_before_a_build(server):
    (server.source / "deploy").mkdir()
    (server.source / "deploy" / "backup.sh").write_text('echo "backup $1" >> "$DOCKER_LOG"\n')
    server.commit("with backup")
    assert server.run(DB_UP="db", BACKUP_DIR="/somewhere").returncode == 0
    lines = server.log.read_text().splitlines()
    assert lines.index("backup /somewhere") < next(i for i, line in enumerate(lines) if "up -d --build" in line)


def test_a_server_override_and_a_list_of_services_are_respected(server):
    assert server.run(COMPOSE_OVERRIDE="/ops/local.yml", DEPLOY_SERVICES="web").returncode == 0
    build = next(line for line in server.log.read_text().splitlines() if "up -d --build" in line)
    assert "-f deploy/compose.yml -f /ops/local.yml" in build and build.endswith("up -d --build web")


def test_services_the_checkout_does_not_have_are_left_out(server):
    assert server.run(DEPLOY_SERVICES="web runner runner-jmeter").returncode == 0
    build = next(line for line in server.log.read_text().splitlines() if "up -d --build" in line)
    assert build.endswith("up -d --build web runner")
    server.commit("second")
    assert server.run(DEPLOY_SERVICES="runner-jmeter").returncode != 0, "never fall back to every service"
    assert server.builds() == 1


def test_sandbox_images_are_built_on_the_runners_own_docker(server):
    tools = server.source / "apps" / "runner" / "tools"
    (server.source / "apps" / "runner" / "sandbox").mkdir(parents=True)
    tools.mkdir()
    (server.source / "apps" / "runner" / "sandbox" / "Dockerfile").write_text("FROM scratch\n")
    (tools / "newman.Dockerfile").write_text("FROM scratch\n")
    server.commit("images")
    assert server.run(RUNNER_DOCKER_HOST="unix:///run/x.sock").returncode == 0
    lines = server.log.read_text()
    assert "at unix:///run/x.sock: build --quiet --tag skillkraft-sandbox-python apps/runner/sandbox" in lines
    assert "--tag skillkraft-tool-newman --file apps/runner/tools/newman.Dockerfile apps/runner/tools" in lines
    assert "skillkraft-tool-jmeter" not in lines

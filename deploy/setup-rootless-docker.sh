#!/usr/bin/env bash
# Gives the runner its own rootless Docker, used by nothing else (ADR-0003).
# Run on the server (Ubuntu) as root, after .env exists:
#   bash deploy/setup-rootless-docker.sh [project folder]
# Safe to run again.
set -euo pipefail
deploy=$(cd "$(dirname "$0")" && pwd)
cd "${1:-$deploy/..}"
project=$PWD
runner=skrunner

fail() { echo "setup-rootless-docker: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || fail "run this as root"
[ -f .env ] || fail "create $project/.env first"

command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
export DEBIAN_FRONTEND=noninteractive
# Only add what is missing. Upgrading Docker here would restart every other container on the server.
export NEEDRESTART_SUSPEND=1
apt-get update -qq
apt-get install -y -qq --no-upgrade uidmap dbus-user-session >/dev/null
command -v dockerd-rootless-setuptool.sh >/dev/null || apt-get install -y -qq --no-upgrade docker-ce-rootless-extras >/dev/null

id "$runner" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$runner"
grep -q "^$runner:" /etc/subuid && grep -q "^$runner:" /etc/subgid || fail "$runner has no subordinate ids"
uid=$(id -u "$runner")
socket=/run/user/$uid/docker.sock

# Without this, rootless Docker silently ignores the CPU limit on each sandbox.
mkdir -p /etc/systemd/system/user@.service.d
printf '[Service]\nDelegate=cpu cpuset io memory pids\n' >/etc/systemd/system/user@.service.d/delegate.conf
systemctl daemon-reload
loginctl enable-linger "$runner"
systemctl restart "user@$uid.service"

as_runner() {
  runuser -u "$runner" -- env HOME="/home/$runner" XDG_RUNTIME_DIR="/run/user/$uid" \
    DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" DOCKER_HOST="unix://$socket" "$@"
}
wait_for() { for _ in $(seq 60); do "$@" >/dev/null 2>&1 && return; sleep 1; done; fail "timed out: $*"; }

wait_for test -S "/run/user/$uid/bus"
# --force: the main Docker stays, because it runs the web app and database.
[ -f "/home/$runner/.config/systemd/user/docker.service" ] || as_runner dockerd-rootless-setuptool.sh install --force
as_runner systemctl --user enable --now docker
wait_for as_runner docker info

as_runner docker build --quiet --tag skillkraft-sandbox-python apps/runner/sandbox >/dev/null
for file in apps/runner/tools/*.Dockerfile; do
  [ -f "$file" ] || continue
  tool=$(basename "$file" .Dockerfile)
  as_runner docker build --quiet --tag "skillkraft-tool-$tool" --file "$file" apps/runner/tools >/dev/null
done

# Prove the limits are applied, not only accepted.
limits=$(as_runner docker run --rm --network=none --memory=256m --cpus=0.5 --pids-limit=64 \
  skillkraft-sandbox-python sh -c 'cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/pids.max /sys/fs/cgroup/cpu.max' | tr '\n' ' ')
[ "$limits" = "268435456 64 50000 100000 " ] || fail "sandbox limits are not applied, got: $limits"

sed -i '/^RUNNER_DOCKER_SOCK=/d' .env
echo "RUNNER_DOCKER_SOCK=$socket" >>.env

# After a restart of the server the socket appears late, so the runner is started once it exists.
# Installed outside the checkout, so it is there whichever commit is checked out.
install -m 755 "$deploy/start-runner.sh" /usr/local/sbin/skillkraft-start-runner
cat >/etc/systemd/system/skillkraft-runner.service <<UNIT
[Unit]
Description=Start the SkillKraft runner once its rootless Docker is up
Requires=docker.service
Wants=user@$uid.service
After=docker.service user@$uid.service

[Service]
Type=oneshot
ExecStart=/bin/bash /usr/local/sbin/skillkraft-start-runner $socket $project

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --quiet skillkraft-runner.service

echo "Rootless Docker is ready for user $runner (socket $socket). Sandbox limits verified."
echo "Now build and start: docker compose --env-file .env -f deploy/compose.yml up -d --build web runner"

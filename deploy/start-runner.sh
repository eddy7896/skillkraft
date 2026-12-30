#!/usr/bin/env bash
# Waits for the rootless Docker socket, then (re)creates the runner. Used at boot.
set -euo pipefail
socket=${1:?usage: deploy/start-runner.sh <socket>}
cd "$(dirname "$0")/.."
for _ in $(seq 120); do [ -S "$socket" ] && break; sleep 1; done
[ -S "$socket" ] || { echo "no Docker socket at $socket" >&2; exit 1; }
docker compose --env-file .env -f deploy/compose.yml up -d --no-deps --force-recreate runner

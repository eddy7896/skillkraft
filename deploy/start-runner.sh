#!/usr/bin/env bash
# Waits for the rootless Docker socket, then (re)creates the runners. Used at boot.
set -euo pipefail
socket=${1:?usage: start-runner.sh <socket> [project folder]}
cd "${2:-$(dirname "$0")/..}"
for _ in $(seq 120); do [ -S "$socket" ] && break; sleep 1; done
[ -S "$socket" ] || { echo "no Docker socket at $socket" >&2; exit 1; }
compose="docker compose --env-file .env -f deploy/compose.yml"
# Unquoted on purpose: every runner service this checkout has.
$compose up -d --no-deps --force-recreate $($compose config --services | grep '^runner')

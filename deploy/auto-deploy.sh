#!/bin/sh
# Run by a timer on the server: builds the newest commit on main, if it has not been tried yet (ADR-0015).
# Hold everything: touch .deploy/hold. Settings: APP_DIR, DEPLOY_QUIET=HH:MM-HH:MM, BACKUP_DIR,
# COMPOSE_OVERRIDE (a second compose file for this server), DEPLOY_SERVICES (default: all; names the
# checkout does not have are skipped), RUNNER_DOCKER_HOST (the runner's own Docker, for sandbox images).
set -eu
cd "${APP_DIR:-/opt/skillkraft}"
mkdir -p .deploy
[ ! -e .deploy/hold ] || { echo "held"; exit 0; }

# No deployment during a session (ADR-0007). Times are the server's clock; a range must not cross midnight.
if [ -n "${DEPLOY_QUIET:-}" ]; then
  now=$(echo "${NOW:-$(date +%H:%M)}" | tr -d :)
  from=$(echo "${DEPLOY_QUIET%-*}" | tr -d :)
  to=$(echo "${DEPLOY_QUIET#*-}" | tr -d :)
  if [ "$now" -ge "$from" ] && [ "$now" -lt "$to" ]; then echo "quiet hours"; exit 0; fi
fi

git fetch --quiet origin main
target=$(git rev-parse origin/main)
[ "$target" != "$(cat .deploy/tried 2>/dev/null || true)" ] || exit 0

compose="docker compose --env-file .env -f deploy/compose.yml${COMPOSE_OVERRIDE:+ -f $COMPOSE_OVERRIDE}"
git checkout --quiet --detach "$target"
if [ -f deploy/backup.sh ] && [ -n "$($compose ps --status running --services db 2>/dev/null)" ]; then
  sh deploy/backup.sh "${BACKUP_DIR:-/var/backups/skillkraft}"
fi
# Recorded before building: a broken commit is not rebuilt every few minutes.
echo "$target" > .deploy/tried
echo "building $target"
services=""
if [ -n "${DEPLOY_SERVICES:-}" ]; then
  have=$($compose config --services)
  for name in $DEPLOY_SERVICES; do
    if echo "$have" | grep -qx "$name"; then services="$services $name"; fi
  done
  [ -n "$services" ] || { echo "none of DEPLOY_SERVICES exists: $DEPLOY_SERVICES" >&2; exit 1; }
fi
# Sandboxes run on the runner's Docker, so their images have to be built there.
if [ -n "${RUNNER_DOCKER_HOST:-}" ]; then
  DOCKER_HOST="$RUNNER_DOCKER_HOST" docker build --quiet --tag skillkraft-sandbox-python apps/runner/sandbox
  for file in apps/runner/tools/*.Dockerfile; do
    [ -f "$file" ] || continue
    tool=$(basename "$file" .Dockerfile)
    DOCKER_HOST="$RUNNER_DOCKER_HOST" docker build --quiet --tag "skillkraft-tool-$tool" --file "$file" apps/runner/tools
  done
fi
# Unquoted on purpose: a list of service names.
$compose up -d --build $services
echo "$target" > .deploy/deployed
echo "deployed $target"

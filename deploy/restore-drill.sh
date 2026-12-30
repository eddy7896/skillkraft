#!/bin/sh
# Restores a backup into a scratch database, counts the rows, then removes the scratch database.
set -eu
file=${1:?usage: deploy/restore-drill.sh <backup file>}
compose="docker compose --env-file .env -f deploy/compose.yml exec -T db"
$compose dropdb -U postgres --if-exists restore_drill
$compose createdb -U postgres restore_drill
$compose pg_restore -U postgres --exit-on-error -d restore_drill < "$file"
$compose psql -U postgres -d restore_drill -c "SELECT (SELECT count(*) FROM users) AS users, (SELECT count(*) FROM submissions) AS submissions"
$compose dropdb -U postgres restore_drill

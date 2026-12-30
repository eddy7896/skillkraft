#!/bin/sh
# Usage, from the project root: deploy/backup.sh <folder>. Keeps the newest 14 copies.
set -eu
folder=${1:?usage: deploy/backup.sh <folder>}
mkdir -p "$folder"
file="$folder/skillkraft-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose --env-file .env -f deploy/compose.yml exec -T db pg_dump -U postgres -Fc skillkraft > "$file.part"
mv "$file.part" "$file"
ls -1t "$folder"/skillkraft-*.dump | tail -n +15 | while read -r old; do rm "$old"; done
echo "$file"

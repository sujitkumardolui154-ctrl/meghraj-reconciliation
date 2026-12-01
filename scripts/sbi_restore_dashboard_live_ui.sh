#!/usr/bin/env bash
# Restore Dashboard UI if the live UI-only change needs to be undone.
# Usage: bash scripts/sbi_restore_dashboard_live_ui.sh <backup-directory>
# Refuses to overwrite a later live UI revision.
set -Eeuo pipefail
umask 077
if [ "$#" -ne 1 ]; then
  echo 'USAGE: bash scripts/sbi_restore_dashboard_live_ui.sh <backup-directory>'; exit 2;
fi
DIR="$1"
case "$DIR" in
  /home/ubuntu/sbi-bulk-report-integration/ui-rollbacks/remove-dashboard-*) ;;
  *) echo 'STOP_UNEXPECTED_BACKUP_DIRECTORY'; exit 1 ;;
esac
test -f "$DIR/index.html" && test -f "$DIR/container-name" || {
  echo 'STOP_BACKUP_INCOMPLETE'; exit 1;
}
MAIN="$(cat "$DIR/container-name")"
case "$MAIN" in
  sbi-reports-main-*) ;;
  *) echo 'STOP_BACKUP_CONTAINER_NAME_UNEXPECTED'; exit 1 ;;
esac
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_REPORT_CONTAINER_NOT_RUNNING'; exit 1;
}
sudo docker exec aws_lightsail-caddy-1 \
  grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_CADDY_NO_LONGER_ROUTES_TO_BACKUP_CONTAINER'; exit 1;
}
# Protect any later UI deployment from being silently overwritten.
WORK="$(mktemp -d /tmp/sbi-ui-rollback.XXXXXXXX)"
trap 'rm -rf "$WORK"' EXIT
sudo docker cp "$MAIN:/app/index.html" "$WORK/current.html"
sudo chown "$(id -u):$(id -g)" "$WORK/current.html"
python3 - "$WORK/current.html" <<'PY'
from pathlib import Path
import sys
current=Path(sys.argv[1]).read_text(encoding="utf-8")
if 'dil-home' in current or 'button.click(); // default to Control Tower' not in current:
    raise SystemExit("STOP_CURRENT_UI_IS_NOT_EXPECTED_DASHBOARD_REMOVAL")
PY
test "$(grep -c 'id="dil-home"' "$DIR/index.html")" = 1 || {
  echo 'STOP_BACKUP_DASHBOARD_SECTION_MISSING'; exit 1;
}
oldowner="$(sudo docker exec "$MAIN" stat -c '%u:%g' /app/index.html)"
oldmode="$(sudo docker exec "$MAIN" stat -c '%a' /app/index.html)"
sudo docker cp "$DIR/index.html" "$MAIN:/app/index.html"
sudo docker exec -u 0 "$MAIN" chown "$oldowner" /app/index.html
sudo docker exec -u 0 "$MAIN" chmod "$oldmode" /app/index.html
wanted="$(sha256sum "$DIR/index.html" | awk '{print $1}')"
got="$(sudo docker exec "$MAIN" sha256sum /app/index.html | awk '{print $1}')"
test "$wanted" = "$got" || { echo 'STOP_RESTORED_FILE_HASH_MISMATCH'; exit 1; }
echo 'SBI_DASHBOARD_UI_RESTORED=PASS'
echo 'CADDY_AND_DATABASES=UNCHANGED'

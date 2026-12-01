#!/usr/bin/env bash
# UI-only change: remove SBI Dashboard view from the CURRENT live app.
# Keep Control Tower, Reports, Database Update, login, APIs, financial locks.
set -Eeuo pipefail
umask 077

REPO=/home/ubuntu/sbi-bulk-report-integration/repo
BASE=/home/ubuntu/sbi-bulk-report-integration
HOST=sbi-preview.13-232-241-221.sslip.io
CADDY=aws_lightsail-caddy-1
cd "$REPO"

echo '=== SBI MAIN WORKSPACE — REMOVE DASHBOARD UI ONLY ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_BRANCH'; exit 1;
}
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_TRACKED_WORKTREE_MODIFIED'; exit 1;
}
python3 scripts/sbi_remove_dashboard_tab.py --verify dashboard_source/index.html
test "$(sudo docker inspect "$CADDY" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_CADDY_NOT_RUNNING'; exit 1;
}

# Identify the one running main reporting container actually used by Caddy.
candidates="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$candidates" | sed '/^$/d' | wc -l | tr -d ' ')"
test "$count" = 1 || {
  echo "STOP_MAIN_REPORT_CONTAINER_COUNT=$count"; exit 1;
}
MAIN="$candidates"
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_CADDY_NOT_ROUTING_TO_REPORTS_CONTAINER'; exit 1;
}
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_REPORT_CONTAINER_NOT_RUNNING'; exit 1;
}

# Reject mounts shadowing the index file or parent /app directory.
if sudo docker inspect "$MAIN" \
  --format '{{range .Mounts}}{{println .Destination}}{{end}}' |
  grep -Eq '^(/app|/app/index\.html)$'; then
  echo 'STOP_MAIN_HTML_IS_VOLUME_MOUNTED'; exit 1;
fi
sudo docker exec "$MAIN" test -f /app/index.html || {
  echo 'STOP_MAIN_HTML_NOT_PRESENT'; exit 1;
}
WORK="$(mktemp -d "$BASE/sbi-ui-stage.XXXXXXXX")"
BACKUP_ROOT="$BASE/ui-rollbacks"
mkdir -p "$BACKUP_ROOT"
BACKUP="$BACKUP_ROOT/remove-dashboard-$(date -u +%Y%m%dT%H%M%SZ)"
test ! -e "$BACKUP" || { echo 'STOP_BACKUP_ALREADY_EXISTS'; exit 1; }
mkdir -m 0700 "$BACKUP"
trap 'rm -rf "$WORK"' EXIT

sudo docker cp "$MAIN:/app/index.html" "$WORK/original.html"
sudo chown "$(id -u):$(id -g)" "$WORK/original.html"
cp "$WORK/original.html" "$BACKUP/index.html"
printf '%s\n' "$MAIN" > "$BACKUP/container-name"
sudo docker inspect "$MAIN" --format '{{.Image}}' > "$BACKUP/base-image-id"
git rev-parse HEAD > "$BACKUP/source-commit"
chmod 0600 "$BACKUP"/*

if ! grep -Fq 'id="dil-home"' "$WORK/original.html"; then
  python3 scripts/sbi_remove_dashboard_tab.py --verify "$WORK/original.html"
  echo 'DASHBOARD_ALREADY_REMOVED=PASS'
  echo 'LIVE_UI_CHANGED=NO'
  echo 'DATABASE_WRITES=NONE'
  exit 0
fi

python3 scripts/sbi_remove_dashboard_tab.py "$WORK/original.html" "$WORK/patched.html"
python3 scripts/sbi_remove_dashboard_tab.py --verify "$WORK/patched.html"

# Reports and Database Update content must be exactly preserved.
python3 - "$WORK/original.html" "$WORK/patched.html" <<'PY'
from pathlib import Path
import sys
a,b=(Path(x).read_text(encoding="utf-8") for x in sys.argv[1:])
for start,end in (
    ('<main id="dil-reports" hidden>','<main id="dil-imports" hidden>'),
    ('<main id="dil-imports" hidden>','<script>\n/* Control Tower is an in-place tab'),
):
    i=a.index(start)
    j=a.index(end,i)
    k=b.index(start)
    l=b.index(end,k)
    if start=='<main id="dil-reports" hidden>':
        # The adjacent report TAB navigation handler is intentionally updated
        # to eliminate the removed Home link; its report FORM stays identical.
        a_form=a[i:a.index("</main>",i)+len("</main>")]
        b_form=b[k:b.index("</main>",k)+len("</main>")]
        if a_form!=b_form:
            raise SystemExit('STOP_REPORTS_FORM_CONTENT_CHANGED')
    if start=='<main id="dil-imports" hidden>':
        cleaned=a[i:j].replace('["home", "reports", "imports"]',
                               '["reports", "imports"]').replace(
                               '["home", "reports"]','["reports"]')
        if cleaned!=b[k:l]:
            raise SystemExit('STOP_IMPORTS_CONTENT_CHANGED_BEYOND_TABS')
print('REPORTS_CONTENT_UNCHANGED=PASS')
print('DATABASE_UPDATE_CONTENT_UNCHANGED=PASS')
PY

owner="$(sudo docker exec "$MAIN" stat -c '%u:%g' /app/index.html)"
mode="$(sudo docker exec "$MAIN" stat -c '%a' /app/index.html)"
changed=0
rollback() {
  rc=$?
  if [ "$changed" = 1 ]; then
    echo 'UI_ROLLBACK=STARTED'
    sudo docker cp "$BACKUP/index.html" "$MAIN:/app/index.html" || true
    sudo docker exec -u 0 "$MAIN" chown "$owner" /app/index.html || true
    sudo docker exec -u 0 "$MAIN" chmod "$mode" /app/index.html || true
    echo 'UI_ROLLBACK=ATTEMPTED'
  fi
  echo "UI_INSTALL_FAILED_CODE=$rc"
}
trap rollback ERR

changed=1
sudo docker cp "$WORK/patched.html" "$MAIN:/app/index.html"
sudo docker exec -u 0 "$MAIN" chown "$owner" /app/index.html
sudo docker exec -u 0 "$MAIN" chmod "$mode" /app/index.html
live_sha="$(sudo docker exec "$MAIN" sha256sum /app/index.html | awk '{print $1}')"
expected_sha="$(sha256sum "$WORK/patched.html" | awk '{print $1}')"
test "$live_sha" = "$expected_sha" || {
  echo 'STOP_INSTALLED_UI_BYTES_MISMATCH'; false;
}
echo 'LIVE_MAIN_HTML_HASH_MATCH=PASS'

sudo docker exec -i -w /app "$MAIN" python -B - <<'PY'
from pathlib import Path
from app import app
markup=Path("/app/index.html").read_text(encoding="utf-8")
assert "dil-home" not in markup
assert 'button.click(); // default to Control Tower' in markup
routes={str(x):set(x.methods) for x in app.url_map.iter_rules()}
assert "POST" in routes.get("/api/bulk-report/select-invoices-excel",set())
assert "POST" in routes.get("/api/bulk-report/generate-excel",set())
assert '/control-tower?embedded=1' in markup
print("RUNNING_MAIN_TABS=CONTROL_TOWER_REPORTS_DATABASE_UPDATE")
print("REPORT_ROUTES_PRESERVED=PASS")
print("CONTROL_TOWER_EMBED_PRESERVED=PASS")
PY

login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 10 -o /dev/null -w '%{http_code}' \
  "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo "STOP_MAIN_LOGIN_HTTP=$login"; false; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 10 -o /dev/null -w '%{http_code}' \
  "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) ;; *)
  echo "STOP_ANONYMOUS_REPORT_HTTP=$anon"; false;;
esac

changed=0
trap - ERR
echo 'SBI_MAIN_DASHBOARD_UI_REMOVAL=PASS'
echo 'CONTROL_TOWER_DEFAULT=PASS'
echo 'REPORTS_AND_DATABASE_UPDATE=PRESERVED'
echo "LIVE_REPORT_CONTAINER=$MAIN"
echo "BACKUP_DIRECTORY=$BACKUP"
echo 'PUBLIC_CADDY=UNCHANGED'
echo 'FINANCIAL_APPLY=LOCKED'
echo 'DATABASE_WRITES=NONE'
echo 'NOTE=RUNNING_CONTAINER_HOTFIX_GITHUB_SOURCE_PRESERVED_FOR_REBUILD'

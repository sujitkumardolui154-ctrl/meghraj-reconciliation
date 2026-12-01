#!/usr/bin/env bash
# Login transition UI-only fix. Never touches financial systems or Caddy.
# If any check fails, restore both original files.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo

echo '=== SBI LOGIN OLD DASHBOARD FLASH FIX ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_RELEASE_BRANCH'; exit 1;
}
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_WORKTREE_MODIFIED'; exit 1;
}
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
names="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')"
test "$count" = 1 || { echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
MAIN="$names"
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_GATEWAY_UPSTREAM_CHANGED'; exit 1;
}
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_NOT_RUNNING'; exit 1;
}

WORK="$(mktemp -d /tmp/sbi-login-flash.XXXXXXXX)"
chmod 0700 "$WORK"
BACKUP_ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$BACKUP_ROOT"
BACKUP="$(mktemp -d "$BACKUP_ROOT/login-flash.XXXXXXXX")"
chmod 0700 "$BACKUP"
CHANGED=0
DONE=0
cleanup() {
  rc=$?
  if [ "$DONE" != 1 ]; then
    if [ "$CHANGED" = 1 ]; then
      echo 'SBI_LOGIN_FLASH_ROLLBACK=START'
      sudo docker cp -a "$BACKUP/login.js" "$MAIN:/app/login.js" || true
      sudo docker cp -a "$BACKUP/login.html" "$MAIN:/app/login.html" || true
      echo 'SBI_LOGIN_FLASH_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_LOGIN_FLASH_FIX_STOPPED=$rc"
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT

for file in login.js login.html index.html; do
  sudo docker cp -a "$MAIN:/app/$file" "$WORK/$file"
done
sudo cp -a "$WORK/login.js" "$BACKUP/login.js"
sudo cp -a "$WORK/login.html" "$BACKUP/login.html"

sudo chown "$(id -u):$(id -g)" "$WORK/login.js" "$WORK/login.html" "$WORK/index.html"
python3 - "$WORK" <<'PY'
from pathlib import Path
import sys

root=Path(sys.argv[1])
current_js=(root/"login.js").read_text(encoding="utf-8")
current_html=(root/"login.html").read_text(encoding="utf-8")
app_html=(root/"index.html").read_text(encoding="utf-8")
source_js=Path("dashboard_source/login.js").read_text(encoding="utf-8")
source_html=Path("dashboard_source/login.html").read_text(encoding="utf-8")

assert 'id="dil-home-button"' not in app_html, "STOP_OLD_DASHBOARD_STILL_ON_MAIN"
assert 'id="dil-tower-button"' in app_html, "STOP_CONTROL_TOWER_MISSING"
assert 'id="bulk-selected-form"' in app_html, "STOP_REPORT_FORM_MISSING"
assert 'const APPLY_RELEASED = false;' in app_html, "STOP_FINANCIAL_LOCK_MISSING"

old='''      status.textContent = "Signed in. Opening your dashboard…";
      window.location.replace("/");'''
new='''      // Load the authorized Workspace document without using a cached pre-release
      // Dashboard. Do not navigate if the main host still serves the old UI.
      status.textContent = "Signed in. Opening your workspace…";
      const workspace = await fetch("/?workspace_ui=control-tower-v2", {
        credentials: "same-origin", cache: "no-store", redirect: "error"
      });
      if (!workspace.ok) {
        throw new Error("Workspace is not ready. Please retry sign-in.");
      }
      const page = await workspace.text();
      if (!page.includes('id="dil-tower-button"') ||
          !page.includes('id="bulk-selected-form"') ||
          page.includes('id="dil-home-button"') ||
          !page.includes('button.click(); // default to Control Tower')) {
        throw new Error("Workspace update is not ready. Refresh and try again.");
      }
      window.location.replace("/?workspace_ui=control-tower-v2&v=" + Date.now());'''
old_tag='<script src="/login.js" defer></script>'
new_tag='<script src="/login.js?v=control-tower-v2" defer></script>'

if current_js==source_js and current_html==source_html:
    print("SBI_LOGIN_FLASH_PATCH_ALREADY_APPLIED=PASS")
    (root/"install.required").write_text("NO")
elif (current_js.count(old)==1 and current_html.count(old_tag)==1
    and current_js.replace(old,new)==source_js
    and current_html.replace(old_tag,new_tag)==source_html):
    (root/"new-login.js").write_text(source_js,encoding="utf-8")
    (root/"new-login.html").write_text(source_html,encoding="utf-8")
    (root/"install.required").write_text("YES")
    print("SBI_LOGIN_FLASH_SOURCE_PARITY=PASS")
else:
    raise SystemExit("STOP_LOGIN_SOURCE_DIFFERENT_FROM_APPROVED_BASELINE")
PY

if [ "$(cat "$WORK/install.required")" = "YES" ]; then
  for file in login.js login.html; do
    # Preserve original container UID/GID. Keep files readable by runtime user.
    sudo chown --reference="$BACKUP/$file" "$WORK/new-$file"
    sudo chmod --reference="$BACKUP/$file" "$WORK/new-$file"
    sudo chmod a+r "$WORK/new-$file"
  done
  CHANGED=1
  for file in login.js login.html; do
    sudo docker cp -a "$WORK/new-$file" "$MAIN:/app/$file"
  done
fi

# Read back container files without requiring extra privileges in app process.
for file in login.js login.html; do
  sudo docker cp "$MAIN:/app/$file" "$WORK/deployed-$file"
  sudo chown "$(id -u):$(id -g)" "$WORK/deployed-$file"
  actual="$(sha256sum "$WORK/deployed-$file" | awk '{print $1}')"
  expected="$(sha256sum "dashboard_source/$file" | awk '{print $1}')"
  test "$actual" = "$expected" || { echo 'STOP_DEPLOYED_LOGIN_SOURCE_HASH_MISMATCH'; exit 1; }
done
echo 'SBI_LOGIN_FILES_HASH_PARITY=PASS'

# Verify original non-root runtime can read both files, and public routes work.
sudo docker exec "$MAIN" python -B -c \
  'from pathlib import Path; assert "workspace_ui=control-tower-v2" in Path("/app/login.js").read_text(); assert "login.js?v=control-tower-v2" in Path("/app/login.html").read_text()' || {
  echo 'STOP_LOGIN_RUNTIME_FILE_READ_FAILED'; exit 1;
}
echo 'SBI_LOGIN_RUNTIME_READ=PASS'
for path in "/login" "/login.js?v=control-tower-v2"; do
  http="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
    -sS -o /dev/null -w '%{http_code}' --max-time 12 \
    "https://$HOST$path" 2>/dev/null || true)"
  test "$http" = 200 || { echo "STOP_PUBLIC_LOGIN_ASSET_HTTP=$http"; exit 1; }
done
echo 'SBI_PUBLIC_LOGIN_AND_JS=PASS'
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS -o /dev/null -w '%{http_code}' --max-time 12 \
  "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_ANON_REPORT_ACCESS_GUARD=PASS' ;;
  *) echo 'STOP_REPORT_ACCESS_GUARD_CHANGED'; exit 1 ;;
esac
DONE=1
echo 'SBI_LOGIN_OLD_DASHBOARD_FLASH_FIX=PASS'
echo 'SBI_CONTROL_TOWER_INITIAL_VIEW=PRESERVED'
echo 'SBI_REPORTS=PRESERVED'
echo 'SBI_FINANCIAL_APPLY=LOCKED'
echo 'SBI_DATABASE_WRITES=NONE'
echo 'SBI_CADDY=UNCHANGED'

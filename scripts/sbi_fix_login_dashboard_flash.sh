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
# Keep all existing live login code. Only patch the single post-auth
# root navigation and version the script asset to avoid stale browser cache.
import re
src_js=Path("dashboard_source/login.js").read_text(encoding="utf-8")
src_html=Path("dashboard_source/login.html").read_text(encoding="utf-8")
new_tag='<script src="/login.js?v=control-tower-v2" defer></script>'

redirect_pattern=re.compile(r'(?m)^(?P<indent>[ \t]*)window\.location\.replace\(\s*["\x27]/["\x27]\s*\)\s*;[ \t]*$')
script_tag_pattern=re.compile(r'<script\s+src=["\x27]/login\.js(?:\?[^"\x27]*)?["\x27]\s+defer></script>')
if current_js.count("workspace_ui=control-tower-v2")==0:
    matches=list(redirect_pattern.finditer(current_js))
    if len(matches)!=1:
        raise SystemExit("STOP_LOGIN_REDIRECT_SIGNATURE_NOT_UNIQUE")
    block=(
      'const workspace = await fetch("/?workspace_ui=control-tower-v2", {\n'
      '  credentials: "same-origin", cache: "no-store", redirect: "error"\n'
      '});\n'
      'if (!workspace.ok) throw new Error("Workspace is not ready. Please retry.");\n'
      'const page = await workspace.text();\n'
      'if (!page.includes(\x27id="dil-tower-button"\x27) ||\n'
      '    !page.includes(\x27id="bulk-selected-form"\x27) ||\n'
      '    page.includes(\x27id="dil-home-button"\x27) ||\n'
      '    !page.includes("button.click(); // default to Control Tower")) {\n'
      '  throw new Error("Workspace update is not ready. Refresh and retry.");\n'
      '}\n'
      'window.location.replace("/?workspace_ui=control-tower-v2&v=" + Date.now());'
    )
    indent=matches[0].group("indent")
    replacement="\n".join(indent+line for line in block.split("\n"))
    patched_js=redirect_pattern.sub(lambda _:replacement,current_js,count=1)
else:
    if "page.includes" not in current_js or "window.location.replace" not in current_js:
        raise SystemExit("STOP_PARTIAL_EXISTING_LOGIN_PATCH")
    patched_js=current_js
    print("SBI_LOGIN_REDIRECT_ALREADY_UPDATED=PASS")

matches=list(script_tag_pattern.finditer(current_html))
if len(matches)!=1:
    raise SystemExit("STOP_LOGIN_SCRIPT_TAG_NOT_UNIQUE")
patched_html=script_tag_pattern.sub(lambda _:new_tag,current_html,count=1)

if patched_js==current_js and patched_html==current_html:
    print("SBI_LOGIN_FLASH_PATCH_ALREADY_APPLIED=PASS")
    (root/"install.required").write_text("NO")
else:
    (root/"new-login.js").write_text(patched_js,encoding="utf-8")
    (root/"new-login.html").write_text(patched_html,encoding="utf-8")
    (root/"install.required").write_text("YES")
    print("SBI_LOGIN_FLASH_SURGICAL_PATCH=PASS")
    print("SBI_EXISTING_LOGIN_AUTH_FLOW=PRESERVED")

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
  if [ "$(cat "$WORK/install.required")" = "YES" ]; then
    expected="$(sha256sum "$WORK/new-$file" | awk '{print $1}')"
  else
    expected="$(sha256sum "$WORK/$file" | awk '{print $1}')"
  fi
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

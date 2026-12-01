#!/usr/bin/env bash
# No backend / login / Caddy changes. Strictly UI boot overlay with rollback.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI CONTROL TOWER STARTUP FLASH FIX ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_RELEASE_BRANCH_MISMATCH'; exit 1;
}
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_WORKTREE_NOT_CLEAN'; exit 1;
}
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
names="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1;
}
MAIN="$names"
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_UPSTREAM_CHANGED'; exit 1;
}
WORK="$(mktemp -d /tmp/sbi-ui-startup.XXXXXXXX)"
chmod 0700 "$WORK"
BACKUPS=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$BACKUPS"
BACKUP="$(mktemp -d "$BACKUPS/startup-flash.XXXXXXXX")"
chmod 0700 "$BACKUP"
APPLIED=0
COMPLETE=0
rollback(){
  rc=$?
  if [ "$COMPLETE" != 1 ] && [ "$APPLIED" = 1 ]; then
    sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
    echo 'SBI_STARTUP_FLASH_ROLLBACK=ATTEMPTED'
  fi
  rm -rf "$WORK"
  if [ "$COMPLETE" != 1 ]; then
    echo "SBI_STARTUP_FLASH_STOPPED_CODE=$rc"
  fi
}
trap rollback EXIT

sudo docker cp -a "$MAIN:/app/index.html" "$WORK/original.html"
sudo cp -a "$WORK/original.html" "$BACKUP/index.html"
sudo cp "$WORK/original.html" "$WORK/new.html"
sudo chown "$(id -u):$(id -g)" "$WORK/new.html"
python3 - "$WORK/original.html" "$WORK/new.html" <<'PY'
from pathlib import Path
import sys
oldp,newp=map(Path,sys.argv[1:])
live=oldp.read_text(encoding="utf-8")
canonical=Path("dashboard_source/index.html").read_text(encoding="utf-8")
def once(s,p):
    if s.count(p)!=1:
        raise SystemExit("STOP_UI_INSERTION_ANCHOR_NOT_UNIQUE")
def section(s,start,end):
    once(s,start)
    i=s.index(start)
    j=s.index(end,i+len(start))
    return s[i:j]
css=section(canonical,'<style id="sbi-startup-cover-style">','</style>')+'</style>\n'
cover=section(canonical,'<div id="sbi-startup-cover"','\n')
entry='  const frame = document.getElementById("dil-tower-frame");\n'
end='  const siblingNames = ["reports", "imports"];\n'
once(canonical,entry)
canonical_init=canonical[canonical.index(entry)+len(entry):canonical.index(end,canonical.index(entry))]
expected=('id="sbi-startup-cover"' in canonical and
          'loading="eager"' in canonical and
          'SBI' not in canonical_init and
          'startupCover.remove();' in canonical_init)
if not expected: raise SystemExit("STOP_APPROVED_UI_SOURCE_INVALID")
if 'id="dil-home-button"' in live or 'const APPLY_RELEASED = false;' not in live:
    raise SystemExit("STOP_LIVE_UI_BASELINE_UNSAFE")
if 'id="dil-tower-button"' not in live or 'id="bulk-selected-form"' not in live:
    raise SystemExit("STOP_LIVE_UI_FORM_MISSING")
if 'sbi-startup-cover-style' in live or 'sbi-startup-cover' in live:
    if not all(x in live for x in [css.strip(),cover.strip(),canonical_init.strip(),'loading="eager"']):
        raise SystemExit("STOP_PARTIAL_STARTUP_PATCH")
    new=live
    print("SBI_STARTUP_PATCH_ALREADY_PRESENT=PASS")
else:
    once(live,'<head>\n')
    once(live,'<body>\n')
    once(live,'referrerpolicy="no-referrer" loading="lazy"')
    once(live,entry)
    new=live.replace('<head>\n','<head>\n'+css,1)
    new=new.replace('<body>\n','<body>\n'+cover,1)
    new=new.replace('referrerpolicy="no-referrer" loading="lazy"',
                    'referrerpolicy="no-referrer" loading="eager"',1)
    new=new.replace(entry,entry+canonical_init,1)
    print("SBI_STARTUP_PATCH_SOURCE_PARITY=PASS")
def panel(s,id):
    marker='<main id="'+id+'" hidden>'
    once(s,marker)
    a=s.index(marker);b=s.index('</main>',a)+len('</main>')
    return s[a:b]
for id in ['dil-reports','dil-imports']:
    if panel(live,id)!=panel(new,id):
        raise SystemExit("STOP_REPORT_OR_DATABASE_PANEL_CHANGED")
if new.count('id="sbi-startup-cover"')!=1 or new.count('sbi-startup-cover-style')!=1:
    raise SystemExit("STOP_STARTUP_COVER_NOT_UNIQUE")
if 'const APPLY_RELEASED = false;' not in new:
    raise SystemExit("STOP_FINANCIAL_UI_LOCK_CHANGED")
newp.write_text(new,encoding="utf-8")
print("SBI_REPORTS_DATABASE_AND_LOCK_PRESERVED=PASS")
print("SBI_STARTUP_COVER_CHECK=PASS")
PY
sudo chown --reference="$WORK/original.html" "$WORK/new.html"
sudo chmod --reference="$WORK/original.html" "$WORK/new.html"
sudo chmod a+r "$WORK/new.html"
APPLIED=1
sudo docker cp -a "$WORK/new.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/after.html"
sudo chown "$(id -u):$(id -g)" "$WORK/after.html"
expected="$(sudo sha256sum "$WORK/new.html" | awk '{print $1}')"
actual="$(sha256sum "$WORK/after.html" | awk '{print $1}')"
test "$expected" = "$actual" || { echo 'STOP_DEPLOYED_HTML_HASH_MISMATCH'; exit 1; }
echo 'SBI_STARTUP_HTML_HASH_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
  'from pathlib import Path; x=Path("/app/index.html").read_text(); assert "sbi-startup-cover" in x and "const APPLY_RELEASED = false;" in x' || {
  echo 'STOP_RUNTIME_CANNOT_READ_HTML'; exit 1;
}
echo 'SBI_STARTUP_RUNTIME_READ=PASS'
for path in "/login" "/"; do
  http="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
    -sS --max-time 12 -o /dev/null -w '%{http_code}' \
    "https://$HOST$path" 2>/dev/null || true)"
  case "$http" in 200|302|303|401) : ;;
    *) echo 'STOP_PUBLIC_LOGIN_OR_HOME_FAILED'; exit 1 ;;
  esac
done
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' \
  "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_ANON_REPORT_GUARD=PASS' ;;
  *) echo 'STOP_AUTH_GUARD_CHANGED'; exit 1 ;;
esac
COMPLETE=1
echo 'SBI_LOGIN_OLD_UI_FLASH_COVER=PASS'
echo 'SBI_CONTROL_TOWER_EAGER_LOAD=PASS'
echo 'SBI_REPORTS_PRESERVED=PASS'
echo 'SBI_DATABASE_UPDATE_PRESERVED=PASS'
echo 'SBI_FINANCIAL_APPLY=LOCKED'
echo 'SBI_DATABASE_WRITES=NONE'
echo 'SBI_CADDY=UNCHANGED'

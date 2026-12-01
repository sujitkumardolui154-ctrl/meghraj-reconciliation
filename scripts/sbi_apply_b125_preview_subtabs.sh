#!/usr/bin/env bash
# Read-only B12.5 Invoice and Credit Note separate subtabs.
# Only replace preview fragment, preserve all other live HTML, auto-rollback.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI B12.5 APPROVED INVOICE CREDIT SUBTABS ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_RELEASE_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_DIRTY_SOURCE_WORKTREE'; exit 1; }
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
sudo docker exec aws_lightsail-caddy-1 grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_CADDY_UPSTREAM_NOT_VERIFIED'; exit 1; }
WORK="$(mktemp -d /tmp/sbi-subtabs.XXXXXXXX)"
ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$ROOT"
BACKUP="$(mktemp -d "$ROOT/subtabs.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
CHANGED=0
SUCCESS=0
cleanup(){
  rc=$?
  if [ "$SUCCESS" != 1 ]; then
    if [ "$CHANGED" = 1 ]; then
      sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
      echo 'SBI_B125_SUBTABS_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_B125_SUBTABS_STOPPED_CODE=$rc"
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/before.html"
sudo cp -a "$WORK/before.html" "$BACKUP/index.html"
sudo cp "$WORK/before.html" "$WORK/new.html"
sudo chown "$(id -u):$(id -g)" "$WORK/before.html" "$WORK/new.html"
python3 - "$WORK/before.html" "$WORK/new.html" <<'PY'
from pathlib import Path
import subprocess,sys
original,output=map(Path,sys.argv[1:])
live=original.read_text(encoding="utf-8")
approved=Path("dashboard_source/index.html").read_text(encoding="utf-8")
prior=subprocess.check_output([
    "git","show","32c2b51dd267ecc845eb38bb543267edac110764:dashboard_source/index.html"
],text=True)
start='<!-- B12.5 source-layout preview. No API routes or real records. -->'
end='<main id="dil-reports" hidden>'
def fragment(s):
    if s.count(start)!=1 or s.count(end)!=1: raise SystemExit("STOP_PREVIEW_BOUNDARIES_INVALID")
    a=s.index(start);b=s.index(end,a)
    return s[a:b]
old=fragment(prior);new=fragment(approved)
if old==new or 'id="b12-credit-tab"' not in new:
    raise SystemExit("STOP_APPROVED_SUBTAB_SOURCE_INVALID")
if fragment(live)==new:
    result=live
    print("SBI_B125_SUBTABS_ALREADY_APPLIED=PASS")
elif fragment(live)==old:
    result=live.replace(old,new,1)
    print("SBI_B125_APPROVED_SUBTABS_PATCH=PASS")
else:
    raise SystemExit("STOP_LIVE_PREVIEW_DRIFT")
for tag in ('b12-invoice-tab','b12-credit-tab','b12-invoice-panel','b12-credit-panel','b12-subtab-script'):
    if result.count('id="'+tag+'"')!=1: raise SystemExit("STOP_SUBTAB_NOT_UNIQUE")
for form in ('ig-invoice-generator','ig-credit-notes','ig-cancellation'):
    if result.count('id="'+form+'"')!=1: raise SystemExit("STOP_MODULE_MISSING")
if result.count('class="b12-locked-fields"')!=4:
    raise SystemExit("STOP_PREVIEW_INTERACTIONS_NOT_LOCKED")
if result.count('const APPLY_RELEASED = false;')!=1:
    raise SystemExit("STOP_FINANCIAL_LOCK_NOT_PRESERVED")
for panel in ('dil-reports','dil-imports'):
    marker='<main id="'+panel+'" hidden>'
    def body(s):
        p=s.index(marker);return s[p:s.index('</main>',p)+7]
    if body(live)!=body(result):
        raise SystemExit("STOP_EXISTING_REPORTS_OR_DB_CHANGED")
if live.replace(fragment(live),'',1)!=result.replace(fragment(result),'',1):
    raise SystemExit("STOP_UNEXPECTED_GLOBAL_HTML_CHANGE")
output.write_text(result,encoding="utf-8")
print("SBI_B125_INVOICE_SUBTAB=PASS")
print("SBI_B125_CREDIT_NOTE_SUBTAB=PASS")
print("SBI_B125_OTHER_PREVIEWS_SUBTAB=PASS")
print("SBI_B125_FINANCIAL_LOCKS=PRESERVED")
PY
sudo chown --reference="$BACKUP/index.html" "$WORK/new.html"
sudo chmod --reference="$BACKUP/index.html" "$WORK/new.html"
sudo chmod a+r "$WORK/new.html"
CHANGED=1
sudo docker cp -a "$WORK/new.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/deployed.html"
sudo chown "$(id -u):$(id -g)" "$WORK/deployed.html"
test "$(sha256sum "$WORK/deployed.html" | awk '{print $1}')" = \
 "$(sudo sha256sum "$WORK/new.html" | awk '{print $1}')" || {
 echo 'STOP_SUBTAB_DEPLOYED_HASH_MISMATCH'; exit 1; }
echo 'SBI_B125_HTML_HASH_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
 'from pathlib import Path; s=Path("/app/index.html").read_text(); assert all(x in s for x in ["id=\"b12-invoice-tab\"","id=\"b12-credit-tab\"","id=\"b12-subtab-script\"","const APPLY_RELEASED = false;"])' || {
 echo 'STOP_RUNTIME_SUBTABS_UNREADABLE';exit 1; }
login="$(curl --noproxy '*' --resolve sbi-preview.13-232-241-221.sslip.io:443:127.0.0.1 -sS --max-time 12 -o /dev/null -w '%{http_code}' https://sbi-preview.13-232-241-221.sslip.io/login 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_LOGIN_STATUS_INVALID'; exit 1; }
anon="$(curl --noproxy '*' --resolve sbi-preview.13-232-241-221.sslip.io:443:127.0.0.1 -sS --max-time 12 -o /dev/null -w '%{http_code}' https://sbi-preview.13-232-241-221.sslip.io/api/bulk-report/status 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_B125_ANON_REPORT_GUARD=PASS' ;; *) echo 'STOP_AUTH_GUARD_CHANGED'; exit 1 ;; esac
SUCCESS=1
echo 'SBI_B125_INVOICE_CREDIT_SUBTABS=DEPLOYED'
echo 'SBI_B125_REPORTS_DATABASE_UPDATE=PRESERVED'
echo 'SBI_B125_FINANCIAL_APPLY=LOCKED'
echo 'SBI_B125_DATABASE_WRITES=NONE'
echo 'SBI_B125_CADDY=UNCHANGED'

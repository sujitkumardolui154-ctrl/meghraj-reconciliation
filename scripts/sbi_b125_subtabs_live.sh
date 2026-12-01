#!/usr/bin/env bash
# B12.5: Separate approved Invoice and Credit Note previews into subtabs.
# HTML only, no financial transactions, automatic rollback.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI B12.5 MODULE SUBTABS ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_RELEASE_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_TRACKED_WORKTREE_DIRTY'; exit 1; }
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_UPSTREAM_CHANGED'; exit 1; }
BASE=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$BASE"
WORK="$(mktemp -d /tmp/sbi-b125-subtabs.XXXXXXXX)"
BACKUP="$(mktemp -d "$BASE/b125-subtabs.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
DONE=0
MODIFIED=0
cleanup() {
  rc=$?
  if [ "$DONE" != 1 ]; then
    if [ "$MODIFIED" = 1 ]; then
      sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
      echo 'SBI_B125_SUBTABS_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_B125_SUBTABS_STOPPED=$rc"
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
import sys
before_path,after_path=map(Path,sys.argv[1:])
live=before_path.read_text(encoding="utf-8")
source=Path("dashboard_source/index.html").read_text(encoding="utf-8")
invoice='  <section class="card" id="ig-invoice-generator"'
credit='  <section class="card" id="ig-credit-notes"'
cancel='  <section class="card" id="ig-cancellation"'
tail='</main>\n<main id="dil-reports" hidden>'
start='  <style id="b12-subtab-style">'
close_invoice='  </div>\n  <div class="b12-subpanel" id="b12-credit-panel"'
close_credit='  </div>\n  <div class="b12-subpanel" id="b12-other-panel"'
close_other='  </div>\n  <script id="b12-subtab-script">'
for required in (invoice,credit,cancel,tail):
    if live.count(required)!=1 or source.count(required)!=1:
        raise SystemExit("STOP_B125_MODULE_ANCHOR_NOT_UNIQUE")
def part(left,right):
    i=source.index(left)
    j=source.index(right,i+len(left))
    return source[i:j]
patches=[
    (invoice,part(start,invoice)),
    (credit,part(close_invoice,credit)),
    (cancel,part(close_credit,cancel)),
    (tail,part(close_other,tail)),
]
if 'id="b12-invoice-panel"' in live or 'id="b12-credit-panel"' in live:
    for marker in ('id="b12-invoice-panel"','id="b12-credit-panel"',
                   'id="b12-other-panel"','id="b12-subtab-script"'):
        if live.count(marker)!=1:
            raise SystemExit("STOP_PARTIAL_EXISTING_SUBTABS")
    after=live
    print("SBI_B125_SUBTABS_ALREADY_DEPLOYED=PASS")
else:
    if ('id="dil-home-button"' in live or
        'const APPLY_RELEASED = false;' not in live or
        'id="sbi-startup-cover"' not in live):
        raise SystemExit("STOP_EXISTING_UI_SECURITY_BASELINE_CHANGED")
    after=live
    for anchor,payload in patches:
        after=after.replace(anchor,payload+anchor,1)
    for marker in ('id="b12-invoice-panel"','id="b12-credit-panel"',
                   'id="b12-other-panel"','id="b12-subtab-script"'):
        if after.count(marker)!=1:
            raise SystemExit("STOP_B125_SUBTAB_INSERTION_FAILED")
    restored=after
    for anchor,payload in patches:
        if restored.count(payload)!=1:
            raise SystemExit("STOP_B125_PATCH_NOT_UNIQUE")
        restored=restored.replace(payload,"",1)
    if restored!=live:
        raise SystemExit("STOP_EXISTING_UI_BODY_CHANGED")
    print("SBI_B125_TWO_APPROVED_SUBTABS=READY")
    print("SBI_B125_OTHER_PREVIEWS_TAB=READY")
assert 'const APPLY_RELEASED = false;' in after
assert after.count('class="b12-locked-fields"')==4
assert 'id="bulk-report-form"' in after
assert 'id="dil-imports"' in after
after_path.write_text(after,encoding="utf-8")
print("SBI_B125_FINANCIAL_CONTROLS_DISABLED=PASS")
print("SBI_B125_REPORTS_AND_DATABASE_UPDATE=PRESERVED")
PY

sudo chown --reference="$BACKUP/index.html" "$WORK/new.html"
sudo chmod --reference="$BACKUP/index.html" "$WORK/new.html"
sudo chmod a+r "$WORK/new.html"
MODIFIED=1
sudo docker cp -a "$WORK/new.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/readback.html"
sudo chown "$(id -u):$(id -g)" "$WORK/readback.html"
expected="$(sudo sha256sum "$WORK/new.html" | awk '{print $1}')"
actual="$(sha256sum "$WORK/readback.html" | awk '{print $1}')"
test "$expected" = "$actual" || {
  echo 'STOP_B125_SUBTABS_HTML_PARITY'; exit 1; }
echo 'SBI_B125_SUBTABS_HTML_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
 'from pathlib import Path; s=Path("/app/index.html").read_text(); assert all(x in s for x in ("b12-invoice-tab","b12-credit-tab","b12-subtab-script","const APPLY_RELEASED = false;"))' || {
   echo 'STOP_B125_RUNTIME_HTML_READ'; exit 1; }
echo 'SBI_B125_SUBTABS_RUNTIME_READ=PASS'
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_B125_LOGIN_HTTP'; exit 1; }
guard="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$guard" in 401|403) echo 'SBI_B125_ANONYMOUS_REPORT_DENIED=PASS' ;;
 *) echo 'STOP_B125_REPORT_AUTH_GUARD'; exit 1 ;;
esac
DONE=1
echo 'SBI_B125_SUBTABS_DEPLOYMENT=PASS'
echo 'SBI_B125_INVOICE_TAB=PASS'
echo 'SBI_B125_CREDIT_NOTE_TAB=PASS'
echo 'SBI_B125_OTHER_PREVIEWS_TAB=PASS'
echo 'SBI_B125_FINANCIAL_APPLY=LOCKED'
echo 'SBI_B125_DATABASE_WRITES=NONE'
echo 'SBI_B125_CADDY=UNCHANGED'

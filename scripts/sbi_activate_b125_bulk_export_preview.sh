#!/usr/bin/env bash
# UI preview only: Invoice/Credit fields editable locally, all actions locked.
# New bulk export mock layout with worksheet-number mapping, no DB or API calls.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI B12.5 BULK INVOICE EXPORT PREVIEW ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_DIRTY_WORKTREE'; exit 1; }
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_NOT_UNIQUE'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_UPSTREAM_CHANGED'; exit 1; }
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_NOT_RUNNING'; exit 1; }
WORK="$(mktemp -d /tmp/sbi-invoice-export-ui.XXXXXXXX)"
ROLLBACK_ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$ROLLBACK_ROOT"
BACKUP="$(mktemp -d "$ROLLBACK_ROOT/invoice-export-ui.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
CHANGED=0
FINISHED=0
cleanup(){
  rc=$?
  if [ "$FINISHED" != 1 ]; then
    if [ "$CHANGED" = 1 ]; then
      sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
      echo 'SBI_EXPORT_UI_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_EXPORT_UI_STOPPED_CODE=$rc"
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/before.html"
sudo cp -a "$WORK/before.html" "$BACKUP/index.html"
sudo cp "$WORK/before.html" "$WORK/after.html"
sudo chown "$(id -u):$(id -g)" "$WORK/before.html" "$WORK/after.html"
python3 - "$WORK/before.html" "$WORK/after.html" <<'PY'
from pathlib import Path
import subprocess,sys,re
src,dst=map(Path,sys.argv[1:])
live=src.read_text(encoding="utf-8")
approved=Path("dashboard_source/index.html").read_text(encoding="utf-8")
base=subprocess.check_output(
 ["git","show","c7d66fa69c22f0810ac5d6c9320b4d2a790390f5^:dashboard_source/index.html"],
 text=True)
open_tag='<main id="dil-module-preview" hidden>'
close_tag='<main id="dil-reports" hidden>'
def content(x):
    if x.count(open_tag)!=1 or x.count(close_tag)!=1:
        raise SystemExit("STOP_UI_SECTION_COUNT")
    i=x.index(open_tag);j=x.index(close_tag,i)
    return x[i:j]
old=content(base);new=content(approved);have=content(live)
if base.replace(old,"",1)!=approved.replace(new,"",1):
    raise SystemExit("STOP_UNAPPROVED_SOURCE_CHANGES")
if have==new:
    merged=live
    print("SBI_EXPORT_UI_ALREADY_PRESENT=PASS")
elif have==old:
    merged=live.replace(old,new,1)
    print("SBI_EXPORT_UI_PATCH=PASS")
else:
    raise SystemExit("STOP_LIVE_UI_DRIFT")
for name in ("b12-export-tab","b12-export-panel","b12-export-numbers",
             "b12-export-from","b12-export-to","b12-export-month",
             "b12-export-pdf","b12-export-xlsx","b12-export-both",
             "b12-export-sheet-rows"):
    if merged.count('id="'+name+'"')!=1:
        raise SystemExit("STOP_EXPORT_UI_MARKER_MISSING")
for element in ("b12-export-pdf","b12-export-xlsx","b12-export-both"):
    if not re.search(r'<button\b(?=[^>]*\bid="'+element+r'")(?=[^>]*\bdisabled\b)[^>]*>',merged):
        raise SystemExit("STOP_EXPORT_ACTION_UNLOCKED")
for n in ("b12-invoice-panel","b12-credit-panel"):
    p=merged.index('id="'+n+'"')
    q=merged.index('</fieldset>',p)
    x=merged[p:q]
    if not x.count('class="b12-preview-fields"')==1:
        raise SystemExit("STOP_APPROVED_INPUT_PREVIEW_NOT_FOUND")
    for button in re.findall(r'<button\b[^>]*>',x):
        if not re.search(r'\bdisabled\b',button):
            raise SystemExit("STOP_FINANCIAL_ACTION_UNLOCKED")
for n in ("dil-reports","dil-imports"):
    marker='<main id="'+n+'" hidden>'
    def panel(x):
        i=x.index(marker);return x[i:x.index('</main>',i)+7]
    if panel(live)!=panel(merged):
        raise SystemExit("STOP_EXISTING_REPORTS_OR_DB_CHANGED")
if 'const APPLY_RELEASED = false;' not in merged:
    raise SystemExit("STOP_FINANCIAL_LOCK_LOST")
if '<script id="b12-preview-navigation">' not in merged:
    raise SystemExit("STOP_WORKSPACE_NAV_LOST")
dst.write_text(merged,encoding="utf-8")
print("SBI_EXPORT_UI_FIELDS=LOCAL_PREVIEW")
print("SBI_EXPORT_UI_PDF=LOCKED")
print("SBI_EXPORT_UI_XLSX=LOCKED")
print("SBI_EXPORT_UI_TEMPLATE=APPROVED_FORMAT_REQUIRED")
print("SBI_EXPORT_UI_ANNEXURE=REQUIRED")
print("SBI_EXPORT_UI_REPORTS_DATABASE=UNCHANGED")
PY
sudo chown --reference="$BACKUP/index.html" "$WORK/after.html"
sudo chmod --reference="$BACKUP/index.html" "$WORK/after.html"
sudo chmod a+r "$WORK/after.html"
CHANGED=1
sudo docker cp -a "$WORK/after.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/deployed.html"
sudo chown "$(id -u):$(id -g)" "$WORK/deployed.html"
test "$(sha256sum "$WORK/deployed.html" | awk '{print $1}')" = \
 "$(sudo sha256sum "$WORK/after.html" | awk '{print $1}')" || {
  echo 'STOP_DEPLOYED_HTML_MISMATCH'; exit 1; }
echo 'SBI_EXPORT_UI_HASH_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
 'from pathlib import Path; s=Path("/app/index.html").read_text(); assert "id=\"b12-export-tab\"" in s and "id=\"b12-export-panel\"" in s and "const APPLY_RELEASED = false;" in s' || {
  echo 'STOP_RUNTIME_HTML_NOT_READABLE'; exit 1; }
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" --max-time 12 -sS -o /dev/null -w '%{http_code}' "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_LOGIN_HTTP_FAILED'; exit 1; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" --max-time 12 -sS -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_EXPORT_UI_ACCESS_GUARD=PASS' ;; *) echo 'STOP_REPORT_ACCESS_GUARD'; exit 1 ;; esac
FINISHED=1
echo 'SBI_B125_BULK_INVOICE_EXPORT_SUBTAB=DEPLOYED'
echo 'SBI_B125_INVOICE_CREDIT_FIELDS=PREVIEW_ONLY'
echo 'SBI_B125_PDF_EXCEL_DOWNLOAD=LOCKED'
echo 'SBI_B125_FINANCIAL_APPLY=LOCKED'
echo 'SBI_B125_DATABASE_WRITES=NONE'
echo 'SBI_B125_CADDY=UNCHANGED'

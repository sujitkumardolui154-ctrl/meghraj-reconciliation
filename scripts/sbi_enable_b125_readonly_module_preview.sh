#!/usr/bin/env bash
# Display B12.5's approved Invoice/GST/Credit Note layouts in existing SSLIP.
# UI-only disabled forms. No APIs, mounts, images, Caddy or financial writes.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI B12.5 READONLY MODULE PREVIEW ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_TRACKED_SOURCE_CHANGED'; exit 1; }
sudo docker image inspect sbi-reporting-main:without-dashboard-f7ece2465bad >/dev/null 2>&1 || true

CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
main="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$main" | sed '/^$/d' | wc -l | tr -d ' ')"
test "$count" = 1 || { echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$main:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_GATEWAY_CHANGED'; exit 1; }
test "$(sudo docker inspect "$main" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_NOT_RUNNING'; exit 1; }

base=/home/ubuntu/sbi-bulk-report-integration
work="$(mktemp -d /tmp/sbi-b125-preview.XXXXXXXX)"
backup_root="$base/ui-rollbacks"
mkdir -p "$backup_root"
backup="$(mktemp -d "$backup_root/b125-preview.XXXXXXXX")"
chmod 0700 "$work" "$backup"
changed=0
success=0
cleanup(){
  rc=$?
  if [ "$success" != 1 ]; then
    if [ "$changed" = 1 ]; then
      sudo docker cp -a "$backup/index.html" "$main:/app/index.html" || true
      echo 'SBI_B125_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_B125_PREVIEW_STOPPED=$rc"
  fi
  rm -rf "$work"
}
trap cleanup EXIT
sudo docker cp -a "$main:/app/index.html" "$work/previous.html"
sudo cp -a "$work/previous.html" "$backup/index.html"
sudo cp "$work/previous.html" "$work/new.html"
sudo chown "$(id -u):$(id -g)" "$work/new.html" "$work/previous.html"

python3 - "$work/previous.html" "$work/new.html" <<'PY'
from pathlib import Path
import sys
before_path,after_path=map(Path,sys.argv[1:])
before=before_path.read_text(encoding="utf-8")
target=Path("dashboard_source/index.html").read_text(encoding="utf-8")
def one(s,needle):
    if s.count(needle)!=1:
        raise SystemExit("STOP_B125_EXPECTED_MARKER_NOT_UNIQUE")
def between(s,left,right):
    one(s,left)
    i=s.index(left)
    j=s.index(right,i+len(left))
    return s[i:j]
if 'id="dil-home-button"' in before or 'id="dil-tower-button"' not in before:
    raise SystemExit("STOP_OLD_DASHBOARD_OR_TOWER_MISSING")
if 'const APPLY_RELEASED = false;' not in before:
    raise SystemExit("STOP_FINANCIAL_LOCK_NOT_PRESENT")
for required in ('id="bulk-selected-form"','id="bulk-report-form"',
                 'id="dil-imports"','id="sbi-startup-cover"'):
    if required not in before:
        raise SystemExit("STOP_EXISTING_WORKSPACE_BASELINE_MISSING")
if 'id="dil-module-preview"' in before:
    if not all(x in before for x in (
      'id="ig-invoice-generator"','id="ig-credit-notes"',
      'id="ig-gst-report"','id="b12-preview-navigation"')):
        raise SystemExit("STOP_PARTIAL_EXISTING_B125_PREVIEW")
    after=before
    print("SBI_B125_ALREADY_PRESENT=PASS")
else:
    new_tab=between(target,
      '<button type="button" id="dil-module-preview-button"',
      '<button type="button" id="dil-reports-button"')
    new_style=between(target,'<style id="b12-preview-style">',
                      '<nav class="dil-nav" aria-label="Workspace sections">')
    preview_main=between(target,
      '<!-- B12.5 source-layout preview. No API routes or real records. -->',
      '<main id="dil-reports" hidden>')
    gst=between(target,
      '<!-- B12.5 GST source-layout preview: no request handlers, export or data connectivity. -->',
      '<!-- Selected-Invoice Bulk Report:')
    navigation=between(target,
      '<script id="b12-preview-navigation">',
      '<script src="/account.js" defer>')
    # Don't silently import a different backend/frontend revision.
    for anchor in ('<button type="button" id="dil-reports-button"',
                   '<nav class="dil-nav" aria-label="Workspace sections">',
                   '<main id="dil-reports" hidden>',
                   '<!-- Selected-Invoice Bulk Report:',
                   '<script src="/account.js" defer>'):
        one(before,anchor)
    after=before
    after=after.replace(
      '<button type="button" id="dil-reports-button"',
      new_tab+'<button type="button" id="dil-reports-button"',1)
    after=after.replace(
      '<nav class="dil-nav" aria-label="Workspace sections">',
      new_style+'<nav class="dil-nav" aria-label="Workspace sections">',1)
    after=after.replace('<main id="dil-reports" hidden>',
      preview_main+'<main id="dil-reports" hidden>'+gst,1)
    after=after.replace('<script src="/account.js" defer>',
                        navigation+'<script src="/account.js" defer>',1)
    if '.dil-nav{max-width:1200px;margin:auto;padding:20px 24px 0;display:flex;gap:12px}' in after:
        after=after.replace(
          '.dil-nav{max-width:1200px;margin:auto;padding:20px 24px 0;display:flex;gap:12px}',
          '.dil-nav{max-width:1200px;margin:auto;padding:20px 24px 0;display:flex;flex-wrap:wrap;gap:12px}',1)
    print("SBI_B125_SOURCE_PREVIEW_IMPORTED=PASS")

def block(s,left,right):
    i=s.index(left)
    j=s.index(right,i+len(left))
    return s[i:j]
# The only change inside Reports is the disabled GST visual preview.
before_reports=block(before,'<main id="dil-reports" hidden>', '</main>')
after_reports=block(after,'<main id="dil-reports" hidden>', '</main>')
if 'id="ig-gst-report"' in after_reports and 'id="ig-gst-report"' not in before_reports:
    check=after_reports.replace(gst,"",1)
    if check!=before_reports:
        raise SystemExit("STOP_EXISTING_REPORT_BODY_CHANGED")
elif after_reports!=before_reports:
    raise SystemExit("STOP_EXISTING_REPORT_BODY_CHANGED")
if block(after,'<main id="dil-imports" hidden>','</main>') != block(before,'<main id="dil-imports" hidden>','</main>'):
    raise SystemExit("STOP_DATABASE_UPDATE_PANEL_CHANGED")
for marker in ('id="dil-module-preview"','id="ig-invoice-generator"',
               'id="ig-credit-notes"','id="ig-gst-report"',
               'id="b12-preview-navigation"','const APPLY_RELEASED = false;'):
    one(after,marker)
if after.count('class="b12-locked-fields"')!=4:
    raise SystemExit("STOP_PREVIEW_FORMS_NOT_LOCKED")
if "<script" in after[after.index('<!-- B12.5 source-layout preview.'):after.index('<main id="dil-reports" hidden>')]:
    raise SystemExit("STOP_PREVIEW_CONTAINS_ACTIVE_SCRIPT")
after_path.write_text(after,encoding="utf-8")
print("SBI_B125_INVOICE_UI=READY_PREVIEW")
print("SBI_B125_CREDIT_NOTE_UI=READY_PREVIEW")
print("SBI_B125_GST_REPORT_UI=READY_PREVIEW")
print("SBI_B125_PAYMENT_PREFLIGHT_UI=NOT_CONNECTED")
print("SBI_B125_ALL_CONTROLS_DISABLED=PASS")
print("SBI_B125_EXISTING_REPORTS_AND_DATABASE=UNCHANGED")
PY

sudo chown --reference="$backup/index.html" "$work/new.html"
sudo chmod --reference="$backup/index.html" "$work/new.html"
sudo chmod a+r "$work/new.html"
changed=1
sudo docker cp -a "$work/new.html" "$main:/app/index.html"
sudo docker cp "$main:/app/index.html" "$work/deployed.html"
sudo chown "$(id -u):$(id -g)" "$work/deployed.html"
actual="$(sha256sum "$work/deployed.html" | awk '{print $1}')"
expected="$(sudo sha256sum "$work/new.html" | awk '{print $1}')"
test "$actual" = "$expected" || {
  echo 'STOP_MAIN_PREVIEW_BYTES_MISMATCH'; exit 1;
}
echo 'SBI_B125_DEPLOYED_HTML_HASH_PARITY=PASS'
sudo docker exec "$main" python -B -c \
 'from pathlib import Path; t=Path("/app/index.html").read_text(); assert all(x in t for x in ["id=\"dil-module-preview\"","id=\"ig-invoice-generator\"","id=\"ig-credit-notes\"","id=\"ig-gst-report\"","const APPLY_RELEASED = false;"])' || {
   echo 'STOP_MAIN_RUNTIME_READ_FAILED'; exit 1;
 }
echo 'SBI_B125_RUNTIME_HTML=PASS'
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' \
  "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_LOGIN_HTTP_INVALID'; exit 1; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' \
  "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_B125_ANONYMOUS_REPORT_DENIED=PASS' ;;
  *) echo 'STOP_ANONYMOUS_REPORT_GUARD'; exit 1 ;;
esac
success=1
echo 'SBI_B125_READONLY_MODULE_PREVIEW=DEPLOYED'
echo 'SBI_B125_EXISTING_LOGIN=PASS'
echo 'SBI_B125_CADDY=UNCHANGED'
echo 'SBI_B125_FINANCIAL_APPLY=LOCKED'
echo 'SBI_B125_DATABASE_WRITES=NONE'
echo 'SBI_B125_BACKEND_RUNTIME=NOT_CONNECTED'

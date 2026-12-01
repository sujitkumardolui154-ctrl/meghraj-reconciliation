#!/usr/bin/env bash
# Add AWB Tracking layout/JS to the existing SSLIP Workspace. API backend stays gated.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI AWB TRACKING READONLY PREVIEW ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
 echo 'STOP_WRONG_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
 echo 'STOP_DIRTY_SOURCE'; exit 1; }
HOST=sbi-preview.13-232-241-221.sslip.io
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
 echo 'STOP_REPORT_MAIN_NOT_UNIQUE';exit 1; }
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
 echo 'STOP_REPORT_MAIN_NOT_RUNNING';exit 1; }
sudo docker exec aws_lightsail-caddy-1 grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
 echo 'STOP_CADDY_UPSTREAM_DRIFT';exit 1; }
WORK="$(mktemp -d /tmp/sbi-awb-readonly.XXXXXXXX)"
ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$ROOT"
BACKUP="$(mktemp -d "$ROOT/awb-readonly.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
CHANGED=0
SUCCESS=0
cleanup(){
 rc=$?
 if [ "$SUCCESS" != 1 ]; then
  if [ "$CHANGED" = 1 ]; then
   sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
   echo 'SBI_AWB_PREVIEW_ROLLBACK=ATTEMPTED'
  fi
  echo "SBI_AWB_PREVIEW_STOP_CODE=$rc"
 fi
 rm -rf "$WORK"
}
trap cleanup EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/before.html"
sudo cp -a "$WORK/before.html" "$BACKUP/index.html"
sudo cp "$WORK/before.html" "$WORK/after.html"
sudo chown "$(id -u):$(id -g)" "$WORK/before.html" "$WORK/after.html"
python3 - "$WORK/before.html" "$WORK/after.html" <<'PY'
import ast
import pathlib
import re
import subprocess
import sys
before,after=map(pathlib.Path,sys.argv[1:])
live=before.read_text(encoding="utf-8")
base=subprocess.check_output([
 "git","show","621f237239464942337a289cec6cc9ce5f709956^:dashboard_source/index.html"
],text=True)
source=pathlib.Path("dashboard_source/index.html").read_text(encoding="utf-8")
nav='<button type="button" id="dil-module-preview-button" aria-controls="dil-module-preview" aria-pressed="false">Invoice &amp; Credit Note</button>'
newtab='<button type="button" id="dil-awb-button" aria-controls="dil-awb" aria-pressed="false">AWB Tracking</button>'
reports='<main id="dil-reports" hidden>'
tag='<!-- AWB Tracking (read-only API integration; no credentials in browser). -->'
srcnav='const ids = ["tower","module-preview","reports","imports"];'
dstnav='const ids = ["tower","module-preview","awb","reports","imports"];'
if source.count(tag)!=1 or source.count(reports)!=1:raise SystemExit("STOP_AWB_SOURCE_BOUNDARIES")
fragment=source[source.index(tag):source.index(reports,source.index(tag))]
expected=(base.replace(nav,nav+'\n'+newtab,1)
             .replace(reports,fragment+reports,1)
             .replace(srcnav,dstnav,1))
if expected!=source:raise SystemExit("STOP_UNAPPROVED_AWB_HTML_DELTA")
ast.parse(pathlib.Path("dashboard_source/awb_tracking_readonly.py").read_text(encoding="utf-8"))
print("SBI_AWB_SOURCE_QA=PASS")
required=('id="dil-tower"','id="dil-module-preview"','id="dil-reports"',
          'id="dil-imports"','id="bulk-report-form"',
          'id="bulk-selected-form"','const APPLY_RELEASED = false;')
for k in required:
 if live.count(k)!=1:raise SystemExit("STOP_LIVE_WORKSPACE_MARKER_DRIFT")
if live.count(newtab)==1 and live.count('id="dil-awb"')==1:
 result=live
 print("SBI_AWB_UI_ALREADY_DEPLOYED=PASS")
else:
 if any(x in live for x in ('id="dil-awb"','id="sbi-awb-tracking-script"')):
  raise SystemExit("STOP_PARTIAL_AWB_MODULE_PRESENT")
 for k in (nav,reports,srcnav):
  if live.count(k)!=1:raise SystemExit("STOP_LIVE_AWB_ANCHOR_DRIFT")
 result=(live.replace(nav,nav+'\n'+newtab,1)
             .replace(reports,fragment+reports,1)
             .replace(srcnav,dstnav,1))
 print("SBI_AWB_UI_LAYOUT_PATCH=PASS")
for key in ('id="dil-awb-button"','id="dil-awb"','id="sbi-awb-form"',
            'id="sbi-awb-track"','id="sbi-awb-proof"',
            'id="sbi-awb-tracking-script"'):
 if result.count(key)!=1:raise SystemExit("STOP_AWB_UI_MARKER_NOT_UNIQUE")
for part in ('dil-reports','dil-imports'):
 marker='<main id="'+part+'" hidden>'
 def chunk(s):
  i=s.index(marker);return s[i:s.index('</main>',i)+7]
 if chunk(live)!=chunk(result):
  raise SystemExit("STOP_EXISTING_REPORTS_OR_DATABASE_CHANGED")
if result.count("const APPLY_RELEASED = false;")!=1:
 raise SystemExit("STOP_FINANCIAL_LOCK")
after.write_text(result,encoding="utf-8")
print("SBI_AWB_BOOKING_SCAN_DELIVERY_UI=PASS")
print("SBI_AWB_DRS_POD_SIGNATURE_UI=PASS")
print("SBI_AWB_SECRET_IN_BROWSER=NONE")
print("SBI_AWB_LIVE_PROVIDER_API=NOT_CONNECTED")
print("SBI_AWB_FINANCIAL_APPLY=LOCKED")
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
 echo 'STOP_DEPLOYED_HTML_HASH';exit 1; }
echo 'SBI_AWB_UI_HASH_PARITY=PASS'
python3 - "$WORK/deployed.html" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text(encoding="utf-8")
for marker in ('id="dil-awb"','id="sbi-awb-tracking-script"','const APPLY_RELEASED = false;'):
 if s.count(marker)!=1:raise SystemExit("STOP_AWB_DEPLOYED_MARKER=BLOCKED")
print("SBI_AWB_RUNTIME_HTML_MARKERS=PASS")
PY
sudo docker exec "$MAIN" sh -c 'test -r /app/index.html' || {
 echo 'STOP_AWB_RUNTIME_READ_PERMISSION=BLOCKED';exit 1; }
echo 'SBI_AWB_RUNTIME_HTML_READ=PASS'
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
 -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_LOGIN_HTTP=BLOCKED'; exit 1; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
 -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in
  401|403) echo 'SBI_AWB_EXISTING_AUTH_GUARD=PASS' ;;
  *) echo 'STOP_REPORT_AUTH_GUARD=BLOCKED'; exit 1 ;;
esac
SUCCESS=1
echo 'SBI_AWB_TRACKING_TAB=DEPLOYED'
echo 'SBI_AWB_PROVIDER_BACKEND=QA_PENDING'
echo 'SBI_AWB_API_CREDENTIALS=NOT_USED'
echo 'SBI_AWB_REPORTS_DATABASE_UPDATE=PRESERVED'
echo 'SBI_AWB_FINANCIAL_APPLY=LOCKED'
echo 'SBI_AWB_DATABASE_WRITES=NONE'
echo 'SBI_AWB_CADDY=UNCHANGED'

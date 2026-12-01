#!/usr/bin/env bash
# UI-only: ten Reports subtabs. Existing report forms, APIs, permissions preserved.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI REPORTS TEN SUBTABS ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
 echo 'STOP_WRONG_SOURCE_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
 echo 'STOP_SOURCE_DIRTY'; exit 1; }
HOST=sbi-preview.13-232-241-221.sslip.io
CADDY=aws_lightsail-caddy-1
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
 echo 'STOP_MAIN_NOT_UNIQUE'; exit 1; }
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
 echo 'STOP_MAIN_NOT_RUNNING'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
 echo 'STOP_CADDY_UPSTREAM_DRIFT'; exit 1; }
WORK="$(mktemp -d /tmp/sbi-reports-subtabs.XXXXXXXX)"
ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$ROOT"
BACKUP="$(mktemp -d "$ROOT/reports-subtabs.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
CHANGED=0
SUCCESS=0
cleanup(){
 rc=$?
 if [ "$SUCCESS" != 1 ]; then
  if [ "$CHANGED" = 1 ]; then
   sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
   echo 'SBI_REPORT_SUBTABS_ROLLBACK=ATTEMPTED'
  fi
  echo "SBI_REPORT_SUBTABS_STOP=$rc"
 fi
 rm -rf "$WORK"
}
trap cleanup EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/prior.html"
sudo cp -a "$WORK/prior.html" "$BACKUP/index.html"
sudo cp "$WORK/prior.html" "$WORK/next.html"
sudo chown "$(id -u):$(id -g)" "$WORK/prior.html" "$WORK/next.html"
python3 - "$WORK/prior.html" "$WORK/next.html" <<'PY'
from pathlib import Path
import subprocess,sys
prior_file,next_file=map(Path,sys.argv[1:])
live=prior_file.read_text(encoding="utf-8")
base=subprocess.check_output(
 ["git","show","686c92c14a066ccdab824feb326897a5250f19f3^:dashboard_source/index.html"],
 text=True)
canonical=Path("dashboard_source/index.html").read_text(encoding="utf-8")
head='<main id="dil-reports" hidden>\n'
tail='<p>Import SOL IDs and invoice numbers as Text in Excel to retain leading zeros.</p>\n'
def between(txt,left,right):
 if txt.count(left)!=1 or txt.count(right)!=1:raise SystemExit("STOP_CANONICAL_COPY_MARKER_MISMATCH")
 a=txt.index(left);b=txt.index(right,a)
 return txt[a:b]
extra=between(canonical,'<style id="sbi-report-subtabs-style">','<!-- B12.5 GST source-layout preview:')
script=between(canonical,'<script id="sbi-report-subtabs-script">','</main>\n\n<script>\n\n(() => {\n  const reports = document.getElementById("dil-reports");')
if (base.replace(head,head+extra,1).replace(tail,tail+script,1)!=canonical):
 raise SystemExit("STOP_UNEXPECTED_REPORT_SOURCE_DIFF")
if live.count('id="sbi-report-subtabs"')==1:
 if 'id="sbi-report-subtabs-script"' not in live:
  raise SystemExit("STOP_PARTIAL_SUBTAB_DEPLOYMENT")
 result=live
 print("SBI_REPORT_SUBTABS_ALREADY_DEPLOYED=PASS")
else:
 for req in (head,tail,'id="bulk-report-form"','id="bulk-selected-form"',
             'id="dil-report-refresh"','id="dil-reconciliation-changes"',
             'id="ig-gst-report"','const APPLY_RELEASED = false;'):
  if live.count(req)!=1:raise SystemExit("STOP_LIVE_BASELINE_NOT_MATCHED")
 if '<script id="sbi-report-subtabs-script">' in live:
  raise SystemExit("STOP_UNEXPECTED_REPORT_SCRIPT_PRESENT")
 result=live.replace(head,head+extra,1).replace(tail,tail+script,1)
 print("SBI_REPORT_SUBTABS_COPY_ONLY_PATCH=PASS")
if result.replace(extra,"",1).replace(script,"",1)!=live and live!=result:
 raise SystemExit("STOP_UNEXPECTED_HTML_CHANGE")
for key in ("bulk","selected","audit","gst","unpaid","ok","error","balance","login","failure"):
 if result.count('id="sbi-report-tab-'+key+'"')!=1:raise SystemExit("STOP_MISSING_REPORT_TAB")
for id in ("bulk-report","bulk-selected-report","dil-reconciliation-changes",
           "ig-gst-report","dil-report-refresh","dil-count-unpaid","dil-count-ok",
           "dil-count-error-value","dil-count-balance-review"):
 if result.count('id="'+id+'"')!=live.count('id="'+id+'"'):
  raise SystemExit("STOP_REPORT_CONTROL_CHANGED")
for tag in ("form","input","select","textarea"):
 if result.count("<"+tag+" ")!=live.count("<"+tag+" "):
  raise SystemExit("STOP_REPORT_FORM_STRUCTURE_CHANGED")
if result.count("const APPLY_RELEASED = false;")!=1:
 raise SystemExit("STOP_FINANCIAL_LOCK_CHANGED")
next_file.write_text(result,encoding="utf-8")
print("SBI_REPORT_SEPARATE_SUBTABS=10")
print("SBI_REPORT_FORMS_AND_API=UNCHANGED")
print("SBI_REPORT_EXPORT_CONTROLS=UNCHANGED")
print("SBI_REPORT_FINANCIAL_APPLY=LOCKED")
PY
sudo chown --reference="$BACKUP/index.html" "$WORK/next.html"
sudo chmod --reference="$BACKUP/index.html" "$WORK/next.html"
sudo chmod a+r "$WORK/next.html"
CHANGED=1
sudo docker cp -a "$WORK/next.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/deployed.html"
sudo chown "$(id -u):$(id -g)" "$WORK/deployed.html"
test "$(sha256sum "$WORK/deployed.html" | awk '{print $1}')" = \
 "$(sudo sha256sum "$WORK/next.html" | awk '{print $1}')" || {
 echo 'STOP_HTML_HASH_PARITY'; exit 1; }
echo 'SBI_REPORT_SUBTABS_HASH_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
 'from pathlib import Path; s=Path("/app/index.html").read_text(); assert "id=\"sbi-report-subtabs\"" in s and "id=\"sbi-report-subtabs-script\"" in s and "const APPLY_RELEASED = false;" in s' || {
 echo 'STOP_RUNTIME_HTML_READ'; exit 1; }
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_LOGIN_HTTP'; exit 1; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_REPORT_AUTH_GUARD=PASS' ;; *)
  echo 'STOP_REPORT_GUARD'; exit 1 ;;
esac
SUCCESS=1
echo 'SBI_REPORTS_TEN_SUBTABS=DEPLOYED'
echo 'SBI_REPORTS_EXISTING_FUNCTIONS=PRESERVED'
echo 'SBI_REPORTS_FINANCIAL_APPLY=LOCKED'
echo 'SBI_REPORTS_DATABASE_WRITES=NONE'
echo 'SBI_REPORTS_CADDY=UNCHANGED'

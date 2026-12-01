#!/usr/bin/env bash
# UI-only: five Reports subtabs, six existing reports grouped under Single Report.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI REPORTS SINGLE REPORT GROUP ==='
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
echo 'SBI_REPORT_INFRA_PREFLIGHT=PASS'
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

def stop(code):
 print(code+'=BLOCKED')
 raise SystemExit(1)

prior_file,next_file=map(Path,sys.argv[1:])
live=prior_file.read_text(encoding="utf-8")
base=subprocess.check_output(
 ["git","show","686c92c14a066ccdab824feb326897a5250f19f3^:dashboard_source/index.html"],text=True)
ten=subprocess.check_output(
 ["git","show","686c92c14a066ccdab824feb326897a5250f19f3:dashboard_source/index.html"],text=True)
approved=Path("dashboard_source/index.html").read_text(encoding="utf-8")
marker='<main id="dil-reports" hidden>'
end='</main>'
def section(s):
 if s.count(marker)!=1:stop("STOP_REPORT_MAIN_NOT_UNIQUE")
 a=s.index(marker); b=s.index(end,a)+len(end)
 if b<=a:stop("STOP_REPORT_MAIN_END_MISSING")
 return s[a:b]
old=section(base);former=section(ten);wanted=section(approved)
print("SBI_REPORT_SOURCE_FILES=READY")
if (base.replace(old,"",1)!=ten.replace(former,"",1) or
    ten.replace(former,"",1)!=approved.replace(wanted,"",1)):
 stop("STOP_SOURCE_REPORT_ONLY_PARITY")
print("SBI_REPORT_SOURCE_DELTA=PASS")
for key in ('id="bulk-report-form"','id="bulk-selected-form"',
            'id="dil-change-fetch"','id="dil-report-refresh"',
            'id="dil-count-unpaid"','id="dil-count-ok"',
            'id="dil-count-error-value"','id="dil-count-balance-review"'):
 for txt in (old,former,wanted):
  if txt.count(key)!=1:stop("STOP_REPORT_CONTROL_MISMATCH")
for api in ('/api/bulk-report/select-invoices-excel',
            '/api/bulk-report/generate-excel',
            '/api/reports/reconciliation-changes',
            '/api/reporting/v2'):
 if old.count(api)!=wanted.count(api):
  stop("STOP_REPORT_REQUEST_CHANGED")
for name in ('bulk','selected','audit','gst','single'):
 if wanted.count('id="sbi-report-tab-'+name+'"')!=1:
  stop("STOP_GROUPED_NAV_INCOMPLETE")
if wanted.count('<div class="card">')!=6 or wanted.count('id="sbi-single-report-group"')!=1:
 stop("STOP_SINGLE_REPORT_GROUP_NOT_SIX")
if wanted.count('<h2 id="sbi-single-report-heading">Single Report</h2>')!=1:
 stop("STOP_SINGLE_REPORT_HEADING")
print("SBI_REPORT_CANONICAL_STRUCTURE=PASS")
have=section(live)
print("SBI_REPORT_RUNTIME_LAYOUT="+("NEW" if have==wanted else ("OLD" if have==old else ("TEN" if have==former else "DRIFT"))))
if have==wanted:
 print("SBI_REPORT_GROUP_ALREADY_APPLIED=PASS")
 result=live
else:
 # Import only reviewed nav, report heading, group-grid marker and the matching
 # tab script. Never overwrite unknown live report forms, scripts or data.
 nav_start='<nav id="sbi-report-subtabs" role="tablist" aria-label="Report sections">'
 script_start='<script id="sbi-report-subtabs-script">'
 footer='<p>Import SOL IDs and invoice numbers as Text in Excel to retain leading zeros.</p>'
 grid_old='<section class="grid">'
 grid_new='<section class="grid" id="sbi-single-report-group" aria-labelledby="sbi-single-report-heading">'
 heading_old='<h2>Reports <small>— Verified Read-only Sources</small></h2>'
 heading_new='<h2 id="sbi-single-report-heading">Single Report</h2>'
 style_start='<style id="sbi-report-subtabs-style">'
 def exact_block(txt,begin,end):
  if txt.count(begin)!=1:stop("STOP_EXPECTED_APPROVED_MARKER")
  a=txt.index(begin)
  b=txt.index(end,a)+len(end)
  if b<=a:stop("STOP_EXPECTED_APPROVED_END")
  return txt[a:b]
 new_nav=exact_block(wanted,nav_start,'</nav>')
 new_script=exact_block(wanted,script_start,'</script>')
 new_style=exact_block(wanted,style_start,'</style>')
 old_nav=exact_block(former,nav_start,'</nav>')
 old_script=exact_block(former,script_start,'</script>')
 old_style=exact_block(former,style_start,'</style>')
 for k in ('id="bulk-report-form"','id="bulk-selected-form"',
           'id="dil-change-fetch"','id="dil-report-refresh"',
           'id="ig-gst-report"','id="dil-count-unpaid"','id="dil-count-ok"',
           'id="dil-count-error-value"','id="dil-count-balance-review"'):
  if have.count(k)!=1:stop("STOP_LIVE_REPORT_CONTROLS_DRIFT")
 if have.count('<div class="card">')!=6:
  stop("STOP_LIVE_REPORT_CARDS_DRIFT")
 if have.count("</main>")!=1:stop("STOP_LIVE_REPORT_END_DRIFT")
 if have.count(grid_old)+have.count(grid_new)!=1:
  stop("STOP_REPORT_GRID_UNKNOWN")
 if have.count(heading_old)+have.count(heading_new)!=1:
  stop("STOP_REPORT_HEADING_UNKNOWN")
 if have.count(style_start)==0 and have.count(nav_start)==0 and have.count(script_start)==0:
  print("SBI_REPORT_LIVE_VARIANT=NO_TABS")
  transformed=have.replace(marker,marker+'\n'+new_style+'\n'+new_nav,1)
  transformed=transformed.replace("</main>",new_script+'\n'+"</main>",1)
 elif have.count(style_start)==1 and have.count(nav_start)==1 and have.count(script_start)==1:
  print("SBI_REPORT_LIVE_VARIANT=TEN_TABS_OR_PARTIAL_GROUP")
  current_nav=exact_block(have,nav_start,'</nav>')
  current_script=exact_block(have,script_start,'</script>')
  current_style=exact_block(have,style_start,'</style>')
  # Live HTML was independently hotpatched. Validate every existing tab ID
  # and strictly constrain previous navigation code before replacing it.
  import re
  live_keys=re.findall(r'<button\\b[^>]*\\bid="sbi-report-tab-([a-z-]+)"[^>]*>',current_nav)
  expected_ten=["bulk","selected","audit","gst","unpaid","ok","error","balance","login","failure"]
  expected_five=["bulk","selected","audit","gst","single"]
  if live_keys not in (expected_ten,expected_five):
   stop("STOP_UNRECOGNIZED_REPORT_TAB_SET")
  if len(re.findall(r'<button\\b',current_nav))!=len(live_keys):
   stop("STOP_EXTRA_REPORT_NAV_BUTTON")
  if any(token in current_nav.lower() for token in ("<script","onload=","onclick=","onerror=","<iframe","javascript:")):
   stop("STOP_UNSAFE_REPORT_TAB_MARKUP")
  current_code=current_script[len(script_start):]
  if len(current_code)>6500 or not all(marker in current_code for marker in
      ('getElementById','addEventListener','activate','sbi-report-tab-')):
   stop("STOP_UNRECOGNIZED_REPORT_NAV_SCRIPT")
  if any(re.search(pattern,current_code,re.I) for pattern in
      (r'\\bfetch\\s*\\(',r'xmlhttprequest',r'\\beval\\s*\\(',r'\\bFunction\\s*\\(',
       r'\\bWebSocket\\b',r'\\bpostMessage\\b',r'\\bimport\\s*\\(',
       r'\\bwindow\\.location',r'\\bdocument\\.cookie',r'\\bapply_released\\b',
       r'\\bfinancial\\b',r'\\bhttps?://')):
   stop("STOP_REPORT_NAV_SCRIPT_UNEXPECTED_BEHAVIOR")
  print("SBI_REPORT_NAV_RUNTIME_SIGNATURE=PASS")
  # Preserve the existing style if altered; update only the approved tab
  # navigation and visibility logic. No reports or API handlers are rewritten.
  transformed=have.replace(current_nav,new_nav,1).replace(current_script,new_script,1)
 else:
  stop("STOP_UNRECOGNIZED_REPORT_NAV")
 if grid_old in transformed:
  transformed=transformed.replace(grid_old,grid_new,1)
 if heading_old in transformed:
  transformed=transformed.replace(heading_old,heading_new,1)
 for key in ('bulk','selected','audit','gst','single'):
  if transformed.count('id="sbi-report-tab-'+key+'"')!=1:
   stop("STOP_NEW_REPORT_TAB_INCOMPLETE")
 for key in ('unpaid','ok','error','balance','login','failure'):
  if 'id="sbi-report-tab-'+key+'"' in transformed:
   stop("STOP_OLD_REPORT_TAB_PRESENT")
 for api in ('/api/bulk-report/select-invoices-excel',
             '/api/bulk-report/generate-excel',
             '/api/reports/reconciliation-changes',
             '/api/reporting/v2'):
  if transformed.count(api)!=have.count(api):
   stop("STOP_REPORT_RUNTIME_API_CHANGED")
 result=live.replace(have,transformed,1)
 print("SBI_REPORT_GROUP_LAYOUT_ONLY_FIX=PASS")
if result.replace(section(result),"",1)!=live.replace(have,"",1):
 stop("STOP_UNRELATED_WORKSPACE_CHANGE")
for key in ('id="dil-imports"','id="dil-tower"','id="dil-module-preview"',
            'const APPLY_RELEASED = false;'):
 if key not in result:stop("STOP_WORKSPACE_OR_FINANCIAL_LOCK_MISSING")
next_file.write_text(result,encoding="utf-8")
print("SBI_REPORT_PARENT_SUBTABS=5")
print("SBI_SINGLE_REPORT_HEADING=PASS")
print("SBI_SINGLE_REPORT_GROUPED_OPTIONS=6")
print("SBI_REPORT_FORMS_AND_API=UNCHANGED")
print("SBI_FINANCIAL_APPLY=LOCKED")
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
echo 'SBI_REPORTS_SINGLE_GROUP=DEPLOYED'
echo 'SBI_REPORTS_EXISTING_FUNCTIONS=PRESERVED'
echo 'SBI_REPORTS_FINANCIAL_APPLY=LOCKED'
echo 'SBI_REPORTS_DATABASE_WRITES=NONE'
echo 'SBI_REPORTS_CADDY=UNCHANGED'

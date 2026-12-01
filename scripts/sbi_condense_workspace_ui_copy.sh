#!/usr/bin/env bash
# Condense only user-facing HTML copy. All logic, routes, forms, and locks preserved.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI ALL TAB UI TEXT CLEANUP ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_BRANCH'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_DIRTY_SOURCE'; exit 1; }
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_CADDY_UPSTREAM_DRIFT'; exit 1; }
WORK="$(mktemp -d /tmp/sbi-compact-copy.XXXXXXXX)"
BACKUP_ROOT=/home/ubuntu/sbi-bulk-report-integration/ui-rollbacks
mkdir -p "$BACKUP_ROOT"
BACKUP="$(mktemp -d "$BACKUP_ROOT/compact-copy.XXXXXXXX")"
chmod 0700 "$WORK" "$BACKUP"
CHANGED=0
DONE=0
cleanup(){
  rc=$?
  if [ "$DONE" != 1 ]; then
    if [ "$CHANGED" = 1 ]; then
      sudo docker cp -a "$BACKUP/index.html" "$MAIN:/app/index.html" || true
      echo 'SBI_UI_COPY_ROLLBACK=ATTEMPTED'
    fi
    echo "SBI_UI_COPY_STOP_CODE=$rc"
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/original.html"
sudo cp -a "$WORK/original.html" "$BACKUP/index.html"
sudo cp "$WORK/original.html" "$WORK/clean.html"
sudo chown "$(id -u):$(id -g)" "$WORK/original.html" "$WORK/clean.html"

python3 - "$WORK/original.html" "$WORK/clean.html" <<'PY'
from pathlib import Path
import subprocess,re,sys
oldp,newp=map(Path,sys.argv[1:])
live=oldp.read_text(encoding="utf-8")
previous=subprocess.check_output(
 ["git","show","8ae270c318ccff0715c7f4c9935a2f65f7cd2e56:dashboard_source/index.html"],
 text=True)
approved=Path("dashboard_source/index.html").read_text(encoding="utf-8")
p_re=re.compile(r'<p\b([^>]*)>([\s\S]*?)</p>')
o=list(p_re.finditer(previous))
n=list(p_re.finditer(approved))
if len(o)!=len(n) or len(o)!=82: raise SystemExit("STOP_PARAGRAPH_STRUCTURE_CHANGED")
updates=[]
for x,y in zip(o,n):
    if x.group(1)!=y.group(1): raise SystemExit("STOP_PARAGRAPH_ATTRIBUTES_CHANGED")
    if x.group()!=y.group():
        # Four approved changes shorten a field label/placeholder or checkbox
        # caption. Verify control tags, names, IDs and attributes unchanged,
        # except the two approved placeholder strings.
        if re.search(r'<(?:button|input|select|textarea|form)\b',x.group(),re.I):
            if len(updates)>=82:
                raise SystemExit("STOP_COPY_REVIEW_LIMIT")
            old_tags=re.findall(r'<[A-Za-z][^>]*>',x.group())
            new_tags=re.findall(r'<[A-Za-z][^>]*>',y.group())
            def normalized(tags):
                return [re.sub(r'\splaceholder="[^"]*"', '', tag) for tag in tags]
            if normalized(old_tags)!=normalized(new_tags):
                raise SystemExit("STOP_INTERACTIVE_STRUCTURE_CHANGED")
        updates.append((x.group(),y.group()))
if len(updates)!=55: raise SystemExit("STOP_APPROVED_COPY_CHANGE_COUNT")
extra=[
("Exact invoice-number selection. The preview below shows sheet allocation only, not database matches.","Preview worksheet order only; no database lookup."),
]

def apply(s,base_mode=False):
    for old,new in updates+extra:
        if s.count(old)==1: s=s.replace(old,new,1)
        elif not base_mode and s.count(new)==1: pass
        else: raise SystemExit("STOP_LIVE_COPY_DRIFT")
    return s
if apply(previous,True)!=approved:
    raise SystemExit("STOP_COPY_ONLY_DIFF_NOT_CERTIFIED")
result=apply(live)
# Reuse source structure and keep security-sensitive IDs unchanged.
for key in ('id="dil-tower"','id="dil-module-preview"','id="dil-reports"',
            'id="dil-imports"','id="b12-export-tab"','id="b12-invoice-tab"',
            'id="b12-credit-tab"','id="bulk-report-form"','id="b12-export-both"',
            'const APPLY_RELEASED = false;','id="sbi-startup-cover"'):
    if result.count(key)!=live.count(key):
        raise SystemExit("STOP_CRITICAL_UI_MARKER_CHANGED")
for tag in ('script','style','form','button','input','textarea','select'):
    rex=re.compile(r'<'+tag+r'\b',re.I)
    if len(rex.findall(live))!=len(rex.findall(result)):
        raise SystemExit("STOP_DOM_CONTROL_COUNT_CHANGED")
newp.write_text(result,encoding="utf-8")
print("SBI_COPY_ONLY_DIFF=PASS")
print("SBI_COMPACT_PARAGRAPHS=55")
print("SBI_COMPACT_LABELS=5")
print("SBI_REPORTS_DATABASE_UPDATE=PRESERVED")
print("SBI_MODULE_AND_SUBTAB_CONTROLS=PRESERVED")
print("SBI_FINANCIAL_LOCKS=PRESERVED")
PY
sudo chown --reference="$BACKUP/index.html" "$WORK/clean.html"
sudo chmod --reference="$BACKUP/index.html" "$WORK/clean.html"
sudo chmod a+r "$WORK/clean.html"
CHANGED=1
sudo docker cp -a "$WORK/clean.html" "$MAIN:/app/index.html"
sudo docker cp "$MAIN:/app/index.html" "$WORK/deployed.html"
sudo chown "$(id -u):$(id -g)" "$WORK/deployed.html"
test "$(sha256sum "$WORK/deployed.html" | awk '{print $1}')" = \
  "$(sudo sha256sum "$WORK/clean.html" | awk '{print $1}')" || {
    echo 'STOP_DEPLOYED_COPY_HASH_MISMATCH'; exit 1;
  }
echo 'SBI_COPY_HTML_HASH_PARITY=PASS'
sudo docker exec "$MAIN" python -B -c \
 'from pathlib import Path; s=Path("/app/index.html").read_text(); assert "const APPLY_RELEASED = false;" in s and "SBI" in s and "id=\"b12-export-tab\"" in s' || {
 echo 'STOP_APP_HTML_READ_FAILED'; exit 1; }
for path in /login /; do
  code="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
    -sS --max-time 12 -o /dev/null -w '%{http_code}' \
    "https://$HOST$path" 2>/dev/null || true)"
  case "$code" in 200|302|303|401) ;; *)
    echo 'STOP_PUBLIC_PAGE_NOT_HEALTHY'; exit 1 ;;
  esac
done
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' \
  "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_REPORT_ACCESS_GUARD=PASS' ;;
  *) echo 'STOP_REPORT_ACCESS_GUARD'; exit 1 ;;
esac
DONE=1
echo 'SBI_WORKSPACE_COMPACT_TEXT=DEPLOYED'
echo 'SBI_LOGIN=UNCHANGED'
echo 'SBI_CADDY=UNCHANGED'
echo 'SBI_FINANCIAL_APPLY=LOCKED'
echo 'SBI_DATABASE_WRITES=NONE'

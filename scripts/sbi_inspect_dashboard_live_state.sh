#!/usr/bin/env bash
# Read-only live SBI UI state. Output: only allowlisted status codes.
# Never touches backend data, credentials, Caddy, or container state.
set -Eeuo pipefail
MAIN_CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
echo '=== SBI DASHBOARD REMOVAL LIVE INSPECTION ==='
test "$(sudo docker inspect "$MAIN_CADDY" --format '{{.State.Running}}')" = true || {
  echo 'SBI_GATEWAY_INSPECTION=NOT_RUNNING'; exit 1;
}
names="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')"
if [ "$count" != 1 ]; then
  echo 'SBI_REPORT_CONTAINER_UNIQUE=NO'
  exit 1
fi
main="$names"
if ! sudo docker exec "$MAIN_CADDY" grep -Fq "$main:8080" /etc/caddy/Caddyfile; then
  echo 'SBI_MAIN_ROUTE_CONFIRMED=NO'
  exit 1
fi
echo 'SBI_REPORT_CONTAINER_UNIQUE=YES'
echo 'SBI_MAIN_ROUTE_CONFIRMED=YES'

# Docker exec uses the application's non-root UID, which may not be allowed to
# open index.html. Copy HTML to a protected temporary location on the AWS host
# without changing the running container, then inspect it as the local user.
work="$(mktemp -d /tmp/sbi-dashboard-inspection.XXXXXXXX)"
chmod 0700 "$work"
trap 'rm -rf "$work"' EXIT
if ! sudo docker cp "$main:/app/index.html" "$work/live-index.html" >/dev/null 2>&1; then
  echo 'SBI_LIVE_HTML_COPY=FAILED'; exit 1
fi
sudo chown "$(id -u):$(id -g)" "$work/live-index.html"
chmod 0600 "$work/live-index.html"
echo 'SBI_LIVE_HTML_COPY=PASS'
python3 - "$work/live-index.html" <<'PY'
from pathlib import Path
import sys
text=Path(sys.argv[1]).read_text(encoding="utf-8")
checks={
    "SBI_DASHBOARD_PANEL_PRESENT":'id="dil-home"' in text,
    "SBI_DASHBOARD_TAB_PRESENT":'id="dil-home-button"' in text,
    "SBI_CONTROL_TOWER_TAB_PRESENT":'id="dil-tower-button"' in text,
    "SBI_CONTROL_TOWER_DEFAULT":(
        '<main id="dil-tower">' in text and
        'button.click(); // default to Control Tower' in text
    ),
    "SBI_REPORT_SELECTED_FORM_PRESENT":'id="bulk-selected-form"' in text,
    "SBI_REPORT_COMBINED_FORM_PRESENT":'id="bulk-report-form"' in text,
    "SBI_DATABASE_UPDATE_PRESENT":'id="dil-imports"' in text,
    "SBI_FINANCIAL_APPLY_LOCK_PRESENT":'const APPLY_RELEASED = false;' in text,
}
for name,value in checks.items():
    print(name+"="+("YES" if value else "NO"))
if checks["SBI_DASHBOARD_PANEL_PRESENT"] or checks["SBI_DASHBOARD_TAB_PRESENT"]:
    print("SBI_DASHBOARD_REMOVAL_STATUS=NOT_APPLIED")
elif all(checks[k] for k in (
    "SBI_CONTROL_TOWER_TAB_PRESENT","SBI_CONTROL_TOWER_DEFAULT",
    "SBI_REPORT_SELECTED_FORM_PRESENT","SBI_REPORT_COMBINED_FORM_PRESENT",
    "SBI_DATABASE_UPDATE_PRESENT","SBI_FINANCIAL_APPLY_LOCK_PRESENT"
)):
    print("SBI_DASHBOARD_REMOVAL_STATUS=APPLIED_VERIFIED_IN_CONTAINER")
else:
    print("SBI_DASHBOARD_REMOVAL_STATUS=PARTIAL_REVIEW_REQUIRED")
PY
# An external smoke check without an authenticated browser or data access.
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
    --silent --show-error --max-time 10 -o /dev/null -w '%{http_code}' \
    "https://$HOST/login" 2>/dev/null || true)"
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
    --silent --show-error --max-time 10 -o /dev/null -w '%{http_code}' \
    "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$login" in
  200) echo 'SBI_PUBLIC_LOGIN=PASS' ;;
  *) echo 'SBI_PUBLIC_LOGIN=REVIEW' ;;
esac
case "$anon" in
  401|403) echo 'SBI_ANON_REPORT_GUARD=PASS' ;;
  *) echo 'SBI_ANON_REPORT_GUARD=REVIEW' ;;
esac
echo 'SBI_LIVE_UI_READONLY_INSPECTION=COMPLETE'
echo 'SBI_LIVE_UI_CHANGED=NO'
echo 'SBI_DATABASE_WRITES=NONE'

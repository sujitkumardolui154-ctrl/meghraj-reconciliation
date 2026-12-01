#!/usr/bin/env bash
# AWB live activation gate: strictly read-only. Never handles API UID/password/token.
set -Eeuo pipefail
umask 077
cd /home/ubuntu/sbi-bulk-report-integration/repo
echo '=== SBI AWB LIVE PREFLIGHT ==='
test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_SOURCE_BRANCH=BLOCKED'; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_UNCOMMITTED_SOURCE=BLOCKED'; exit 1; }
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_NOT_UNIQUE=BLOCKED'; exit 1; }
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_MAIN_NOT_RUNNING=BLOCKED'; exit 1; }
sudo docker exec aws_lightsail-caddy-1 grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_APPROVED_GATEWAY_MISMATCH=BLOCKED'; exit 1; }
echo 'SBI_AWB_RUNNING_WORKSPACE=PASS'
python3 - <<'PY'
import ast
from pathlib import Path
paths = [
    Path("dashboard_source/awb_tracking_readonly.py"),
    Path("deployment/reporting_staging/app.py"),
    Path("tests/test_awb_tracking_readonly.py"),
]
try:
    for p in paths:
        ast.parse(p.read_text(encoding="utf-8"),filename=str(p))
except (SyntaxError, OSError, UnicodeError):
    print("SBI_AWB_SOURCE_SYNTAX=BLOCKED")
    raise SystemExit(1)
backend=paths[0].read_text(encoding="utf-8")
canary=paths[1].read_text(encoding="utf-8")
assert 'os.getenv("SBI_AWB_TRACKING_ENABLED", "0") == "1"' in backend
assert 'claims.get("awb_tracking_viewer") is True' in canary
assert "verify_session_cookie" in canary
assert "check_revoked=True" in canary
assert "csrf_valid()" in backend
assert "https://crm.markerp.in" in backend
print("SBI_AWB_SOURCE_SYNTAX=PASS")
print("SBI_AWB_SOURCE_CLAIM_GATE=PASS")
print("SBI_AWB_SOURCE_CSRF_GATE=PASS")
print("SBI_AWB_SOURCE_DEFAULT_OFF=PASS")
PY
# No UID/password/token is supplied, read or logged. TLS trust check only.
python3 - <<'PY'
import socket,ssl
try:
    context=ssl.create_default_context()
    with socket.create_connection(("crm.markerp.in",443),timeout=6) as conn:
        with context.wrap_socket(conn,server_hostname="crm.markerp.in") as tls:
            tls.settimeout(6)
            if tls.version() not in ("TLSv1.2","TLSv1.3"):
                raise ssl.SSLError("TLS too old")
    print("SBI_AWB_PROVIDER_TLS=PASS")
except (OSError,ssl.SSLError):
    print("SBI_AWB_PROVIDER_TLS=BLOCKED")
PY
sudo docker exec -i "$MAIN" python -B - <<'PY'
from pathlib import Path
import os
files=[Path("/run/secrets/marker_awb_uid"),Path("/run/secrets/marker_awb_password")]
print("SBI_AWB_PRIVATE_KEY_FILES="+("PRESENT" if all(p.is_file() for p in files) else "ABSENT"))
print("SBI_AWB_RUNTIME_FEATURE_FLAG="+("ENABLED" if os.environ.get("SBI_AWB_TRACKING_ENABLED")=="1" else "OFF"))
print("SBI_AWB_RUNTIME_SOURCE="+("PRESENT" if Path("/app/awb_tracking_readonly.py").is_file() else "ABSENT"))
try:
    from app import app
    routes={r.rule:r.methods for r in app.url_map.iter_rules()}
    required={
        "/api/awb/status":"GET",
        "/api/awb/track":"POST",
        "/api/awb/proof":"POST",
    }
    ok=all(method in routes.get(path,set()) for path,method in required.items())
    print("SBI_AWB_RUNTIME_ROUTES="+("REGISTERED" if ok else "NOT_REGISTERED"))
except Exception:
    print("SBI_AWB_RUNTIME_ROUTES=NOT_VERIFIED")
PY
# Do not read old credential values (visible in the supplied screenshot).
echo 'SBI_AWB_PORTAL_ROTATION=NOT_VERIFIED'
echo 'SBI_AWB_OWNER_CLAIM_APPROVAL=PENDING'
echo 'SBI_AWB_HTTPS_E2E=NOT_TESTED'
echo 'SBI_AWB_LIVE_ACTIVATION=BLOCKED'
echo 'SBI_AWB_PREFLIGHT=COMPLETE'
echo 'SBI_AWB_DEPLOYMENT_CHANGES=NONE'
echo 'SBI_AWB_PROVIDER_LOGIN_ATTEMPTS=NONE'
echo 'SBI_AWB_DATABASE_WRITES=NONE'
echo 'FINANCIAL_APPLY=LOCKED'

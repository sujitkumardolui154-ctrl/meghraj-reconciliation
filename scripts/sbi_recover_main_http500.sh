#!/usr/bin/env bash
# Recover HTTP 500 after UI-only HTML replacement. No app code or gateway edits.
set -Eeuo pipefail
umask 077
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
names="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_REPORT_CONTAINER_NOT_UNIQUE'; exit 1; }
MAIN="$names"
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_UPSTREAM_MISMATCH'; exit 1; }
echo 'MAIN_REPORT_CONTAINER_VERIFIED=PASS'
WORK="$(mktemp -d /tmp/sbi-http500-fix.XXXXXXXX)"
chmod 0700 "$WORK"
trap 'rm -rf "$WORK"' EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/index-before.html"
sudo cp -a "$WORK/index-before.html" "$WORK/index-fix.html"
# Only change read permission; preserve owner/group, content and current UI.
sudo chmod a+r "$WORK/index-fix.html"
sudo docker cp -a "$WORK/index-fix.html" "$MAIN:/app/index.html"
echo 'MAIN_HTML_READ_PERMISSIONS_REPAIRED=PASS'
expected="$(sudo sha256sum "$WORK/index-before.html" | awk '{print $1}')"
# Read back as a file rather than hashing the Docker TAR stream.
sudo docker cp "$MAIN:/app/index.html" "$WORK/index-after.html"
got="$(sudo sha256sum "$WORK/index-after.html" | awk '{print $1}')"
test "$expected" = "$got" || {
  echo 'STOP_LIVE_HTML_CONTENT_CHANGED'; exit 1; }
echo 'MAIN_HTML_CONTENT_UNCHANGED=PASS'
if sudo docker exec -w /app "$MAIN" python -B -c 'from pathlib import Path; p=Path("/app/index.html"); assert p.read_bytes().startswith(b"<!DOCTYPE html>")' >/dev/null 2>&1; then
  echo 'MAIN_SERVICE_HTML_READ=PASS'
else
  echo 'STOP_MAIN_SERVICE_HTML_READ_FAILED'
  exit 1
fi
code="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/" 2>/dev/null || true)"
if [ "$code" = 200 ] || [ "$code" = 302 ] || [ "$code" = 303 ] || [ "$code" = 401 ]; then
  echo 'MAIN_PUBLIC_HOME_HTTP=PASS'
else
  echo "MAIN_PUBLIC_HOME_HTTP=$code"
  echo 'STOP_HTTP500_NOT_RESOLVED'
  exit 1
fi
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" \
  -sS --max-time 12 -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in
  401|403) echo 'MAIN_ANON_REPORT_GUARD=PASS' ;;
  *) echo 'STOP_MAIN_ANON_REPORT_GUARD_FAILED'; exit 1 ;;
esac
echo 'SBI_MAIN_HTTP500_RECOVERY=PASS'
echo 'FINANCIAL_APPLY=LOCKED'
echo 'DATABASE_WRITES=NONE'

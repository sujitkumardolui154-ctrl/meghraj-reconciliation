#!/usr/bin/env bash
# Reversible image-only blue/green release: main report gateway, not PR129.
set -Eeuo pipefail
umask 077
BASE=/home/ubuntu/sbi-bulk-report-integration
CADDY=aws_lightsail-caddy-1
HOST=sbi-preview.13-232-241-221.sslip.io
NET=sbi_pr129_preview_net
IMAGE=sbi-reporting-main:without-dashboard-f7ece2465bad
NEW=sbi-report-dashboardless-f7ece2465bad
WORK="$(mktemp -d "$BASE/dashboardless-release.XXXXXXXX")"
BACKUP="$BASE/dashboardless-backup-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 0700 "$BACKUP"
CHANGED=0
DONE=0
CADDY_SOURCE=""
cleanup() {
  rc=$?
  if [ "$DONE" != 1 ]; then
    if [ "$CHANGED" = 1 ]; then
      echo 'SBI_RELEASE_ROLLBACK=START'
      sudo cp "$BACKUP/Caddyfile" "$CADDY_SOURCE" || true
      sudo docker exec "$CADDY" caddy reload --config /etc/caddy/Caddyfile >/dev/null 2>&1 || true
      echo 'SBI_RELEASE_ROLLBACK=ATTEMPTED'
    fi
    sudo docker rm -f "$NEW" >/dev/null 2>&1 || true
    echo "SBI_RELEASE_STOPPED_EXIT=$rc"
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT

echo '=== SBI IMMUTABLE DASHBOARDLESS CUTOVER ==='
old="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$old" | sed '/^$/d' | wc -l | tr -d ' ')"
test "$count" = 1 || { echo 'STOP_OLD_MAIN_NOT_UNIQUE'; exit 1; }
for item in "$old" "$CADDY"; do
  test "$(sudo docker inspect "$item" --format '{{.State.Running}}')" = true || {
    echo 'STOP_ORIGINAL_SERVICE_NOT_RUNNING'; exit 1;
  }
  sudo docker inspect "$item" --format '{{range $n,$v := .NetworkSettings.Networks}}{{println $n}}{{end}}' |
    grep -Fxq "$NET" || { echo 'STOP_SHARED_NETWORK_MISSING'; exit 1; }
done
test "$(sudo docker image inspect "$IMAGE" --format '{{index .Config.Labels "io.sbi.release.change"}}')" = remove-dashboard-only || {
  echo 'STOP_IMAGE_PROVENANCE_MISSING'; exit 1;
}
if sudo docker inspect "$NEW" >/dev/null 2>&1; then
  echo 'STOP_CANDIDATE_ALREADY_EXISTS'; exit 1
fi

CADDY_SOURCE="$(sudo docker inspect "$CADDY" --format '{{range .Mounts}}{{if eq .Destination "/etc/caddy/Caddyfile"}}{{.Source}}{{end}}{{end}}')"
if [ -z "$CADDY_SOURCE" ]; then
  src_dir="$(sudo docker inspect "$CADDY" --format '{{range .Mounts}}{{if eq .Destination "/etc/caddy"}}{{.Source}}{{end}}{{end}}')"
  test -n "$src_dir" && CADDY_SOURCE="$src_dir/Caddyfile"
fi
test -f "$CADDY_SOURCE" || { echo 'STOP_CADDY_SOURCE_NOT_FOUND'; exit 1; }
sudo cp "$CADDY_SOURCE" "$BACKUP/Caddyfile"
sudo cp "$BACKUP/Caddyfile" "$WORK/next.Caddyfile"
sudo chown "$(id -u):$(id -g)" "$WORK/next.Caddyfile"
python3 - "$WORK/next.Caddyfile" "$old" "$NEW" <<'PY'
from pathlib import Path
import sys
p,old,new=sys.argv[1:]
p=Path(p)
s=p.read_text()
if s.count(old+":8080")!=3:
    raise SystemExit("STOP_MAIN_PROXY_COUNT_UNEXPECTED")
if new+":8080" in s:
    raise SystemExit("STOP_ALREADY_PROMOTED")
if "sbi-bulk-report-pr129-https-preview:8080" not in s:
    raise SystemExit("STOP_PR129_ROUTE_MISSING")
p.write_text(s.replace(old+":8080",new+":8080"))
print("SBI_MAIN_ROUTING_PATCH=PASS")
PY

# All environment values remain on the authorized AWS server.
sudo docker inspect "$old" --format '{{range .Config.Env}}{{println .}}{{end}}' > "$WORK/private.env"
chmod 0600 "$WORK/private.env"
mount_count="$(sudo docker inspect "$old" --format '{{len .Mounts}}')"
mount_opts=()
if [ "$mount_count" -gt 0 ]; then
  while IFS='|' read -r kind dest; do
    case "$kind" in bind|volume) ;; *) echo 'STOP_MOUNT_TYPE'; exit 1 ;; esac
    case "$dest" in
      /app|/app/*|/tmp|/tmp/*|/run/docker.sock|/var/run/docker.sock|/var/lib/postgresql|/var/lib/postgresql/*)
        echo 'STOP_UNSAFE_MOUNT'; exit 1 ;;
    esac
  done < <(sudo docker inspect "$old" --format '{{range .Mounts}}{{printf "%s|%s\n" .Type .Destination}}{{end}}')
  mount_opts=(--volumes-from "$old:ro")
fi
sudo docker run -d --name "$NEW" --restart unless-stopped --network "$NET" \
  --cap-drop ALL --security-opt no-new-privileges \
  ${mount_opts[@]} --env-file "$WORK/private.env" "$IMAGE" >/dev/null
echo 'SBI_NEW_CONTAINER=STARTED'
test "$(sudo docker inspect "$NEW" --format '{{len .Mounts}}')" = "$mount_count" || {
  echo 'STOP_MOUNTS_COUNT_MISMATCH'; exit 1;
}
if sudo docker inspect "$NEW" --format '{{range .Mounts}}{{printf "%s|%t\n" .Destination .RW}}{{end}}' |
  grep -q '|true$'; then
  echo 'STOP_CANDIDATE_WRITABLE_MOUNT'; exit 1
fi
a="$(sudo docker inspect "$old" --format '{{range .Mounts}}{{println .Destination}}{{end}}' | sort)"
b="$(sudo docker inspect "$NEW" --format '{{range .Mounts}}{{println .Destination}}{{end}}' | sort)"
test "$a" = "$b" || { echo 'STOP_MOUNT_DESTINATIONS_MISMATCH'; exit 1; }
echo 'SBI_CANDIDATE_MOUNTS_READ_ONLY=PASS'

# Source permissions checked using the candidate's actual runtime identity.
sudo docker exec -i "$NEW" python -B - <<'PY'
from pathlib import Path
from app import app
s=Path("/app/index.html").read_text(encoding="utf-8")
assert "dil-home" not in s
assert 'button.click(); // default to Control Tower' in s
assert 'id="bulk-selected-form"' in s
assert 'id="bulk-report-form"' in s
assert 'id="dil-imports"' in s
assert 'const APPLY_RELEASED = false;' in s
routes={str(x):set(x.methods) for x in app.url_map.iter_rules()}
assert "POST" in routes.get("/api/bulk-report/select-invoices-excel",set())
print("SBI_NEW_UI_AND_REPORT_ROUTES=PASS")
PY
for i in 1 2 3 4 5 6 7 8 9 10; do
  http="$(sudo docker exec "$NEW" python -B -c 'import requests; print(requests.get("http://127.0.0.1:8080/login",timeout=5).status_code)' 2>/dev/null || true)"
  test "$http" = 200 && break
  sleep 2
done
test "$http" = 200 || { echo 'STOP_NEW_LOGIN_NOT_READY'; exit 1; }
echo 'SBI_NEW_LOGIN=PASS'
candidate_anon="$(sudo docker exec "$NEW" python -B -c 'import requests; print(requests.get("http://127.0.0.1:8080/api/bulk-report/status",timeout=8,allow_redirects=False).status_code)' 2>/dev/null || true)"
case "$candidate_anon" in
  401|403) echo 'SBI_NEW_ANONYMOUS_GUARD=PASS' ;;
  *) echo 'STOP_CANDIDATE_REPORT_ACCESS_GUARD'; exit 1 ;;
esac

sudo docker cp "$WORK/next.Caddyfile" "$CADDY:/tmp/sbi-no-dashboard.Caddyfile"
sudo docker exec "$CADDY" caddy validate --config /tmp/sbi-no-dashboard.Caddyfile >/dev/null 2>&1 || {
  echo 'STOP_NEW_GATEWAY_INVALID'; exit 1;
}
echo 'SBI_CADDY_DRY_RUN=PASS'
before="$(sudo sha256sum "$BACKUP/Caddyfile" | awk '{print $1}')"
now="$(sudo sha256sum "$CADDY_SOURCE" | awk '{print $1}')"
test "$before" = "$now" || { echo 'STOP_CADDY_CHANGED_CONCURRENTLY'; exit 1; }
CHANGED=1
sudo cp "$WORK/next.Caddyfile" "$CADDY_SOURCE"
sudo docker exec "$CADDY" caddy reload --config /etc/caddy/Caddyfile >/dev/null 2>&1
home="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" -sS --max-time 12 \
  -o /dev/null -w '%{http_code}' "https://$HOST/" 2>/dev/null || true)"
case "$home" in 200|302|303|401) echo 'SBI_PUBLIC_HOME=PASS' ;;
  *) echo 'STOP_PUBLIC_HOME_INVALID'; exit 1 ;;
esac
login="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" -sS --max-time 12 \
  -o /dev/null -w '%{http_code}' "https://$HOST/login" 2>/dev/null || true)"
test "$login" = 200 || { echo 'STOP_PUBLIC_LOGIN_INVALID'; exit 1; }
anon="$(curl --noproxy '*' --resolve "$HOST:443:127.0.0.1" -sS --max-time 12 \
  -o /dev/null -w '%{http_code}' "https://$HOST/api/bulk-report/status" 2>/dev/null || true)"
case "$anon" in 401|403) echo 'SBI_REPORT_ACCESS_GUARD=PASS' ;;
  *) echo 'STOP_REPORT_ACCESS_GUARD'; exit 1 ;;
esac
DONE=1
echo 'SBI_DASHBOARDLESS_IMAGE_LIVE=PASS'
echo 'SBI_OLD_MAIN_CONTAINER=UNCHANGED'
echo 'SBI_PR129_PREVIEW=UNCHANGED'
echo 'SBI_CONTROL_TOWER_DEFAULT=PASS'
echo 'SBI_FINANCIAL_APPLY=LOCKED'
echo 'SBI_FINANCIAL_DATABASE_WRITES=NONE'

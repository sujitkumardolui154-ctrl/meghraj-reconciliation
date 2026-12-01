#!/usr/bin/env bash
# Stage 2: package the VERIFIED live no-Dashboard HTML in an immutable image.
# Build only: no restarts or changes to Caddy, IAM, database or finance.
set -Eeuo pipefail
umask 077
REPO=/home/ubuntu/sbi-bulk-report-integration/repo
BASE=/home/ubuntu/sbi-bulk-report-integration
CADDY=aws_lightsail-caddy-1
BRANCH=ui/remove-dashboard-tab-20261201
cd "$REPO"

echo '=== SBI REMOVE DASHBOARD — IMMUTABLE IMAGE PACKAGING ==='
test "$(git branch --show-current)" = "$BRANCH" || {
  echo 'STOP_WRONG_RELEASE_BRANCH'; exit 1;
}
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_TRACKED_WORKTREE_NOT_CLEAN'; exit 1;
}
python3 scripts/sbi_remove_dashboard_tab.py --verify dashboard_source/index.html
test "$(sudo docker inspect "$CADDY" --format '{{.State.Running}}')" = true || {
  echo 'STOP_CADDY_NOT_RUNNING'; exit 1;
}
candidates="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
count="$(printf '%s\n' "$candidates" | sed '/^$/d' | wc -l | tr -d ' ')"
test "$count" = 1 || { echo "STOP_LIVE_REPORT_CONTAINER_COUNT=$count"; exit 1; }
MAIN="$candidates"
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_CADDY_MAIN_UPSTREAM_CHANGED'; exit 1;
}
test "$(sudo docker inspect "$MAIN" --format '{{.State.Running}}')" = true || {
  echo 'STOP_LIVE_REPORT_CONTAINER_NOT_RUNNING'; exit 1;
}
sudo docker exec "$MAIN" test -f /app/index.html || {
  echo 'STOP_LIVE_INDEX_NOT_FOUND'; exit 1;
}

WORKROOT="$BASE/ui-image-builds"
mkdir -p "$WORKROOT"
chmod 0700 "$WORKROOT"
WORK="$(mktemp -d "$WORKROOT/dashboardless.XXXXXXXX")"
trap 'rm -rf "$WORK"' EXIT
sudo docker cp -a "$MAIN:/app/index.html" "$WORK/index-preserved.html"
file_owner="$(sudo stat -c '%u' "$WORK/index-preserved.html")"
file_group="$(sudo stat -c '%g' "$WORK/index-preserved.html")"
file_mode="$(sudo stat -c '%a' "$WORK/index-preserved.html")"
sudo cp "$WORK/index-preserved.html" "$WORK/index.html"
sudo chown "$(id -u):$(id -g)" "$WORK/index.html"
python3 scripts/sbi_remove_dashboard_tab.py --verify "$WORK/index.html"
echo 'LIVE_DASHBOARD_REMOVAL_VERIFIED=PASS'

# Building from the base image would discard any other live hotpatched code.
# Stop if any app source other than index.html has changed in the writable layer.
if sudo docker diff "$MAIN" |
  grep -E '^[ACD] /app/.*\.(py|js|json|html|css)$' |
  grep -vE '^[AC] /app/index\.html$' >/dev/null; then
  echo 'STOP_OTHER_LIVE_APP_CODE_DRIFT_DETECTED'; exit 1;
fi
if sudo docker inspect "$MAIN" --format '{{range .Mounts}}{{println .Destination}}{{end}}' |
  grep -Eq '^(/app|/app/index\.html)$'; then
  echo 'STOP_LIVE_HTML_IS_MOUNTED'; exit 1;
fi
echo 'OTHER_LIVE_APP_CODE_DRIFT=NONE'

base_image="$(sudo docker inspect "$MAIN" --format '{{.Image}}')"
base_image_ref="$(sudo docker inspect "$MAIN" --format '{{.Config.Image}}')"
# The tag/reference must still identify the exact image currently running.
test "$(sudo docker image inspect "$base_image_ref" --format '{{.Id}}')" = "$base_image" || {
  echo 'STOP_BASE_IMAGE_REFERENCE_DRIFT'; exit 1;
}
runtime_user="$(sudo docker inspect "$MAIN" --format '{{.Config.User}}')"
if [ -z "$runtime_user" ]; then runtime_user=root; fi
revision="$(git rev-parse --short=12 HEAD)"
image="sbi-reporting-main:without-dashboard-$revision"
if sudo docker image inspect "$image" >/dev/null 2>&1; then
  echo 'STOP_IMAGE_TAG_ALREADY_EXISTS_REVIEW_BEFORE_REBUILD'; exit 1;
fi
cat > "$WORK/Dockerfile" <<'DOCKER'
ARG BASE_IMAGE
FROM ${BASE_IMAGE}
ARG OWNER_UID
ARG OWNER_GID
ARG OWNER_MODE
ARG APP_USER
USER root
COPY --chown=${OWNER_UID}:${OWNER_GID} index.html /app/index.html
RUN chmod ${OWNER_MODE} /app/index.html
USER ${APP_USER}
LABEL io.sbi.release.change="remove-dashboard-only"
DOCKER

sudo docker build --pull=false \
  --build-arg "BASE_IMAGE=$base_image_ref" \
  --build-arg "OWNER_UID=$file_owner" \
  --build-arg "OWNER_GID=$file_group" \
  --build-arg "OWNER_MODE=$file_mode" \
  --build-arg "APP_USER=$runtime_user" \
  -t "$image" "$WORK" >/dev/null

expected="$(sha256sum "$WORK/index.html" | awk '{print $1}')"
image_digest="$(sudo docker run --rm --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges \
  --entrypoint python "$image" -B -c \
  'from pathlib import Path; import hashlib; p=Path("/app/index.html"); print(hashlib.sha256(p.read_bytes()).hexdigest())')"
test "$expected" = "$image_digest" || {
  echo 'STOP_BUILT_IMAGE_HTML_HASH_MISMATCH'; exit 1;
}
base_cmd="$(sudo docker image inspect "$base_image" --format '{{json .Config.Cmd}}')"
new_cmd="$(sudo docker image inspect "$image" --format '{{json .Config.Cmd}}')"
base_entrypoint="$(sudo docker image inspect "$base_image" --format '{{json .Config.Entrypoint}}')"
new_entrypoint="$(sudo docker image inspect "$image" --format '{{json .Config.Entrypoint}}')"
test "$base_cmd" = "$new_cmd" && test "$base_entrypoint" = "$new_entrypoint" || {
  echo 'STOP_ENTRYPOINT_OR_CMD_CHANGED'; exit 1;
}
new_user="$(sudo docker image inspect "$image" --format '{{.Config.User}}')"
test "$new_user" = "$runtime_user" || {
  echo 'STOP_IMAGE_USER_CHANGED'; exit 1;
}

echo 'IMMUTABLE_DASHBOARDLESS_IMAGE=BUILT'
echo "IMAGE=$image"
echo 'IMAGE_HTML_HASH_PARITY=PASS'
echo 'IMAGE_STARTUP_COMMANDS_PRESERVED=PASS'
echo 'IMAGE_USER_PRESERVED=PASS'
echo "ORIGINAL_IMAGE=$base_image"
echo 'CURRENT_LIVE_APP=UNCHANGED'
echo 'PUBLIC_CADDY=UNCHANGED'
echo 'CONTAINER_RESTARTS=NONE'
echo 'FINANCIAL_APPLY=LOCKED'
echo 'FINANCIAL_DATABASE_WRITES=NONE'
echo 'NEXT_GATE=APPROVED_IMMUTABLE_IMAGE_BLUE_GREEN_RELEASE'

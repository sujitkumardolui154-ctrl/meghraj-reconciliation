#!/usr/bin/env bash
# B12.6.1A: AWS runtime and historical QA reuse inventory.
# READ ONLY. Does not deploy/build/pull, switch Docker contexts, read secrets,
# modify Caddy, restart containers, run financial operations, or change Git.
set -u

REPO="$HOME/sbi-aws-app"
REPORTS="sbi-reports-main-6d320a1d0368"
CADDY="aws_lightsail-caddy-1"
BASE="sbi-private-qa:u5j28c-b11-5-candidate"
SITE="https://sbi-preview.13-232-241-221.sslip.io/login"

echo "=== B12.6.1A READONLY AWS INVENTORY ==="
echo "HOST=$(hostname)"
echo "USER=$(id -un)"
echo "EXPECTED_REPORTS=$REPORTS"
echo "EXPECTED_CADDY=$CADDY"
echo "EXPECTED_QA_BASE=$BASE"

echo "=== SOURCE IDENTITY (NO SECRETS) ==="
if [ -d "$REPO/.git" ]; then
  git -C "$REPO" rev-parse HEAD 2>/dev/null | sed 's/^/GIT_REVISION=/'
  git -C "$REPO" branch --show-current 2>/dev/null | sed 's/^/GIT_BRANCH=/'
  dirty=$(git -C "$REPO" status --porcelain 2>/dev/null | wc -l)
  echo "GIT_CHANGED_PATH_COUNT=$dirty"
  # Never print diff, filenames or .env contents.
else
  echo "SOURCE_CHECKOUT=NOT_FOUND"
fi

echo "=== DOCKER ACCESS CHECK ==="
if ! command -v docker >/dev/null 2>&1; then
  echo "DOCKER_BINARY=NOT_FOUND"
  echo "STOP=CORRECT_AWS_HOST_OR_DOCKER_INSTALLATION_REQUIRED"
  exit 2
fi

# First try the user's Docker daemon. Use noninteractive sudo only as fallback.
# No Docker daemon or network configuration is changed.
DOCKER_MODE=""
if docker info --format '{{.Name}}' >/dev/null 2>&1; then
  DOCKER_MODE="user"
elif command -v sudo >/dev/null 2>&1 &&
     sudo -n docker info --format '{{.Name}}' >/dev/null 2>&1; then
  DOCKER_MODE="sudo"
fi

dock() {
  if [ "$DOCKER_MODE" = "user" ]; then
    docker "$@"
  else
    sudo -n docker "$@"
  fi
}

if [ -z "$DOCKER_MODE" ]; then
  echo "DOCKER_DAEMON_ACCESS=DENIED_OR_UNAVAILABLE"
  echo "STOP=VERIFY_HOST_DOCKER_CONTEXT_AND_PERMISSIONS"
  exit 2
fi

echo "DOCKER_ACCESS=PASS"
echo "DOCKER_ACCESS_MODE=$DOCKER_MODE"
docker context show 2>/dev/null | sed 's/^/USER_DOCKER_CONTEXT=/' || true
dock info --format 'DOCKER_DAEMON_NAME={{.Name}}' 2>/dev/null || true

echo "=== EXISTING RELEVANT CONTAINERS (NAMES ONLY) ==="
dock ps -a --format '{{.Names}} | {{.Image}} | {{.Status}}' \
  | grep -Ei 'sbi|caddy' || echo "SBI_CADDY_CONTAINERS=NONE_VISIBLE"

reports_ok=0
caddy_ok=0
base_ok=0

echo "=== REPORTS SERVICE ==="
if dock inspect "$REPORTS" \
  --format 'REPORTS_RUNNING={{.State.Running}} REPORTS_IMAGE={{.Config.Image}} REPORTS_MOUNT_COUNT={{len .Mounts}} REPORTS_RESTART={{.HostConfig.RestartPolicy.Name}}' \
  2>/dev/null; then
  reports_ok=1
else
  echo "REPORTS=NOT_FOUND_IN_SELECTED_DAEMON"
fi

echo "=== CADDY SERVICE ==="
if dock inspect "$CADDY" \
  --format 'CADDY_RUNNING={{.State.Running}} CADDY_IMAGE={{.Config.Image}}' \
  2>/dev/null; then
  caddy_ok=1
else
  echo "CADDY=NOT_FOUND_IN_SELECTED_DAEMON"
fi

echo "=== HISTORICAL QA IMAGE ==="
if dock image inspect "$BASE" --format 'QA_BASE_IMAGE_ID={{.Id}}' \
  2>/dev/null; then
  base_ok=1
else
  echo "QA_BASE_IMAGE=NOT_FOUND_IN_SELECTED_DAEMON"
fi

echo "=== ANONYMOUS HTTPS LOGIN PROBE ==="
if command -v curl >/dev/null 2>&1; then
  curl -L --max-redirs 0 --connect-timeout 5 --max-time 12 \
    --silent --output /dev/null --write-out 'LOGIN_HTTP=%{http_code}\n' \
    "$SITE" || echo "LOGIN_HTTPS_PROBE=UNAVAILABLE"
else
  echo "CURL=NOT_FOUND"
fi

echo "=== B12.6.1A DECISION ==="
if [ "$reports_ok" -eq 1 ] && [ "$caddy_ok" -eq 1 ] &&
   [ "$base_ok" -eq 1 ]; then
  echo "RUNTIME_INVENTORY=FOUND"
  echo "NEXT=PIN_IMAGE_DIGEST_COMPARE_MOUNTS_AND_REUSE_QA"
else
  echo "RUNTIME_INVENTORY=INCOMPLETE"
  echo "QA_REUSE_APPROVAL=NOT_VERIFIED"
  echo "STOP=FIND_CORRECT_AWS_HOST_DOCKER_CONTEXT_OR_RECOVER_IMAGE_PROVENANCE"
fi
echo "DEPLOYMENT_EXECUTED_BY_SCRIPT=NO"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "DATABASE_WRITE_ACTION=NONE"
echo "PRODUCTION_RELEASE_ACTION=NONE"
if [ "$reports_ok" -eq 1 ] && [ "$caddy_ok" -eq 1 ] &&
   [ "$base_ok" -eq 1 ]; then
  exit 0
fi
exit 2

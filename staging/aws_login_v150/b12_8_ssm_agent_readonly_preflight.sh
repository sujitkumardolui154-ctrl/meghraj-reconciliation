#!/usr/bin/env bash
# B12.8 — read-only preflight on the existing AWS Lightsail Ubuntu host.
# This script DOES NOT install, register, stop, start or configure SSM Agent.
# It DOES NOT touch Docker, Caddy, PostgreSQL, Git or financial records.
set -uo pipefail

echo "=== B12.8 AWS LIGHTSAIL SSM AGENT PREFLIGHT ==="
echo "HOST=$(hostname 2>/dev/null || echo UNKNOWN)"
echo "EXPECTED_REGION=ap-south-1"
echo "EXPECTED_LIGHTSAIL_NAME=sbi-reconciliation-stage"

if [ -r /etc/os-release ]; then
  (
    . /etc/os-release
    echo "HOST_OS_ID=$ID"
    echo "HOST_OS_VERSION_ID=$VERSION_ID"
  )
else
  echo "HOST_OS=NOT_VERIFIED"
fi

echo "HOST_ARCH=$(uname -m 2>/dev/null || echo UNKNOWN)"

if command -v snap >/dev/null 2>&1; then
  echo "SNAP_COMMAND=FOUND"
  if snap list amazon-ssm-agent >/dev/null 2>&1; then
    echo "SSM_AGENT_SNAP=INSTALLED"
  else
    echo "SSM_AGENT_SNAP=NOT_FOUND"
  fi
else
  echo "SNAP_COMMAND=NOT_FOUND"
  echo "SSM_AGENT_SNAP=NOT_VERIFIED"
fi

if command -v dpkg >/dev/null 2>&1; then
  if dpkg -s amazon-ssm-agent 2>/dev/null | grep -Fxq 'Status: install ok installed'; then
    echo "SSM_AGENT_DEB=INSTALLED"
  else
    echo "SSM_AGENT_DEB=NOT_FOUND"
  fi
else
  echo "SSM_AGENT_DEB=NOT_VERIFIED"
fi

if command -v systemctl >/dev/null 2>&1; then
  for unit in snap.amazon-ssm-agent.amazon-ssm-agent.service amazon-ssm-agent.service; do
    case "$unit" in
      snap.amazon-ssm-agent.amazon-ssm-agent.service) label="SSM_AGENT_SNAP_SERVICE";;
      *) label="SSM_AGENT_DEB_SERVICE";;
    esac
    state=$(systemctl is-active "$unit" 2>/dev/null || true)
    case "$state" in
      active|inactive|failed|activating|deactivating) ;;
      *) state="NOT_FOUND_OR_UNAVAILABLE";;
    esac
    echo "$label=$state"
  done
else
  echo "SSM_AGENT_SERVICE=NOT_VERIFIED"
fi

# Report only whether common registration path exists; never print contents.
if [ -e /var/lib/amazon/ssm/registration ] ||
   [ -e /var/snap/amazon-ssm-agent/common/registration ]; then
  echo "SSM_REGISTRATION_FILE=PRESENT_REVIEW_ONLY"
else
  echo "SSM_REGISTRATION_FILE=NOT_FOUND_AT_COMMON_PATHS"
fi

for endpoint in ssm.ap-south-1.amazonaws.com ssmmessages.ap-south-1.amazonaws.com; do
  case "$endpoint" in
    ssm.ap-south-1.amazonaws.com) label="AWS_SSM_DNS";;
    *) label="AWS_SSMMESSAGES_DNS";;
  esac
  if command -v getent >/dev/null 2>&1 && getent ahostsv4 "$endpoint" >/dev/null 2>&1; then
    echo "$label=PASS"
  else
    echo "$label=NOT_VERIFIED"
  fi
done

if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
  echo "SUDO_NONINTERACTIVE=AVAILABLE"
else
  echo "SUDO_NONINTERACTIVE=NOT_AVAILABLE"
fi

echo "B12_8_SSM_PREFLIGHT=COLLECTED"
echo "SSM_MANAGED_NODE_REGISTRATION=NOT_PROVEN_BY_LOCAL_PREFLIGHT"
echo "IAM_ROLES_CREATED_BY_SCRIPT=NONE"
echo "ACTIVATIONS_CREATED_BY_SCRIPT=NONE"
echo "AGENT_CHANGES_BY_SCRIPT=NONE"
echo "REMOTE_COMMANDS_EXECUTED_BY_SCRIPT=NONE"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "PRODUCTION_RELEASE_ACTION=NONE"

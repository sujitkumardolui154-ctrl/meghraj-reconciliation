#!/usr/bin/env bash
# R31 Stage 1H — current AWS Docker Reports provenance, READ ONLY.
# No container exec/cp, full config/env output, credentials, requests,
# writes, Docker context switching, Caddy config edits or financial DB access.
set -euo pipefail
umask 077
python3 - <<'PY'
import json
import re
import subprocess
import sys

REPORTS = "sbi-reports-main-6d320a1d0368"
CADDY = "aws_lightsail-caddy-1"
BASE = "sbi-private-qa:u5j28c-b11-5-candidate"
HISTORICAL_IMAGE = "sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f"
HISTORICAL_SOURCE = "1d3139b32949a9bb83ee2191858a12275220ca3b"
REVISION_KEYS = {
    "org.opencontainers.image.revision", "org.label-schema.vcs-ref",
    "source_revision", "SOURCE_REVISION", "git_sha", "GIT_SHA",
    "git_commit", "GIT_COMMIT", "vcs-ref",
}
def call(command):
    try:
        return subprocess.run(command, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=12, check=False)
    except (FileNotFoundError, PermissionError, subprocess.TimeoutExpired):
        return None

def stop(label):
    print("STOP=" + label)
    print("R31_STAGE1H_EFFECTIVE_TENANT_ISOLATION=NOT_TESTED")
    print("R31_STAGE1H_FINANCIAL_APPLY=LOCKED")
    print("R31_STAGE1H_PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(2)

docker = None
for candidate in (["docker"], ["sudo", "-n", "docker"]):
    result = call(candidate + ["info", "--format", "{{.ID}}"])
    if result is not None and result.returncode == 0:
        docker = candidate
        break
if docker is None:
    stop("AUTHORIZED_DOCKER_DAEMON_UNAVAILABLE")

def inspect(kind, value):
    result = call(docker + [kind, "inspect", value])
    if result is None or result.returncode:
        return None
    try:
        objects = json.loads(result.stdout)
        return objects[0] if isinstance(objects, list) and len(objects) == 1 else None
    except (ValueError, UnicodeError):
        return None

def revisions(*label_maps):
    values = set()
    for labels in label_maps:
        if not isinstance(labels, dict):
            continue
        for key, value in labels.items():
            if key in REVISION_KEYS and isinstance(value, str):
                candidate = value.lower().strip()
                if re.fullmatch(r"[a-f0-9]{40}", candidate):
                    values.add(candidate)
    if not values:
        return "MISSING"
    if len(values) > 1:
        return "CONFLICT"
    return "HISTORICAL_MATCH" if values.pop() == HISTORICAL_SOURCE else "DIFFERENT"

def networks(container):
    details = container.get("NetworkSettings") or {}
    paths = details.get("Networks") or {}
    return set(paths) if isinstance(paths, dict) else set()

reports = inspect("container", REPORTS)
if reports is None:
    stop("EXPECTED_REPORTS_CONTAINER_NOT_IN_SELECTED_DAEMON")
proxy = inspect("container", CADDY)
if proxy is None:
    stop("EXPECTED_CADDY_CONTAINER_NOT_IN_SELECTED_DAEMON")
running = bool((reports.get("State") or {}).get("Running"))
proxy_running = bool((proxy.get("State") or {}).get("Running"))
image_id = reports.get("Image")
image = inspect("image", image_id) if isinstance(image_id, str) and image_id else None
if image is None:
    stop("REPORTS_IMAGE_ID_NOT_INSPECTABLE")
base = inspect("image", BASE)
config = reports.get("Config") or {}
image_config = image.get("Config") or {}
host = reports.get("HostConfig") or {}
ports = (reports.get("NetworkSettings") or {}).get("Ports") or {}
published = any(v for v in ports.values()) if isinstance(ports, dict) else False
source_status = revisions(config.get("Labels"), image_config.get("Labels"))
image_status = ("HISTORICAL_MATCH" if image_id == HISTORICAL_IMAGE
                else "DIFFERENT" if isinstance(image_id, str) and image_id.startswith("sha256:")
                else "UNVERIFIED")
user = config.get("User")
user_status = ("HISTORICAL_NONROOT_MATCH" if user == "10001:10001"
               else "OTHER_OR_MISSING")
overlap = bool(networks(reports) & networks(proxy))

print("R31_STAGE1H_METADATA=COLLECTED")
print("R31_STAGE1H_REPORTS_RUNNING=" + ("YES" if running else "NO"))
print("R31_STAGE1H_CADDY_RUNNING=" + ("YES" if proxy_running else "NO"))
print("R31_STAGE1H_IMAGE_ID_PROVENANCE=" + image_status)
print("R31_STAGE1H_SOURCE_REVISION_PROVENANCE=" + source_status)
print("R31_STAGE1H_QA_BASE_IMAGE=" + ("FOUND" if base is not None else "MISSING"))
print("R31_STAGE1H_SHARED_DOCKER_NETWORK=" + ("YES" if overlap else "NO"))
print("R31_STAGE1H_REPORTS_PUBLIC_PORT=" + ("YES" if published else "NO"))
print("R31_STAGE1H_REPORTS_READONLY_FS=" + ("YES" if bool(host.get("ReadonlyRootfs")) else "NO"))
print("R31_STAGE1H_REPORTS_PRIVILEGED=" + ("YES" if bool(host.get("Privileged")) else "NO"))
print("R31_STAGE1H_RUNTIME_USER=" + user_status)
print("R31_STAGE1H_DEPLOYED_SOURCE_PARITY=NOT_CERTIFIED")
print("R31_STAGE1H_BACKEND_IDENTITY_PROPAGATION=NOT_TESTED")
print("R31_STAGE1H_EFFECTIVE_TENANT_ISOLATION=NOT_TESTED")
print("R31_STAGE1H_SECURITY_CONTRACT=REVIEW_REQUIRED")
print("R31_STAGE1H_FINANCIAL_APPLY=LOCKED")
print("R31_STAGE1H_PRODUCTION_RELEASE=BLOCKED")
if not running or not proxy_running:
    stop("ORIGINAL_REPORTS_OR_CADDY_NOT_RUNNING")
PY

#!/usr/bin/env bash
# B12.6 consolidated REVIEW Batch A — read-only route and rollback metadata.
# No docker exec/cp, Caddy writes/reload, secrets, production HTTP calls or DB queries.
# Do NOT print raw Docker inspect, Cmd, Env, mount Source or Caddyfile contents.
set -euo pipefail
umask 077
python3 - <<'PY'
import json
import pathlib
import subprocess
import sys

REPORTS = "sbi-reports-main-6d320a1d0368"
CADDY = "aws_lightsail-caddy-1"
ROLLBACK_ID = "sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f"
QA_BASE = "sbi-private-qa:u5j28c-b11-5-candidate"
HOST_TOKEN = "sbi-preview.13-232-241-221.sslip.io"
REPORTS_TOKEN = "sbi-reports-main-6d320a1d0368:8080"
PIPELINE_TOKEN = "sbi-preview:8080"

def command(argv):
    try:
        p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=15, check=False)
        return p.stdout if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

docker = None
for candidate in (["docker"], ["sudo", "-n", "docker"]):
    if command(candidate + ["info", "--format", "{{.Name}}"]) is not None:
        docker = candidate
        break
if docker is None:
    print("B12_BATCH_A_DOCKER=NOT_AVAILABLE")
    raise SystemExit(2)

def inspect(kind, ident):
    data = command(docker + [kind, "inspect", ident])
    if data is None:
        return None
    try:
        result = json.loads(data)
        if isinstance(result, list) and len(result) == 1:
            return result[0]
    except (ValueError, UnicodeError):
        pass
    return None

def mount_summary(info, prefix):
    mounts = info.get("Mounts") or []
    if not isinstance(mounts, list):
        print(prefix + "_MOUNT_SUMMARY=UNVERIFIED")
        return []
    readonly = sum(1 for m in mounts if m.get("RW") is False)
    writable = sum(1 for m in mounts if m.get("RW") is True)
    print(prefix + "_MOUNT_COUNT=" + str(len(mounts)))
    print(prefix + "_MOUNT_READONLY_COUNT=" + str(readonly))
    print(prefix + "_MOUNT_WRITABLE_COUNT=" + str(writable))
    return mounts

def caddy_config_from_mounts(mounts):
    # Read only the specifically mounted Caddyfile. No general directory scan.
    for mount in mounts:
        if mount.get("Type") != "bind":
            continue
        destination = mount.get("Destination")
        source = mount.get("Source")
        if not isinstance(source, str) or not source.startswith("/"):
            continue
        if destination == "/etc/caddy/Caddyfile":
            path = pathlib.Path(source)
        elif destination == "/etc/caddy":
            path = pathlib.Path(source) / "Caddyfile"
        else:
            continue
        try:
            if path.is_symlink() or not path.is_file():
                continue
            st = path.stat()
            if st.st_size <= 0 or st.st_size > 262144:
                continue
            return path.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError):
            continue
    return None

print("B12_BATCH_A_METADATA=COLLECTING")
reports = inspect("container", REPORTS)
caddy = inspect("container", CADDY)
if reports is None or caddy is None:
    print("STOP=REPORTS_OR_CADDY_NOT_FOUND")
    raise SystemExit(2)

reports_running = (reports.get("State") or {}).get("Running") is True
caddy_running = (caddy.get("State") or {}).get("Running") is True
print("B12_BATCH_A_REPORTS_RUNNING=" + ("YES" if reports_running else "NO"))
print("B12_BATCH_A_CADDY_RUNNING=" + ("YES" if caddy_running else "NO"))
report_mounts = mount_summary(reports, "B12_BATCH_A_REPORTS")
caddy_mounts = mount_summary(caddy, "B12_BATCH_A_CADDY")

image_id = reports.get("Image", "")
image_match = (isinstance(image_id, str) and image_id == ROLLBACK_ID)
print("B12_BATCH_A_REPORTS_HISTORICAL_IMAGE_MATCH=" + ("YES" if image_match else "NO"))
print("B12_BATCH_A_ROLLBACK_IMAGE_PRESENT=" + (
    "YES" if inspect("image", ROLLBACK_ID) is not None else "NO"
))
print("B12_BATCH_A_QA_BASE_IMAGE_PRESENT=" + (
    "YES" if inspect("image", QA_BASE) is not None else "NO"
))

content = caddy_config_from_mounts(caddy_mounts)
print("B12_BATCH_A_CADDYFILE_READONLY_DISCOVERY=" + (
    "YES" if content is not None else "UNAVAILABLE"
))
if content is not None:
    print("B12_BATCH_A_SSLIP_HOST_TOKEN=" + ("YES" if HOST_TOKEN in content else "NO"))
    print("B12_BATCH_A_REPORTS_UPSTREAM_TOKEN=" + ("YES" if REPORTS_TOKEN in content else "NO"))
    print("B12_BATCH_A_PIPELINE_UPSTREAM_TOKEN=" + ("YES" if PIPELINE_TOKEN in content else "NO"))
else:
    for key in ("SSLIP_HOST_TOKEN", "REPORTS_UPSTREAM_TOKEN", "PIPELINE_UPSTREAM_TOKEN"):
        print("B12_BATCH_A_" + key + "=UNVERIFIED")

print("B12_BATCH_A_EFFECTIVE_ROUTE_CERTIFICATION=NOT_GRANTED")
print("B12_BATCH_A_ROLLBACK_RESTORE_TEST=NOT_EXECUTED")
print("B12_BATCH_A_SECURITY_APPROVAL=NOT_GRANTED")
print("FINANCIAL_APPLY=LOCKED")
print("PRODUCTION_RELEASE=BLOCKED")
if not reports_running or not caddy_running:
    print("STOP=REQUIRED_ORIGINAL_SERVICE_NOT_RUNNING")
    raise SystemExit(2)
PY

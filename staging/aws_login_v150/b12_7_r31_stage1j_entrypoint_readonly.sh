#!/usr/bin/env bash
# R31 Stage 1J: classify original Reports container command and image command.
# Read-only Docker inspect; no exec/cp, stdout redaction by construction.
set -euo pipefail
umask 077
python3 - <<'PY'
import json
import subprocess

NAME = "sbi-reports-main-6d320a1d0368"
def docker_command(argv):
    try:
        proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=12, check=False)
        return proc.stdout if proc.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None
docker = None
for cmd in (["docker"], ["sudo", "-n", "docker"]):
    if docker_command(cmd + ["info", "--format", "{{.ID}}"]) is not None:
        docker = cmd
        break
if docker is None:
    print("STOP=DOCKER_ACCESS_NOT_VERIFIED")
    raise SystemExit(2)

def inspect(kind, name):
    data = docker_command(docker + [kind, "inspect", name])
    if data is None:
        return None
    try:
        seq = json.loads(data)
        return seq[0] if isinstance(seq, list) and len(seq) == 1 else None
    except (ValueError, UnicodeDecodeError):
        return None

def argv(value):
    if value is None:
        return []
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return value[:25]
    return []

def classify(cfg):
    args = argv(cfg.get("Entrypoint")) + argv(cfg.get("Cmd"))
    modules = [x for x in args if x in (
        "app:app", "b12_personal_browser_entrypoint:app", "production_gateway:app"
    )]
    if len(modules) != 1:
        return "MISSING_OR_UNKNOWN"
    return {
        "app:app": "AWS_PHASE1_APP",
        "b12_personal_browser_entrypoint:app": "B12_PERSONAL_BROWSER",
        "production_gateway:app": "PRODUCTION_GATEWAY"
    }[modules[0]]

container = inspect("container", NAME)
if container is None:
    print("STOP=REPORTS_NOT_FOUND")
    raise SystemExit(2)
config = container.get("Config") or {}
image_id = container.get("Image")
image = inspect("image", image_id) if isinstance(image_id, str) else None
if image is None:
    print("STOP=IMAGE_NOT_INSPECTABLE")
    raise SystemExit(2)
imageconfig = image.get("Config") or {}
container_class = classify(config)
image_class = classify(imageconfig)
state = container.get("State") or {}
print("R31_STAGE1J_ENTRYPOINT_METADATA=COLLECTED")
print("R31_STAGE1J_REPORTS_RUNNING=" + ("YES" if state.get("Running") else "NO"))
print("R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS=" + container_class)
print("R31_STAGE1J_IMAGE_ENTRYPOINT_CLASS=" + image_class)
print("R31_STAGE1J_ENTRYPOINT_CLASS_MATCH=" + ("YES" if container_class == image_class and container_class != "MISSING_OR_UNKNOWN" else "NO"))
print("R31_STAGE1J_ACTIVE_MODULE_BYTES=NOT_ATTESTED")
print("R31_STAGE1J_CADDY_UPSTREAM_ROUTE=NOT_TESTED")
print("R31_STAGE1J_EMPLOYEE_UID_SOL_SCOPE=NOT_TESTED")
print("R31_STAGE1J_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED")
print("R31_STAGE1J_FINANCIAL_APPLY=LOCKED")
print("R31_STAGE1J_PRODUCTION_RELEASE=BLOCKED")
if not state.get("Running"):
    print("STOP=REPORTS_NOT_RUNNING")
    raise SystemExit(2)
PY

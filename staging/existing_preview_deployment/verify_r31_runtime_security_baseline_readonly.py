#!/usr/bin/env python3
"""R31 same-url runtime SECURITY BASELINE — metadata-only, NO DEPLOYMENT.

No Firebase calls, PostgreSQL connections/queries, secrets read, docker writes,
Caddy edits, public route activation, credentials or token requests. This only
checks current existing Docker/network/Caddy metadata before an independent
network/secret-mount/fixture deployment approval can be considered.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "staging/existing_preview_deployment/existing_preview_target_policy.json"
URL = "https://sbi-preview.13-232-241-221.sslip.io/login"
LOGIN_TOKEN = "sbi-login-workspace"
CADDY = "aws_lightsail-caddy-1"
PG = "sbi-r3114-private-postgres"
QA_NET = "sbi-r3114-private-isolated"
CADDY_PRIOR_SHA256 = "61d14b20bd57ce7ba4e6150324bddacefa186e5196b40c19fd57827907b0877b"

class Blocked(Exception):
    """A fixed nonsecret refusal code."""

def require(ok, reason):
    if not ok:
        raise Blocked(reason)

def cmd(argv, timeout=18):
    try:
        p=subprocess.run(argv,capture_output=True,check=False,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired):
        raise Blocked("READONLY_COMMAND_UNAVAILABLE") from None
    if p.returncode != 0:
        raise Blocked("READONLY_COMMAND_FAILED")
    return p.stdout

def source(sha):
    require(bool(re.fullmatch("[0-9a-f]{40}", sha)), "SOURCE_SHA_INVALID")
    require(cmd(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()==sha,
            "SOURCE_SHA_MISMATCH")
    require(not cmd(["git","-C",str(ROOT),"status","--porcelain"]).strip(),
            "SOURCE_DIRTY")
    try:
        policy=json.loads(POLICY.read_text("utf-8"))
    except (OSError,ValueError):
        raise Blocked("POLICY_UNAVAILABLE") from None
    require(policy.get("user_required_url")==URL
            and policy.get("financial_apply")=="LOCKED"
            and policy.get("production_release")=="BLOCKED"
            and policy.get("actual_deployment_performed") is False,
            "EXISTING_URL_OR_LOCK_CHANGED")

def docker_inspect(kind, name):
    # Docker inspect contains env and mount metadata in memory, none printed.
    # Never print raw stdout or exceptions: env values may be secret.
    try:
        rows=json.loads(cmd(["sudo","-n","docker",kind,"inspect",name]))
    except (ValueError, UnicodeError):
        raise Blocked("DOCKER_INSPECT_INVALID") from None
    require(type(rows) is list and len(rows)==1 and type(rows[0]) is dict,
            "DOCKER_INSPECT_INVALID")
    return rows[0]

def live_login_name():
    raw=cmd(["sudo","-n","docker","ps","--format","{{.Names}}"])
    names=raw.decode("utf-8",errors="replace").splitlines()
    matches=[n for n in names if LOGIN_TOKEN in n]
    require(len(matches)==1, "LOGIN_CONTAINER_UNAVAILABLE_OR_AMBIGUOUS")
    return matches[0]

def networks(obj):
    return set(((obj.get("NetworkSettings") or {}).get("Networks") or {}))

def mount_has_qa_secrets(obj):
    mounts=obj.get("Mounts") or []
    if type(mounts) is not list:
        raise Blocked("MOUNT_METADATA_INVALID")
    for mount in mounts:
        require(type(mount) is dict, "MOUNT_METADATA_INVALID")
        destination=mount.get("Destination")
        if type(destination) is str and (
            destination.startswith("/run/secrets/r3114")
            or destination.startswith("/home/ubuntu/sbi-r3114c-app-secrets")
        ):
            return True
    return False

def baseline(login,pg,net):
    """Return observation labels, not a release decision."""
    require(login.get("State",{}).get("Running") is True,
            "LOGIN_CONTAINER_NOT_RUNNING")
    require(pg.get("State",{}).get("Running") is True,
            "QA_POSTGRES_NOT_RUNNING")
    require(login.get("HostConfig",{}).get("Privileged") is False,
            "LOGIN_IS_PRIVILEGED")
    require(pg.get("HostConfig",{}).get("Privileged") is False,
            "QA_POSTGRES_PRIVILEGED")
    require(net.get("Internal") is True and net.get("Attachable") is False,
            "QA_PRIVATE_NETWORK_CHANGED")
    require(networks(pg)=={QA_NET}, "QA_POSTGRES_NETWORK_CHANGED")
    require(pg.get("HostConfig",{}).get("PortBindings") in (None,{}),
            "QA_POSTGRES_PUBLIC_PORTS_CHANGED")
    require(QA_NET not in networks(login),
            "LOGIN_ALREADY_ATTACHED_TO_QA_POSTGRES_NETWORK")
    require(not mount_has_qa_secrets(login),
            "LOGIN_ALREADY_MOUNTS_QA_PG_SECRETS")
    return {
        "login_running":"PASS",
        "pg_isolation":"PASS_PRIVATE_NO_PUBLIC_PORTS",
        "login_pg_network":"SEPARATE_NO_UNAPPROVED_ATTACHMENT",
        "qa_role_secrets":"NOT_MOUNTED_IN_CURRENT_LOGIN",
        "login_host_ports":(
            "NONE" if login.get("HostConfig",{}).get("PortBindings") in (None,{})
            else "PRESENT_REVIEW_REQUIRED"
        ),
        "login_readonly_fs":(
            "TRUE" if login.get("HostConfig",{}).get("ReadonlyRootfs") is True
            else "FALSE_OR_NOT_VERIFIED"
        ),
    }

def caddy_fingerprint():
    raw=cmd(["sudo","-n","docker","exec",CADDY,"cat","/etc/caddy/Caddyfile"])
    return ("PASS_MATCH_PRIOR_READONLY_BASELINE"
            if hashlib.sha256(raw).hexdigest()==CADDY_PRIOR_SHA256
            else "DRIFT_REQUIRES_INDEPENDENT_REVIEW")

def main(sha):
    print("=== R31 SAME-HOST RLS RUNTIME SECURITY READONLY BASELINE ===",flush=True)
    source(sha)
    print("R31_RUNTIME_SOURCE_AND_URL=PASS_PINNED",flush=True)
    login=docker_inspect("container",live_login_name())
    pg=docker_inspect("container",PG)
    net=docker_inspect("network",QA_NET)
    evidence=baseline(login,pg,net)
    for key,val in evidence.items():
        print("R31_RUNTIME_"+key.upper()+"="+val,flush=True)
    print("R31_RUNTIME_CADDY_FINGERPRINT="+caddy_fingerprint(),flush=True)
    # Print image IDs only as SHA256, no environment/mount values/paths.
    image=login.get("Image")
    if type(image) is str and re.fullmatch("sha256:[0-9a-f]{64}",image):
        print("R31_RUNTIME_EXISTING_LOGIN_IMAGE_ID="+image,flush=True)
    else:
        print("R31_RUNTIME_EXISTING_LOGIN_IMAGE_ID=NOT_VERIFIED",flush=True)
    print("R31_RUNTIME_NEW_SINGLE_ROUTE=NOT_ENABLED_OR_DEPLOYED_BY_THIS_AUDIT",flush=True)
    print("R31_RUNTIME_NETWORK_BRIDGE_APPROVAL=NOT_GRANTED",flush=True)
    print("R31_RUNTIME_SECRET_MOUNT_APPROVAL=NOT_GRANTED",flush=True)
    print("R31_RUNTIME_SYNTHETIC_HTTP_FIXTURES=NOT_APPROVED",flush=True)
    print("R31_RUNTIME_TWO_OWNER_HTTPS_RLS=NOT_TESTED",flush=True)
    print("R31_RUNTIME_MODE=READONLY_METADATA_ONLY",flush=True)
    return 0

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        status=main(args.source_sha)
    except Blocked as e:
        code=str(e)
        print("STOP=R31_RUNTIME_"+(
            code if re.fullmatch(r"[A-Z0-9_]{3,90}",code) else "REVIEW_REQUIRED"
        ),flush=True)
        status=2
    except (OSError,ValueError,TypeError,UnicodeError,KeyError):
        print("STOP=R31_RUNTIME_UNEXPECTED_METADATA_REVIEW_REQUIRED",flush=True)
        status=2
    finally:
        print("R31_RUNTIME_FINANCIAL_APPLY=LOCKED",flush=True)
        print("R31_RUNTIME_PRODUCTION_RELEASE=BLOCKED",flush=True)
    raise SystemExit(status)

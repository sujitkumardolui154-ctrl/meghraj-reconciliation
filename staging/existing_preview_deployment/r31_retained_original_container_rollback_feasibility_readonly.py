#!/usr/bin/env python3
"""R31 Stage4 — ORIGINAL-CONTAINER RETENTION ROLLBACK FEASIBILITY, READ ONLY.

For one future explicitly authorized IN-PLACE release, retain original Docker
container stopped (do not destroy/recreate it), then run new image under the
same original service name and DNS alias. To rollback, stop/remove the NEW
container ONLY, rename the retained original back, and start original. This
script DOES NOT perform any of those actions. Merely checks prerequisites.

It never prints Firebase/PG secrets, Docker inspect JSON, old container name,
network name, mount source paths, or env values. No Docker mutations, no SQL,
no file writes, no detached second service, no finance API enablement.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

# This module already passed operator AWS read-only backup/runtime acceptance.
import r31_minimal_original_runtime_rollback_readiness_readonly as baseline

ROOT=Path(__file__).resolve().parents[2]
SERVICE="sbi-login-workspace"
CADDY="aws_lightsail-caddy-1"
HOLD="sbi-r31-original-login-retained"
POSTGRES_DIR=Path("/var/run/postgresql")
POSTGRES_SOCKET=POSTGRES_DIR/".s.PGSQL.5432"
STATUS_SECRET=Path("/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo")
STATUS_SECRET_PARENT=STATUS_SECRET.parent
EXPECTED_CMD=["gunicorn","--bind","0.0.0.0:8080","--workers","1",
              "--threads","4","app:app"]

class Stop(Exception): pass

def require(cond, code):
    if not cond:
        raise Stop(code)

def docker(*params):
    try:
        p=subprocess.run(("/usr/bin/docker",*params),stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL,timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("DOCKER_READONLY_METADATA_UNAVAILABLE") from None
    require(p.returncode==0,"DOCKER_READONLY_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace")

def docker_inspect(kind,name):
    try:
        data=json.loads(docker("inspect","--type="+kind,name))
    except ValueError:
        raise Stop("DOCKER_INSPECT_JSON_INVALID") from None
    require(type(data) is list and len(data)==1 and type(data[0]) is dict,
            "DOCKER_INSPECT_SHAPE_CHANGED")
    return data[0]

def network_exclusivity(live,network):
    caddy=docker_inspect("container",CADDY)
    require((caddy.get("State") or {}).get("Running") is True,
            "CADDY_NOT_RUNNING")
    caddy_net=(caddy.get("NetworkSettings") or {}).get("Networks") or {}
    require(network in caddy_net,"CADDY_NOT_ON_ORIGINAL_LOGIN_NETWORK")
    opts=(live.get("NetworkSettings") or {}).get("Networks") or {}
    require(type(opts.get(network)) is dict
            and SERVICE in (opts[network].get("Aliases") or []),
            "ORIGINAL_SERVICE_DNS_ALIAS_NOT_EXPLICIT")
    names=docker("ps","--filter","network="+network,
                 "--format","{{.Names}}").splitlines()
    matches=0
    for name in names:
        obj=docker_inspect("container",name)
        aliases=(((obj.get("NetworkSettings") or {}).get("Networks") or {})
                 .get(network) or {}).get("Aliases") or []
        if SERVICE in aliases:
            require(obj.get("Id")==live.get("Id"),
                    "ANOTHER_RUNNING_CONTAINER_SHARES_CADDY_ALIAS")
            matches+=1
    require(matches==1,"CADDY_ALIAS_UNIQUENESS_UNVERIFIED")
    print("R31_RETAINED_ROLLBACK_CADDY_NETWORK=PASS_SAME_PRIVATE_NETWORK")
    print("R31_RETAINED_ROLLBACK_SERVICE_DNS=PASS_UNIQUE_ORIGINAL_ALIAS")

def retained_slot():
    names=docker("ps","-a","--format","{{.Names}}").splitlines()
    require(HOLD not in names,
            "ORIGINAL_RETENTION_SLOT_ALREADY_OCCUPIED")
    print("R31_RETAINED_ROLLBACK_RESERVED_NAME=PASS_UNUSED")
    # This is a *design constraint*, NOT a rename, stop or any other action.
    print("R31_RETAINED_ROLLBACK_STRATEGY=KEEP_STOPPED_ORIGINAL_CONTAINER")
    print("R31_RETAINED_ROLLBACK_ORIGINAL_CONTAINER_DELETE=FORBIDDEN")

def security_launch_parity(live):
    config=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    require(config.get("Cmd")==EXPECTED_CMD,"ORIGINAL_ENTRY_COMMAND_CHANGED")
    require(config.get("Entrypoint") in (None,[]),
            "ORIGINAL_CUSTOM_ENTRYPOINT_NEEDS_REVIEW")
    cap=host.get("CapDrop") or []
    require(type(cap) is list and any(str(x).upper()=="ALL" for x in cap),
            "ORIGINAL_ALL_CAPABILITIES_DROP_NOT_VERIFIED")
    opts=host.get("SecurityOpt") or []
    require(type(opts) is list
            and any(str(x).startswith("no-new-privileges") for x in opts),
            "ORIGINAL_NO_NEW_PRIVILEGES_NOT_VERIFIED")
    require(host.get("PidsLimit")==128,"ORIGINAL_PROCESS_LIMIT_CHANGED")
    require(host.get("Memory")==384*1024*1024,"ORIGINAL_MEMORY_LIMIT_CHANGED")
    volumes=live.get("Mounts") or []
    require(type(volumes) is list and len(volumes)==2,
            "ORIGINAL_BIND_PROFILE_DRIFT")
    by_dest={m.get("Destination"):m for m in volumes}
    require(set(by_dest)=={"/data","/run/secrets/firebase-service-account.json"},
            "ORIGINAL_BIND_DESTINATIONS_CHANGED")
    require(by_dest["/data"].get("RW") is True
            and by_dest["/run/secrets/firebase-service-account.json"].get("RW") is False,
            "ORIGINAL_BIND_PERMISSIONS_CHANGED")
    tmpfs=host.get("Tmpfs") or {}
    require(type(tmpfs) is dict and set(tmpfs)=={"/tmp"},
            "ORIGINAL_TMPFS_DESTINATION_CHANGED")
    env=config.get("Env") or []
    keys=[x.partition("=")[0] for x in env]
    require(len(keys)==len(set(keys))==11,
            "ORIGINAL_ENV_KEYS_NOT_UNIQUE")
    for prefix in ("SBI_R31_DB_STATUS_ENABLED","SBI_R31_DB_STATUS_DSN_FILE"):
        require(prefix not in keys,"ORIGINAL_DBSTATUS_ALREADY_ENABLED")
    actual_env=dict(x.partition("=")[::2] for x in env)
    require(actual_env.get("GOOGLE_APPLICATION_CREDENTIALS")
            =="/run/secrets/firebase-service-account.json"
            and actual_env.get("SBI_PRIVATE_WORKSPACE_DB")=="/data/workspace.sqlite3",
            "ORIGINAL_AUTH_OR_WORKSPACE_ENV_CHANGED")
    print("R31_RETAINED_ROLLBACK_ORIGINAL_LAUNCH_CONTRACT=PASS_NONROOT_READONLY_RESOURCE_RESTRICTED")
    print("R31_RETAINED_ROLLBACK_ORIGINAL_TWO_BINDS=PASS_PERSISTENT_DATA_AND_FIREBASE")
    print("R31_RETAINED_ROLLBACK_ORIGINAL_ENV_VALUES=NOT_DISCLOSED")
    print("R31_RETAINED_ROLLBACK_OWNER_WORKSPACE=KEEP_EXISTING_HOST_BIND")

def proposed_mount_prerequisites():
    try:
        dirs=STATUS_SECRET_PARENT.lstat()
        secret=STATUS_SECRET.lstat()
        pg=POSTGRES_DIR.lstat()
        sock=POSTGRES_SOCKET.lstat()
    except OSError:
        raise Stop("PROPOSED_POSTGRES_SOCKET_OR_SECRET_NOT_FOUND") from None
    require(stat.S_ISDIR(dirs.st_mode) and dirs.st_uid==0
            and dirs.st_gid==0 and stat.S_IMODE(dirs.st_mode)==0o700,
            "PROPOSED_SECRET_PARENT_NOT_ROOT_ONLY")
    require(stat.S_ISREG(secret.st_mode)
            and secret.st_uid==10001 and secret.st_gid==10001
            and stat.S_IMODE(secret.st_mode)==0o600
            and secret.st_nlink==1 and 8<=secret.st_size<=2048,
            "PROPOSED_SECRET_OWNER_OR_MODE_CHANGED")
    require(stat.S_ISDIR(pg.st_mode) and not POSTGRES_DIR.is_symlink(),
            "PROPOSED_PG_SOCKET_DIRECTORY_CHANGED")
    require(stat.S_ISSOCK(sock.st_mode) and not POSTGRES_SOCKET.is_symlink(),
            "PROPOSED_PG_SOCKET_NOT_UNIX_SOCKET")
    print("R31_RETAINED_ROLLBACK_PROPOSED_DB_MOUNTS=PASS_HOST_METADATA_ONLY")
    print("R31_RETAINED_ROLLBACK_PROPOSED_SECRET_CONTENT=NOT_READ")
    print("R31_RETAINED_ROLLBACK_NEW_MOUNT_WRITES=NONE")

def run(sha):
    require(os.geteuid()==0,"HOST_ROOT_READONLY_REVIEW_REQUIRED")
    baseline.source(sha)
    live,network=baseline.running_original()
    oldimage=baseline.inspect("image",baseline.ORIGINAL_IMAGE)
    require(oldimage.get("Id")==baseline.ORIGINAL_IMAGE,
            "ORIGINAL_IMAGE_MISSING")
    baseline.candidate_image()
    baseline.backup_matches(live,network)
    security_launch_parity(live)
    network_exclusivity(live,network)
    retained_slot()
    proposed_mount_prerequisites()
    print("R31_RETAINED_ROLLBACK_PRECONDITIONS=PASS_STATIC_FEASIBILITY_ONLY")
    print("R31_RETAINED_ROLLBACK_LIVE_STOP_RENAME_CREATE=NOT_PERFORMED")
    print("R31_RETAINED_ROLLBACK_EXECUTABLE_RESTORE=NOT_WRITTEN_OR_TESTED")
    print("R31_RETAINED_ROLLBACK_OLD_CONTAINER=RUNNING_UNCHANGED")
    print("R31_RETAINED_ROLLBACK_DEPLOYMENT_APPROVAL=NOT_GRANTED")
    print("R31_RETAINED_ROLLBACK_DATABASE_QUERIES=NONE")
    print("R31_RETAINED_ROLLBACK_SENSITIVE_VALUES=NOT_PRINTED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        run(args.source_sha)
        rc=0
    except (Stop, baseline.Stop) as exc:
        value=str(exc)
        print("STOP_R31_RETAINED_ROLLBACK="+(
             value if re.fullmatch(r"[A-Z0-9_]{3,110}",value)
             else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_RETAINED_ROLLBACK=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)

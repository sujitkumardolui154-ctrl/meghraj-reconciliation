#!/usr/bin/env python3
"""R31 status-only AWS login: READ-ONLY cutover configuration contract.

This validates a proposed replacement in memory from Docker's *current*
read-only metadata. It never builds, stops, creates, renames, restarts, or
modifies Docker containers or images; does not read conninfo/password contents,
issue SQL, print private mount paths, or leak effective env values.

PASS is DESIGN/PARITY ONLY: it is not a validated cutover, executable rollback,
or a substitute for separate owner maintenance approval and HTTP/Firebase E2E.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_retained_original_container_rollback_feasibility_readonly as feasibility

ROOT=Path(__file__).resolve().parents[2]
STATUS_ON="admin-readonly-metadata-v1"
DSN="/run/secrets/r31-dbstatus.conninfo"
HOST_SOCKET="/var/run/postgresql"
STATUS_SOCKET_DEST="/var/run/postgresql"
STATUS_SECRET_SOURCE="/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo"
APPROVED_ADDITIONAL={
    "SBI_R31_DB_STATUS_ENABLED":STATUS_ON,
    "SBI_R31_DB_STATUS_DSN_FILE":DSN,
}
FORBIDDEN={
    "SBI_R31_PRIVATE_STAGING_ENABLED",
    "SBI_R31_11_3_RUNTIME_ENABLED",
    "SBI_R31_11_4_RUNTIME_ENABLED",
    "SBI_R31_INPLACE_RLS_ENABLED",
    "SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED",
}
EXPECTED_MOUNTS={
    "/data":True,
    "/run/secrets/firebase-service-account.json":False,
}
CHECKED_ORIGINAL_CMD=["gunicorn","--bind","0.0.0.0:8080","--workers","1",
                      "--threads","4","app:app"]

class Stop(Exception):pass

def require(test,reason):
    if not test:raise Stop(reason)

def envmap(raw):
    require(type(raw) is list and all(type(x) is str and "=" in x
                for x in raw),"ENVIRONMENT_FORMAT_UNEXPECTED")
    keys=[x.split("=",1)[0] for x in raw]
    require(len(keys)==len(set(keys))
            and all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*",k) for k in keys),
            "ENVIRONMENT_KEYS_INVALID_OR_DUPLICATE")
    return dict(x.split("=",1) for x in raw)

def verify_runtime_shell(live):
    conf=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    require(conf.get("User")=="10001:10001"
            and conf.get("Cmd")==CHECKED_ORIGINAL_CMD
            and conf.get("Entrypoint") in (None,[])
            and host.get("ReadonlyRootfs") is True
            and host.get("Privileged") is False
            and host.get("PortBindings") in (None,{})
            and host.get("RestartPolicy",{}).get("Name")=="unless-stopped",
            "ORIGINAL_SECURITY_OR_ENTRYPOINT_DRIFT")
    require(host.get("Memory")==384*1024*1024 and
            host.get("PidsLimit")==128 and
            type(host.get("Tmpfs")) is dict and
            set(host["Tmpfs"])=={"/tmp"},
            "ORIGINAL_RESOURCE_OR_TMPFS_DRIFT")
    caps=host.get("CapDrop") or []
    opts=host.get("SecurityOpt") or []
    require(type(caps) is list and
            any(str(x).upper()=="ALL" for x in caps) and
            type(opts) is list and
            any(str(x).startswith("no-new-privileges") for x in opts),
            "ORIGINAL_CAPABILITIES_OR_NNP_DRIFT")
    mounts=live.get("Mounts") or []
    require(type(mounts) is list and len(mounts)==2,
            "ORIGINAL_MOUNT_COUNT_CHANGED")
    by_dest={m.get("Destination"):m for m in mounts}
    require(set(by_dest)==set(EXPECTED_MOUNTS)
            and all(by_dest[d].get("Type")=="bind"
                    and by_dest[d].get("RW") is rw
                    for d,rw in EXPECTED_MOUNTS.items()),
            "ORIGINAL_MOUNT_DESTINATIONS_OR_MODES_CHANGED")
    original_env=envmap(conf.get("Env") or [])
    require(len(original_env)==11 and
            all(k not in original_env for k in FORBIDDEN|set(APPROVED_ADDITIONAL)),
            "ORIGINAL_ENVIRONMENT_FLAGS_UNAPPROVED")
    require(original_env.get("GOOGLE_APPLICATION_CREDENTIALS")
            =="/run/secrets/firebase-service-account.json"
            and original_env.get("SBI_PRIVATE_WORKSPACE_DB")
            =="/data/workspace.sqlite3",
            "ORIGINAL_FIREBASE_OR_WORKSPACE_POINTER_CHANGED")
    print("R31_CUTOVER_DRYRUN_ORIGINAL_SECURITY=PASS_NO_ROOT_NO_HOST_PORTS")
    print("R31_CUTOVER_DRYRUN_ORIGINAL_RESOURCES=PASS_RETAIN_READONLY_TMPFS_CAPS_LIMITS")
    print("R31_CUTOVER_DRYRUN_ORIGINAL_BINDS=PASS_TWO_EXISTING_UNMODIFIED")
    print("R31_CUTOVER_DRYRUN_ORIGINAL_RUNTIME_ENV=PASS_ELEVEN_VALUES_PRIVATE")
    return original_env

def verify_candidate_env(original_env, old_image, new_image):
    prior=envmap((old_image.get("Config") or {}).get("Env") or [])
    current=envmap((new_image.get("Config") or {}).get("Env") or [])
    # Existing user-supplied env values are only entries differing from the
    # original image defaults. Never replay the old image's SBI_SOURCE_SHA.
    overrides={k:v for k,v in original_env.items()
               if prior.get(k)!=v and k!="SBI_SOURCE_SHA"}
    require("GOOGLE_APPLICATION_CREDENTIALS" in overrides and
            "SBI_PRIVATE_WORKSPACE_DB" in overrides,
            "ORIGINAL_RUNTIME_AUTH_OVERRIDES_NOT_DETECTED")
    require(not (FORBIDDEN|set(APPROVED_ADDITIONAL)) & set(overrides),
            "UNAPPROVED_RUNTIME_OVERRIDE_FLAG")
    # Preserve prior app runtime env semantics in the model; do not silently
    # drop original keys. New candidate must carry required inherited values.
    unchanged={k for k in original_env
               if k not in overrides and k!="SBI_SOURCE_SHA"}
    missing={k for k in unchanged if k not in current}
    require(not missing,"NEW_IMAGE_MISSING_ORIGINAL_BASE_ENV_KEYS")
    mismatched={k for k in unchanged if current.get(k)!=original_env[k]}
    require(not mismatched,"NEW_IMAGE_CHANGES_ORIGINAL_BASE_ENV_VALUES")
    require(current.get("SBI_SOURCE_SHA")==baseline.NEW_BUILD_SOURCE,
            "NEW_IMAGE_PROVENANCE_ENV_UNEXPECTED")
    require(not (FORBIDDEN|set(APPROVED_ADDITIONAL)) & set(current),
            "NEW_IMAGE_HAS_FORBIDDEN_OR_ENABLED_FLAGS")
    modeled=dict(current)
    modeled.update(overrides)
    modeled.update(APPROVED_ADDITIONAL)
    require(modeled.get("SBI_SOURCE_SHA")==baseline.NEW_BUILD_SOURCE,
            "MODELED_IMAGE_REVISION_WOULD_BE_STALE")
    require(modeled["GOOGLE_APPLICATION_CREDENTIALS"]
            ==original_env["GOOGLE_APPLICATION_CREDENTIALS"]
            and modeled["SBI_PRIVATE_WORKSPACE_DB"]
            ==original_env["SBI_PRIVATE_WORKSPACE_DB"],
            "MODELED_AUTH_OR_DATA_MOUNT_POINTER_CHANGED")
    require(all(modeled[k]==v for k,v in APPROVED_ADDITIONAL.items()),
            "MODELED_STATUS_ONLY_FLAGS_NOT_EXACT")
    print("R31_CUTOVER_DRYRUN_NEW_IMAGE=PASS_IMMUTABLE_PINNED_SOURCE")
    print("R31_CUTOVER_DRYRUN_ENV_OVERRIDES=PASS_PRESERVE_ORIGINAL_RUNTIME_ONLY")
    print("R31_CUTOVER_DRYRUN_EFFECTIVE_ENV_VALUES=NOT_DISCLOSED")
    print("R31_CUTOVER_DRYRUN_NEW_FLAGS=EXACT_TWO_STATUS_ONLY")

def verify_proposed_mounts(live):
    # Earlier separate feasibility preflight checked these two host paths and
    # UID/mode. Recheck in this process via the approved source-only helper.
    feasibility.proposed_mount_prerequisites()
    mounts=live.get("Mounts") or []
    by_dest={m.get("Destination"):m for m in mounts}
    require(len(by_dest)==2
            and STATUS_SOCKET_DEST not in by_dest
            and DSN not in by_dest,
            "STATUS_MOUNT_ALREADY_PRESENT")
    proposed={
        STATUS_SOCKET_DEST:(HOST_SOCKET,False),
        DSN:(STATUS_SECRET_SOURCE,False),
    }
    require(set(proposed).isdisjoint(set(by_dest)) and
            all(isinstance(src,str) and rw is False
                for src,rw in proposed.values()),
            "STATUS_MOUNT_PLAN_NOT_READONLY")
    print("R31_CUTOVER_DRYRUN_NEW_MOUNTS=EXACT_TWO_READONLY_SOURCE_VERIFIED")
    print("R31_CUTOVER_DRYRUN_NEW_MOUNT_SOURCE_PATHS=NOT_DISCLOSED")

def main(sha):
    require(os.geteuid()==0,"ROOT_READONLY_INSPECTION_REQUIRED")
    baseline.source(sha)
    live,net=baseline.running_original()
    old_image=baseline.inspect("image",baseline.ORIGINAL_IMAGE)
    require(old_image.get("Id")==baseline.ORIGINAL_IMAGE,
            "ORIGINAL_IMAGE_NOT_AVAILABLE")
    new_image=baseline.inspect("image",baseline.CANDIDATE_TAG)
    baseline.candidate_image()
    baseline.backup_matches(live,net)
    feasibility.security_launch_parity(live)
    feasibility.network_exclusivity(live,net)
    feasibility.retained_slot()
    original_env=verify_runtime_shell(live)
    verify_candidate_env(original_env,old_image,new_image)
    verify_proposed_mounts(live)
    # Docker name/alias handoff and full live rollback are NOT proven offline.
    print("R31_CUTOVER_DRYRUN_CADDY_ALIAS_HANDOFF=UNTESTED_LIVE_CUTOVER_GATE")
    print("R31_CUTOVER_DRYRUN_WORKSPACE_DATA_SNAPSHOT=NOT_VERIFIED")
    print("R31_CUTOVER_DRYRUN_PRIVATE_RELEASE_LOCK=NOT_ACQUIRED")
    print("R31_CUTOVER_DRYRUN_EXACT_LAUNCH_SPEC=READONLY_MODEL_NO_COMMAND_ISSUED")
    print("R31_CUTOVER_DRYRUN_STATUS=PASS_SOURCE_AND_STATIC_RUNTIME_CONTRACT_ONLY")
    print("R31_CUTOVER_DRYRUN_DOCKER_CHANGES=NONE")
    print("R31_CUTOVER_DRYRUN_POSTGRES_QUERIES=NONE")
    print("R31_CUTOVER_DRYRUN_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        main(args.source_sha)
        rc=0
    except (Stop,baseline.Stop,feasibility.Stop) as problem:
        value=str(problem)
        print("STOP_R31_CUTOVER_DRYRUN="+(
            value if re.fullmatch(r"[A-Z0-9_]{3,110}",value)
            else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_CUTOVER_DRYRUN=UNEXPECTED_METADATA_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)

#!/usr/bin/env python3
"""R31 Stage4 — read-only review of a colliding immutable image tag.

The previous guarded build returned IMAGE_TAG_ALREADY_EXISTS_STOP.
Do not delete, retag, rebuild, execute docker run, or replace service.
Inspect only intended image config and original running login runtime.
Avoid printing Docker environment values or private settings.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

ROOT=Path(__file__).resolve().parents[2]
CANDIDATE_SOURCE_SHA="5668d2f652c5e7ecc143604c44814f7122a852bf"
IMAGE_TAG="sbi-r31-dbstatus-permanent:"+CANDIDATE_SOURCE_SHA[:12]
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
BUILD_LOG=BACKUP_ROOT/("status-image-build-"+CANDIDATE_SOURCE_SHA[:12]+".log")
LOGIN_FRAGMENT="sbi-login-workspace"

class Stop(Exception): pass

def require(ok, code):
    if not ok:
        raise Stop(code)

def command(*args):
    try:
        result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("LOCAL_SOURCE_OR_DOCKER_METADATA_UNAVAILABLE") from None
    require(result.returncode==0,"LOCAL_METADATA_COMMAND_FAILED")
    return result.stdout.decode("utf-8","replace").strip()

def inspect(*args):
    try:
        value=json.loads(command("/usr/bin/docker","inspect",*args))
    except (ValueError,TypeError):
        raise Stop("DOCKER_METADATA_FORMAT_INVALID") from None
    require(type(value) is list and len(value)==1 and type(value[0]) is dict,
            "DOCKER_METADATA_FORMAT_INVALID")
    return value[0]

def verify_source(sha):
    require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"INSPECTOR_SOURCE_SHA_INVALID")
    require(command("git","-C",str(ROOT),"rev-parse","HEAD")==sha,
            "INSPECTOR_SOURCE_NOT_PINNED")
    require(not command("git","-C",str(ROOT),"status","--porcelain"),
            "INSPECTOR_SOURCE_TREE_CHANGED")
    print("R31_STAGE4_IMAGE_REVIEW_SOURCE=PASS_PINNED_CLEAN")

def original_runtime():
    names=command("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    candidates=[name for name in names if LOGIN_FRAGMENT in name]
    require(len(candidates)==1,"ORIGINAL_LOGIN_NOT_UNIQUE")
    item=inspect("--type=container",candidates[0])
    cfg=item.get("Config") or {}
    host=item.get("HostConfig") or {}
    networks=(item.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=item.get("Mounts") or []
    env=cfg.get("Env") or []
    require(item.get("Name","").lstrip("/")==candidates[0]
            and item.get("Image")==ORIGINAL_IMAGE
            and (item.get("State") or {}).get("Running") is True,
            "ORIGINAL_LOGIN_CHANGED")
    require(cfg.get("User")=="10001:10001"
            and host.get("ReadonlyRootfs") is True
            and host.get("Privileged") is False
            and host.get("PortBindings") in ({},None),
            "ORIGINAL_LOGIN_SECURITY_CHANGED")
    require(type(networks) is dict and len(networks)==1
            and type(mounts) is list and len(mounts)==2
            and type(env) is list and len(env)==11,
            "ORIGINAL_LOGIN_RUNTIME_SHAPE_CHANGED")
    print("R31_STAGE4_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING")

def private_log_status():
    if not BUILD_LOG.exists() and not BUILD_LOG.is_symlink():
        print("R31_STAGE4_EXISTING_TAG_BUILD_LOG=NOT_FOUND")
        return
    try:
        st=BUILD_LOG.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_gid==0
                and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1,
                "PRIVATE_BUILD_LOG_UNSAFE")
        require(st.st_size>0,"PRIVATE_BUILD_LOG_EMPTY")
        bst=BACKUP_ROOT.lstat()
        require(stat.S_ISDIR(bst.st_mode) and bst.st_uid==0
                and stat.S_IMODE(bst.st_mode)==0o700,
                "PRIVATE_BACKUP_ROOT_UNSAFE")
    except OSError:
        raise Stop("PRIVATE_BUILD_LOG_METADATA_UNAVAILABLE") from None
    # Content is not viewed. Existence alone never proves image provenance.
    print("R31_STAGE4_EXISTING_TAG_BUILD_LOG=FOUND_PRIVATE_NOT_READ")

def review_image():
    img=inspect("--type=image",IMAGE_TAG)
    image_id=img.get("Id")
    require(type(image_id) is str
            and re.fullmatch(r"sha256:[0-9a-f]{64}",image_id),
            "EXISTING_IMAGE_ID_NOT_VALID")
    require(image_id!=ORIGINAL_IMAGE,"EXISTING_TAG_POINTS_TO_ORIGINAL_LOGIN_IMAGE")
    cfg=img.get("Config") or {}
    labels=cfg.get("Labels") or {}
    env=cfg.get("Env") or []
    repo_tags=img.get("RepoTags") or []
    require(type(labels) is dict and type(env) is list
            and all(type(x) is str and "=" in x for x in env)
            and type(repo_tags) is list,
            "EXISTING_IMAGE_CONFIG_MALFORMED")
    require(IMAGE_TAG in repo_tags,"EXISTING_TAG_REPO_REFERENCE_MISMATCH")
    require(labels.get("org.opencontainers.image.revision")==CANDIDATE_SOURCE_SHA,
            "EXISTING_TAG_REVISION_LABEL_MISMATCH")
    require(cfg.get("User")=="10001:10001",
            "EXISTING_TAG_NONROOT_RUNTIME_MISMATCH")
    require(cfg.get("WorkingDir")=="/app",
            "EXISTING_TAG_WORKDIR_MISMATCH")
    cmd=cfg.get("Cmd")
    require(type(cmd) is list and cmd[:1]==["gunicorn"]
            and "app:app" in cmd,
            "EXISTING_TAG_GUNICORN_COMMAND_MISMATCH")
    exposed=cfg.get("ExposedPorts") or {}
    require(type(exposed) is dict and set(exposed)=={"8080/tcp"},
            "EXISTING_TAG_IMAGE_PORT_DECLARATION_MISMATCH")
    names=[x.split("=",1)[0] for x in env]
    require(len(names)==len(set(names)),"EXISTING_TAG_DUPLICATE_ENV_KEYS")
    require(any(x=="SBI_SOURCE_SHA="+CANDIDATE_SOURCE_SHA for x in env),
            "EXISTING_TAG_BUILD_SOURCE_ENV_MISMATCH")
    forbidden=("SBI_R31_PRIVATE_STAGING_ENABLED",
               "SBI_R31_11_3_RUNTIME_ENABLED",
               "SBI_R31_11_4_RUNTIME_ENABLED",
               "SBI_R31_INPLACE_RLS_ENABLED",
               "SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED",
               "SBI_R31_DB_STATUS_ENABLED",
               "SBI_R31_DB_STATUS_DSN_FILE")
    require(not any(x in names for x in forbidden),
            "EXISTING_TAG_UNAPPROVED_FEATURE_FLAGS_PRESENT")
    # Do not allow accidental credential baking in Config.Env.
    require(not any(x.upper().startswith("PG") or any(
        word in x.upper() for word in ("PASSWORD","TOKEN","PRIVATE_KEY","SECRET","API_KEY"))
        for x in names),"EXISTING_TAG_CREDENTIAL_ENV_KEY_DETECTED")
    require(not cfg.get("Volumes"),"EXISTING_TAG_UNEXPECTED_DECLARED_VOLUMES")
    print("R31_STAGE4_EXISTING_TAG=FOUND")
    print("R31_STAGE4_EXISTING_TAG_SOURCE=PASS_MATCHES_PREVIOUS_BUILD_COMMIT")
    print("R31_STAGE4_EXISTING_TAG_UID=PASS_10001_10001")
    print("R31_STAGE4_EXISTING_TAG_APP_COMMAND=PASS_GUNICORN")
    print("R31_STAGE4_EXISTING_TAG_ENV=PASS_NO_DBSTATUS_OR_STAGING_FLAGS")
    print("R31_STAGE4_EXISTING_TAG_IMAGE_ID="+image_id)
    private_log_status()
    print("R31_STAGE4_EXISTING_TAG=METADATA_MATCH_ONLY_PROVENANCE_REVIEW_PENDING")
    print("R31_STAGE4_EXISTING_TAG_REBUILD=NOT_PERFORMED")
    print("R31_STAGE4_APP_CUTOVER=NOT_PERFORMED")
    return 0

def main(sha):
    require(os.geteuid()==0,"ROOT_READONLY_METADATA_REQUIRED")
    verify_source(sha)
    original_runtime()
    return review_image()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    values=parser.parse_args()
    try:
        exit_code=main(values.source_sha)
    except Stop as exc:
        status=str(exc)
        print("STOP_R31_STAGE4_TAG_REVIEW="+(
            status if re.fullmatch(r"[A-Z0-9_]{3,110}",status)
            else "UNEXPECTED_REVIEW_REQUIRED"))
        exit_code=2
    except Exception:
        print("STOP_R31_STAGE4_TAG_REVIEW=UNEXPECTED_METADATA_FAILURE")
        exit_code=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(exit_code)

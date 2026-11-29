#!/usr/bin/env python3
"""R31 Stage4: read-only AWS login image SOURCE parity (original vs candidate).

No Docker runtime mutation, network access, SQL, secret reads, or build.
Compare claimed Git revisions to on-host Git blobs/Dockerfile COPY lists.
This does NOT attest image filesystem contents or prove browser parity.
The private U5J invoice/credit/GST QA service is a different deployment.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[2]
LOGIN="sbi-login-workspace"
OLD_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
CANDIDATE_IMAGE="sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555"
BUILD_SHA="5668d2f652c5e7ecc143604c44814f7122a852bf"
BUILD_TAG="sbi-r31-dbstatus-permanent:"+BUILD_SHA[:12]
ORIGINAL_DOCKERFILE="staging/aws_login_v150/Dockerfile"
CANDIDATE_DOCKERFILE="staging/aws_login_v150/Dockerfile.r31_permanent_admin_db_status_candidate"
ALLOW=("dashboard_source/","staging/aws_login_v150/","staging/railway_public/")
CRITICAL_UI={
    "dashboard_source/index.html",
    "dashboard_source/dashboard.js",
    "dashboard_source/dashboard_theme.css",
    "dashboard_source/login.html",
    "dashboard_source/login.js",
    "dashboard_source/login.css",
    "staging/aws_login_v150/workspace_ui.html",
    "staging/aws_login_v150/github_workstream_board.html",
    "staging/aws_login_v150/tower_theme.css",
}
class Stop(Exception): pass

def guard(cond, reason):
    if not cond:
        raise Stop(reason)

def command(*args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("DOCKER_GIT_METADATA_UNAVAILABLE") from None
    guard(p.returncode==0,"DOCKER_GIT_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace")

def git(*args):
    return command("git","-C",str(ROOT),*args)

def docker_inspect(kind,name):
    try:
        record=json.loads(command("/usr/bin/docker","inspect","--type="+kind,name))
    except ValueError:
        raise Stop("DOCKER_METADATA_INVALID") from None
    guard(type(record) is list and len(record)==1 and type(record[0]) is dict,
          "DOCKER_METADATA_INVALID")
    return record[0]

def get_revision(image, expected_id):
    guard(image.get("Id")==expected_id,"IMAGE_DIGEST_CHANGED")
    config=image.get("Config") or {}
    labels=config.get("Labels") or {}
    guard(type(labels) is dict,"IMAGE_LABELS_UNEXPECTED")
    rev=labels.get("org.opencontainers.image.revision")
    env=config.get("Env") or []
    guard(type(env) is list and all(type(x) is str and "=" in x for x in env),
          "IMAGE_ENVIRONMENT_SHAPE_INVALID")
    sha_env=[x.partition("=")[2] for x in env if x.startswith("SBI_SOURCE_SHA=")]
    guard(type(rev) is str and re.fullmatch(r"[a-f0-9]{40}",rev),
          "ORIGINAL_IMAGE_SOURCE_REVISION_UNAVAILABLE")
    guard(len(sha_env)==1 and sha_env[0]==rev,
          "ORIGINAL_IMAGE_SOURCE_ENV_LABEL_INCONSISTENT")
    return rev

def validate_live():
    names=command("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    matching=[name for name in names if LOGIN in name]
    guard(len(matching)==1,"ORIGINAL_LOGIN_NOT_UNIQUE")
    live=docker_inspect("container",matching[0])
    config=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    nets=(live.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=live.get("Mounts") or []
    env=config.get("Env") or []
    guard(live.get("Image")==OLD_IMAGE
          and live.get("Name","").lstrip("/")==matching[0]
          and (live.get("State") or {}).get("Running") is True,
          "ORIGINAL_LOGIN_IMAGE_OR_IDENTITY_CHANGED")
    guard(config.get("User")=="10001:10001"
          and host.get("ReadonlyRootfs") is True
          and host.get("Privileged") is False
          and host.get("PortBindings") in (None,{}),
          "ORIGINAL_LOGIN_SECURITY_CHANGED")
    guard(len(nets)==1 and len(mounts)==2 and len(env)==11,
          "ORIGINAL_LOGIN_SHAPE_CHANGED")
    guard(not any(m.get("Destination") in (
          "/var/run/postgresql","/run/secrets/r31-dbstatus.conninfo"
          ) for m in mounts),"ORIGINAL_LOGIN_PG_MOUNTS_UNEXPECTED")
    print("R31_STAGE4_PARITY_EXISTING_AWS_LOGIN=PASS_UNCHANGED_RUNNING")

def copy_sources(revision, dockerfile):
    # Source metadata comparison only; do not build, read secrets, or execute.
    try:
        data=git("show",revision+":"+dockerfile)
    except Stop:
        raise Stop("ORIGINAL_DOCKERFILE_SOURCE_NOT_AVAILABLE") from None
    paths=[]
    for line in data.splitlines():
        line=line.strip()
        if not line.startswith("COPY "): continue
        tokens=shlex.split(line)
        guard(len(tokens)>=3 and tokens[0]=="COPY"
              and not tokens[1].startswith("--"),
              "UNSUPPORTED_DOCKERFILE_COPY_SYNTAX")
        for source in tokens[1:-1]:
            guard(source.startswith(ALLOW)
                  and not any(ch in source for ch in ("..","$","*","?","[","]","\\")),
                  "DOCKERFILE_COPY_SOURCE_OUTSIDE_ALLOWLIST")
            paths.append(source)
    guard(len(paths)>=15 and len(set(paths))==len(paths),
          "SOURCE_DOCKERFILE_COPY_LIST_INVALID")
    return set(paths)

def blob_oid(rev,path):
    # Returns only Git blob hash, never file contents.
    try:
        oid=git("rev-parse",rev+":"+path).strip()
    except Stop:
        return None
    if not re.fullmatch(r"[a-f0-9]{40,64}",oid): return None
    return oid

def compare(old_sha):
    guard(re.fullmatch(r"[a-f0-9]{40}",old_sha) is not None,
          "ORIGINAL_SOURCE_REVISION_INVALID")
    for sha in (old_sha,BUILD_SHA):
        try:
            obj=git("cat-file","-t",sha).strip()
        except Stop:
            raise Stop("GIT_REVISION_OBJECT_UNAVAILABLE_LOCAL") from None
        guard(obj=="commit","SOURCE_REVISION_NOT_A_COMMIT")
    old_paths=copy_sources(old_sha,ORIGINAL_DOCKERFILE)
    new_paths=copy_sources(BUILD_SHA,CANDIDATE_DOCKERFILE)
    removed=sorted(old_paths-new_paths)
    added=sorted(new_paths-old_paths)
    changed=sorted(path for path in old_paths & new_paths
                   if blob_oid(old_sha,path)!=blob_oid(BUILD_SHA,path))
    missing_source=[path for path in new_paths if blob_oid(BUILD_SHA,path) is None]
    guard(not missing_source,"CANDIDATE_SOURCE_BLOBS_MISSING")
    print("R31_STAGE4_PARITY_OLD_DOCKER_COPY_FILES="+str(len(old_paths)))
    print("R31_STAGE4_PARITY_NEW_DOCKER_COPY_FILES="+str(len(new_paths)))
    print("R31_STAGE4_PARITY_REMOVED_FILES="+str(len(removed)))
    print("R31_STAGE4_PARITY_NEW_FILES="+str(len(added)))
    print("R31_STAGE4_PARITY_MODIFIED_FILES="+str(len(changed)))
    critical_modified=sorted(set(changed)&CRITICAL_UI)
    critical_removed=sorted(set(removed)&CRITICAL_UI)
    if critical_modified:
        print("R31_STAGE4_PARITY_CHANGED_UI_FILES="+",".join(critical_modified))
    if critical_removed:
        print("R31_STAGE4_PARITY_REMOVED_UI_FILES="+",".join(critical_removed))
    print("R31_STAGE4_PARITY_U5J_PRIVATE_MULTISITE=OUTSIDE_AWS_LOGIN_RELEASE_SCOPE")
    print("R31_STAGE4_PARITY_SOURCE_ONLY=NOT_IMAGE_FILESYSTEM_ATTESTED")
    if removed or critical_modified or critical_removed:
        print("R31_STAGE4_PARITY_RELEASE_DECISION=BLOCKED_PENDING_SOURCE_CHANGE_REVIEW")
    else:
        print("R31_STAGE4_PARITY_RELEASE_DECISION=SOURCE_SHAPE_ACCEPTABLE_FURTHER_REVIEW_REQUIRED")
    print("R31_STAGE4_PARITY_ROLLBACK_EXECUTION=NOT_TESTED")
    print("R31_STAGE4_DOCKER_MUTATIONS=NONE")
    print("R31_STAGE4_PERMANENT_CUTOVER=NOT_PERFORMED")

def main(sha):
    guard(os.geteuid()==0,"ROOT_READONLY_METADATA_REQUIRED")
    guard(re.fullmatch(r"[a-f0-9]{40}",sha) is not None,"INSPECTOR_SHA_INVALID")
    guard(git("rev-parse","HEAD").strip()==sha,"INSPECTOR_SOURCE_NOT_PINNED")
    guard(not git("status","--porcelain").strip(),"INSPECTOR_SOURCE_TREE_DIRTY")
    print("R31_STAGE4_PARITY_INSPECTOR_SOURCE=PASS_PINNED_CLEAN")
    validate_live()
    original=docker_inspect("image",OLD_IMAGE)
    candidate=docker_inspect("image",BUILD_TAG)
    guard(candidate.get("Id")==CANDIDATE_IMAGE,"CANDIDATE_IMAGE_CHANGED")
    old_sha=get_revision(original,OLD_IMAGE)
    new_sha=get_revision(candidate,CANDIDATE_IMAGE)
    guard(new_sha==BUILD_SHA,"CANDIDATE_SOURCE_REVISION_CHANGED")
    print("R31_STAGE4_PARITY_OLD_IMAGE_SOURCE=VALID_40CHAR_GIT_SHA")
    print("R31_STAGE4_PARITY_CANDIDATE_IMAGE_SOURCE=PASS_MATCHED_BUILD_SHA")
    compare(old_sha)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    values=parser.parse_args()
    try:
        main(values.source_sha)
        exitcode=0
    except Stop as exc:
        reason=str(exc)
        print("STOP_R31_STAGE4_PARITY="+(
              reason if re.fullmatch(r"[A-Z0-9_]{3,110}",reason)
              else "REVIEW_REQUIRED"))
        exitcode=2
    except Exception:
        print("STOP_R31_STAGE4_PARITY=UNEXPECTED_REVIEW_REQUIRED")
        exitcode=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(exitcode)

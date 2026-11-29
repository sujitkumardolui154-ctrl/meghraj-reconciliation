#!/usr/bin/env python3
"""R31 Stage 4 — owner-approved immutable image BUILD ONLY.

Run on EXISTING AWS host from exact clean SHA-pinned worktree with sudo.
MUTATES LOCAL DOCKER IMAGE STORE ONLY. Does not start, stop, create,
recreate, connect, or replace a container or network; does not query DB,
read DB secrets, or change Firebase/Caddy/financial permissions.

Build context is constructed from exactly the Dockerfile's COPY sources,
allowlisted by directory and verified to be ordinary checked-out files.
The entire Git repository and AWS credential files are NEVER a build context.
The created image is an *unreleased* candidate pending in-place cutover approval.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
DOCKERFILE=ROOT/"staging/aws_login_v150/Dockerfile.r31_permanent_admin_db_status_candidate"
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
SERVICE="sbi-login-workspace"
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
APPROVAL="AUTHORIZE_R31_BUILD_PERMANENT_IMAGE_ONLY"
APPROVED_DIRS=("dashboard_source/","staging/aws_login_v150/","staging/railway_public/")

class Stop(Exception): pass

def require(test, code):
    if not test: raise Stop(code)

def command(*args, timeout=30):
    try:
        result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=timeout,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("GIT_DOCKER_METADATA_UNAVAILABLE") from None
    require(result.returncode==0,"GIT_DOCKER_METADATA_COMMAND_FAILED")
    return result.stdout.decode("utf-8","replace")

def image_metadata(name):
    try:
        raw=command("/usr/bin/docker","image","inspect",name)
        items=json.loads(raw)
    except (ValueError,TypeError):
        raise Stop("DOCKER_IMAGE_METADATA_INVALID") from None
    require(type(items) is list and len(items)==1 and type(items[0]) is dict,
            "DOCKER_IMAGE_METADATA_INVALID")
    return items[0]

def verify_original(sha):
    require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"INVALID_SOURCE_SHA")
    require(command("git","-C",str(ROOT),"rev-parse","HEAD").strip()==sha,
            "SOURCE_HEAD_NOT_PINNED")
    require(not command("git","-C",str(ROOT),"status","--porcelain").strip(),
            "SOURCE_TREE_NOT_CLEAN")
    names=command("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    matches=[name for name in names if SERVICE in name]
    require(len(matches)==1,"ORIGINAL_LOGIN_NOT_UNIQUE_OR_RUNNING")
    try:
        info=json.loads(command("/usr/bin/docker","inspect",
                                "--type=container",matches[0]))
    except ValueError:
        raise Stop("ORIGINAL_CONTAINER_METADATA_INVALID") from None
    require(type(info) is list and len(info)==1 and type(info[0]) is dict,
            "ORIGINAL_CONTAINER_METADATA_INVALID")
    live=info[0]
    cfg=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    require(live.get("Name","").lstrip("/")==matches[0]
            and live.get("Image")==ORIGINAL_IMAGE
            and (live.get("State") or {}).get("Running") is True
            and cfg.get("User")=="10001:10001"
            and host.get("ReadonlyRootfs") is True
            and host.get("Privileged") is False,
            "ORIGINAL_LOGIN_RUNTIME_CHANGED")
    require(image_metadata(ORIGINAL_IMAGE).get("Id")==ORIGINAL_IMAGE,
            "ORIGINAL_ROLLBACK_IMAGE_NOT_AVAILABLE")
    require(BACKUP_ROOT.is_dir() and not BACKUP_ROOT.is_symlink(),
            "PRIVATE_RUNTIME_BACKUP_NOT_PRESENT")
    st=BACKUP_ROOT.stat()
    require(st.st_uid==0 and st.st_gid==0
            and stat.S_IMODE(st.st_mode)==0o700,
            "PRIVATE_BACKUP_ROOT_UNSAFE")
    generations=[]
    for d in BACKUP_ROOT.iterdir():
        if (d.is_dir() and not d.is_symlink()
                and d.name.startswith("before-dbstatus-")):
            required=("original-container.inspect.json",
                      "original-image.inspect.json",
                      "original-network.inspect.json")
            if all((d/f).is_file() and not (d/f).is_symlink()
                   and (d/f).stat().st_uid==0
                   and stat.S_IMODE((d/f).stat().st_mode)==0o600
                   for f in required):
                generations.append(d)
    require(bool(generations),"ORIGINAL_PRIVATE_INSPECT_BACKUP_MISSING")
    print("R31_STAGE4_BUILD_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING")
    print("R31_STAGE4_BUILD_PRIVATE_ROLLBACK_EVIDENCE=PASS_ROOT_ONLY")

def parse_copy_sources():
    require(DOCKERFILE.is_file() and not DOCKERFILE.is_symlink(),
            "STATUS_IMAGE_DOCKERFILE_MISSING_OR_SYMLINK")
    source=DOCKERFILE.read_text(encoding="utf-8")
    require("USER 10001:10001" in source
            and "COPY staging/aws_login_v150/r31_admin_database_status_readonly.py" in source
            and "psycopg[binary]" in source,
            "STATUS_IMAGE_SECURITY_CONTRACT_CHANGED")
    require("COPY staging/aws_login_v150/r31_stage_blueprint.py" not in source
            and "COPY staging/aws_login_v150/r31_inplace_single_route_qa.py" not in source,
            "STAGING_QA_SOURCE_IN_IMAGE_REFUSED")
    paths=[]
    for line in source.splitlines():
        line=line.strip()
        if not line.startswith("COPY "):
            continue
        tokens=shlex.split(line)
        require(len(tokens)>=3 and tokens[0]=="COPY","UNSUPPORTED_DOCKER_COPY")
        for name in tokens[1:-1]:
            require(name.startswith(APPROVED_DIRS)
                    and not any(x in name for x in ("*", "?", "[", "]", "$", "..","\\")),
                    "DOCKER_COPY_SOURCE_NOT_ALLOWED")
            path=ROOT/name
            require(path.is_file() and not path.is_symlink()
                    and not path.is_relative_to(ROOT/".git"),
                    "DOCKER_COPY_SOURCE_MISSING_OR_UNSAFE")
            parts=path.relative_to(ROOT).parts
            require(all(not (ROOT.joinpath(*parts[:i])).is_symlink()
                        for i in range(1,len(parts))),
                    "SOURCE_PARENT_SYMLINK_REFUSED")
            paths.append(name)
    require(20<=len(set(paths))<=50,"DOCKERFILE_COPY_LIST_REVIEW_REQUIRED")
    return source,sorted(set(paths))

def build_image(sha):
    tag="sbi-r31-dbstatus-permanent:"+sha[:12]
    present=subprocess.run(["/usr/bin/docker","image","inspect",tag],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                           timeout=12,check=False)
    require(present.returncode != 0,"IMAGE_TAG_ALREADY_EXISTS_STOP")
    dockerfile, names=parse_copy_sources()
    print("R31_STAGE4_BUILD_CONTEXT=EXACT_DOCKERFILE_COPY_FILES_ONLY")
    print("R31_STAGE4_BUILD_CONTEXT_FILE_COUNT="+str(len(names)))
    print("R31_STAGE4_BUILD_CONTEXT_SECRET_FILES=NOT_INCLUDED")
    print("R31_STAGE4_BUILD_OPERATION=APPROVED_IMAGE_STORE_WRITE_ONLY")
    print("R31_STAGE4_BUILD_EXISTING_CONTAINER=UNCHANGED_BEFORE_BUILD")
    try:
        given=input("Type "+APPROVAL+" to build image only: ")
    except EOFError:
        raise Stop("BUILD_ONLY_APPROVAL_MISSING") from None
    require(given==APPROVAL,"BUILD_ONLY_APPROVAL_MISSING")
    verify_original(sha)
    with tempfile.TemporaryDirectory(prefix="r31-status-build-") as directory:
        ctx=Path(directory)
        (ctx/"Dockerfile").write_text(dockerfile,encoding="utf-8")
        os.chmod(ctx/"Dockerfile",0o600)
        for path in names:
            dest=ctx/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            with open(ROOT/path,"rb") as src,open(dest,"xb") as out:
                while True:
                    b=src.read(1024*1024)
                    if not b: break
                    out.write(b)
            dest.chmod(0o644)
        # Never insert AWS host files, .git, context-level secrets or a broad
        # repository copy into the Docker daemon build context.
        args=["/usr/bin/docker","build",
              "--file",str(ctx/"Dockerfile"),
              "--build-arg","SBI_SOURCE_SHA="+sha,
              "--tag",tag,str(ctx)]
        # Build log may include package metadata. Store only on private host.
        log=BACKUP_ROOT/("status-image-build-"+sha[:12]+".log")
        fd=os.open(log,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:
            with os.fdopen(fd,"wb") as out:
                try:
                    result=subprocess.run(args,stdout=out,stderr=subprocess.STDOUT,
                                          timeout=900,check=False)
                except (OSError,subprocess.TimeoutExpired):
                    raise Stop("IMAGE_BUILD_INTERRUPTED_REVIEW_ROOT_ONLY_LOG") from None
        except BaseException:
            raise
        require(result.returncode==0,"IMAGE_BUILD_FAILED_REVIEW_ROOT_ONLY_LOG")
    built=image_metadata(tag)
    require(re.fullmatch(r"sha256:[0-9a-f]{64}",str(built.get("Id"))) is not None,
            "BUILT_IMAGE_DIGEST_INVALID")
    cfg=built.get("Config") or {}
    labels=cfg.get("Labels") or {}
    require(cfg.get("User")=="10001:10001"
            and labels.get("org.opencontainers.image.revision")==sha,
            "BUILT_IMAGE_IDENTITY_CONTRACT_INVALID")
    verify_original(sha)
    print("R31_STAGE4_CANDIDATE_IMAGE_BUILT=PASS")
    print("R31_STAGE4_CANDIDATE_IMAGE_ID="+str(built["Id"]))
    print("R31_STAGE4_CANDIDATE_IMAGE_SOURCE_REVISION=PINNED_40CHAR_SHA")
    print("R31_STAGE4_CANDIDATE_IMAGE_UID=10001_10001")
    print("R31_STAGE4_OLD_LOGIN_RUNNING_IMAGE=UNCHANGED")
    print("R31_STAGE4_DOCKER_NEW_CONTAINER=NOT_CREATED")
    print("R31_STAGE4_CADDY_FIREBASE_ROUTES=NOT_CHANGED")
    print("R31_STAGE4_PG_SOCKET_SECRET_MOUNTS=NOT_ADDED")
    print("R31_STAGE4_PERMANENT_CUTOVER=NOT_AUTHORIZED")
    return 0

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    require(os.geteuid()==0,"HOST_ROOT_APPROVAL_REQUIRED")
    verify_original(args.source_sha)
    return build_image(args.source_sha)

if __name__=="__main__":
    try:
        rc=main()
    except Stop as exc:
        value=str(exc)
        print("STOP_R31_STAGE4_BUILD="+(
            value if re.fullmatch("[A-Z0-9_]{3,96}",value)
            else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_STAGE4_BUILD=UNEXPECTED_OPERATOR_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)

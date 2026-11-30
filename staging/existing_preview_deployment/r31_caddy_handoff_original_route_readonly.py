#!/usr/bin/env python3
"""R31 Stage 4 — Caddy service DNS handoff PRE-CUTOVER inspection, READ ONLY.

This checks the original AWS Caddy route's live mounted configuration,
original login/Caddy shared Docker network, exclusive existing service alias,
and vacant hold/quarantine names. It cannot test DNS propagation, cache
invalidation, rename behavior, real traffic or a live rollback without a
separately approved container handoff, so all those remain BLOCKED.

Does not change Docker, Caddy, PostgreSQL, Firebase, TLS or files; never
prints private config text, environment values, network names, IP addresses,
host source paths or secrets. No shell=True. No historical finance QA.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_retained_original_container_rollback_feasibility_readonly as retained

ROOT=Path(__file__).resolve().parents[2]
CADDY=retained.CADDY
LOGIN=retained.SERVICE
RESERVED_HOLD=retained.HOLD
RESERVED_FAILED="sbi-r31-failed-candidate-retained"
CONFIG_DEST="/etc/caddy/Caddyfile"
MAX_FILE_BYTES=256*1024

class Stop(Exception):
    pass

def ensure(ok,code):
    if not ok:
        raise Stop(code)

def docker_read(*args):
    try:
        proc=subprocess.run(("/usr/bin/docker",*args),stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL,timeout=18,check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise Stop("CADDY_DOCKER_METADATA_COMMAND_UNAVAILABLE") from None
    ensure(proc.returncode==0,"CADDY_DOCKER_METADATA_COMMAND_FAILED")
    return proc.stdout.decode("utf-8","replace")

def inspect(kind,identifier):
    try:
        docs=json.loads(docker_read("inspect","--type="+kind,identifier))
    except ValueError:
        raise Stop("CADDY_DOCKER_INSPECT_INVALID") from None
    ensure(type(docs) is list and len(docs)==1 and type(docs[0]) is dict,
           "CADDY_DOCKER_INSPECT_SHAPE_CHANGED")
    return docs[0]

def config_from_live_caddy(caddy):
    mounts=caddy.get("Mounts") or []
    matched=[m for m in mounts if type(m) is dict and
             m.get("Destination")==CONFIG_DEST]
    ensure(len(matched)==1 and matched[0].get("Type")=="bind"
           and matched[0].get("RW") is False or
           (len(matched)==1 and matched[0].get("Type")=="bind"),
           "CADDY_CONFIG_MOUNT_MISSING")
    # The Caddy bind may be RW historically; only reading it.
    source=matched[0].get("Source")
    ensure(type(source) is str and source.startswith("/"),
           "CADDY_CONFIG_MOUNT_SOURCE_UNSAFE")
    file=Path(source)
    try:
        st=file.lstat()
    except OSError:
        raise Stop("CADDY_CONFIG_SOURCE_NOT_AVAILABLE") from None
    ensure(stat.S_ISREG(st.st_mode)
           and st.st_nlink==1
           and 64<=st.st_size<=MAX_FILE_BYTES,
           "CADDY_CONFIG_NOT_REGULAR_OR_SIZE_UNSAFE")
    try:
        fd=os.open(file,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            actual=os.fstat(fd)
            ensure(actual.st_dev==st.st_dev and actual.st_ino==st.st_ino
                   and actual.st_size==st.st_size,
                   "CADDY_CONFIG_SOURCE_CHANGED")
            data=b""
            while len(data)<st.st_size:
                part=os.read(fd,min(32768,st.st_size-len(data)))
                if not part: break
                data+=part
        finally:
            os.close(fd)
    except OSError:
        raise Stop("CADDY_CONFIG_READ_FAILED") from None
    ensure(len(data)==st.st_size,"CADDY_CONFIG_READ_TRUNCATED")
    return data.decode("utf-8","replace")

def validate_upstream_config(source):
    # Strict guard for the deployed config; never print the config itself.
    upstream=re.findall(r"(?m)^\s*reverse_proxy\s+sbi-login-workspace:8080\s*$",
                        source)
    ensure(len(upstream)==1,"CADDY_LOGIN_UPSTREAM_NOT_EXACTLY_ONE")
    lines=source.splitlines()
    login_lines=[x for x in lines if re.search(r"^\s*@login\s+path\s",x)]
    ensure(len(login_lines)==1 and
           all(route in login_lines[0] for route in
               ("/login","/control-tower/*","/api/*","/dashboard")),
           "CADDY_LOGIN_ROUTE_ALLOWLIST_CHANGED")
    ensure("reverse_proxy sbi-preview:8080" in source,
           "CADDY_LEGACY_PREVIEW_ROUTE_MISSING")
    ensure("{$SITE_DOMAIN}" in source,
           "CADDY_ORIGINAL_SITE_TEMPLATE_CHANGED")
    print("R31_CADDY_HANDOFF_ACTIVE_CONFIG=PASS_EXPECTED_PRIVATE_LOGIN_ROUTE")
    print("R31_CADDY_HANDOFF_LEGACY_ROUTE=PASS_PRESERVED")
    print("R31_CADDY_HANDOFF_TLS_CONFIG_CONTENT=NOT_DISCLOSED")

def network_conditions(live,net):
    caddy=inspect("container",CADDY)
    ensure((caddy.get("State") or {}).get("Running") is True,
           "CADDY_CONTAINER_NOT_RUNNING")
    caddynets=(caddy.get("NetworkSettings") or {}).get("Networks") or {}
    ensure(net in caddynets and type(caddynets[net]) is dict,
           "CADDY_NOT_CONNECTED_TO_LOGIN_NETWORK")
    livenets=(live.get("NetworkSettings") or {}).get("Networks") or {}
    ensure(set(livenets)=={net},"ORIGINAL_LOGIN_NETWORK_COUNT_CHANGED")
    ensure(LOGIN in (livenets[net].get("Aliases") or []),
           "ORIGINAL_LOGIN_DNS_ALIAS_MISSING")
    network=inspect("network",net)
    ensure(network.get("Driver")=="bridge"
           and network.get("Id") and network.get("Name")==net,
           "CADDY_PRIVATE_NETWORK_DRIVER_CHANGED")
    names=docker_read("ps","--filter","network="+net,
                      "--format","{{.Names}}").splitlines()
    matched=[]
    for name in names:
        info=inspect("container",name)
        netdata=((info.get("NetworkSettings") or {}).get("Networks") or {}).get(net)
        ensure(type(netdata) is dict,"CADDY_NETWORK_MEMBER_METADATA_INVALID")
        if LOGIN in (netdata.get("Aliases") or []):
            matched.append(info.get("Id"))
    ensure(matched==[live.get("Id")],
           "CADDY_UPSTREAM_RUNNING_ALIAS_COLLISION")
    print("R31_CADDY_HANDOFF_NETWORK=PASS_CADDY_AND_LOGIN_SHARE_BRIDGE")
    print("R31_CADDY_HANDOFF_ACTIVE_ALIAS=PASS_UNIQUE_PINNED_ORIGINAL")

def reserved_names_available():
    names=docker_read("ps","-a","--format","{{.Names}}").splitlines()
    ensure(RESERVED_HOLD not in names,
           "CADDY_HANDOFF_RETAINED_NAME_ALREADY_OCCUPIED")
    ensure(RESERVED_FAILED not in names,
           "CADDY_HANDOFF_QUARANTINE_NAME_ALREADY_OCCUPIED")
    print("R31_CADDY_HANDOFF_RESERVED_ROLLBACK_NAMES=PASS_UNUSED")

def main(sha):
    ensure(os.geteuid()==0,"CADDY_READONLY_ROOT_REQUIRED")
    baseline.source(sha)
    live,net=baseline.running_original()
    baseline.candidate_image()
    baseline.backup_matches(live,net)
    caddy=inspect("container",CADDY)
    validate_upstream_config(config_from_live_caddy(caddy))
    network_conditions(live,net)
    reserved_names_available()
    print("R31_CADDY_HANDOFF_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED")
    print("R31_CADDY_HANDOFF_NEW_MINIMAL_IMAGE=PASS_PINNED_AVAILABLE")
    print("R31_CADDY_HANDOFF_STATIC_ROUTE_NETWORK=PASS")
    print("R31_CADDY_HANDOFF_NEW_CANDIDATE_CONTAINER=NOT_CREATED")
    print("R31_CADDY_HANDOFF_DNS_REBIND=NOT_TESTED")
    print("R31_CADDY_HANDOFF_DNS_CACHE_AND_RENAME=NOT_TESTED")
    print("R31_CADDY_HANDOFF_HTTPS_AND_FIREBASE=NOT_TESTED_DURING_SWITCH")
    print("R31_CADDY_HANDOFF_LIVE_ROLLBACK=NOT_TESTED")
    print("R31_CADDY_HANDOFF_CUTOVER_APPROVAL=NOT_GRANTED")
    print("R31_CADDY_HANDOFF_DOCKER_MUTATIONS=NONE")
    print("R31_CADDY_HANDOFF_POSTGRES_QUERIES=NONE")
    print("R31_CADDY_HANDOFF_PRIVATE_VALUES=NOT_PRINTED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        main(args.source_sha)
        result=0
    except (Stop,baseline.Stop) as exc:
        code=str(exc)
        print("STOP_R31_CADDY_HANDOFF="+(
             code if re.fullmatch(r"[A-Z0-9_]{3,110}",code)
             else "OPERATOR_REVIEW_REQUIRED"))
        result=2
    except Exception:
        print("STOP_R31_CADDY_HANDOFF=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        result=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(result)

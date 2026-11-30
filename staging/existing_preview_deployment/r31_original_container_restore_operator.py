#!/usr/bin/env python3
"""R31 retained-original container RESTORE operator.

DEFAULT PRE-CUTOVER MODE: --mode preflight, READ ONLY.
POST-CUTOVER ONLY: --mode restore; separately approved operator explicitly
types full authorization. RESTORE WILL STOP+REMOVE ONLY the PINNED new login
container, quarantine it for investigation, rename the HELD original back
 to its previous name and start it.
No shell commands, database SQL, finance writes, Caddy editing or secret export.

This is source-prepared, NOT a tested live rollback. The operator must obtain
independent change approval and preserve an external emergency access path.
Do not run --mode restore until an authorized cutover has actually occurred.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_retained_original_container_rollback_feasibility_readonly as feasibility

ROOT=Path(__file__).resolve().parents[2]
OLD=baseline.ORIGINAL_IMAGE
NEW=baseline.CANDIDATE_IMAGE
HOLD=feasibility.HOLD
QUARANTINE="sbi-r31-failed-candidate-retained"
ALIAS=feasibility.SERVICE
CADDY=feasibility.CADDY
BACKUPS=baseline.BACKUP_ROOT
LOCK=Path("/run/lock/sbi-r31-status-restore.lock")
APPROVAL="AUTHORIZE_R31_RESTORE_RETAINED_ORIGINAL_ONLY"

class Stop(Exception): pass

def check(ok,reason):
    if not ok:
        raise Stop(reason)

def read_command(*parts):
    try:
        p=subprocess.run(parts,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=18,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("RESTORE_METADATA_COMMAND_UNAVAILABLE") from None
    check(p.returncode==0,"RESTORE_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace").strip()

def inspect(kind, value):
    try:
        d=json.loads(read_command("/usr/bin/docker","inspect","--type="+kind,value))
    except ValueError:
        raise Stop("RESTORE_DOCKER_INSPECT_INVALID") from None
    check(type(d) is list and len(d)==1 and type(d[0]) is dict,
          "RESTORE_DOCKER_INSPECT_INVALID")
    return d[0]

def source(sha):
    check(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"RESTORE_SOURCE_SHA_INVALID")
    check(read_command("git","-C",str(ROOT),"rev-parse","HEAD")==sha,
          "RESTORE_SOURCE_REVISION_CHANGED")
    check(not read_command("git","-C",str(ROOT),"status","--porcelain"),
          "RESTORE_SOURCE_DIRTY")
    print("R31_RESTORE_SOURCE=PASS_PINNED_CLEAN")

def protected_generations():
    try:
        st=BACKUPS.lstat()
    except OSError:
        raise Stop("RESTORE_PRIVATE_BACKUP_MISSING") from None
    check(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==0
          and stat.S_IMODE(st.st_mode)==0o700,
          "RESTORE_PRIVATE_BACKUP_ROOT_UNSAFE")
    generations=[]
    for sub in BACKUPS.iterdir():
        if not sub.name.startswith("before-dbstatus-"):continue
        st=sub.lstat()
        check(stat.S_ISDIR(st.st_mode) and st.st_uid==0
              and st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o700,
              "RESTORE_PRIVATE_BACKUP_GENERATION_UNSAFE")
        data=[baseline.private_json(sub/name,sub) for name in baseline.BACKUP_NAMES]
        if data[0].get("Image")==OLD and data[1].get("Id")==OLD:
            generations.append(data)
    check(bool(generations),"RESTORE_ORIGINAL_BACKUP_NOT_FOUND")
    return generations

def old_backup_for_held(held):
    identities=[(row[0],row[1],row[2]) for row in protected_generations()
                if row[0].get("Id")==held.get("Id")]
    check(len(identities)==1,"RESTORE_ORIGINAL_ID_BACKUP_AMBIGUOUS")
    return identities[0]

def validate_original(held,old):
    config=held.get("Config") or {}
    host=held.get("HostConfig") or {}
    backup_config=old.get("Config") or {}
    backup_host=old.get("HostConfig") or {}
    check(held.get("Name","").lstrip("/")==HOLD,
          "RESTORE_HELD_ORIGINAL_NAME_WRONG")
    check(held.get("Image")==OLD
          and old.get("Image")==OLD
          and held.get("Id")==old.get("Id"),
          "RESTORE_HELD_ORIGINAL_ID_OR_IMAGE_CHANGED")
    check(config==backup_config,"RESTORE_ORIGINAL_CONFIG_CHANGED")
    check(host==backup_host,"RESTORE_ORIGINAL_HOSTCONFIG_CHANGED")
    check(held.get("Mounts")==old.get("Mounts"),
          "RESTORE_ORIGINAL_MOUNT_PROFILE_CHANGED")
    state=held.get("State") or {}
    check(state.get("Running") is False
          and state.get("Paused") is not True
          and state.get("Dead") is not True,
          "RESTORE_HELD_ORIGINAL_NOT_STOPPED")
    names=(held.get("NetworkSettings") or {}).get("Networks") or {}
    old_networks=(old.get("NetworkSettings") or {}).get("Networks") or {}
    check(len(names)==len(old_networks)==1
          and set(names)==set(old_networks),
          "RESTORE_ORIGINAL_NETWORK_MISSING")
    net=next(iter(names))
    check(ALIAS in (names[net].get("Aliases") or []),
          "RESTORE_ORIGINAL_SERVICE_ALIAS_MISSING")
    mounts=held.get("Mounts") or []
    check(len(mounts)==2 and
          all(m.get("Type")=="bind" for m in mounts),
          "RESTORE_ORIGINAL_MOUNTS_NOT_TWO_BINDS")
    for mount in mounts:
        name=mount.get("Source")
        check(type(name) is str and name.startswith("/"),
              "RESTORE_ORIGINAL_BIND_SOURCE_UNSAFE")
        try: info=os.lstat(name)
        except OSError:
            raise Stop("RESTORE_ORIGINAL_BIND_SOURCE_MISSING") from None
        check(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode),
              "RESTORE_ORIGINAL_BIND_SOURCE_TYPE_CHANGED")
    return net

def validate_candidate(live,original_name,net):
    check(live.get("Name","").lstrip("/")==original_name
          and live.get("Image")==NEW
          and (live.get("State") or {}).get("Running") is True,
          "RESTORE_LIVE_CANDIDATE_IDENTITY_CHANGED")
    config=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    env=config.get("Env") or []
    keys={x.split("=",1)[0]:x.split("=",1)[1]
          for x in env if type(x) is str and "=" in x}
    check(config.get("User")=="10001:10001"
          and host.get("ReadonlyRootfs") is True
          and host.get("Privileged") is False
          and host.get("PortBindings") in (None,{}),
          "RESTORE_CANDIDATE_SECURITY_PROFILE_CHANGED")
    check(keys.get("SBI_R31_DB_STATUS_ENABLED")=="admin-readonly-metadata-v1"
          and keys.get("SBI_R31_DB_STATUS_DSN_FILE")
          =="/run/secrets/r31-dbstatus.conninfo",
          "RESTORE_CANDIDATE_STATUS_FEATURE_FLAGS_MISSING")
    networks=(live.get("NetworkSettings") or {}).get("Networks") or {}
    check(set(networks)=={net} and ALIAS in (networks[net].get("Aliases") or []),
          "RESTORE_CANDIDATE_CADDY_DNS_CHANGED")
    binds=live.get("Mounts") or []
    by_dst={m.get("Destination"):m for m in binds}
    check(len(binds)==4 and len(by_dst)==4
          and by_dst.get("/var/run/postgresql",{}).get("RW") is False
          and by_dst.get("/run/secrets/r31-dbstatus.conninfo",{}).get("RW") is False,
          "RESTORE_CANDIDATE_STATUS_MOUNTS_UNEXPECTED")
    check(by_dst["/var/run/postgresql"].get("Source")=="/var/run/postgresql"
          and by_dst["/run/secrets/r31-dbstatus.conninfo"].get("Source")
          =="/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo",
          "RESTORE_CANDIDATE_STATUS_MOUNT_SOURCES_CHANGED")
    return True

def state_after_cutover():
    check(inspect("image",OLD).get("Id")==OLD,
          "RESTORE_ORIGINAL_IMAGE_NOT_AVAILABLE")
    check(inspect("image",baseline.CANDIDATE_TAG).get("Id")==NEW,
          "RESTORE_CANDIDATE_IMAGE_NOT_AVAILABLE")
    held=inspect("container",HOLD)
    old,old_image,old_network=old_backup_for_held(held)
    net=validate_original(held,old)
    original_name=old.get("Name","").lstrip("/")
    check(bool(original_name) and ALIAS in original_name
          and original_name!=HOLD,
          "RESTORE_ORIGINAL_CONTAINER_NAME_UNEXPECTED")
    live=inspect("container",original_name)
    validate_candidate(live,original_name,net)
    check(old_image.get("Id")==OLD
          and old_network.get("Name")==net,
          "RESTORE_NETWORK_OR_IMAGE_BACKUP_CHANGED")
    network=inspect("network",net)
    check(network.get("Id")==old_network.get("Id"),
          "RESTORE_DOCKER_NETWORK_CHANGED")
    caddy=inspect("container",CADDY)
    check((caddy.get("State") or {}).get("Running") is True
          and net in ((caddy.get("NetworkSettings") or {}).get("Networks") or {}),
          "RESTORE_CADDY_NETWORK_NOT_AVAILABLE")
    # Fail if any other running container has the Caddy service alias.
    running=read_command("/usr/bin/docker","ps","--filter","network="+net,
                         "--format","{{.Names}}").splitlines()
    matches=0
    for name in running:
        obj=inspect("container",name)
        alias=((obj.get("NetworkSettings") or {}).get("Networks") or {}).get(net,{})
        if ALIAS in (alias.get("Aliases") or []):
            check(obj.get("Id")==live.get("Id"),
                  "RESTORE_CADDY_SERVICE_ALIAS_NOT_EXCLUSIVE")
            matches+=1
    check(matches==1,"RESTORE_CADDY_SERVICE_ALIAS_NOT_UNIQUE")
    names=read_command("/usr/bin/docker","ps","-a",
                       "--format","{{.Names}}").splitlines()
    check(QUARANTINE not in names,
          "RESTORE_CANDIDATE_QUARANTINE_SLOT_OCCUPIED")
    print("R31_RESTORE_QUARANTINE_NAME=PASS_UNUSED")
    print("R31_RESTORE_POSTCUTOVER_ORIGINAL=PASS_STOPPED_INTACT")
    print("R31_RESTORE_POSTCUTOVER_CANDIDATE=PASS_RUNNING_EXACT_IMAGE")
    print("R31_RESTORE_POSTCUTOVER_FIREBASE_WORKSPACE=PASS_ORIGINAL_MOUNTS")
    print("R31_RESTORE_POSTCUTOVER_CADDY=PASS_NETWORK_ALIAS")
    return held,live,original_name

def restore_actions(candidate_id,original_id,original_name):
    # Pure command planning: no Docker call, no shell and no secret values.
    check(re.fullmatch(r"[a-f0-9]{64}",candidate_id or "") is not None
          and re.fullmatch(r"[a-f0-9]{64}",original_id or "") is not None,
          "RESTORE_CONTAINER_ID_FORMAT_CHANGED")
    check(candidate_id!=original_id,"RESTORE_CONTAINER_IDS_NOT_DISTINCT")
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,150}",
                       original_name or "") is not None,
          "RESTORE_ORIGINAL_NAME_UNSAFE")
    return (
        ("stop","--time","12",candidate_id),
        ("rename",candidate_id,QUARANTINE),
        ("rename",original_id,original_name),
        ("start",original_id),
    )

def docker_change(*args):
    try:
        p=subprocess.run(("/usr/bin/docker",*args),
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL,
                         timeout=45,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("RESTORE_DOCKER_CHANGE_UNCONFIRMED_OPERATOR_REVIEW") from None
    check(p.returncode==0,"RESTORE_DOCKER_CHANGE_NONZERO_OPERATOR_REVIEW")

def restore(sha):
    # --restore MUST be separately approved, AFTER a real sanctioned cutover.
    source(sha)
    held,active,name=state_after_cutover()
    print("R31_RESTORE_EXECUTION=REQUIRES_FRESH_EXPLICIT_APPROVAL")
    try:
        phrase=input("Type "+APPROVAL+" to restore original: ")
    except EOFError:
        raise Stop("RESTORE_AUTHORIZATION_MISSING") from None
    check(phrase==APPROVAL,"RESTORE_AUTHORIZATION_MISSING")
    fd=os.open(LOCK,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Never act on previously validated containers after drift.
        held2,active2,name2=state_after_cutover()
        check(name==name2 and held2.get("Id")==held.get("Id")
              and active2.get("Id")==active.get("Id"),
              "RESTORE_DOCKER_CONTAINERS_CHANGED_AFTER_APPROVAL")
        commands=restore_actions(active2["Id"],held2["Id"],name)
        print("R31_RESTORE_STAGE=STOP_ONLY_PINNED_NEW_CANDIDATE")
        docker_change(*commands[0])
        # The new candidate must be fully stopped before removing it.
        stopped=inspect("container",active2["Id"])
        check((stopped.get("State") or {}).get("Running") is False,
              "RESTORE_NEW_CANDIDATE_STOP_UNVERIFIED")
        print("R31_RESTORE_STAGE=QUARANTINE_PINNED_STOPPED_CANDIDATE")
        docker_change(*commands[1])
        print("R31_RESTORE_STAGE=RENAME_RETAINED_ORIGINAL")
        docker_change(*commands[2])
        print("R31_RESTORE_STAGE=START_ORIGINAL_IMAGE")
        docker_change(*commands[3])
        restored=inspect("container",held2["Id"])
        check(restored.get("Image")==OLD
              and restored.get("Name","").lstrip("/")==name
              and (restored.get("State") or {}).get("Running") is True,
              "RESTORE_ORIGINAL_RESTART_NOT_CONFIRMED")
        restored_net=(restored.get("NetworkSettings") or {}).get("Networks") or {}
        check(len(restored_net)==1 and
              ALIAS in (next(iter(restored_net.values())).get("Aliases") or []),
              "RESTORE_ORIGINAL_CADDY_ALIAS_AFTER_RESTART_UNVERIFIED")
        quarantined=inspect("container",active2["Id"])
        check(quarantined.get("Name","").lstrip("/")==QUARANTINE
              and quarantined.get("Image")==NEW
              and (quarantined.get("State") or {}).get("Running") is False,
              "RESTORE_CANDIDATE_QUARANTINE_NOT_VERIFIED")
        print("R31_RESTORE_ORIGINAL_CONTAINER=PASS_RESTARTED_SAME_ID")
        print("R31_RESTORE_FAILED_CANDIDATE=STOPPED_RETAINED_NOT_DELETED")
        print("R31_RESTORE_CADDY_HTTPS_LOGIN=REQUIRES_SEPARATE_EXTERNAL_CHECK")
        print("R31_RESTORE_DATABASE_FINANCIAL_WRITES=NONE")
    finally:
        os.close(fd)

def preflight(sha):
    baseline.source(sha)
    live,net=baseline.running_original()
    old=baseline.inspect("image",OLD)
    check(old.get("Id")==OLD,"PREFLIGHT_ORIGINAL_IMAGE_MISSING")
    baseline.candidate_image()
    baseline.backup_matches(live,net)
    print("R31_RESTORE_SOURCE_PREPARATION=PASS_STATIC_PREFLIGHT")
    print("R31_RESTORE_CURRENT_STATE=PRE_CUTOVER")
    print("R31_RESTORE_POSTCUTOVER_CONDITIONS=NOT_APPLICABLE")
    print("R31_RESTORE_EXECUTABLE_ROLLBACK=SOURCE_ONLY_NOT_EXECUTED")
    print("R31_RESTORE_DOCKER_MODIFICATIONS=NONE")

def self_test():
    # No live Docker or secrets. Test immutable identity and that the staged
    # command sequence keeps both original and failed candidate containers.
    new_id="a"*64
    old_id="b"*64
    actions=restore_actions(new_id,old_id,"sbi-login-workspace")
    check(actions==(
       ("stop","--time","12",new_id),
       ("rename",new_id,QUARANTINE),
       ("rename",old_id,"sbi-login-workspace"),
       ("start",old_id),
    ),"RESTORE_SEQUENCE_CHANGED")
    check(not any(a[0]=="rm" for a in actions)
          and not any(a[0]=="stop" and old_id in a for a in actions),
          "RESTORE_ACTIONS_NOT_RETAINING_ORIGINAL")
    check(OLD!=NEW and HOLD!=ALIAS and QUARANTINE!=HOLD
          and QUARANTINE!=ALIAS,"RESTORE_IDENTITY_CONSTANTS_INVALID")
    print("R31_RESTORE_SOURCE_SELF_TEST=PASS_OFFLINE_GUARDED_COMMAND_SEQUENCE")
    print("R31_RESTORE_RETENTION=KEEP_BOTH_CONTAINERS")
    print("R31_RESTORE_LIVE_EXECUTION=NOT_TESTED")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha")
    parser.add_argument("--mode",choices=("preflight","restore","self-test"),
                        default="preflight")
    args=parser.parse_args()
    if args.mode=="self-test":
        self_test()
        return
    check(os.geteuid()==0,"RESTORE_ROOT_OPERATOR_REQUIRED")
    check(bool(args.source_sha),"RESTORE_SOURCE_SHA_REQUIRED")
    if args.mode=="preflight":
        preflight(args.source_sha)
    else:
        restore(args.source_sha)

if __name__=="__main__":
    try:
        main()
        rc=0
    except (Stop,baseline.Stop) as exc:
        reason=str(exc)
        print("STOP_R31_RESTORE="+(
             reason if re.fullmatch(r"[A-Z0-9_]{3,110}",reason)
             else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_RESTORE=UNEXPECTED_OPERATOR_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)

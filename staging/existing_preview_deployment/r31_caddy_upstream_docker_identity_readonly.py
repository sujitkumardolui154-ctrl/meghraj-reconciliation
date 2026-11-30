#!/usr/bin/env python3
"""R31 Stage 4: mounted Caddy @login upstream to Docker identity, READ ONLY.

Prior AWS source result: exactly one direct @login reverse_proxy endpoint, but
NOT the original sbi-login-workspace. Determine whether it corresponds to a
running OTHER Docker endpoint on Caddy's existing shared bridge network,
the legacy preview, a duplicate alias, or is unresolved/unsupported.

No HTTP requests, DNS requests, DB SQL, Docker mutation, Caddy reload or
disclosure of upstream address, network name, container name/image, config,
env, secret, credential or mount source. The mounted file may differ from
the LIVE IN-MEMORY Caddy config. Never authorize cutover from this result.
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import re
from pathlib import Path

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_caddy_handoff_original_route_readonly as caddy
import r31_caddy_login_handler_target_readonly as login

ROOT=Path(__file__).resolve().parents[2]
MAX_MEMBERS=90
MAX_CADDY_NETWORKS=6
LEGACY_NAME="aws_lightsail-sbi-preview-1"
LEGACY_ALIAS="sbi-preview"

class Stop(Exception): pass

def require(test,reason):
    if not test:raise Stop(reason)

def member_data(container,network):
    nets=(container.get("NetworkSettings") or {}).get("Networks") or {}
    ep=nets.get(network)
    if not isinstance(ep,dict):
        return None
    host=container.get("Name","").lstrip("/").lower()
    labels={str(x).lower() for x in (ep.get("Aliases") or [])}
    labels.add(host)
    ip=str(ep.get("IPAddress") or "").strip().lower()
    return {"id":container.get("Id"),"name":host,"aliases":labels,"ip":ip,
            "running":(container.get("State") or {}).get("Running") is True}

def match_hostname(host,container,network):
    ep=member_data(container,network)
    if ep is None:return False
    if host in ep["aliases"]:return True
    try:
        return ep["ip"]!="" and ipaddress.ip_address(host)==ipaddress.ip_address(ep["ip"])
    except ValueError:
        return False

def classify_target(host,port,original,caddy_container,others,network):
    require(isinstance(host,str) and host!="" and type(port) is int,
            "TARGET_FORMAT_UNEXPECTED")
    if port!=8080:
        return "NONSTANDARD_PORT_NOT_VERIFIED",0
    if match_hostname(host,original,network):
        return "ORIGINAL_LOGIN_CONTAINER_MATCH",1
    if match_hostname(host,caddy_container,network):
        return "CADDY_CONTAINER_SELF_TARGET_NEEDS_REVIEW",1
    matching=[info for info in others if match_hostname(host,info,network)]
    if len(matching)>1:
        return "MULTIPLE_RUNNING_DOCKER_ENDPOINT_MATCHES_BLOCK",len(matching)
    if len(matching)==1:
        endpoint=member_data(matching[0],network)
        if not endpoint["running"]:
            return "NONRUNNING_DOCKER_ENDPOINT_NEEDS_REVIEW",1
        if (endpoint["name"]==LEGACY_NAME
                or LEGACY_ALIAS in endpoint["aliases"]):
            return "RUNNING_LEGACY_PREVIEW_ENDPOINT_MATCH",1
        return "RUNNING_OTHER_SHARED_NETWORK_ENDPOINT_MATCH",1
    # No external resolution. Localhost/Caddy loopback is not the original
    # login's Docker port and must not be silently treated as equivalent.
    if host in ("127.0.0.1","localhost","::1"):
        return "CADDY_LOCALHOST_ENDPOINT_NOT_VERIFIED",0
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return "UPSTREAM_DNS_ALIAS_NOT_MATCHED_ON_SHARED_NETWORK",0
    return "UPSTREAM_IP_NOT_MATCHED_ON_SHARED_NETWORK",0

def upstream_from_mounted_config(config):
    block=login.login_block(config)
    require(block is not None,"LOGIN_HANDLER_NOT_PRESENT")
    targets,indirect=login.parse_tokens(block)
    require(indirect==0,"LOGIN_HANDLER_INDIRECT_TARGET_NEEDS_REVIEW")
    require(len(targets)==1,"LOGIN_HANDLER_TARGET_COUNT_NOT_ONE")
    endpoint=login.parse_endpoint(targets[0])
    require(endpoint is not None,"LOGIN_UPSTREAM_SYNTAX_UNSUPPORTED")
    return endpoint

def inspect_attached_network_containers(network,original,caddy_container,require_original):
    # Only running containers attached to the one already verified private
    # bridge network; no scan of unrelated networks or credentials.
    ids=caddy.docker_read("ps","--filter","network="+network,
                          "--format","{{.ID}}").splitlines()
    require(0<len(ids)<=MAX_MEMBERS,
            "SHARED_NETWORK_MEMBER_COUNT_OUT_OF_RANGE")
    others=[]
    seen=set()
    for ident in ids:
        require(re.fullmatch(r"[a-f0-9]{12,64}",ident) is not None,
                "DOCKER_CONTAINER_ID_FORMAT_CHANGED")
        current=caddy.inspect("container",ident)
        fullid=current.get("Id")
        require(fullid not in seen and isinstance(fullid,str),
                "DUPLICATE_SHARED_CONTAINER_METADATA")
        seen.add(fullid)
        if fullid in (original.get("Id"),caddy_container.get("Id")):
            continue
        ep=member_data(current,network)
        require(ep is not None and ep["running"],
                "SHARED_NETWORK_ACTIVE_MEMBER_MISMATCH")
        others.append(current)
    require(caddy_container.get("Id") in seen,
            "CADDY_NOT_IN_EXPECTED_NETWORK")
    require((original.get("Id") in seen) is require_original,
            "ORIGINAL_NETWORK_MEMBERSHIP_CHANGED")
    print("R31_CADDY_DOCKER_TARGET_ATTACHED_NETWORK=PASS_RUNNING_MEMBER_INVENTORY")
    print("R31_CADDY_DOCKER_TARGET_CONTAINER_IDENTIFIERS=NOT_DISCLOSED")
    return others

def main(sha):
    require(os.geteuid()==0,"HOST_ROOT_READONLY_REQUIRED")
    baseline.source(sha)
    original,network=baseline.running_original()
    baseline.candidate_image()
    baseline.backup_matches(original,network)
    proxy=caddy.inspect("container",caddy.CADDY)
    require((proxy.get("State") or {}).get("Running") is True,
            "CADDY_NOT_RUNNING")
    caddy.network_conditions(original,network)
    caddy.reserved_names_available()
    body=caddy.config_from_live_caddy(proxy)
    host,port=upstream_from_mounted_config(body)
    networks=(proxy.get("NetworkSettings") or {}).get("Networks") or {}
    require(isinstance(networks,dict)
            and 1<=len(networks)<=MAX_CADDY_NETWORKS
            and network in networks,
            "CADDY_ATTACHED_NETWORK_SET_UNEXPECTED")
    matches=[]
    default_result="UPSTREAM_ENDPOINT_NOT_RESOLVED_ON_CADDY_NETWORKS"
    for attached in sorted(networks):
        others=inspect_attached_network_containers(
            attached,original,proxy,attached==network)
        candidate,count=classify_target(
            host,port,original,proxy,others,attached)
        if count>0:
            matches.append((attached,candidate,count))
        elif attached==network:
            default_result=candidate
    require(len(matches)<=1
            and all(entry[2]==1 for entry in matches),
            "UPSTREAM_ENDPOINT_AMBIGUOUS_MULTIPLE_MATCHES")
    if matches:
        matched_network,result,count=matches[0]
        scope=("ORIGINAL_SHARED_NETWORK" if matched_network==network
               else "ANOTHER_CADDY_ATTACHED_NETWORK")
    else:
        result,count=default_result,0
        scope="NOT_MATCHED_ON_CADDY_ATTACHED_NETWORKS"
    print("R31_CADDY_DOCKER_TARGET_CADDY_NETWORK_COUNT="+str(len(networks)))
    print("R31_CADDY_DOCKER_TARGET_MATCH_SCOPE="+scope)
    print("R31_CADDY_DOCKER_TARGET_BACKEND_CLASS="+result)
    print("R31_CADDY_DOCKER_TARGET_MATCH_COUNT="+str(count))
    print("R31_CADDY_DOCKER_TARGET_UPSTREAM_VALUE=NOT_DISCLOSED")
    print("R31_CADDY_DOCKER_TARGET_MOUNTED_CONFIG=READ_ONLY_NOT_MODIFIED")
    print("R31_CADDY_DOCKER_TARGET_LOADED_CADDY_RUNTIME=NOT_VERIFIED")
    print("R31_CADDY_DOCKER_TARGET_HTTPS_FIREBASE=NOT_TESTED")
    print("R31_CADDY_DOCKER_TARGET_ALIAS_TRANSFER=NOT_TESTED")
    print("R31_CADDY_DOCKER_TARGET_CUTOVER=NOT_AUTHORIZED")
    print("R31_CADDY_DOCKER_TARGET_DOCKER_MODIFICATIONS=NONE")
    print("R31_CADDY_DOCKER_TARGET_DATABASE_QUERIES=NONE")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        main(args.source_sha)
        code=0
    except (Stop,baseline.Stop,caddy.Stop,login.Stop) as problem:
        reason=str(problem)
        print("STOP_R31_CADDY_DOCKER_TARGET="+(
            reason if re.fullmatch(r"[A-Z_0-9]{3,110}",reason)
            else "OPERATOR_REVIEW_REQUIRED"))
        code=2
    except Exception:
        print("STOP_R31_CADDY_DOCKER_TARGET=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        code=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(code)

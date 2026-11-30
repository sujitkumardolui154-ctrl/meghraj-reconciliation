#!/usr/bin/env python3
"""R31 Stage 4: identify mounted Caddy @login proxy TARGET privately.

READ ONLY. Inspect actual host-mounted Caddyfile and live original Docker
network aliases privately. Print classifications only: never print domains,
proxy targets, private IP addresses, full Docker inspect, mount paths, env,
passwords or Caddyfile text. No Docker/Caddy/DB writes, no network requests.
A file-based finding cannot attest active in-memory Caddy configuration or
future alias handoff. Actual cutover remains separately blocked.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
from urllib.parse import urlsplit

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_caddy_handoff_original_route_readonly as caddy

SERVICE=caddy.LOGIN
MAX_LINES=2000
MAX_UPSTREAM_TOKENS=12

class Stop(Exception):
    pass

def require(value, code):
    if not value:
        raise Stop(code)

def unquote(line):
    # Never output private contents.
    return line.strip() if not line.lstrip().startswith("#") else ""

def login_block(config):
    lines=config.splitlines()
    require(len(lines)<=MAX_LINES,"CADDY_CONFIG_TOO_MANY_LINES")
    markers=[i for i,line in enumerate(lines)
             if re.match(r"^\s*handle\s+@login(?:\s*\{|\s*$)",unquote(line))]
    if len(markers)==0:
        print("R31_CADDY_TARGET_LOGIN_HANDLER=NOT_FOUND")
        return None
    require(len(markers)==1,"MULTIPLE_LOGIN_HANDLERS_UNSUPPORTED")
    idx=markers[0]
    first=unquote(lines[idx])
    require(re.fullmatch(r"handle\s+@login\s*\{",first) is not None,
            "LOGIN_HANDLE_SYNTAX_NOT_SIMPLE_BLOCK")
    depth=1
    content=[]
    for j in range(idx+1,len(lines)):
        line=unquote(lines[j])
        if not line:
            continue
        # Unknown inline curly placeholders inside login handler may prevent
        # sound static parsing. Report uncertainty rather than guess.
        if "{$" in line or (chr(36)+"{") in line:
            raise Stop("LOGIN_HANDLER_VARIABLE_BLOCK_UNSUPPORTED")
        opening=line.count("{")
        closing=line.count("}")
        depth+=opening-closing
        require(depth>=0,"LOGIN_HANDLER_BRACES_UNBALANCED")
        if depth==0:
            require(closing>0 and line.strip()=="}",
                    "LOGIN_HANDLER_CLOSING_SYNTAX_UNSUPPORTED")
            print("R31_CADDY_TARGET_LOGIN_HANDLER=PASS_ONE_BLOCK")
            return content
        content.append(line)
    raise Stop("LOGIN_HANDLER_BLOCK_NOT_CLOSED")

def parse_tokens(block):
    direct=[]
    indirect=0
    for line in block:
        if not re.match(r"^reverse_proxy(?:\s|$)",line):
            continue
        try:
            tokens=shlex.split(line,comments=True)
        except ValueError:
            raise Stop("LOGIN_PROXY_SYNTAX_NOT_PARSEABLE") from None
        require(tokens and tokens[0]=="reverse_proxy","LOGIN_PROXY_TOKEN_INVALID")
        if len(tokens)<2 or tokens[1]=="{" or tokens[1].startswith("@"):
            indirect+=1
            continue
        # Caddy reverse_proxy [matcher] [upstreams] { ... }.
        candidates=[token for token in tokens[1:] if token!="{"] 
        require(0<len(candidates)<=MAX_UPSTREAM_TOKENS,
                "LOGIN_PROXY_TARGET_COUNT_UNSUPPORTED")
        direct.extend(candidates)
    require(len(direct)<=MAX_UPSTREAM_TOKENS,
            "LOGIN_PROXY_TARGET_COUNT_UNSUPPORTED")
    print("R31_CADDY_TARGET_LOGIN_PROXY_DIRECT_COUNT="+str(len(direct)))
    print("R31_CADDY_TARGET_LOGIN_PROXY_INDIRECT_COUNT="+str(indirect))
    return direct,indirect

def parse_endpoint(text):
    try:
        if text.startswith(("http://","https://")):
            parsed=urlsplit(text)
            if (not parsed.hostname or parsed.username or parsed.password
                    or parsed.path not in ("","/") or parsed.query
                    or parsed.fragment):
                return None
            port=parsed.port or (443 if parsed.scheme=="https" else 80)
            return parsed.hostname.lower(),port
        match=re.fullmatch(r"([A-Za-z0-9_.-]+):([0-9]{1,5})",text)
        if match:
            host,port=match.groups()
            return host.lower(),int(port)
    except ValueError:
        return None
    return None

def classify_host(raw,original):
    parsed=parse_endpoint(raw)
    if parsed is None:
        return "SYNTAX_UNKNOWN"
    host,port=parsed
    if port!=8080:
        return "NONSTANDARD_PORT"
    nets=(original.get("NetworkSettings") or {}).get("Networks") or {}
    require(len(nets)==1,"ORIGINAL_NETWORK_SHAPE_CHANGED")
    active=next(iter(nets.values()))
    aliases={str(x).lower() for x in (active.get("Aliases") or [])}
    aliases.add(original.get("Name","").lstrip("/").lower())
    ip=str(active.get("IPAddress") or "").lower()
    if host in aliases or (ip and host==ip):
        return "ORIGINAL_LOGIN"
    if host in {"127.0.0.1","localhost","::1"}:
        return "CADDY_LOCALHOST_NOT_ORIGINAL_CONTAINER"
    return "OTHER_OR_UNRESOLVED"

def private_review(block,original):
    if block is None:
        print("R31_CADDY_TARGET_ROUTE_CLASS=NO_EXPLICIT_HANDLE")
        return
    targets,indirect=parse_tokens(block)
    kinds=[classify_host(t,original) for t in targets]
    matches=sum(kind=="ORIGINAL_LOGIN" for kind in kinds)
    unknown=sum(kind in ("OTHER_OR_UNRESOLVED","SYNTAX_UNKNOWN","NONSTANDARD_PORT")
                for kind in kinds)
    print("R31_CADDY_TARGET_ORIGINAL_LOGIN_REFERENCES="+str(matches))
    print("R31_CADDY_TARGET_UNRESOLVED_OR_OTHER_REFERENCES="+str(unknown))
    if len(kinds)==1 and kinds[0]=="ORIGINAL_LOGIN" and indirect==0:
        result="MOUNTED_LOGIN_HANDLER_POINTS_TO_ORIGINAL_CONTAINER"
    elif indirect:
        result="INDIRECT_OR_MIXED_LOGIN_PROXY_NEEDS_PRIVATE_REVIEW"
    elif not kinds:
        result="NO_DIRECT_LOGIN_PROXY_IN_HANDLER"
    elif any(k=="CADDY_LOCALHOST_NOT_ORIGINAL_CONTAINER" for k in kinds):
        result="LOGIN_HANDLER_USES_CADDY_LOCALHOST"
    elif kinds and all(k=="OTHER_OR_UNRESOLVED" for k in kinds):
        result="LOGIN_HANDLER_TARGET_OTHER_OR_UNRESOLVED"
    else:
        result="LOGIN_HANDLER_TARGET_AMBIGUOUS"
    print("R31_CADDY_TARGET_ROUTE_CLASS="+result)
    print("R31_CADDY_TARGET_UPSTREAM_DETAILS=NOT_DISCLOSED")
    print("R31_CADDY_TARGET_LOADED_RUNTIME_CONFIGURATION=NOT_VERIFIED")
    print("R31_CADDY_TARGET_DNS_HANDOFF=NOT_TESTED")
    print("R31_CADDY_TARGET_INPLACE_CUTOVER=BLOCKED")

def main(sha):
    require(os.geteuid()==0,"CADDY_TARGET_ROOT_READONLY_REQUIRED")
    baseline.source(sha)
    original,network=baseline.running_original()
    baseline.candidate_image()
    baseline.backup_matches(original,network)
    instance=caddy.inspect("container",caddy.CADDY)
    require((instance.get("State") or {}).get("Running") is True,
            "CADDY_CONTAINER_NOT_RUNNING")
    caddy.network_conditions(original,network)
    caddy.reserved_names_available()
    body=caddy.config_from_live_caddy(instance)
    private_review(login_block(body),original)
    print("R31_CADDY_TARGET_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED")
    print("R31_CADDY_TARGET_NEW_IMAGE=PASS_PINNED_UNLAUNCHED")
    print("R31_CADDY_TARGET_DOCKER_MODIFICATIONS=NONE")
    print("R31_CADDY_TARGET_CADDYFILE_MODIFICATIONS=NONE")
    print("R31_CADDY_TARGET_DATABASE_QUERIES=NONE")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        main(args.source_sha)
        status=0
    except (Stop,caddy.Stop,baseline.Stop) as e:
        message=str(e)
        print("STOP_R31_CADDY_TARGET="+(
            message if re.fullmatch(r"[A-Z0-9_]{3,110}",message)
            else "OPERATOR_REVIEW_REQUIRED"))
        status=2
    except Exception:
        print("STOP_R31_CADDY_TARGET=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        status=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(status)

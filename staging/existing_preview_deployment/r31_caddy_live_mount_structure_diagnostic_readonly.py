#!/usr/bin/env python3
"""R31 Stage 4 — READ-ONLY diagnostic of the *mounted Caddyfile*, NOT reload.

Previous strict check stopped with CADDY_LOGIN_UPSTREAM_NOT_EXACTLY_ONE.
This diagnostic categorizes the difference in private mounted Caddyfile
syntax without emitting the file, upstream hostnames, domain, credentials,
mount paths or network names. No Docker mutations, SQL, network requests,
Caddy reload or unsafe fallbacks. Does not establish active in-memory Caddy
runtime config, DNS rebinding behavior or approve a cutover.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_caddy_handoff_original_route_readonly as previous

ROOT=Path(__file__).resolve().parents[2]
EXPECTED="sbi-login-workspace:8080"
KNOWN_SOURCE_FILES={
    "WORKSPACE":"staging/aws_login_v150/Caddyfile.workspace",
    "CONTROL_TOWER_TAB":"staging/aws_login_v150/Caddyfile.control_tower_tab",
    "CONTROL_TOWER":"staging/aws_login_v150/Caddyfile.control_tower",
}
CONFIG_MAX_CHARS=256*1024

class Stop(Exception): pass

def require(value,reason):
    if not value:
        raise Stop(reason)

def classify_config(source):
    require(type(source) is str and len(source)<=CONFIG_MAX_CHARS,
            "CADDY_MOUNTED_CONFIG_LENGTH_INVALID")
    matches=[]
    for category,path in KNOWN_SOURCE_FILES.items():
        known=(ROOT/path).read_text(encoding="utf-8")
        if source==known: matches.append(category)
    require(len(matches)<=1,"KNOWN_CADDY_SOURCE_IDENTICAL_COLLISION")
    exact=re.findall(r"(?m)^\s*reverse_proxy\s+sbi-login-workspace:8080\s*$",source)
    # In the diagnostic do not emit arbitrary upstream tokens.
    tokens=re.findall(r"(?m)^\s*reverse_proxy(?:\s+|$)([^\r\n]*)",source)
    direct=sum(bool(re.match(r"^\s*sbi-login-workspace:8080(?:\s|$)",t)) for t in tokens)
    login_tokens=sum("sbi-login-workspace" in t for t in tokens)
    variable_proxy=sum(bool(re.search(r"\{|\$\{|env\.",t)) for t in tokens)
    imported=sum(bool(re.match(r"^\s*import\s+",line)) for line in source.splitlines())
    known_history=sum(any(token in t for token in
        ("sbi-control-tower-tab:8080","sbi-login-control-tower:8080")) for t in tokens)
    matchers=sum(bool(re.match(r"^\s*@login\s+path\s+",line)) for line in source.splitlines())
    templates=sum("{$SITE_DOMAIN}" in line for line in source.splitlines())
    print("R31_CADDY_DIAG_LIVE_MOUNTED_FILE=PASS_READONLY")
    print("R31_CADDY_DIAG_MOUNTED_CONFIG_CLASS="+(matches[0] if matches else "CUSTOM_OR_UNRECOGNIZED"))
    print("R31_CADDY_DIAG_STRICT_EXPECTED_UPSTREAM_COUNT="+str(len(exact)))
    print("R31_CADDY_DIAG_DIRECT_EXPECTED_UPSTREAM_COUNT="+str(direct))
    print("R31_CADDY_DIAG_EXPECTED_TOKEN_ON_PROXY_LINES="+str(login_tokens))
    print("R31_CADDY_DIAG_PROXY_DIRECTIVES_COUNT="+str(len(tokens)))
    print("R31_CADDY_DIAG_KNOWN_HISTORICAL_UPSTREAM_LINES="+str(known_history))
    print("R31_CADDY_DIAG_VARIABLE_PROXY_DIRECTIVES="+str(variable_proxy))
    print("R31_CADDY_DIAG_IMPORT_DIRECTIVES="+str(imported))
    print("R31_CADDY_DIAG_LOGIN_MATCHER_LINES="+str(matchers))
    print("R31_CADDY_DIAG_SITE_TEMPLATE_LINES="+str(templates))
    print("R31_CADDY_DIAG_CADDYFILE_CONTENT=NOT_DISCLOSED")
    print("R31_CADDY_DIAG_UPSTREAM_HOSTS=NOT_DISCLOSED")
    if len(exact)==1:
        assessment="EXACT_EXPECTED_PROXY_LINE_PRESENT"
    elif direct>=1:
        assessment="EXPECTED_PROXY_TOKEN_PRESENT_WITH_DIFFERENT_SYNTAX"
    elif known_history:
        assessment="KNOWN_HISTORICAL_LOGIN_UPSTREAM_DETECTED"
    elif variable_proxy or imported:
        assessment="VARIABLE_OR_IMPORT_REQUIRES_PRIVATE_REVIEW"
    else:
        assessment="NO_EXPECTED_DIRECT_UPSTREAM_REQUIRES_PRIVATE_REVIEW"
    print("R31_CADDY_DIAG_CLASSIFICATION="+assessment)
    print("R31_CADDY_DIAG_ACTUAL_LOADED_RUNTIME_ROUTE=NOT_VERIFIED")
    print("R31_CADDY_DIAG_ALIAS_HANDOFF_OR_ROLLBACK=NOT_TESTED")
    print("R31_CADDY_DIAG_CUTOVER_AUTHORIZATION=NOT_GRANTED")

def main(sha):
    require(os.geteuid()==0,"CADDY_DIAG_ROOT_READONLY_REQUIRED")
    baseline.source(sha)
    live,network=baseline.running_original()
    baseline.candidate_image()
    baseline.backup_matches(live,network)
    caddy=previous.inspect("container",previous.CADDY)
    require((caddy.get("State") or {}).get("Running") is True,
            "CADDY_NOT_RUNNING")
    caddy_nets=(caddy.get("NetworkSettings") or {}).get("Networks") or {}
    require(network in caddy_nets,"CADDY_NOT_IN_LOGIN_PRIVATE_NETWORK")
    caddyfile=previous.config_from_live_caddy(caddy)
    classify_config(caddyfile)
    # No dependency on the strict upstream check that stopped previously.
    previous.network_conditions(live,network)
    previous.reserved_names_available()
    print("R31_CADDY_DIAG_OLD_LOGIN=PASS_RUNNING_UNCHANGED")
    print("R31_CADDY_DIAG_NEW_IMAGE=PASS_PINNED_UNLAUNCHED")
    print("R31_CADDY_DIAG_DOCKER_CADDY_MUTATIONS=NONE")
    print("R31_CADDY_DIAG_POSTGRES_SQL=NONE")
    print("R31_CADDY_DIAG_ORIGINAL_CONFIG=NOT_MODIFIED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        main(args.source_sha)
        rc=0
    except (Stop,baseline.Stop,previous.Stop) as e:
        code=str(e)
        print("STOP_R31_CADDY_DIAG="+(
           code if re.fullmatch(r"[A-Z0-9_]{3,110}",code)
           else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_CADDY_DIAG=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)

#!/usr/bin/env python3
"""B12.7: opt-in private QA reporting bridge for approved read-only AWS checks.

Standard library only. Source is immutable SHA-pinned and stage allowlisted.
Never writes financial DB data, never prints raw command output, and refuses
to publish to a public GitHub repository. No background schedule is installed.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

SOURCE_REPO = "sujitkumardolui154-ctrl/meghraj-reconciliation"
SOURCE_COMMIT = "8f146e14df0ef8670d9ddee3cba941b4a5f2097f"
SOURCE_DIRECTORY = "staging/aws_login_v150"
STAGES = {
    "aws-runtime": ("b12_6_inplace_readonly_preflight.sh", "RUNTIME_INVENTORY", "FOUND", [1, 2, 5]),
    "aws-database": ("b12_6_identify_replacement_and_db_readonly.sh", "REPLACEMENT_TARGET", "IDENTIFIED_FOR_FURTHER_REVIEW", [2, 8, 10, 14]),
    "r31-schema": ("b12_6_r31_stage1_aws_schema_readonly.sh", "R31_STAGE1_CATALOG_METADATA", "COLLECTED", [9, 10]),
    "r31-stage1b": ("b12_6_r31_schema_binding_readonly.sh", "R31_STAGE1B_CATALOG_STRUCTURE", "COLLECTED", [3, 8, 9, 10]),
    "r31-stage1c": ("b12_6_r31_stage1c_schema_scope_readonly.sh", "R31_STAGE1C_CATALOG_CHECK", "COLLECTED", [9, 12, 15]),
    "r31-stage1d": ("b12_7_r31_stage1d_readonly_security_catalog.sh", "R31_STAGE1D_DEPENDENCY_METADATA", "COLLECTED", [9, 10, 12, 15]),
    "r31-stage1e": ("b12_7_r31_stage1e_view_dependency_readonly.sh", "R31_STAGE1E_DEPENDENCY_METADATA", "COLLECTED", [9, 10, 12, 15]),
    "r31-stage1f": ("b12_7_r31_stage1f_view_scope_hints_readonly.sh", "R31_STAGE1F_LEXICAL_HINTS", "COLLECTED", [9, 10, 12, 15, 18]),
    "r31-stage1g": ("b12_7_r31_stage1g_report_boundary_source_audit.sh", "R31_STAGE1G_PINNED_SOURCE_REVIEW", "COLLECTED", [9, 10, 12, 18]),
    "r31-stage1h": ("b12_7_r31_stage1h_runtime_provenance_readonly.sh", "R31_STAGE1H_METADATA", "COLLECTED", [1, 2, 3, 5, 12, 24, 30, 31]),
    "r31-stage1j": ("b12_7_r31_stage1j_entrypoint_readonly.sh", "R31_STAGE1J_ENTRYPOINT_METADATA", "COLLECTED", [1, 2, 3, 12, 25, 30, 31]),
    "combined": ("b12_6_r31_combined_readonly_gate.sh", "COMBINED_READONLY_DISCOVERY", "PASS", [1, 2, 5, 8, 9, 10, 14, 30]),
}
# The combined stage is pinned at its last-reviewed commit, not SOURCE_COMMIT.
PINNED_OVERRIDES = {"combined": "87651bb26e343f30a8c687fd7271f3db6e78641c", "r31-stage1d": "920336aaefdc5727b8f801e63d114129dc0c66a3", "r31-stage1e": "a6c90846ee57af0713a13e1d2d77694f7d84609c", "r31-stage1f": "dce7ba0fe683c0a8738652cefe69589654242ad9", "r31-stage1g": "5ea0b3e2c3b3af63c027bb916fd196c3c17171a9", "r31-stage1h": "360b6c66754422924a68f77c409490c81004e61b", "r31-stage1j": "6e4bb4035ec916206114cdfa52c2ac61d2d42f96"}
SAFE_SIGNALS = {
    "RUNTIME_INVENTORY": {"FOUND", "INCOMPLETE"},
    "LOGIN_HTTP": {"200", "401", "403", "404", "500", "503", "000"},
    "REPLACEMENT_TARGET": {"UNCONFIRMED", "INVENTORIED_ONLY", "IDENTIFIED_FOR_FURTHER_REVIEW"},
    "DB_METADATA_CHECK": {"READONLY_METADATA_SUCCESS", "SQL_ACCESS_NOT_AVAILABLE", "POSTGRES_PEER_ACCESS_UNAVAILABLE"},
    "MAIN_DB_PRESENT": {"true", "false"},
    "STAGING_DB_PRESENT": {"true", "false"},
    "REPORT_ROLE_PRESENT": {"true", "false"},
    "REPORT_ROLE_LOGIN": {"true", "false", "unknown"},
    "REPORT_ROLE_SUPERUSER": {"true", "false", "unknown"},
    "R31_STAGE1_CATALOG_METADATA": {"COLLECTED"},
    "R31_STAGE1_SCHEMA_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1B_CATALOG_STRUCTURE": {"COLLECTED"},
    "R31_STAGE1B_SCHEMA_CERTIFICATION": {"REQUIRES_APPROVED_CONTRACT_REVIEW"},
    "R31_STAGE1C_CATALOG_CHECK": {"COLLECTED"},
    "R31_STAGE1C_SCHEMA_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1C_ADAPTER_BINDING": {"NOT_TESTED"},
    "R31_STAGE1D_DEPENDENCY_METADATA": {"COLLECTED"},
    "R31_STAGE1D_SCHEMA_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1D_AUTHENTICATED_READER_LOGIN": {"NOT_TESTED"},
    "R31_STAGE1D_OWNER_ISOLATION": {"NOT_CERTIFIED"},
    "R31_STAGE1E_DEPENDENCY_METADATA": {"COLLECTED"},
    "R31_STAGE1E_SECURITY_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1E_AUTHENTICATED_READER_LOGIN": {"NOT_TESTED"},
    "R31_STAGE1F_LEXICAL_HINTS": {"COLLECTED"},
    "R31_STAGE1F_SECURITY_CONTRACT": {"MANUAL_REVIEW_REQUIRED"},
    "R31_STAGE1F_TENANT_ISOLATION": {"NOT_CERTIFIED"},
    "R31_STAGE1F_AUTHENTICATED_READER_LOGIN": {"NOT_TESTED"},
    "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED": {"NO"},
    "R31_STAGE1G_PINNED_SOURCE_REVIEW": {"COLLECTED"},
    "R31_STAGE1G_EXPLICIT_VIEWER_CLAIMS": {"YES", "NO"},
    "R31_STAGE1G_HELPER_SCOPE_ARG": {"YES", "NO"},
    "R31_STAGE1G_GATEWAY_BACKEND_FORWARD": {"YES", "NO"},
    "R31_STAGE1G_EXPLICIT_USER_UID_FORWARD": {"YES", "NO"},
    "R31_STAGE1G_EFFECTIVE_TENANT_ISOLATION": {"UNVERIFIED"},
    "R31_STAGE1G_DEPLOYED_SOURCE_PARITY": {"NOT_TESTED"},
    "R31_STAGE1G_SECURITY_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1H_METADATA": {"COLLECTED"},
    "R31_STAGE1H_REPORTS_RUNNING": {"YES", "NO"},
    "R31_STAGE1H_CADDY_RUNNING": {"YES", "NO"},
    "R31_STAGE1H_IMAGE_ID_PROVENANCE": {"HISTORICAL_MATCH", "DIFFERENT", "UNVERIFIED"},
    "R31_STAGE1H_SOURCE_REVISION_PROVENANCE": {"HISTORICAL_MATCH", "DIFFERENT", "MISSING", "CONFLICT"},
    "R31_STAGE1H_QA_BASE_IMAGE": {"FOUND", "MISSING"},
    "R31_STAGE1H_SHARED_DOCKER_NETWORK": {"YES", "NO"},
    "R31_STAGE1H_REPORTS_PUBLIC_PORT": {"YES", "NO"},
    "R31_STAGE1H_REPORTS_READONLY_FS": {"YES", "NO"},
    "R31_STAGE1H_REPORTS_PRIVILEGED": {"YES", "NO"},
    "R31_STAGE1H_RUNTIME_USER": {"HISTORICAL_NONROOT_MATCH", "OTHER_OR_MISSING"},
    "R31_STAGE1H_DEPLOYED_SOURCE_PARITY": {"NOT_CERTIFIED"},
    "R31_STAGE1H_BACKEND_IDENTITY_PROPAGATION": {"NOT_TESTED"},
    "R31_STAGE1H_EFFECTIVE_TENANT_ISOLATION": {"NOT_TESTED"},
    "R31_STAGE1H_SECURITY_CONTRACT": {"REVIEW_REQUIRED"},
    "R31_STAGE1J_ENTRYPOINT_METADATA": {"COLLECTED"},
    "R31_STAGE1J_REPORTS_RUNNING": {"YES", "NO"},
    "R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS": {"AWS_PHASE1_APP", "B12_PERSONAL_BROWSER", "PRODUCTION_GATEWAY", "MISSING_OR_UNKNOWN"},
    "R31_STAGE1J_IMAGE_ENTRYPOINT_CLASS": {"AWS_PHASE1_APP", "B12_PERSONAL_BROWSER", "PRODUCTION_GATEWAY", "MISSING_OR_UNKNOWN"},
    "R31_STAGE1J_ENTRYPOINT_CLASS_MATCH": {"YES", "NO"},
    "R31_STAGE1J_ACTIVE_MODULE_BYTES": {"NOT_ATTESTED"},
    "R31_STAGE1J_CADDY_UPSTREAM_ROUTE": {"NOT_TESTED"},
    "R31_STAGE1J_EMPLOYEE_UID_SOL_SCOPE": {"NOT_TESTED"},
    "R31_STAGE1J_SECURITY_CONTRACT": {"MANUAL_REVIEW_REQUIRED"},
    "READER_SCHEMA_USAGE": {"true", "false"},
    "COMBINED_READONLY_DISCOVERY": {"PASS"},
    "R31_STAGE1_FULL_SCHEMA_CERTIFICATION": {"REVIEW_REQUIRED"},
    "QA_REUSE_PROVENANCE": {"NOT_VERIFIED"},
    "CURRENT_DATABASE": {"sbi_reconciliation_main", "sbi_reconciliation_staging"},
    "PG_VERSION_MAJOR": {"16", "15"},
    "PG_MAJOR": {"16", "15"},
    "READER_ROLE_EXISTS": {"true", "false"},
    "READER_ROLE_CAN_LOGIN": {"true", "false", "UNKNOWN"},
    "READER_ROLE_BYPASSRLS": {"true", "false", "UNKNOWN"},
    "READER_ROLE_CREATEDB": {"true", "false", "UNKNOWN"},
    "APP_DB_BINDING": {"UNVERIFIED_UNTIL_APPROVED_ADAPTER_TEST"},
    "APP_PG_AUTHENTICATED_AS_READER": {"NOT_TESTED"},
    "APP_DB_ENV_KEY_NAMES": {"NONE", "UNVERIFIED"},
}
SOURCE_RELATIONS = {"import_batches", "payment_source_rows", "payments"}
OWNER_FIELDS = {"owner_uid", "owner_id", "tenant_id"}
INDEX_KEYS = {"source_system", "source_kind", "source_sha256", "owner_uid", "owner_id", "tenant_id", "id"}
INDEX_NAME = "import_batches_source_system_source_kind_source_sha256_key"

def extract_safe(raw: str) -> dict:
    """Fail-closed allowlist: no raw stdout/stderr can become report content."""
    signals = {}
    owner_fields = {}
    rls_flags = {}
    index_keys = {}
    index_meta = {}
    access_grants = {}
    view_options = {}
    policy_counts = {}
    dependency_counts = {}
    view_owner_flags = {}
    view_relation_counts = {}
    view_function_dep_counts = {}
    view_scope_hints = {}
    dropped = 0
    for line in raw.splitlines():
        if len(line) > 400:
            dropped += 1
            continue
        if "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name in SAFE_SIGNALS and value in SAFE_SIGNALS[name]:
            signals[name] = value
            continue
        if name == "OWNER_SCOPE_COLUMN":
            match = re.fullmatch(r"(import_batches|payment_source_rows|payments)\.(owner_uid|owner_id|tenant_id)=(YES|NO)", value)
            if match:
                owner_fields[match.group(1) + "." + match.group(2)] = match.group(3)
                continue
        if name == "RLS_METADATA":
            match = re.fullmatch(r"(import_batches|payment_source_rows|payments):ENABLED=(true|false):FORCED=(true|false)", value)
            if match:
                rls_flags[match.group(1)] = {"enabled": match.group(2) == "true", "forced": match.group(3) == "true"}
                continue
        if name == "SOURCE_SHA_INDEX":
            match = re.fullmatch(r"import_batches_source_system_source_kind_source_sha256_key:UNIQUE=(true|false):PREDICATE_PRESENT=(true|false)", value)
            if match:
                index_meta = {"unique": match.group(1) == "true", "has_predicate": match.group(2) == "true"}
                continue
        if name == "SOURCE_SHA_INDEX_KEY":
            match = re.fullmatch(r"([1-9][0-9]?):([a-z][a-z0-9_]*)", value)
            if match and match.group(2) in INDEX_KEYS:
                index_keys[match.group(1)] = match.group(2)
                continue
        if name == "RELATION_GRANTS":
            match = re.fullmatch(r"(import_batches|payment_source_rows|payments|invoice_financial_summary|payment_financial_summary):SELECT=(true|false):INSERT=(true|false):UPDATE=(true|false):DELETE=(true|false)", value)
            if match:
                access_grants[match.group(1)] = {"select": match.group(2) == "true", "insert": match.group(3) == "true", "update": match.group(4) == "true", "delete": match.group(5) == "true"}
                continue
        if name == "VIEW_OPTIONS":
            match = re.fullmatch(r"(invoice_financial_summary|payment_financial_summary):INVOKER=(true|false):BARRIER=(true|false)", value)
            if match:
                view_options[match.group(1)] = {"security_invoker":match.group(2) == "true", "security_barrier":match.group(3) == "true"}
                continue
        if name == "POLICY_COUNT":
            match = re.fullmatch(r"(import_batches|payment_source_rows|payments):([0-9]{1,3})", value)
            if match:
                policy_counts[match.group(1)] = int(match.group(2))
                continue
        if name in ("SOURCE_FK_COUNT", "TARGET_FK_COUNT", "OWNER_MAPPING_NAME_CANDIDATES_COUNT") and re.fullmatch(r"[0-9]{1,5}", value):
            dependency_counts[name] = int(value)
            continue
        if name == "VIEW_OWNER_FLAGS":
            match = re.fullmatch(r"(invoice_financial_summary|payment_financial_summary):SUPERUSER=(true|false|UNKNOWN):BYPASSRLS=(true|false|UNKNOWN):READER_IS_OWNER=(true|false)", value)
            if match:
                view_owner_flags[match.group(1)] = {"superuser":match.group(2), "bypassrls":match.group(3), "reader_is_owner": match.group(4) == "true"}
                continue
        if name == "VIEW_RELATION_COUNTS":
            match = re.fullmatch(r"(invoice_financial_summary|payment_financial_summary):KNOWN=([0-9]{1,4}):OTHER=([0-9]{1,4})", value)
            if match:
                view_relation_counts[match.group(1)] = {"known":int(match.group(2)), "other":int(match.group(3))}
                continue
        if name == "VIEW_FUNCTION_DEP_COUNT":
            match = re.fullmatch(r"(invoice_financial_summary|payment_financial_summary):([0-9]{1,4})", value)
            if match:
                view_function_dep_counts[match.group(1)] = int(match.group(2))
                continue
        if name == "VIEW_SCOPE_HINTS":
            match = re.fullmatch(r"(invoice_financial_summary|payment_financial_summary):WHERE=(true|false):OWNER=(true|false):TENANT=(true|false):SOL_BRANCH=(true|false):FIREBASE=(true|false):SESSION=(true|false)", value)
            if match:
                view_scope_hints[match.group(1)] = {
                    "where_token": match.group(2) == "true",
                    "owner_token": match.group(3) == "true",
                    "tenant_token": match.group(4) == "true",
                    "sol_branch_token": match.group(5) == "true",
                    "firebase_token": match.group(6) == "true",
                    "session_token": match.group(7) == "true",
                }
                continue
        dropped += 1
    return {
        "signals": signals,
        "owner_columns": owner_fields,
        "rls_flags": rls_flags,
        "source_sha_index": index_meta,
        "source_sha_index_keys": [index_keys[k] for k in sorted(index_keys, key=int)],
        "access_grants": access_grants,
        "view_options": view_options,
        "policy_counts": policy_counts,
        "dependency_counts": dependency_counts,
        "view_owner_flags": view_owner_flags,
        "view_relation_counts": view_relation_counts,
        "view_function_dep_counts": view_function_dep_counts,
        "view_scope_hints": view_scope_hints,
        "non_allowlisted_line_count": dropped,
    }

def create_report(stage: str, exit_code: int, raw: str, source_digest: str) -> dict:
    expected_name, expected_value = STAGES[stage][1:3]
    safe = extract_safe(raw)
    expected_seen = safe["signals"].get(expected_name) == expected_value
    if stage == "r31-stage1d":
        required = (len(safe["access_grants"]) == 5 and len(safe["view_options"]) == 2
                    and len(safe["policy_counts"]) == 3 and len(safe["dependency_counts"]) == 3)
        expected_seen = expected_seen and required
    if stage == "r31-stage1e":
        required = (len(safe["view_owner_flags"]) == 2
                    and len(safe["view_relation_counts"]) == 2
                    and len(safe["view_function_dep_counts"]) == 2
                    and "READER_SCHEMA_USAGE" in safe["signals"])
        expected_seen = expected_seen and required
    if stage == "r31-stage1f":
        required = (len(safe["view_scope_hints"]) == 2
                    and safe["signals"].get("R31_STAGE1F_SECURITY_CONTRACT") == "MANUAL_REVIEW_REQUIRED"
                    and safe["signals"].get("R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED") == "NO")
        expected_seen = expected_seen and required
    if stage == "r31-stage1g":
        required = (safe["signals"].get("R31_STAGE1G_EXPLICIT_VIEWER_CLAIMS") in ("YES","NO")
                    and safe["signals"].get("R31_STAGE1G_HELPER_SCOPE_ARG") in ("YES","NO")
                    and safe["signals"].get("R31_STAGE1G_GATEWAY_BACKEND_FORWARD") in ("YES","NO")
                    and safe["signals"].get("R31_STAGE1G_EXPLICIT_USER_UID_FORWARD") in ("YES","NO")
                    and safe["signals"].get("R31_STAGE1G_EFFECTIVE_TENANT_ISOLATION") == "UNVERIFIED"
                    and safe["signals"].get("R31_STAGE1G_DEPLOYED_SOURCE_PARITY") == "NOT_TESTED"
                    and safe["signals"].get("R31_STAGE1G_SECURITY_CONTRACT") == "REVIEW_REQUIRED")
        expected_seen = expected_seen and required
    if stage == "r31-stage1h":
        needed = {
            "R31_STAGE1H_REPORTS_RUNNING", "R31_STAGE1H_CADDY_RUNNING",
            "R31_STAGE1H_IMAGE_ID_PROVENANCE", "R31_STAGE1H_SOURCE_REVISION_PROVENANCE",
            "R31_STAGE1H_QA_BASE_IMAGE", "R31_STAGE1H_SHARED_DOCKER_NETWORK",
            "R31_STAGE1H_REPORTS_PUBLIC_PORT", "R31_STAGE1H_REPORTS_READONLY_FS",
            "R31_STAGE1H_REPORTS_PRIVILEGED", "R31_STAGE1H_RUNTIME_USER",
            "R31_STAGE1H_DEPLOYED_SOURCE_PARITY", "R31_STAGE1H_BACKEND_IDENTITY_PROPAGATION",
            "R31_STAGE1H_EFFECTIVE_TENANT_ISOLATION", "R31_STAGE1H_SECURITY_CONTRACT",
        }
        expected_seen = (expected_seen and all(x in safe["signals"] for x in needed)
                         and safe["signals"].get("R31_STAGE1H_REPORTS_RUNNING") == "YES"
                         and safe["signals"].get("R31_STAGE1H_CADDY_RUNNING") == "YES"
                         and safe["signals"].get("R31_STAGE1H_DEPLOYED_SOURCE_PARITY") == "NOT_CERTIFIED"
                         and safe["signals"].get("R31_STAGE1H_SECURITY_CONTRACT") == "REVIEW_REQUIRED")
    if stage == "r31-stage1j":
        required = {
            "R31_STAGE1J_REPORTS_RUNNING", "R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS",
            "R31_STAGE1J_IMAGE_ENTRYPOINT_CLASS", "R31_STAGE1J_ENTRYPOINT_CLASS_MATCH",
            "R31_STAGE1J_ACTIVE_MODULE_BYTES", "R31_STAGE1J_CADDY_UPSTREAM_ROUTE",
            "R31_STAGE1J_EMPLOYEE_UID_SOL_SCOPE", "R31_STAGE1J_SECURITY_CONTRACT",
        }
        expected_seen = (expected_seen and all(k in safe["signals"] for k in required)
                         and safe["signals"].get("R31_STAGE1J_REPORTS_RUNNING") == "YES"
                         and safe["signals"].get("R31_STAGE1J_SECURITY_CONTRACT") == "MANUAL_REVIEW_REQUIRED"
                         and safe["signals"].get("R31_STAGE1J_ACTIVE_MODULE_BYTES") == "NOT_ATTESTED")
    result = "FAILED" if exit_code != 0 else ("DISCOVERY_PASS" if expected_seen else "REVIEW")
    return {
        "schema_version": 1,
        "run_id": secrets.token_hex(12),
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "stage": stage,
        "source_commit": PINNED_OVERRIDES.get(stage, SOURCE_COMMIT),
        "source_file_sha256": source_digest,
        "process_exit_code": exit_code,
        "execution_status": result,
        "complete_stage_certification": "NOT_GRANTED",
        "affected_task_ids_for_review": STAGES[stage][3],
        "safe_evidence": safe,
        "historical_qa_reuse_certified": False,
        "financial_apply": "LOCKED",
        "production_release": "BLOCKED",
        "database_mutation_action": "NONE_BY_BRIDGE",
    }

def report_directory() -> Path:
    base = Path.home() / ".local" / "state" / "sbi-qa-bridge"
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(base, 0o700)
    return base

def persist_local(report: dict) -> Path:
    base = report_directory()
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if len(raw) > 32768:
        raise RuntimeError("REPORT_EXCEEDS_SAFE_SIZE_LIMIT")
    latest = base / "latest.json"
    temp = base / ("." + report["run_id"] + ".tmp")
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
        os.replace(temp, latest)
    finally:
        if temp.exists():
            temp.unlink()
    return latest

def download_stage(stage: str, destination: Path) -> bytes:
    name = STAGES[stage][0]
    ref = PINNED_OVERRIDES.get(stage, SOURCE_COMMIT)
    url = "https://raw.githubusercontent.com/" + SOURCE_REPO + "/" + ref + "/" + SOURCE_DIRECTORY + "/" + name
    request = urllib.request.Request(url, headers={"User-Agent": "SBI-B12.7-ReadOnlyQABridge"})
    with urllib.request.urlopen(request, timeout=20) as response:
        body = response.read(200001)
    if len(body) > 200000 or not body.startswith(b"#!/usr/bin/env bash\n"):
        raise RuntimeError("PINNED_SCRIPT_INVALID_OR_OVERSIZE")
    with destination.open("xb") as stream:
        stream.write(body)
    os.chmod(destination, 0o600)
    return body

def execute(stage: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="sbi-qa-b127-") as scratch:
        path = Path(scratch) / STAGES[stage][0]
        data = download_stage(stage, path)
        digest = hashlib.sha256(data).hexdigest()
        syntax = subprocess.run(["bash", "-n", str(path)], capture_output=True, timeout=12, check=False)
        if syntax.returncode != 0:
            raise RuntimeError("PINNED_SCRIPT_SYNTAX_REJECTED")
        try:
            completed = subprocess.run(["bash", str(path)], capture_output=True, timeout=180, check=False)
            raw = completed.stdout[:240000].decode("utf-8", "replace")
            # Read stderr only for allowlisted signals; never print it.
            raw += "\n" + completed.stderr[:16000].decode("utf-8", "replace")
            rc = completed.returncode
        except subprocess.TimeoutExpired:
            raw, rc = "", 124
    return create_report(stage, rc, raw, digest)

def token_from_file(path: str) -> str:
    p = Path(path)
    if p.is_symlink():
        raise RuntimeError("TOKEN_FILE_SYMLINK_DENIED")
    st = p.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise RuntimeError("TOKEN_FILE_PERMISSIONS_MUST_BE_OWNER_ONLY_0600")
    token = p.read_text(encoding="utf-8").strip()
    if not token or "\n" in token or len(token) > 2000:
        raise RuntimeError("TOKEN_FILE_INVALID")
    return token

def api_request(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "User-Agent": "SBI-B12.7-PrivateQABridge",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request("https://api.github.com" + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.loads(res.read(100000))

def publish_private(repo: str, token_path: str, report: dict) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", repo):
        raise RuntimeError("INVALID_PRIVATE_REPOSITORY")
    token = token_from_file(token_path)
    quoted = "/repos/" + urllib.parse.quote(repo.split("/")[0]) + "/" + urllib.parse.quote(repo.split("/")[1])
    meta = api_request("GET", quoted, token)
    if meta.get("private") is not True or meta.get("visibility") != "private" or meta.get("archived"):
        raise RuntimeError("REPORT_DESTINATION_NOT_PRIVATE")
    if meta.get("full_name", "").casefold() != repo.casefold():
        raise RuntimeError("REPOSITORY_IDENTITY_MISMATCH")
    destination = quoted + "/contents/qa-reports/latest.json"
    try:
        old = api_request("GET", destination, token)
        old_sha = old.get("sha")
    except urllib.error.HTTPError as err:
        if err.code != 404:
            raise
        old_sha = None
    body = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    if len(body) > 32768:
        raise RuntimeError("REPORT_TOO_LARGE")
    payload = {
        "message": "B12.7 private QA stage " + report["stage"] + " " + report["run_id"],
        "content": base64.b64encode(body).decode("ascii"),
    }
    if old_sha:
        payload["sha"] = old_sha
    api_request("PUT", destination, token, payload)

def self_test() -> None:
    sample = "\n".join([
        "AWS_SECRET_ACCESS_KEY=DO_NOT_PUBLISH",
        "PGPASSWORD=DO_NOT_PUBLISH",
        "PAYMENT_CUSTOMER_NAME=DO_NOT_PUBLISH",
        "OWNER_SCOPE_COLUMN=import_batches.owner_uid=NO",
        "OWNER_SCOPE_COLUMN=payments.tenant_id=YES",
        "RLS_METADATA=payments:ENABLED=false:FORCED=false",
        "SOURCE_SHA_INDEX_KEY=1:source_system",
        "SOURCE_SHA_INDEX_KEY=2:source_kind",
        "SOURCE_SHA_INDEX_KEY=3:source_sha256",
        "R31_STAGE1C_CATALOG_CHECK=COLLECTED",
        "R31_STAGE1C_SCHEMA_CONTRACT=REVIEW_REQUIRED",
    ])
    report = create_report("r31-stage1c", 0, sample, "0" * 64)
    serialized = json.dumps(report, sort_keys=True)
    for secret in ("DO_NOT_PUBLISH", "PGPASSWORD", "AWS_SECRET_ACCESS_KEY", "PAYMENT_CUSTOMER_NAME"):
        assert secret not in serialized, "PRIVACY_CHECK_FAILED"
    assert report["execution_status"] == "DISCOVERY_PASS"
    assert report["safe_evidence"]["owner_columns"]["import_batches.owner_uid"] == "NO"
    assert report["safe_evidence"]["source_sha_index_keys"] == ["source_system", "source_kind", "source_sha256"]
    assert create_report("r31-stage1c", 2, sample, "0" * 64)["execution_status"] == "FAILED"
    print("B12_7_SELF_TEST=PASS")
    print("B12_7_RAW_OUTPUT_EXCLUSION=PASS")
    print("B12_7_PUBLISH_DEFAULT=DISABLED")
    print("B12_7_FINANCIAL_APPLY=LOCKED")
    print("B12_7_PRODUCTION_RELEASE=BLOCKED")

def main() -> int:
    parser = argparse.ArgumentParser(description="B12.7 safe, private AWS QA reporting bridge")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("self-test", help="Synthetic test; no network, no files, no AWS change")
    run = sub.add_parser("run", help="Execute one exact pinned read-only QA stage")
    run.add_argument("--stage", choices=sorted(STAGES), required=True)
    run.add_argument("--private-repo", help="Explicitly approved private GitHub reporting repository")
    run.add_argument("--token-file", help="Owner-only 0600 token file on AWS")
    publish = sub.add_parser("publish", help="Publish latest local report to verified private GitHub repo")
    publish.add_argument("--private-repo", required=True)
    publish.add_argument("--token-file", required=True)
    args = parser.parse_args()
    try:
        if args.action == "self-test":
            self_test()
            return 0
        if args.action == "run":
            if bool(args.private_repo) != bool(args.token_file):
                raise RuntimeError("PUBLISH_NEEDS_BOTH_PRIVATE_REPO_AND_TOKEN_FILE")
            report = execute(args.stage)
            persist_local(report)
            print("B12_7_STAGE=" + args.stage)
            print("B12_7_PROCESS_EXIT=" + str(report["process_exit_code"]))
            print("B12_7_EXECUTION_STATUS=" + report["execution_status"])
            print("B12_7_LOCAL_REPORT_SAVED=YES")
            if args.private_repo:
                publish_private(args.private_repo, args.token_file, report)
                print("B12_7_PRIVATE_REPORT_PUBLISHED=YES")
            else:
                print("B12_7_PRIVATE_REPORT_PUBLISHED=NO")
            print("NEXT=REVIEW_PRIVATE_QA_REPORT_AND_UPDATE_34_TASKS")
            return 0 if report["execution_status"] == "DISCOVERY_PASS" else 2
        if args.action == "publish":
            report = json.loads((report_directory() / "latest.json").read_text(encoding="utf-8"))
            if report.get("schema_version") != 1 or report.get("stage") not in STAGES:
                raise RuntimeError("LOCAL_REPORT_SCHEMA_UNTRUSTED")
            publish_private(args.private_repo, args.token_file, report)
            print("B12_7_PRIVATE_REPORT_PUBLISHED=YES")
            return 0
    except Exception as exc:
        # Never echo exception details; network and token exceptions may include sensitive URLs.
        code = "BRIDGE_FAILED"
        if isinstance(exc, RuntimeError) and re.fullmatch(r"[A-Z0-9_]+", str(exc)):
            code = str(exc)
        print("B12_7_ERROR=" + code, file=sys.stderr)
        return 2
    return 2

if __name__ == "__main__":
    raise SystemExit(main())

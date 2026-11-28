#!/usr/bin/env python3
"""R31 permanent Lightsail deployment stages 1-4: safe combined readiness.

Stage 1: the *existing* vetted pg_catalog-only schema SQL can be run on the
host via a pre-approved local read-only postgres session.
Stage 2: evaluate proof requirements; never grant employee access from names.
Stage 3: detect the missing genuine central-PG business adapter; do not repoint
the isolated QA adapter or promote a SQLite reader to a financial PG connector.
Stage 4: require independent trust-boundary and rollback approvals.
No tests are replayed, no fixtures are written, no deployment is attempted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "staging/existing_preview_deployment/r31_central_summary_schema_metadata_only.sql"
POLICY = ROOT / "staging/existing_preview_deployment/existing_preview_target_policy.json"
APP = ROOT / "staging/aws_login_v150/app.py"
OWNER_SOURCE = ROOT / "staging/aws_login_v150/r31_permanent_owner_evidence_readonly.py"
QA_ADAPTER = ROOT / "staging/aws_login_v150/r31_11_4_runtime_rls_adapter.py"
REUSE = Path(__file__).with_name("r31_stages1_4_evidence.json")
EXPECTED_SQL_BLOB = "6af351e475f901aa105bd9f8e16829f2c3e30ca5"
HOST = "https://sbi-preview.13-232-241-221.sslip.io/login"
DB = "sbi_reconciliation_main"
EXPECTED_OBJECTS = {"invoice_financial_summary", "payment_financial_summary"}
SAFE_IDENTITY_COLUMN_NAMES = {"owner_uid", "tenant_id", "organization_id", "organisation_id"}
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ALLOWED_COL_TYPE = re.compile(r"^[A-Za-z0-9 _,().\[\]\"/-]{1,180}$")


class Blocked(Exception):
    pass


def require(ok: bool, code: str) -> None:
    if not ok:
        raise Blocked(code)


def command(args: list[str], timeout: int = 12) -> bytes:
    """Run only hard-coded read-only commands; redact stderr and args on failure."""
    require(type(args) is list and all(type(v) is str for v in args), "COMMAND_CONTRACT_INVALID")
    try:
        p = subprocess.run(args, capture_output=True, check=False, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise Blocked("READONLY_COMMAND_UNAVAILABLE") from None
    require(p.returncode == 0, "READONLY_COMMAND_FAILED")
    require(len(p.stdout) <= 65536, "READONLY_OUTPUT_TOO_LARGE")
    return p.stdout


def pin_source(sha: str) -> None:
    require(SHA_RE.fullmatch(sha) is not None, "SOURCE_SHA_INVALID")
    require(command(["git", "-C", str(ROOT), "rev-parse", "HEAD"]).decode().strip() == sha,
            "SOURCE_HEAD_MISMATCH")
    require(not command(["git", "-C", str(ROOT), "status", "--porcelain"]).strip(),
            "SOURCE_NOT_CLEAN")
    blob = command([
        "git", "-C", str(ROOT), "rev-parse", "HEAD:" +
        "staging/existing_preview_deployment/r31_central_summary_schema_metadata_only.sql"
    ]).decode().strip()
    require(blob == EXPECTED_SQL_BLOB, "REVIEWED_READONLY_SQL_CHANGED")


def safe_source_contract() -> dict:
    try:
        policy = json.loads(POLICY.read_text("utf-8"))
        source = APP.read_text("utf-8")
        owner_source = OWNER_SOURCE.read_text("utf-8")
        qa_adapter = QA_ADAPTER.read_text("utf-8")
        sql = SQL.read_text("utf-8")
        reuse = json.loads(REUSE.read_text("utf-8"))
    except (OSError, UnicodeError, ValueError):
        raise Blocked("REQUIRED_SOURCE_MISSING_OR_INVALID") from None
    require(type(policy) is dict and policy.get("user_required_url") == HOST
            and policy.get("financial_apply") == "LOCKED"
            and policy.get("production_release") == "BLOCKED"
            and policy.get("actual_deployment_performed") is False,
            "EXISTING_APPLICATION_RELEASE_SCOPE_CHANGED")
    require("financial_data_connected=False" in source
            and "financial_execution_enabled=False" in source,
            "EXISTING_APPLICATION_FINANCE_GUARD_CHANGED")
    require('TABLE="payment_received_evidence_v1"' in owner_source
            and "central_postgresql_connected=False" in owner_source,
            "SQLITE_READER_SOURCE_CONTRACT_CHANGED")
    require("sbi_r31_11_4_auth_qa_20261126" in qa_adapter,
            "QA_POSTGRES_ADAPTER_SCOPE_CHANGED")
    require("BEGIN TRANSACTION READ ONLY" in sql
            and "ROLLBACK;" in sql
            and "pg_catalog" in sql
            and "sbi_reconciliation_main" in sql
            and "sbi_pr129_report_login" in sql,
            "SQL_METADATA_ONLY_GUARDS_CHANGED")
    require(type(reuse) is dict and reuse.get("schema") == "SBI-R31-STAGES1-4-REUSE-V1",
            "REUSE_EVIDENCE_INVALID")
    require(reuse.get("baseline", {}).get("financial_apply") == "LOCKED"
            and reuse.get("baseline", {}).get("production_release") == "BLOCKED"
            and reuse.get("baseline", {}).get("live_two_owner_central_pg") == "NOT_TESTED",
            "REUSE_EVIDENCE_RELEASE_GUARD_CHANGED")
    return reuse


def validate_sql_result(raw: bytes) -> dict:
    """Parse only vetted status + metadata JSON. Never print names or columns."""
    require(type(raw) is bytes and len(raw) < 65536, "SQL_METADATA_RESPONSE_INVALID")
    try:
        lines = [line.strip() for line in raw.decode("utf-8", "strict").splitlines()
                 if line.strip()]
    except UnicodeError:
        raise Blocked("SQL_METADATA_ENCODING_INVALID") from None
    expected_prefix = "R31_CENTRAL_SUMMARY_SCHEMA_IDENTITY=PASS_READONLY_POSTGRES16"
    expected_suffix = [
        "R31_CENTRAL_SUMMARY_EMPLOYEE_ISOLATION=NOT_ESTABLISHED",
        "R31_CENTRAL_SUMMARY_APP_CONNECTION=NOT_CONFIGURED",
        "R31_CENTRAL_SUMMARY_FINANCIAL_APPLY=LOCKED",
        "R31_CENTRAL_SUMMARY_PRODUCTION_RELEASE=BLOCKED",
    ]
    require(len(lines) == 6 and lines[0] == expected_prefix
            and lines[2:] == expected_suffix, "SQL_METADATA_STATUS_CONTRACT_MISMATCH")
    try:
        record = json.loads(lines[1])
    except ValueError:
        raise Blocked("SQL_METADATA_JSON_INVALID") from None
    require(type(record) is dict
            and set(record) == {
                "schema_only", "financial_rows_accessed", "app_deployed",
                "central_employee_rls_verified", "objects"
            } and record["schema_only"] is True
            and record["financial_rows_accessed"] is False
            and record["app_deployed"] is False
            and record["central_employee_rls_verified"] is False,
            "SQL_METADATA_ISOLATION_CLAIM_CHANGED")
    objs = record["objects"]
    require(type(objs) is list and len(objs) == 2, "SQL_METADATA_OBJECT_COUNT_INVALID")
    seen = set()
    total_columns = 0
    for obj in objs:
        require(type(obj) is dict and set(obj) == {
            "schema_name", "object_name", "relation_type", "rls_enabled",
            "rls_forced", "view_security_invoker", "report_reader_select",
            "column_count", "columns"
        }, "SQL_METADATA_OBJECT_INVALID")
        name = obj["object_name"]
        schema = obj["schema_name"]
        require(type(name) is str and name in EXPECTED_OBJECTS and name not in seen
                and type(schema) is str and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,62}",schema),
                "SQL_METADATA_OBJECT_IDENTITY_INVALID")
        seen.add(name)
        require(obj["relation_type"] in {"table", "partitioned_table", "view",
                                         "materialized_view"}, "SQL_METADATA_RELTYPE_INVALID")
        require(all(type(obj[field]) is bool for field in [
            "rls_enabled", "rls_forced", "view_security_invoker", "report_reader_select"
        ]), "SQL_METADATA_SECURITY_FLAGS_INVALID")
        require(obj["report_reader_select"] is True, "SQL_METADATA_REPORT_SELECT_MISSING")
        columns = obj["columns"]
        require(type(columns) is list and type(obj["column_count"]) is int
                and obj["column_count"] == len(columns) and len(columns) <= 256,
                "SQL_METADATA_COLUMN_COUNT_INVALID")
        found = set()
        for col in columns:
            require(type(col) is dict and set(col) == {"name", "type"},
                    "SQL_METADATA_COLUMN_INVALID")
            cn = col["name"]
            ct = col["type"]
            require(type(cn) is str and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,62}",cn)
                    and cn not in found and type(ct) is str
                    and ALLOWED_COL_TYPE.fullmatch(ct) is not None,
                    "SQL_METADATA_COLUMN_CONTENT_INVALID")
            found.add(cn)
        total_columns += len(columns)
    require(seen == EXPECTED_OBJECTS, "SQL_METADATA_REQUIRED_SUMMARY_MISSING")
    # Never derive authorization from column names or FORCE-RLS flags alone.
    return {"object_count": 2, "column_count": total_columns,
            "source_schema_readonly": True,
            "mapping_approved": False,
            "employee_scoped_rls_accepted": False}


def read_existing_pg_catalog() -> dict:
    """Operator-only single SQL catalog read on the already-authorized local socket.

    No user-supplied SQL, no database endpoints from input, no credentials,
    no configuration changes, no customer/financial rows and no writes.
    """
    cmd = [
        "sudo", "-n", "-u", "postgres",
        "psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1",
        "-h", "/var/run/postgresql", "-p", "5432",
        "-U", "postgres", "-d", DB, "-f", str(SQL)
    ]
    return validate_sql_result(command(cmd, timeout=30))


def combined_decision(reuse: dict, metadata: dict | None) -> dict:
    """One coherent 1->4 readiness decision; no fabricated approval."""
    require(reuse["baseline"]["financial_apply"] == "LOCKED",
            "FINANCIAL_APPLY_BASELINE_CHANGED")
    stage1 = "PASS_CATALOG_METADATA_ONLY" if metadata else "PENDING_AWS_READONLY_SCHEMA_CHECK"
    stage2 = "BLOCKED_EMPLOYEE_MAPPING_AND_SOURCE_APPROVAL"
    stage3 = "BLOCKED_PERMANENT_CENTRAL_PG_ADAPTER_NOT_IMPLEMENTED"
    stage4 = "BLOCKED_SECURITY_CHANGE_AND_ROLLBACK_NOT_APPROVED"
    return {
        "stage1": stage1, "stage2": stage2, "stage3": stage3, "stage4": stage4,
        "reusable_prior_tests": len(reuse["existing_evidence"]),
        "historical_test_suites_reexecuted": 0,
        "live_database_queries": 1 if metadata else 0,
        "remaining_real_approvals": [
            "approved_business_source_and_employee_record_mapping",
            "reviewed_per_employee_tenant_enforcement_and_readonly_db_role",
            "permanent_adapter_implementation_source_review",
            "independent_security_change_and_rollback_signoff",
            "future_real_https_two_user_own_and_cross_owner_acceptance"
        ],
        "employee_financial_access": "NOT_AUTHORIZED",
        "actual_deployment": "NOT_PERFORMED",
        "financial_apply": "LOCKED",
        "production_release": "BLOCKED"
    }


def print_decision(plan: dict) -> None:
    print("R31_COMBINED_STAGE1_SCHEMA=" + plan["stage1"])
    print("R31_COMBINED_STAGE2_SOURCE_AUTHORIZATION=" + plan["stage2"])
    print("R31_COMBINED_STAGE3_PERMANENT_BACKEND=" + plan["stage3"])
    print("R31_COMBINED_STAGE4_SECURITY_ROLLBACK=" + plan["stage4"])
    print("R31_COMBINED_REUSED_EVIDENCE_PACKAGES=" + str(plan["reusable_prior_tests"]))
    print("R31_COMBINED_HISTORICAL_QA_REEXECUTED=0")
    print("R31_COMBINED_METADATA_SQL_QUERIES=" + str(plan["live_database_queries"]))
    print("R31_COMBINED_EMPLOYEE_FINANCIAL_ACCESS=NOT_AUTHORIZED")
    print("R31_COMBINED_PERMANENT_DEPLOYMENT=NOT_PERFORMED")
    print("R31_COMBINED_FINANCIAL_APPLY=LOCKED")
    print("R31_COMBINED_PRODUCTION_RELEASE=BLOCKED")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="R31 combined stages 1-4 read-only go/no-go")
    p.add_argument("--source-sha", required=True)
    p.add_argument("--mode", choices=["source-only", "aws-readonly-schema"],
                   default="source-only")
    a = p.parse_args(argv)
    print("=== R31 COMBINED STAGES 1-4 READONLY ACCEPTANCE ===", flush=True)
    try:
        pin_source(a.source_sha)
        reuse = safe_source_contract()
        metadata = read_existing_pg_catalog() if a.mode == "aws-readonly-schema" else None
        plan = combined_decision(reuse, metadata)
        print_decision(plan)
        if metadata:
            print("R31_COMBINED_SCHEMA_OBJECTS=" + str(metadata["object_count"]))
            print("R31_COMBINED_SCHEMA_COLUMNS_TOTAL=" + str(metadata["column_count"]))
        print("R31_COMBINED_SOURCE_ONLY_CONTRACT=PASS" if not metadata
              else "R31_COMBINED_AWS_SQL_METADATA=PASS_READONLY")
        # Metadata PASS is not 1-4 overall PASS. Return nonzero to block deployment.
        print("STOP=R31_COMBINED_APPROVAL_AND_PERMANENT_INTEGRATION_REQUIRED")
        return 2
    except Blocked as e:
        status = str(e)
        print("STOP=R31_COMBINED_" + (status if re.fullmatch(r"[A-Z0-9_]{3,90}",status)
                                     else "REVIEW_REQUIRED"))
        return 2
    except (ValueError, OSError, TypeError, KeyError):
        print("STOP=R31_COMBINED_UNEXPECTED_READONLY_REVIEW_REQUIRED")
        return 2
    finally:
        print("R31_COMBINED_FINANCIAL_APPLY=LOCKED")
        print("R31_COMBINED_PRODUCTION_RELEASE=BLOCKED")


if __name__ == "__main__":
    raise SystemExit(main())

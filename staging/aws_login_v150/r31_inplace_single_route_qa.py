"""R31 same-host single-route HTTPS QA candidate — NOT DEPLOYED.

This blueprint registers exactly one QA endpoint. Firebase authentication is
supplied ONLY by the existing dashboard_sessions.install_sessions(app) hook.
No staging receipt-sync routes, financial writes, client-selected owner IDs,
or environment/host-derived database destinations are available here.
"""
from __future__ import annotations

import os
from flask import Blueprint, g, jsonify, request
from dashboard_sessions import MASTER_UID

from r31_11_4_runtime_rls_adapter import (
    ENABLE_FLAG as ADAPTER_ENABLE_FLAG,
    RuntimeRLSBlocked,
    read_tenant_source_only,
    _binding_for_uid,
)

ROUTE="/api/r31-private-qa/tenant-rls-source-r3114"
INPLACE_ENV="SBI_R31_INPLACE_RLS_ENABLED"
INPLACE_VALUE="inplace-single-route-tenant-qa-v1"
OTHER_STAGE_FLAGS=(
    "SBI_R31_PRIVATE_STAGING_ENABLED",
    "SBI_R31_11_3_RUNTIME_ENABLED",
)
ALLOWED_FIXTURES={
    "QA-A":100,
    "QA-B":200,
}
EXPECTED_MARKER_BY_ROLE={
    "r3113_login_a":"QA-A",
    "r3113_login_b":"QA-B",
}

inplace_rls=Blueprint("r31_inplace_single_rls_qa",__name__)

def enabled():
    return (
        os.environ.get(INPLACE_ENV)==INPLACE_VALUE
        and os.environ.get("SBI_R31_11_4_RUNTIME_ENABLED")==ADAPTER_ENABLE_FLAG
        and all(os.environ.get(k) is None for k in OTHER_STAGE_FLAGS)
    )

def approved_qa_user(user):
    claims=getattr(user,"custom_claims",None)
    return (
        user is not None and type(claims) is dict
        and claims.get("dil_dashboard") is True
        and claims.get("dil_admin") is not True
        and getattr(user,"disabled",True) is False
        and getattr(user,"email_verified",False) is True
        and type(getattr(user,"uid",None)) is str
        and bool(user.uid)
        and user.uid != MASTER_UID
    )

def sanitized_fixture_proof(rows, expected_role):
    """Return harmless QA markers only; refuse all ordinary/customer rows.

    Empty QA database cannot establish tenant isolation. For positive HTTPS
    acceptance, DBA must separately approve two committed QA-only fixtures,
    one per mapped owner, with cleanup and zero-row verification.
    """
    if type(rows) is not list or len(rows)>1:
        raise RuntimeRLSBlocked("QA_FIXTURE_COUNT_UNEXPECTED")
    if not rows:
        return {"fixture_state":"EMPTY_CANNOT_PROVE_ISOLATION","markers":[]}
    r=rows[0]
    if type(r) is not dict or set(r)!={
        "source_row_number","raw_sol","source_status","credit_paise"
    }:
        raise RuntimeRLSBlocked("QA_FIXTURE_SHAPE_INVALID")
    marker=r["raw_sol"]
    required_marker=EXPECTED_MARKER_BY_ROLE.get(expected_role)
    if (required_marker is None or marker != required_marker
        or type(marker) is not str or marker not in ALLOWED_FIXTURES
        or type(r["credit_paise"]) is not int
        or r["credit_paise"]!=ALLOWED_FIXTURES[marker]
        or r["source_status"]!="QA_SYNTHETIC"
        or type(r["source_row_number"]) is not int
        or r["source_row_number"]!=1):
        raise RuntimeRLSBlocked("QA_NON_SYNTHETIC_SOURCE_REFUSED")
    return {"fixture_state":"QA_SYNTHETIC_SINGLE_OWNER_ONLY","markers":[marker]}

@inplace_rls.route(
    ROUTE,
    methods=["GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"],
    provide_automatic_options=False,
)
def qa_only_tenant_source():
    # Explicitly deny all methods other than GET. No HEAD or OPTIONS DB reads.
    if request.method!="GET":
        return jsonify(error="Method not allowed",financial_execution_enabled=False),405
    if not enabled():
        return jsonify(error="QA route unavailable",financial_execution_enabled=False),503
    # Any attempt to supply client-side owner or role is rejected rather
    # than silently determining the tenant from attacker-controlled fields.
    if (request.args or request.content_length not in (None,0)
        or any(h in request.headers for h in (
        "X-Owner-Uid","X-Pg-Role","X-DIL-Owner","X-Tenant-Uid"
    ))):
        return jsonify(error="QA request parameters not accepted",
                       financial_execution_enabled=False),400
    user=getattr(g,"dil_user",None)
    if not approved_qa_user(user):
        return jsonify(error="Approved QA employee required",
                       financial_execution_enabled=False),403
    try:
        # Always uses verified Firebase UID -> strictly mapped PostgreSQL
        # session_user -> forced RLS. No superuser or shared-report fallback.
        role,_secret_path=_binding_for_uid(user.uid)
        if role not in EXPECTED_MARKER_BY_ROLE:
            return jsonify(error="QA account is not approved for this endpoint",
                           financial_execution_enabled=False),403
        rows=read_tenant_source_only(user,limit=3)
        proof=sanitized_fixture_proof(rows,role)
    except RuntimeRLSBlocked:
        return jsonify(error="Restricted QA source unavailable",
                       financial_execution_enabled=False),503
    except Exception:
        # Never log/return PostgreSQL or Firebase identifiers/queries/errors.
        return jsonify(error="Restricted QA source unavailable",
                       financial_execution_enabled=False),503
    return jsonify(
        report="R31_INPLACE_TENANT_RLS_SYNTHETIC_QA_ONLY",
        fixture_state=proof["fixture_state"],
        synthetic_owner_fixture_markers=proof["markers"],
        invoice_generation_enabled=False,
        gst_generation_enabled=False,
        reconciliation_execution_enabled=False,
        financial_execution_enabled=False,
        production_financial_writes=False,
    )

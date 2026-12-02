"""Separate B12 employee synthetic QA WSGI candidate (never deploy live).

This module is an *independent source candidate*, not an automatic replacement
for the current sbi-reports-main image. Current Bulk Report and Caddy routing
must remain unchanged until a backwards-compatible in-place release exists.
Private Tailscale's private_entrypoint must never be routed to public Caddy.
"""

import os

from flask import g, jsonify, request

from b12_personal_browser_policy import (
    PUBLIC_METHODS,
    personal_request_permitted,
)

SITE_ORIGIN = "https://sbi-preview.13-232-241-221.sslip.io"
SITE_HOST = "sbi-preview.13-232-241-221.sslip.io"

# Exact opt-in. No accidental public candidate when instantiated from an
# unrelated QA or production image.
if os.environ.get("B12_EMPLOYEE_QA_ENABLED") != "synthetic-only-v1":
    raise RuntimeError("EMPLOYEE_QA_NOT_APPROVED")
if os.environ.get("B12_PERSONAL_BROWSER_MODE") != "personal-readonly-v1":
    raise RuntimeError("B12_PERSONAL_BROWSER_MODE_NOT_APPROVED")

# Force fail-closed write settings BEFORE importing the app/blueprints.
# Optional worker role and data-source checks remain in feature-level handlers.
_LOCKED = {
    "SBI_R31_PRIVATE_STAGING_ENABLED": "0",
    "SBI_R31_11_3_RUNTIME_ENABLED": "0",
    "SBI_R31_11_4_RUNTIME_ENABLED": "0",
    "SBI_PRIVATE_REPORTS_QA_ENABLED": "0",
    "SBI_INVOICE_GST_FINALIZE_ENABLED": "0",
    "SBI_CREDIT_NOTE_FINALIZE_ENABLED": "0",
    "SBI_INVOICE_GST_CANCELLATION_ENABLED": "0",
    "SBI_INVOICE_GST_DEPLOYMENT_MODE": "PERSONAL_READONLY",
}
for _key, _value in _LOCKED.items():
    os.environ[_key] = _value

# Load previously QA-qualified read-only Invoice/GST and Credit Note surfaces.
# Without approved read-only database credentials/source XLSX, corresponding
# handlers continue to respond with 503 instead of fabricating financial data.
os.environ["SBI_PRIVATE_INVOICE_UI_ENABLED"] = "1"
os.environ["SBI_PRIVATE_SBI_MASTER_LOOKUP_ENABLED"] = "1"
os.environ["SBI_INVOICE_GST_ENABLED"] = "1"
os.environ["SBI_CREDIT_NOTE_ENABLED"] = "1"

from app import app  # noqa: E402
from dashboard_sessions import ORIGINS, is_master  # noqa: E402
from b12_employee_qa_policy import (  # noqa: E402
    ScopeDenied, authorize_employee, employee_request_permitted, install_employee_qa,
)

# Retain live AWS Bulk Report and certified snapshot catalog capabilities.
# These blueprints came from the deployed Reports source revision
# 1d3139b32949a9bb83ee2191858a12275220ca3b. Bulk Report only
# processes a submitted XLSX in memory; the snapshot catalog remains
# NOT_CONNECTED without independently approved data.
from bulk_reports import bulk_report  # noqa: E402
from readonly_reports_gateway import readonly_reports  # noqa: E402

app.register_blueprint(bulk_report)
app.register_blueprint(readonly_reports)
install_employee_qa(app)

# This is the public SSLIP entrypoint, NOT the Tailscale-only entrypoint.
# Reject legacy-origin POST requests, wildcards and unknown Host values.
ORIGINS.clear()
ORIGINS.add(SITE_ORIGIN)
app.config["TRUSTED_HOSTS"] = [SITE_HOST]

@app.before_request
def personal_browser_owner_and_method_gate():
    # install_sessions(app) was registered by app.py before this handler.
    # All non-public paths have an independently Firebase-verified g.dil_user.
    method = request.method
    path = request.path

    if path in PUBLIC_METHODS:
        if not personal_request_permitted(path, method):
            return jsonify(error="PERSONAL_METHOD_NOT_ALLOWED"), 403
        return None

    user = getattr(g, "dil_user", None)
    if user is None:
        return jsonify(error="Login required"), 401
    if not is_master(user):
        if not employee_request_permitted(path, method):
            return jsonify(error="EMPLOYEE_ROUTE_DENIED"), 403
        try:
            authorize_employee()
        except ScopeDenied:
            return jsonify(error="EMPLOYEE_SCOPE_DENIED"), 403
        if not personal_request_permitted(path, method):
            return jsonify(error="B12_PERSONAL_READONLY_ROUTE_LOCKED"), 403
        return None

    allow_evidence_upload = (
        os.environ.get("B12_PERSONAL_ALLOW_EVIDENCE_UPLOAD") == "1"
    )
    if not personal_request_permitted(
        path, method, evidence_upload=allow_evidence_upload
    ):
        return jsonify(
            error="B12_PERSONAL_READONLY_ROUTE_LOCKED",
            financial_execution_enabled=False,
            invoice_finalization_enabled=False,
        ), 403

    return None


@app.after_request
def personal_browser_no_store(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

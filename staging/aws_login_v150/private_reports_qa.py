"""U5J.28C-R1: explicit QA-only source report routes for the private app.

These routes do NOT produce synthetic customer rows or access old Firestore,
PostgreSQL financial tables, or remote services. A separate, approved and
owner-scoped provider must be supplied after data-source certification.
"""
import os
from flask import Blueprint, Response, g, jsonify

from sbi_report_access import can_view_report

KINDS = frozenset(("unpaid", "ok", "error-value", "balance-review"))


def create_private_reports_qa_blueprint(provider=None):
    """Register only in privately authorized QA; no source means 503."""
    bp = Blueprint("private_reports_qa", __name__)

    def deny(code, status):
        result = jsonify(error=code, financial_execution_enabled=False,
                         reconciliation_executed=False)
        result.headers["Cache-Control"] = "private, no-store"
        result.headers["X-Content-Type-Options"] = "nosniff"
        return result, status

    def authorized():
        return can_view_report(
            getattr(g, "dil_user", None),
            getattr(g, "dil_identity", None),
        )

    @bp.get("/api/reports")
    def index():
        if not authorized():
            return deny("REPORT_VIEWER_PERMISSION_REQUIRED", 403)
        if provider is None:
            return deny("REPORT_DATA_SOURCE_NOT_CONNECTED", 503)
        # Only an independently reviewed owner-scoped provider may be wired.
        # No provider is supplied by the current AWS application.
        try:
            metadata = provider.get_metadata(
                getattr(g.dil_user, "uid", None)
            )
        except Exception:
            return deny("REPORT_SOURCE_VERIFICATION_FAILED", 503)
        if not isinstance(metadata, dict) or metadata.get("version") != "1.4.2" or (
            metadata.get("reconciliation_executed") is not False
        ) or type(metadata.get("completed_import_rows")) is not int or (
            metadata["completed_import_rows"] < 0
        ) or not isinstance(metadata.get("reports"), dict) or (
            set(metadata["reports"]) != KINDS
        ):
            return deny("REPORT_SOURCE_CONTRACT_UNVERIFIED", 503)
        if any(
            not isinstance(v, dict)
            or type(v.get("rows")) is not int or v["rows"] < 0
            for v in metadata["reports"].values()
        ):
            return deny("REPORT_SOURCE_CONTRACT_UNVERIFIED", 503)
        response = jsonify(metadata)
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @bp.get("/api/reports/<kind>.csv")
    def csv_report(kind):
        if not authorized():
            return deny("REPORT_VIEWER_PERMISSION_REQUIRED", 403)
        if kind not in KINDS:
            return deny("REPORT_KIND_NOT_APPROVED", 404)
        if provider is None:
            return deny("REPORT_DATA_SOURCE_NOT_CONNECTED", 503)
        try:
            payload, count = provider.get_csv(
                getattr(g.dil_user, "uid", None), kind
            )
        except Exception:
            return deny("REPORT_SOURCE_VERIFICATION_FAILED", 503)
        if (not isinstance(payload, bytes)
                or len(payload) > 48 * 1024 * 1024
                or type(count) is not int or count < 0 or count > 20000):
            return deny("REPORT_SOURCE_CONTRACT_UNVERIFIED", 503)
        response = Response(payload, content_type="text/csv; charset=utf-8")
        response.headers["Content-Disposition"] = (
            'attachment; filename="sbi-' + kind + '-private-qa.csv"'
        )
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Report-Rows"] = str(count)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return bp

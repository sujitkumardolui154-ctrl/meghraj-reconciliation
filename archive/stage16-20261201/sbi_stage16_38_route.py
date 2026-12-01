"""Stage 16.38 nonproduction reference, archived from conversation.

Disabled by default; requires middleware and restricted connector.
"""
from flask import Blueprint, current_app, g, jsonify
from sbi_stage16_32_owner_binding import (
    verified_owner_uid, OwnerBindingError
)
from sbi_stage16_33_scoped_read import read_own_invoice_ids

def create_stage16_blueprint(open_restricted_connection):
    bp = Blueprint("stage16_owner_read", __name__)

    @bp.get("/api/stage16/owner-invoices")
    def owner_invoices():
        if current_app.config.get(
            "STAGE16_ISOLATED_ROUTE_ENABLED"
        ) is not True:
            return jsonify(error="FEATURE_DISABLED"), 503
        if current_app.extensions.get("dil_sessions") is not True:
            return jsonify(error="AUTH_MIDDLEWARE_REQUIRED"), 503
        user = getattr(g, "dil_user", None)
        if user is None:
            return jsonify(error="SESSION_REQUIRED"), 401
        try:
            uid = verified_owner_uid()
            if uid != user.uid:
                raise OwnerBindingError("OWNER_MISMATCH")
            with open_restricted_connection(uid) as conn:
                rows = read_own_invoice_ids(conn, limit=20)
            return jsonify(
                invoice_ids=rows,
                financial_execution_enabled=False
            )
        except OwnerBindingError:
            return jsonify(error="ACCESS_DENIED"), 403
        except Exception:
            return jsonify(error="SERVICE_UNAVAILABLE"), 503
    return bp

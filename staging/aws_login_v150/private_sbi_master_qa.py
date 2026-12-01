"""U5J.28C-B8 — private read-only SBI source-master lookup for Invoice UI.

This is ONLY a candidate SOURCE reference, never a verified invoice customer
or verified generation location. It does not import the master into invoice_qa,
does not select an invoice branch, and does not enable invoice finalization.
The 1,484-branch XLSX must be mounted privately, read-only and hash pinned.
"""
import os
from pathlib import Path
import re

from flask import Blueprint, jsonify, request
from master_workbook_gate import inspect_private_workbook
from u5j28c_full_master_lookup import lookup_source_mapping

MASTER_PIN = "ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0"
SOURCE_STATUS = "WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT"
SOURCE_FILE_NAME = "SBI_SOL_Branch_Master_FINAL.xlsx"
MAX_SOURCE_BYTES = 10 * 1024 * 1024


class SourceMasterUnavailable(RuntimeError):
    pass


def configured_source():
    """Fail closed unless the operator has explicitly pinned a private XLSX."""
    path_string = os.environ.get("SBI_PRIVATE_SBI_MASTER_XLSX", "")
    if not path_string:
        raise SourceMasterUnavailable("PRIVATE_SBI_MASTER_NOT_CONNECTED")
    path = Path(path_string)
    if (not path.is_absolute() or path.name != SOURCE_FILE_NAME
            or path.is_symlink() or path.parent.is_symlink()):
        raise SourceMasterUnavailable("PRIVATE_SBI_MASTER_SOURCE_UNSAFE")
    try:
        if not path.is_file() or not 0 < path.stat().st_size <= MAX_SOURCE_BYTES:
            raise SourceMasterUnavailable("PRIVATE_SBI_MASTER_SOURCE_UNAVAILABLE")
    except OSError:
        raise SourceMasterUnavailable("PRIVATE_SBI_MASTER_SOURCE_UNAVAILABLE") from None
    return path


def read_source_mapping(sol: str):
    """Hash/format/check every read; no caching, financial database or writes."""
    audit = inspect_private_workbook(configured_source())
    if (audit.get("source_sha256") != MASTER_PIN
            or audit.get("canonical_count") != 1484
            or audit.get("supplemental_review_rows_excluded") != 19
            or audit.get("source_status") != SOURCE_STATUS
            or audit.get("issue_counts") != {"ALIAS_POINTS_TO_MULTIPLE_SOL": 8}
            or audit.get("optional_notice_counts", {}).get(
                "LOCATION_UNMAPPED_REFERENCE_ONLY") != 917):
        raise SourceMasterUnavailable("PRIVATE_SBI_MASTER_INTEGRITY_REVIEW_REQUIRED")
    return lookup_source_mapping(audit, sol)


def create_private_sbi_master_lookup_blueprint(*, can_read, can_create,
                                               source_lookup=None):
    blueprint = Blueprint(
        "private_sbi_master_qa", __name__, url_prefix="/api/invoice-gst"
    )
    lookup = source_lookup if source_lookup is not None else read_source_mapping

    @blueprint.get("/source-branch")
    def source_branch():
        # Firebase session is validated by the host's global before_request.
        if not (can_read() or can_create()):
            return jsonify(error="INVOICE_BRANCH_LOOKUP_PERMISSION_REQUIRED",
                           financial_execution_enabled=False), 403
        sol = request.args.get("sol", "")
        if not isinstance(sol, str) or re.fullmatch(r"[0-9]{5}", sol) is None:
            return jsonify(error="EXACT_FIVE_DIGIT_SOL_REQUIRED",
                           financial_execution_enabled=False), 400
        try:
            mapping = lookup(sol)
        except SourceMasterUnavailable as exc:
            return jsonify(error=str(exc), financial_execution_enabled=False), 503
        except Exception:
            # No branch/source details in exceptions or infrastructure logs.
            return jsonify(error="PRIVATE_SBI_MASTER_INTEGRITY_REVIEW_REQUIRED",
                           financial_execution_enabled=False), 503
        if not isinstance(mapping, dict) or mapping.get("verified") is not False:
            return jsonify(error="PRIVATE_SBI_MASTER_RESULT_UNTRUSTED",
                           financial_execution_enabled=False), 503
        if mapping.get("matched") is True and mapping.get("sol_id") != sol:
            return jsonify(error="PRIVATE_SBI_MASTER_RESULT_UNTRUSTED",
                           financial_execution_enabled=False), 503
        safe = {
            "status": mapping.get("status"),
            "matched": mapping.get("matched"),
            "verified": False,
            "selectable_for_invoice": False,
            "sol_id": mapping.get("sol_id") if mapping.get("matched") else None,
            "official_name_candidate": (
                mapping.get("official_name_candidate") if mapping.get("matched") else None
            ),
            "billing_location_candidate": (
                mapping.get("billing_location_candidate")
                if mapping.get("matched") else None
            ),
            "financial_execution_enabled": False,
        }
        response = jsonify(safe)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return blueprint

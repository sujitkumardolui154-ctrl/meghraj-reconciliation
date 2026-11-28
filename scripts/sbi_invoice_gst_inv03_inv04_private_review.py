#!/usr/bin/env python3
"""INV-03 row-only exception CSV + INV-04 approved PDF/GST offline reference.

Operator-only, source-pinned, no database/network calls, no financial writes.
Keep private source files and generated CSV/JSON on an authorized QA machine.
The review CSV deliberately contains sheet row + issue code, not names,
SOL IDs, addresses, source aliases, or any customer/vendor financial data.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

REPO = Path(__file__).resolve().parents[1]
MASTER_GATE = REPO / "staging/invoice-gst/master_workbook_gate.py"
INVOICE_CORE = REPO / "dashboard_source/invoice_gst_core.py"
APPROVED_MASTER_SHA = "ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0"
APPROVED_PDF_SHA = "631bfbcb15c4db3edca61f953bbe3f2e865dac370ff0f437cf443afacb111495"
EXPECTED_PDF_PAGES = 6
EXPECTED_GST_HEADERS = (
    "FY", "Invoice Branch", "Invoice Generate Location", "Month",
    "Invoice Date", "Branch Code", "Client Name", "Branch Code",
    "GST NO", "Invoice No", "Taxable Amount", "CGST", "SGST",
    "Total Bill Amount", "Error / Verification Flags",
    "Original Extracted Branch Name",
)
ISSUE_CODE = re.compile(r"^[A-Z][A-Z0-9_]{2,90}$")
COLS = (
    "Source Sheet", "Source Row", "Exception Code", "Review Status",
    "Independent Evidence Reference", "Reviewer", "Proposed Correction",
    "Review Decision Date",
)


class PrivateReviewError(ValueError):
    pass


def _load(module_name, path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise PrivateReviewError("REQUIRED_REVIEW_MODULE_MISSING")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def pinned_file(path, expected):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise PrivateReviewError("PINNED_SOURCE_FILE_MISSING_OR_SYMLINK")
    if _file_hash(path) != expected:
        raise PrivateReviewError("APPROVED_SOURCE_SHA256_MISMATCH")
    return path


def check_pdf_reference(path):
    pinned_file(path, APPROVED_PDF_SHA)
    try:
        from pypdf import PdfReader
    except ImportError:
        raise PrivateReviewError("ISOLATED_PYPDF_DEPENDENCY_REQUIRED") from None
    try:
        pdf = PdfReader(str(path), strict=True)
        if pdf.is_encrypted:
            raise PrivateReviewError("PDF_REFERENCE_ENCRYPTED")
        pages = len(pdf.pages)
    except PrivateReviewError:
        raise
    except Exception:
        raise PrivateReviewError("PDF_REFERENCE_UNREADABLE") from None
    if pages != EXPECTED_PDF_PAGES:
        raise PrivateReviewError("OWNER_APPROVED_PDF_PAGE_COUNT_MISMATCH")
    return {
        "approved_pdf_sha256": APPROVED_PDF_SHA,
        "pdf_page_count": pages,
        "pdf_reference_structural_check": "PASS_APPROVED_BYTES_AND_PAGE_COUNT",
        "generated_invoice_pixel_parity": "NOT_TESTED",
    }


def verify_gst_contract():
    """Synthetic contract oracle only; no real invoice or GST month assignment."""
    core = _load("inv04_invoice_gst_core", INVOICE_CORE)
    if tuple(core.HEADERS) != EXPECTED_GST_HEADERS or len(core.HEADERS) != 16:
        raise PrivateReviewError("GST_16_COLUMN_HEADER_CONTRACT_MISMATCH")
    branch = {
        "verified": True, "branch_key": "QA-00001",
        "client_name": "QA SBI SAMPLE BRANCH", "invoice_branch": "QA KOLKATA",
        "invoice_generate_location": "QA KOLKATA",
        "original_branch_name": "QA ORIGINAL SAMPLE",
        "sol_id": "00001", "client_class": "SBI_BANK",
        "gstin": "19AAACS8577K3ZK", "recipient_title": "QA TEST MANAGER",
        "customer_address": "QA SYNTHETIC ADDRESS", "state_code": "19",
    }
    source = {
        "invoice_no": "MXP99001", "branch_key": "QA-00001",
        "service_from": "2026-09-01", "service_to": "2026-09-30",
        "invoice_date": "2026-10-03",
        "shipments": [
            {
                "dispatch_date": "2026-09-12", "lr_no": "QA-LR-1",
                "packet_ref_no": "", "consignee": "QA TEST CONSIGNEE",
                "weight_kg": "0.500", "amount": "100.00",
            }
        ],
    }
    draft = core.build_invoice(source, branch)
    if (draft["status"] != "PREVIEW" or draft["taxable"] != "100.00"
            or draft["cgst"] != "9.00" or draft["sgst"] != "9.00"
            or draft["total"] != "118.00"
            or draft["service_month"] != "September 2026"
            or draft["invoice_date"] != "2026-10-03"
            or draft["financial_execution_enabled"] is not False):
        raise PrivateReviewError("SYNTHETIC_INVOICE_CONTRACT_MISMATCH")
    # Test gst_row formatting only; this does NOT finalize an invoice.
    synthetic = dict(draft, status="FINALIZED", verification_flags="")
    row = core.gst_row(synthetic)
    if (len(row) != 16 or row[5] != row[7] or row[5] != "00001"
            or row[6] != "QA SBI SAMPLE BRANCH"
            or row[8] != "19AAACS8577K3ZK"
            or row[9] != "MXP99001" or row[3] != "September 2026"
            or Decimal(row[10]) + Decimal(row[11]) + Decimal(row[12])
            != Decimal(row[13])):
        raise PrivateReviewError("SYNTHETIC_GST_16_COLUMN_ROW_MISMATCH")
    multi = dict(source, service_to="2026-10-31",
                 invoice_date="2026-11-03")
    multi["shipments"] = [
        dict(source["shipments"][0], dispatch_date="2026-10-12")
    ]
    overlap = core.build_invoice(multi, branch)
    if (overlap["gst_period_policy"] != "MULTI_MONTH_REVIEW_REQUIRED"
            or not overlap["multi_month_period"]):
        raise PrivateReviewError("MULTI_MONTH_GST_FAIL_CLOSED_REGRESSION")
    return {
        "synthetic_gst_16_column_contract": "PASS_OFFLINE_ONLY",
        "synthetic_invoice_tax_arithmetic": "PASS_OFFLINE_ONLY",
        "multi_month_gst_policy": "REVIEW_REQUIRED_NOT_ATTRIBUTED",
        "actual_exported_gst_xlsx_parity": "NOT_TESTED",
    }


def row_exception_data(audit):
    result = []
    for issue in audit["issues"]:
        num = issue.get("row")
        code = issue.get("code")
        if (type(num) is not int or num < 2
                or num > audit["canonical_count"] + 1
                or not isinstance(code, str) or not ISSUE_CODE.fullmatch(code)):
            raise PrivateReviewError("INVALID_MASTER_ISSUE_DATA")
        result.append((
            "Clean Branch Master", num, code, "PENDING_REVIEW", "", "", "", ""
        ))
    if len(result) != audit["issue_count"]:
        raise PrivateReviewError("ISSUE_ROWS_COUNT_MISMATCH")
    return result


def private_directory(path):
    path = Path(path)
    if not path.is_dir() or path.is_symlink():
        raise PrivateReviewError("PRIVATE_OUTPUT_DIRECTORY_REQUIRED")
    info = path.stat()
    if (info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077):
        raise PrivateReviewError("PRIVATE_OUTPUT_DIRECTORY_PERMISSIONS_REQUIRED")
    return path


def _new_file(path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return os.open(path, flags, 0o600)


def write_private_review(audit, pdf_data, gst_data, target):
    target = private_directory(target)
    # New report version keeps existing 932-case historical evidence untouched.
    stem = "inv03_inv04_policy_v2_" + audit["source_sha256"][:12]
    csv_path = target / (stem + "_exception_rows.csv")
    json_path = target / (stem + "_aggregate.json")
    optional_path = target / (stem + "_optional_address_pin.csv")
    rows = row_exception_data(audit)
    notices = audit.get("optional_notices", [])
    if any((not isinstance(note, dict)
            or type(note.get("row")) is not int
            or not 2 <= note["row"] <= audit["canonical_count"] + 1
            or note.get("status") not in ("NO ADDRESS", "NO PIN CODE"))
           for note in notices):
        raise PrivateReviewError("INVALID_OPTIONAL_ADDRESS_PIN_NOTICES")
    if len(notices) != audit.get("optional_notice_count", 0):
        raise PrivateReviewError("OPTIONAL_NOTICE_COUNT_MISMATCH")
    counts = audit["issue_counts"]
    report = {
        "milestone": "INV03_INV04_PRIVATE_OFFLINE_ACCEPTANCE",
        "source_sha256": audit["source_sha256"],
        "canonical_count": audit["canonical_count"],
        "candidate_count": audit["canonical_candidates"],
        "supplemental_review_rows_excluded": audit["supplemental_review_rows_excluded"],
        "issue_occurrences": audit["issue_count"],
        "distinct_affected_source_rows": len({i[1] for i in rows}),
        "issue_counts": counts,
        "optional_notice_count": len(notices),
        "optional_notice_counts": audit.get("optional_notice_counts", {}),
        "optional_address_pin_report": optional_path.name,
        "optional_address_pin_severity": "INFORMATIONAL_NOT_BLOCKING",
        "source_status": audit["source_status"],
        "review_records_written": len(rows),
        "review_status": "ALL_EXCEPTIONS_PENDING_INDEPENDENT_REVIEW",
        "approved_branch_import": "NOT_AUTHORIZED",
        **pdf_data,
        **gst_data,
        "vendor_asset_approval": "PENDING_PRIVATE_ORIGINAL_BUNDLE",
        "authenticated_invoice_gst_endpoints": "NOT_TESTED",
        "financial_apply": "LOCKED",
        "production_release": "BLOCKED",
        "database_writes": "NONE",
    }
    created = []
    try:
        with os.fdopen(_new_file(csv_path), "w", newline="", encoding="utf-8") as stream:
            created.append(csv_path)
            writer = csv.writer(stream)
            writer.writerow(COLS)
            writer.writerows(rows)
        with os.fdopen(_new_file(optional_path), "w", newline="", encoding="utf-8") as stream:
            created.append(optional_path)
            writer = csv.writer(stream)
            writer.writerow(("Source Sheet", "Source Row", "Address/PIN Status", "Severity"))
            writer.writerows(("Clean Branch Master", note["row"], note["status"], "INFORMATIONAL") for note in notices)
        with os.fdopen(_new_file(json_path), "w", encoding="utf-8") as stream:
            created.append(json_path)
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return report, csv_path, json_path


def run(master, pdf, output):
    pinned_file(master, APPROVED_MASTER_SHA)
    gate = _load("inv03_private_master_gate", MASTER_GATE)
    audit = gate.inspect_private_workbook(master)
    if (audit["source_sha256"] != APPROVED_MASTER_SHA
            or audit["canonical_count"] != 1484
            or audit["supplemental_review_rows_excluded"] != 19
            or audit["source_status"]
            != "WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT"):
        raise PrivateReviewError("APPROVED_MASTER_AUDIT_CONTRACT_MISMATCH")
    return write_private_review(
        audit, check_pdf_reference(pdf), verify_gst_contract(), output
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-xlsx", required=True, type=Path)
    parser.add_argument("--approved-pdf", required=True, type=Path)
    parser.add_argument("--private-output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report, csv_path, json_path = run(
            args.source_xlsx, args.approved_pdf, args.private_output_dir
        )
    except Exception as exc:
        # No exception strings: paths/third-party parser errors may reveal
        # private file metadata or other sensitive local details.
        print(json.dumps({
            "status": "BLOCKED_PRIVATE_INV03_INV04_REVIEW",
            "error_class": type(exc).__name__,
            "financial_apply": "LOCKED",
            "production_release": "BLOCKED",
        }))
        return 2
    print("INV03_EXCEPTION_REVIEW_CSV=" + str(csv_path))
    print("INV03_INV04_AGGREGATE_REPORT=" + str(json_path))
    print("INV03_OPTIONAL_ADDRESS_PIN_CSV=" + str(json_path.parent / report["optional_address_pin_report"]))
    print(json.dumps(report, indent=2, sort_keys=True))
    print("INV03_INV04_COMPLETED=REVIEW_ONLY_NOT_LIVE_ACCEPTANCE")
    return 0


if __name__ == "__main__":
    sys.exit(main())

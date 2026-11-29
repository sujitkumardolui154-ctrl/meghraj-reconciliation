"""U5J.28C-B7 private, read-only active SBI invoice/SOL evidence audit.

The SBI master includes all bank branches; the Invoice Details. worksheet
supplies the actual transaction population. No financial writes, source
modification, report downloads, automatic padding or mapping approvals.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, datetime
import hashlib
import os
from pathlib import Path
import re

from openpyxl import load_workbook
from master_workbook_gate import inspect_private_workbook

MASTER_SHA256 = "ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0"
OUT_NAME = "SBI_U5J28C_B7_ACTIVE_INVOICE_MAPPING_REVIEW.csv"
SOL_RE = re.compile(r"[0-9]{5}\Z")
# Approved original R24 invoice sheet; explicitly forbid inferred column moves.
SOURCE_LAYOUTS = {
    34: {"invoice_no": 9, "taxable": 10, "cgst": 11, "sgst": 12, "total": 13},
    35: {"invoice_no": 10, "taxable": 11, "cgst": 12, "sgst": 13, "total": 14},
}
CSV_FIELDS = (
    "Review Status", "Source Row", "Invoice No (SOURCE)",
    "Invoice Date (SOURCE)", "SOL ID (SOURCE TEXT ONLY)",
    "Client Name (SOURCE)", "Official Branch Name (MASTER REFERENCE)",
    "Invoice Branch (SOURCE)", "Invoice Generation Location (SOURCE)",
    "Review Reasons", "Verified Location (REVIEWER INPUT)",
    "Reviewer", "Approval Evidence Reference",
)
MAX_SOURCE_ROWS = 25000


class SourceReviewError(ValueError):
    pass


def _text(value):
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value).strip()


def _normal(value):
    return re.sub(r"[^A-Z0-9]+", " ", _text(value).upper()).strip()


def _excel_safe(value):
    s = _text(value)
    if s.lstrip().startswith(("=", "+", "-", "@")) or s.startswith(("\t", "\r", "\n")):
        return "'" + s
    return s


def check_invoice_headers(headers):
    """No indexing from unreviewed or shifted Excel versions."""
    width = len(headers)
    if width not in SOURCE_LAYOUTS:
        raise SourceReviewError("UNSUPPORTED_INVOICE_SOURCE_COLUMN_COUNT")
    expected = {
        2: "Invoice Branch", 3: "Invoice Generate Location",
        5: "Invoice Date", 6: "Branch Code", 7: "Client Name",
    }
    layout = SOURCE_LAYOUTS[width]
    expected.update({
        layout["invoice_no"]: "Invoice No",
        layout["taxable"]: "Taxable Amount",
        layout["cgst"]: "CGST",
        layout["sgst"]: "SGST",
        layout["total"]: "Total Bill Amount",
    })
    if width == 35:
        expected[8] = "Branch Code"
    if any(headers[col] != label for col, label in expected.items()):
        raise SourceReviewError("ORIGINAL_INVOICE_SOURCE_HEADER_MISMATCH")
    return layout


def review_source_rows(headers, numbered_rows, candidates, alias_issue_rows):
    """All exact 5-digit SOLs are REFERENCES only; no approval inferred."""
    layout = check_invoice_headers(headers)
    source = []
    reasons = Counter()
    seen_invoices = defaultdict(list)
    for n, cells in numbered_rows:
        if n > MAX_SOURCE_ROWS + 1:
            raise SourceReviewError("SOURCE_ROW_LIMIT_EXCEEDED")
        values = list(cells)
        if len(values) < len(headers):
            values.extend([None] * (len(headers) - len(values)))
        invoice_raw = values[layout["invoice_no"]]
        no = _text(invoice_raw)
        sol_raw = values[6]
        sol = _text(sol_raw)
        name = _text(values[7])
        location = _text(values[3])
        invoice_branch = _text(values[2])
        issue_date = _text(values[5])
        if not (no or sol or name or location or issue_date):
            continue
        errors = []
        invoice_is_text = isinstance(invoice_raw, str) and not no.startswith("=")
        if not invoice_is_text or not no:
            errors.append("INVOICE_NUMBER_NOT_VERIFIED_TEXT")
        elif not no.upper().startswith("MXP"):
            # Preserve nonstandard IDs for owner review, never discard rows.
            errors.append("INVOICE_NUMBER_FORMAT_REVIEW")
        else:
            seen_invoices[no.casefold()].append(n)

        if not isinstance(sol_raw, str):
            errors.append("SOL_NOT_TEXT_SOURCE_REVIEW")
        elif not SOL_RE.fullmatch(sol):
            errors.append("SOL_NOT_EXACT_FIVE_DIGIT_TEXT")
        master = candidates.get(sol) if isinstance(sol_raw, str) and SOL_RE.fullmatch(sol) else None
        if master is None:
            errors.append("NO_EXACT_MASTER_SOL_MATCH")
        else:
            if master["source_row"] in alias_issue_rows:
                errors.append("MASTER_ALIAS_CONFLICT_REVIEW")
            if not name or _normal(name) != _normal(master["Official Branch Name"]):
                errors.append("CLIENT_NAME_SOURCE_MASTER_REVIEW")

        if not location or location.startswith("="):
            errors.append("INVOICE_GENERATION_LOCATION_UNMAPPED")
        # A present location is NOT automatically verified against legal
        # recipient evidence or most-frequent historical billing labels.
        if not issue_date or issue_date.startswith("="):
            errors.append("INVOICE_DATE_UNVERIFIED")
        if not invoice_branch or invoice_branch.startswith("="):
            errors.append("INVOICE_BRANCH_UNVERIFIED")

        source.append({
            "row": n, "invoice": no, "sol": sol, "source_name": name,
            "official_name": master["Official Branch Name"] if master else "",
            "invoice_branch": invoice_branch, "location": location,
            "issue_date": issue_date, "master_exact": master is not None,
            "errors": errors,
        })

    duplicate_keys = {key for key, nums in seen_invoices.items() if len(nums) > 1}
    active_master_sols = set()
    invalid_error_count = 0
    for row in source:
        if row["invoice"].casefold() in duplicate_keys:
            row["errors"].append("DUPLICATE_INVOICE_NUMBER")
        # Report "Invalid Error" only when a transaction cannot be mapped
        # (SOL absent, source location blank) or invoice number duplicates.
        # Name differences and present-but-unverified locations need review.
        core_mapping_failures = {
            "SOL_NOT_TEXT_SOURCE_REVIEW", "SOL_NOT_EXACT_FIVE_DIGIT_TEXT",
            "NO_EXACT_MASTER_SOL_MATCH",
            "INVOICE_GENERATION_LOCATION_UNMAPPED",
            "DUPLICATE_INVOICE_NUMBER",
        }
        row["status"] = (
            "Invalid Error" if any(e in core_mapping_failures for e in row["errors"])
            else "PENDING_INDEPENDENT_REVIEW"
        )
        invalid_error_count += row["status"] == "Invalid Error"
        if row["master_exact"] and row["invoice"]:
            active_master_sols.add(row["sol"])
        reasons.update(row["errors"])

    return {
        "rows": source,
        "source_rows": len(source),
        "distinct_invoice_numbers": len(seen_invoices),
        "duplicate_invoice_groups": len(duplicate_keys),
        "distinct_exact_master_sols_with_invoices": len(active_master_sols),
        "invalid_error_preview_rows": invalid_error_count,
        "reasons": dict(reasons),
    }


def audit_private_sources(master_xlsx, invoice_xlsx):
    master_path = Path(master_xlsx)
    invoice_path = Path(invoice_xlsx)
    if (not master_path.is_file() or master_path.suffix.lower() != ".xlsx"
            or not invoice_path.is_file() or invoice_path.suffix.lower() != ".xlsx"):
        raise SourceReviewError("PRIVATE_XLSX_SOURCES_REQUIRED")
    digest = hashlib.sha256(master_path.read_bytes()).hexdigest()
    if digest != MASTER_SHA256:
        raise SourceReviewError("SBI_MASTER_HISTORICAL_HASH_MISMATCH")
    master = inspect_private_workbook(master_path)
    if master["canonical_count"] != 1484 or master["source_status"] != (
        "WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT"
    ):
        raise SourceReviewError("SBI_REFERENCE_MASTER_CONTRACT_MISMATCH")
    candidates = {r["SOL ID"]: r for r in master["candidates"]}
    if len(candidates) != 1484:
        raise SourceReviewError("DUPLICATE_MASTER_SOL_IDENTITY")
    alias_issue_rows = {
        item["row"] for item in master["issues"]
        if item["code"] == "ALIAS_POINTS_TO_MULTIPLE_SOL"
    }
    inv_sha = hashlib.sha256()
    with invoice_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            inv_sha.update(chunk)
    wb = load_workbook(invoice_path, read_only=True,
                       data_only=False, keep_links=False)
    try:
        if "Invoice Details." not in wb.sheetnames:
            raise SourceReviewError("INVOICE_DETAILS_SHEET_NOT_FOUND")
        ws = wb["Invoice Details."]
        if ws.max_row > MAX_SOURCE_ROWS + 1:
            raise SourceReviewError("SOURCE_ROW_LIMIT_EXCEEDED")
        it = ws.iter_rows(values_only=True)
        headers = next(it, ())
        result = review_source_rows(headers, enumerate(it, start=2),
                                    candidates, alias_issue_rows)
    finally:
        wb.close()
    return inv_sha.hexdigest(), result


def write_private_review(output_file, rows):
    target = Path(output_file)
    if (not target.is_absolute() or target.name != OUT_NAME
            or not target.parent.is_dir() or target.parent.is_symlink()
            or target.exists() or target.is_symlink()):
        raise SourceReviewError("PRIVATE_REVIEW_OUTPUT_NOT_NEW_OR_UNSAFE")
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(CSV_FIELDS)
            for r in rows:
                values = [
                    r["status"], r["row"], r["invoice"],
                    r["issue_date"], r["sol"], r["source_name"],
                    r["official_name"], r["invoice_branch"], r["location"],
                    "; ".join(r["errors"]),
                ]
                writer.writerow([_excel_safe(v) for v in values]
                                + ["", "", ""])
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--master-xlsx", required=True)
    parser.add_argument("--invoice-xlsx", required=True)
    parser.add_argument("--private-review-output")
    args = parser.parse_args()
    try:
        digest, summary = audit_private_sources(args.master_xlsx,
                                                args.invoice_xlsx)
        if args.private_review_output:
            write_private_review(args.private_review_output, summary["rows"])
    except Exception as e:
        print("STOP=" + type(e).__name__ + "_" +
              (str(e) if isinstance(e, SourceReviewError) else "SOURCE_REVIEW"))
        return 2
    print("=== U5J.28C-B7 ACTIVE TRANSACTION SOURCE AUDIT ===")
    print("MASTER_HISTORICAL_PIN=PASS")
    print("SOURCE_WORKBOOK_SHA256=" + digest)
    for key in ("source_rows", "distinct_invoice_numbers",
                "duplicate_invoice_groups",
                "distinct_exact_master_sols_with_invoices",
                "invalid_error_preview_rows"):
        print(key.upper() + "=" + str(summary[key]))
    for name, count in sorted(summary["reasons"].items()):
        print("REVIEW_CATEGORY|" + name + "|" + str(count))
    print("PRIVATE_REVIEW_CSV=" + (
        "CREATED_0600" if args.private_review_output else "NOT_CREATED"
    ))
    print("SOURCE_FINANCIAL_CERTIFICATION=PENDING")
    print("MASTER_AUTO_VERIFICATION=NONE")
    print("DATABASE_WRITES=NONE")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""U5J.28C-B5: prepare a PRIVATE review roster, never verified DB records.

The pinned SBI source is a WORKING REVIEW workbook. Only rows with source
Review Flag exactly 'OK', no recorded issue, and review status pending are
eligible for an OPTIONAL sample human review batch. The new priority is
evidence review on each invoice request, regardless of past activity.
No financial or database writes.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import os
from pathlib import Path
import re
from master_workbook_gate import inspect_private_workbook

PIN = "ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0"
OUT_NAME = "SBI_U5J28C_B5_PENDING_INDEPENDENT_REVIEW.csv"
HEADERS = (
    "Review Status", "Source Row", "Official Branch Name (SOURCE)",
    "SOL ID (SOURCE, EXACT TEXT)", "Master Review Flag",
    "Master Address (UNVERIFIED)", "Master PIN (UNVERIFIED)",
    "Verified Client Name", "Verified Invoice Branch",
    "Verified Invoice Generation Location", "Verified Recipient Title",
    "Verified Recipient Address", "Verified Client Class",
    "Verified Customer GSTIN", "Reviewer", "Review Evidence Reference",
    "Review Completed At (UTC)", "Owner Approval Reference",
)
REQUIRED_FLAGS = {
    "BILLING LOCATION NOT FOUND; NO ALTERNATE ALIAS": 915,
    "NO ALTERNATE ALIAS": 447,
    "MULTIPLE BILLING LOCATIONS; NO ALTERNATE ALIAS": 68,
    "OK": 46,
    "MULTIPLE BILLING LOCATIONS": 6,
    "MASTER NAME CONFLICT; BILLING LOCATION NOT FOUND": 2,
}


def selected_review_rows(audit):
    if audit.get("source_sha256") != PIN:
        raise ValueError("PINNED_SOURCE_MISMATCH")
    if audit.get("canonical_count") != 1484:
        raise ValueError("CANONICAL_SOURCE_COUNT_CHANGED")
    if audit.get("source_status") != "WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT":
        raise ValueError("MASTER_SOURCE_APPROVAL_NOT_PROVEN")
    if audit.get("review_flag_counts") != REQUIRED_FLAGS:
        raise ValueError("REVIEW_FLAG_DISTRIBUTION_CHANGED")
    # The 917 reference-only missing locations are no longer blocking issues.
    if audit.get("issue_count") != 8:
        raise ValueError("SOURCE_ALIAS_ISSUE_COUNTS_CHANGED")
    if audit.get("optional_notice_counts", {}).get("LOCATION_UNMAPPED_REFERENCE_ONLY") != 917:
        raise ValueError("REFERENCE_LOCATION_NOTICE_COUNT_CHANGED")
    impacted = {x["row"] for x in audit["issues"]}
    eligible = [
        x for x in audit["candidates"]
        if x["Review Flag"] == "OK"
        and x["source_row"] not in impacted
    ]
    if len(eligible) != 42:
        raise ValueError("FIRST_REVIEW_BATCH_NOT_42")
    if len({x["SOL ID"] for x in eligible}) != len(eligible):
        raise ValueError("REVIEW_BATCH_DUPLICATE_SOL")
    return eligible


def safe_cell(raw):
    val = str(raw or "")
    if val.lstrip().startswith(("=", "+", "-", "@")) or val.startswith(("\t", "\r", "\n")):
        return "'" + val
    return val


def private_roster(audit, output):
    selected = selected_review_rows(audit)
    path = Path(output)
    if not path.is_absolute() or path.name != OUT_NAME:
        raise ValueError("PRIVATE_REVIEW_OUTPUT_NAME_REQUIRED")
    if not path.parent.is_dir() or path.parent.is_symlink() or path.is_symlink():
        raise ValueError("PRIVATE_REVIEW_DIRECTORY_REQUIRED")
    # No overwrite, no directory permission expansion, no symlink traversal.
    mode = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        mode |= os.O_NOFOLLOW
    fd = os.open(path, mode, 0o600)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS)
            for entry in selected:
                initial = [
                    "PENDING_INDEPENDENT_REVIEW",
                    str(entry["source_row"]),
                    entry["Official Branch Name"],
                    entry["SOL ID"],
                    entry["Review Flag"],
                    entry["Address"],
                    entry["Pincode"],
                ]
                writer.writerow([safe_cell(x) for x in initial] + [""] * (len(HEADERS)-len(initial)))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return len(selected)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source-xlsx", required=True)
    p.add_argument("--private-output", required=True)
    args = p.parse_args()
    try:
        audit = inspect_private_workbook(args.source_xlsx)
        count = private_roster(audit, args.private_output)
    except Exception as exc:
        # Do not expose source-specific row values in terminal output.
        print("STOP=" + type(exc).__name__)
        return 2
    print("=== U5J.28C-B5 PRIVATE REVIEW ROSTER ===")
    print("MASTER_PIN=PASS")
    print("MASTER_FLAG_OK=46")
    print("OK_ROWS_WITH_ALIAS_CONFLICT=4")
    print("FIRST_REVIEW_CANDIDATES=" + str(count))
    print("ROW_APPROVAL_STATUS=PENDING_INDEPENDENT_REVIEW")
    print("PRIVATE_FILE_MODE=0600")
    print("SOL_COLUMN=IMPORT_AS_TEXT_TO_PRESERVE_LEADING_ZEROS")
    print("DATABASE_WRITES=NONE")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

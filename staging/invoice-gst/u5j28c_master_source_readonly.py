"""U5J.28C-B: safe read-only inventory of the pinned SBI source master.

No CSV export, no db access, and no customer names/addresses leave the host.
"""
import hashlib
from pathlib import Path
import sys

PIN = "ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0"
APPROVED_LOCATION = Path("/home/ubuntu/SBI_SOL_Branch_Master_FINAL.xlsx")

def main():
    if len(sys.argv) > 2:
        print("STOP=UNEXPECTED_ARGUMENTS")
        return 2
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else APPROVED_LOCATION
    if not path.is_file() or path.name != "SBI_SOL_Branch_Master_FINAL.xlsx":
        print("STOP=EXPECTED_MASTER_FILE_NOT_FOUND")
        return 2
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
    if digest.hexdigest() != PIN:
        print("STOP=HISTORICAL_MASTER_HASH_MISMATCH")
        return 2
    try:
        from master_workbook_gate import inspect_private_workbook, safe_audit_summary
        report = safe_audit_summary(inspect_private_workbook(path))
    except ImportError:
        print("STOP=OPENPYXL_NOT_INSTALLED_IN_QA_VENV")
        return 2
    except Exception as exc:
        # Print only a bounded exception CLASS, never confidential data.
        print("STOP=MASTER_REVIEW_FAILED_" + type(exc).__name__)
        return 2
    print("=== U5J.28C MASTER REVIEW ===")
    print("MASTER_SHA256=PASS")
    print("CANONICAL_ROWS=" + str(report["canonical_count"]))
    print("SUPPLEMENTAL_REVIEW_ROWS_EXCLUDED=" + str(
        report["supplemental_review_rows_excluded"]))
    print("CANONICAL_CANDIDATES=" + str(report["canonical_candidates"]))
    print("REVIEW_ISSUES_COUNT=" + str(report["issue_count"]))
    print("SOURCE_STATUS=" + str(report["source_status"]))
    print("AUTOMATIC_IMPORT=PROHIBITED")
    print("DATABASE_WRITES=NONE")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

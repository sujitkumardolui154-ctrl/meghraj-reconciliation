"""U5J.28C-B7: pick up *available* mapping from the full SBI master.

Pure lookup over the audited 1,484-row reference master. No active/inactive
branch subset, no historical invoice eligibility filter, and no mapping
guesses. Source billing location is only an UNVERIFIED candidate. Separate
invoice-level evidence must authorize finalization.
"""
from __future__ import annotations
import re

SOL = re.compile(r"[0-9]{5}\Z")


def lookup_source_mapping(audit: dict, requested_sol: str) -> dict:
    """Return on-demand SOURCE evidence only, never an invoice approval."""
    if not isinstance(audit, dict) or audit.get("canonical_count") != 1484:
        raise ValueError("FULL_MASTER_REFERENCE_REQUIRED")
    if not isinstance(requested_sol, str) or SOL.fullmatch(requested_sol) is None:
        return {
            "status": "SOURCE_SOL_FORMAT_REVIEW_REQUIRED",
            "matched": False, "verified": False,
            "billing_location_candidate": None,
        }
    rows = [
        row for row in audit.get("candidates", [])
        if row.get("SOL ID") == requested_sol
    ]
    if len(rows) > 1:
        return {
            "status": "SOURCE_SOL_IDENTITY_CONFLICT",
            "matched": False, "verified": False,
            "billing_location_candidate": None,
        }
    if not rows:
        return {
            "status": "SOURCE_SOL_NOT_YET_IN_MASTER",
            "matched": False, "verified": False,
            "billing_location_candidate": None,
        }
    row = rows[0]
    source_row = row.get("source_row")
    # Alias collisions cannot silently select the invoicing identity/location.
    conflicted = any(
        issue.get("row") == source_row
        for issue in audit.get("issues", [])
    )
    location = row.get("Billing Location (Most Frequent)")
    status = row.get("Billing Location Selection Status")
    if not isinstance(location, str) or not location.strip():
        candidate = None
    elif status == "No billing location found":
        candidate = None
    else:
        candidate = location.strip()
    if conflicted:
        classification = "SOURCE_CONFLICT_REVIEW_REQUIRED"
        candidate = None
    elif candidate is None:
        classification = "SOURCE_LOCATION_NOT_MAPPED_YET"
    else:
        classification = "SOURCE_LOCATION_CANDIDATE_UNVERIFIED"
    return {
        "status": classification,
        "matched": True,
        "verified": False,
        "official_name_candidate": row.get("Official Branch Name"),
        "sol_id": row.get("SOL ID"),
        "billing_location_candidate": candidate,
        "source_row": source_row,
    }

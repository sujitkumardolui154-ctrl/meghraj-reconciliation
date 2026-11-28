"""Permanent employee-scoped read-only payment evidence API, Stage R31-1.

This exposes *existing* owner-specific persisted payment evidence from the
same private SQLite ledger already used by the dashboard. It is not the
PostgreSQL financial database and never matches invoices, applies payments,
or modifies the ledger. It is OFF by default until separately reviewed.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import re
import sqlite3
import stat
from urllib.parse import quote

from flask import Blueprint, g, jsonify, request

# This reader does not import the Excel upload/ledger packages at import time:
# they import openpyxl, while querying an existing SQLite ledger does not.
# This table name is pinned to payment_received_ledger.TABLE in source tests.
TABLE="payment_received_evidence_v1"

def _store():
    """Same private-root checks as payment_evidence_upload._store, no writes."""
    raw=os.environ.get("SBI_PAYMENT_EVIDENCE_DIR","")
    base=Path(raw)
    if not raw or not base.is_absolute() or base.is_symlink() or not base.is_dir():
        raise OSError("Private payment evidence storage not configured")
    info=base.stat()
    if (info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o700):
        raise OSError("Private payment evidence permissions are invalid")
    return base

FLAG="SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED"
VALUE="owner-evidence-readonly-v1"
ROUTE="/api/payment-evidence/owner-source-rows"
LIMIT_MAX=100
VALID_NUMBER=re.compile(r"(?:0|[1-9][0-9]{0,9})\Z")
FIELDS=(
    "receipt_id","excel_row","description","sol_id_text",
    "canonical_sol","official_branch_name","credit_amount",
    "source_status","review_reasons_json",
)
READ_SQL=f"""SELECT rowid, {','.join(FIELDS)}
 FROM {TABLE}
 WHERE owner_uid=? AND rowid>?
 ORDER BY rowid ASC LIMIT ?"""

owner_evidence_readonly=Blueprint("r31_owner_evidence_readonly",__name__)

def _enabled():
    return os.environ.get(FLAG)==VALUE

def _owner_from_auth():
    user=getattr(g,"dil_user",None)
    uid=getattr(user,"uid",None)
    claims=getattr(user,"custom_claims",None)
    if (type(uid) is not str or not 1<=len(uid)<=200
        or type(claims) is not dict
        or claims.get("dil_dashboard") is not True
        or getattr(user,"disabled",True) is not False):
        raise ValueError("AUTHENTICATED_EMPLOYEE_REQUIRED")
    return uid

def _integer(raw, *, low, high):
    if type(raw) is not str or VALID_NUMBER.fullmatch(raw) is None:
        raise ValueError("PAGINATION_INVALID")
    num=int(raw)
    if not low<=num<=high:
        raise ValueError("PAGINATION_INVALID")
    return num

def _open_existing_ledger_readonly():
    # Reuse the application's existing private data ownership checks.
    # Do NOT call payment_evidence_upload._connection(): it CREATEs tables and
    # indexes and chmods the DB, even when used only to SELECT.
    base=_store()
    dbpath=base/"receipts.sqlite3"
    if dbpath.is_symlink() or not dbpath.is_file():
        raise OSError("NO_APPROVED_LEDGER")
    s=dbpath.stat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid()
        or stat.S_IMODE(s.st_mode)&0o077 or s.st_nlink!=1):
        raise OSError("UNSAFE_LEDGER_METADATA")
    # SQLite URI mode=ro prevents CREATE, INSERT, UPDATE and DELETE.
    # Using immutable=1 here would incorrectly ignore existing WAL commits.
    uri="file:"+quote(str(dbpath),safe="/")+"?mode=ro"
    conn=sqlite3.connect(uri,uri=True,timeout=5)
    try:
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
        return conn
    except Exception:
        conn.close()
        raise

def read_owner_evidence(*, owner_uid:str, after:int, limit:int, connect=None):
    """Read only this server-authenticated owner's *saved source* evidence.

    No implicit CREATE TABLE, source upload, PostgreSQL fallback, DB updates,
    payment allocation or admin-style cross-owner access.
    """
    if (type(owner_uid) is not str or not 1<=len(owner_uid)<=200
        or type(after) is not int or not 0<=after<=9999999999
        or type(limit) is not int or not 1<=limit<=LIMIT_MAX):
        raise ValueError("OWNER_QUERY_INVALID")
    opener=connect or _open_existing_ledger_readonly
    with closing(opener()) as conn:
        rows=conn.execute(READ_SQL,(owner_uid,after,limit)).fetchall()
    result=[]
    last=after
    for r in rows:
        row=dict(r)
        ident=row.pop("rowid")
        if type(ident) is not int or ident<=last:
            raise ValueError("UNEXPECTED_LEDGER_ORDER")
        last=ident
        # Keep flags as raw saved evidence, not a reconstructed decision.
        # No owner_uid or private DB paths/secrets are returned.
        result.append({
            "receipt_id":row["receipt_id"],
            "source_row":row["excel_row"],
            "description":row["description"],
            "sol_id":row["sol_id_text"],
            "canonical_sol":row["canonical_sol"],
            "official_branch_name":row["official_branch_name"],
            "credit_amount":row["credit_amount"],
            "source_status":row["source_status"],
            "review_reasons_json":row["review_reasons_json"],
        })
    return result,last

@owner_evidence_readonly.route(
    ROUTE,methods=["GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"],
    provide_automatic_options=False,
)
def owner_source_rows():
    if request.method!="GET":
        return jsonify(error="Method not allowed",financial_writes=False),405
    if not _enabled():
        return jsonify(error="Private source report not enabled",
                       financial_writes=False),503
    # The owner must come from the verified Firebase server-side session;
    # never accept client-provided user IDs, roles, table names or SQL.
    if (set(request.args)-{"after","limit"}
        or request.content_length not in (None,0)
        or any(name in request.headers for name in (
            "X-Owner-Uid","X-DIL-Owner","X-Pg-Role","X-Tenant-Uid"
        ))):
        return jsonify(error="Unexpected query fields",financial_writes=False),400
    if any(len(request.args.getlist(key))!=1 for key in request.args):
        return jsonify(error="Duplicate query fields refused",
                       financial_writes=False),400
    try:
        owner=_owner_from_auth()
    except ValueError:
        return jsonify(error="Approved employee required",
                       financial_writes=False),403
    try:
        after=_integer(request.args.get("after","0"),low=0,high=9999999999)
        limit=_integer(request.args.get("limit","50"),low=1,high=LIMIT_MAX)
    except ValueError:
        return jsonify(error="Invalid pagination",financial_writes=False),400
    try:
        rows,next_cursor=read_owner_evidence(
            owner_uid=owner,after=after,limit=limit)
    except (OSError,sqlite3.Error,ValueError,TypeError):
        # Do not echo private receipt rows, filesystem details or SQL errors.
        return jsonify(error="Private source ledger unavailable",
                       financial_writes=False),503
    return jsonify(
        report="R31_PERMANENT_OWNER_PAYMENT_EVIDENCE_SOURCE",
        source="EXISTING_OWNER_SCOPED_PRIVATE_EVIDENCE_LEDGER",
        rows=rows,
        next_after=next_cursor,
        reconciliation_status="NOT_CALCULATED",
        matched_payment_amount=None,
        invoice_allocation_enabled=False,
        financial_writes=False,
        financial_apply_locked=True,
        central_postgresql_connected=False,
    )

"""Isolated employee QA policy. No real financial data or DB adapter."""
import json
import os
import re
import stat
from pathlib import Path

from flask import g, jsonify, request

MAPPING_PATH = Path("/run/sbi-employee-qa/assignments.json")
SOL = re.compile(r"[0-9]{1,12}\Z")
UID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
FEATURE = "synthetic_records"
EMPLOYEE_ROUTES = frozenset({
    ("GET", "/employee/qa"), ("HEAD", "/employee/qa"),
    ("GET", "/api/employee-qa/records"),
    ("HEAD", "/api/employee-qa/records"),
    ("GET", "/auth/me"), ("HEAD", "/auth/me"),
    ("POST", "/auth/logout"),
})
# Explicitly fictional fixtures, never a connection to actual records.
FIXTURES = (
    {"record_id": "QA-A", "sol_id": "0001"},
    {"record_id": "QA-B", "sol_id": "0002"},
    {"record_id": "QA-SBISA", "sol_id": "1"},
)

class ScopeDenied(Exception):
    pass

def _unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ScopeDenied()
        result[key] = value
    return result

def read_assignments():
    """Trust only a root-owned, non-writable local file in QA custody."""
    try:
        for parent in (MAPPING_PATH.parent, MAPPING_PATH.parent.parent):
            info = parent.lstat()
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                    or info.st_mode & 0o022):
                raise ScopeDenied()
        fd = os.open(MAPPING_PATH, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as file:
            info = os.fstat(file.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                    or info.st_mode & 0o022 or info.st_size > 65536):
                raise ScopeDenied()
            data = file.read(65537)
            if len(data) > 65536:
                raise ScopeDenied()
        return json.loads(data, object_pairs_hook=_unique_object)
    except (OSError, ValueError, UnicodeError, ScopeDenied):
        raise ScopeDenied() from None

def scope_for(user, identity, mapping):
    """Reject client-derived scope, unknown keys, invalid and duplicate assignments."""
    uid = getattr(user, "uid", None)
    claims = getattr(user, "custom_claims", None)
    if (not isinstance(uid, str) or not UID.fullmatch(uid)
            or not isinstance(identity, dict) or identity.get("uid") != uid
            or getattr(user, "disabled", True)
            or not isinstance(claims, dict)
            or claims.get("dil_dashboard") is not True
            or claims.get("dil_admin") is not None and claims.get("dil_admin") is not False):
        raise ScopeDenied()
    if (not isinstance(mapping, dict) or set(mapping) != {"version", "assignments"}
            or type(mapping["version"]) is not int or mapping["version"] != 1
            or not isinstance(mapping["assignments"], dict)):
        raise ScopeDenied()
    for assigned_uid, entry in mapping["assignments"].items():
        if (not isinstance(assigned_uid, str) or not UID.fullmatch(assigned_uid)
                or not isinstance(entry, dict)
                or set(entry) != {"active", "sol_ids", "features"}
                or type(entry["active"]) is not bool
                or not isinstance(entry["sol_ids"], list)
                or not entry["sol_ids"]
                or not all(isinstance(x, str) and SOL.fullmatch(x) for x in entry["sol_ids"])
                or len(set(entry["sol_ids"])) != len(entry["sol_ids"])
                or entry["features"] != [FEATURE]):
            raise ScopeDenied()
    entry = mapping["assignments"].get(uid)
    if not entry or entry["active"] is not True:
        raise ScopeDenied()
    return frozenset(entry["sol_ids"])

def employee_request_permitted(path, method):
    return (method, path) in EMPLOYEE_ROUTES

def authorize_employee():
    if os.environ.get("B12_EMPLOYEE_QA_ENABLED") != "synthetic-only-v1":
        raise ScopeDenied()
    return scope_for(getattr(g, "dil_user", None),
                     getattr(g, "dil_identity", None), read_assignments())

def select_records(scope, requested_sol=None, record_id=None):
    """Only filter the fixture set after intersecting with server-derived scope."""
    if requested_sol is not None and requested_sol not in scope:
        raise ScopeDenied()
    return [dict(row) for row in FIXTURES
            if row["sol_id"] in scope
            and (requested_sol is None or row["sol_id"] == requested_sol)
            and (record_id is None or row["record_id"] == record_id)]

def install_employee_qa(app):
    @app.get("/employee/qa")
    def employee_qa_home():
        return jsonify(mode="SYNTHETIC_ONLY", financial_apply="LOCKED",
                       production_release="BLOCKED",
                       records_url="/api/employee-qa/records")

    @app.get("/api/employee-qa/records")
    def employee_qa_records():
        try:
            scope = authorize_employee()
            if (set(request.args) - {"sol_id", "record_id"}
                    or any(len(request.args.getlist(k)) != 1 for k in request.args)):
                raise ScopeDenied()
            result = select_records(scope, request.args.get("sol_id"),
                                    request.args.get("record_id"))
        except ScopeDenied:
            return jsonify(error="EMPLOYEE_SCOPE_DENIED"), 403
        return jsonify(mode="SYNTHETIC_ONLY", records=result,
                       financial_apply="LOCKED", production_release="BLOCKED")

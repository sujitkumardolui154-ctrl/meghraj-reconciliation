"""Offline Stage 16.34-style regression; synthetic fake DB only.

This reference is self-contained relative to the archived Stage 16 modules.
Requires Python >=3.10. Does not need Firebase credentials or Postgres.
Do not confuse its PASS with real signed-session end-to-end acceptance.
"""
import sys
import types
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

stub = types.ModuleType("sbi_stage16_32_owner_binding")
class OwnerBindingError(RuntimeError):
    pass
stub.OwnerBindingError = OwnerBindingError
stub.verified_owner_uid = lambda: "synthetic-owner-a"
sys.modules[stub.__name__] = stub

from sbi_stage16_33_scoped_read import read_own_invoice_ids
import sbi_stage16_33_scoped_read as adapter

class FakeDB:
    def __init__(self, owner="synthetic-owner-a",
                 database="sbi_stage16_disposable_qa",
                 rls=True, writable=False, row_owner=None):
        self.owner, self.database = owner, database
        self.rls, self.writable = rls, writable
        self.row_owner = row_owner or owner
        self.active = False
        self.sql = ""
    @contextmanager
    def transaction(self):
        self.active = True
        try:
            yield self
        finally:
            self.active = False
    def cursor(self):
        return self
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, sql, params=None):
        assert self.active, "QUERY_OUTSIDE_TRANSACTION"
        self.sql = sql
    def fetchone(self):
        if "SELECT current_database()" in self.sql:
            return (
                self.database, "stage16_login_a",
                "stage16_login_a", "on", self.owner,
                True, False, False
            )
        return (self.rls, self.writable, self.writable, self.writable)
    def fetchall(self):
        return [("synthetic-invoice-001", self.row_owner)]

def check(label, db, expected_pass):
    try:
        passed = read_own_invoice_ids(db) == ["synthetic-invoice-001"]
    except (OwnerBindingError, AssertionError):
        passed = False
    assert passed == expected_pass, label
    print(label + "=PASS")

check("VALID_OWNER_READ", FakeDB(), True)
check("CROSS_OWNER_DENIAL", FakeDB(row_owner="synthetic-owner-b"), False)
check("WRONG_DATABASE_DENIAL", FakeDB(database="sbi_reconciliation_main"), False)
check("RLS_DISABLED_DENIAL", FakeDB(rls=False), False)
check("WRITE_PRIVILEGE_DENIAL", FakeDB(writable=True), False)
check("DB_OWNER_MISMATCH_DENIAL", FakeDB(owner="synthetic-owner-b"), False)
adapter.verified_owner_uid = lambda: (_ for _ in ()).throw(
    OwnerBindingError("SESSION_REQUIRED")
)
check("MISSING_SESSION_DENIAL", FakeDB(), False)
print("STAGE16_34_OFFLINE_FUNCTIONAL_QA=PASS")

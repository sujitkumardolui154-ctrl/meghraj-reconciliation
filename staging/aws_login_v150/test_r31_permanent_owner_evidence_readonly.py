"""Offline tests for actual owner-separated private payment-evidence source reads.

Uses temporary SQLite and fake request identity, NOT actual Firebase/DB/AWS.
The runtime route still depends on the real installed Firebase middleware.
"""
from __future__ import annotations

import ast
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask,g,request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"staging/aws_login_v150"))

import r31_permanent_owner_evidence_readonly as api

def create_fixture(db):
    with sqlite3.connect(db) as conn:
        conn.execute(f"""CREATE TABLE {api.TABLE} (
          owner_uid TEXT NOT NULL, receipt_id TEXT NOT NULL,
          excel_row INTEGER NOT NULL, description TEXT NOT NULL,
          sol_id_text TEXT NOT NULL, canonical_sol TEXT NOT NULL,
          official_branch_name TEXT NOT NULL, credit_amount TEXT NOT NULL,
          source_status TEXT NOT NULL, review_reasons_json TEXT NOT NULL
        )""")
        conn.executemany(
            f"""INSERT INTO {api.TABLE} (
              owner_uid,receipt_id,excel_row,description,sol_id_text,
              canonical_sol,official_branch_name,credit_amount,
              source_status,review_reasons_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            [
              ("test-owner-A","a"*32,2,"A source payment","00123","123",
               "BRANCH A","1.00","PENDING_RECONCILIATION","[]"),
              ("test-owner-B","b"*32,2,"B source payment","00456","456",
               "BRANCH B","2.00","HOLD_SOL_MASTER",
               '["SOL_MASTER_MAPPING_PENDING_OR_AMBIGUOUS"]'),
              ("test-owner-A","c"*32,3,"A second source","00123","123",
               "BRANCH A","3.00","PENDING_RECONCILIATION","[]"),
            ]
        )
    os.chmod(db,0o600)

class PermanentOwnerSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.base.chmod(0o700)
        self.db=self.base/"receipts.sqlite3"
        create_fixture(self.db)
        self.app=Flask(__name__)
        self.app.register_blueprint(api.owner_evidence_readonly)

        # Fake auth is test-only; production app uses real Firebase middleware.
        @self.app.before_request
        def fake_auth():
            value=request.headers.get("X-Offline-Test-Account","test-owner-A")
            if value=="anonymous":
                return None
            claims={"dil_dashboard": value!="not-approved"}
            g.dil_user=SimpleNamespace(
                uid=value,
                disabled=value=="disabled",
                custom_claims=claims,
            )
        self.app.testing=True
        self.env=patch.dict(os.environ,{
            "SBI_PAYMENT_EVIDENCE_DIR":str(self.base),
            api.FLAG:api.VALUE,
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def call(self,path=api.ROUTE, method="GET",headers=None):
        with self.app.test_client() as client:
            return client.open(path,method=method,headers=headers or {})

    def test_two_actual_owner_scoped_rows_a_never_reads_b(self):
        resp=self.call()
        self.assertEqual(resp.status_code,200)
        o=resp.json
        self.assertEqual(o["report"],"R31_PERMANENT_OWNER_PAYMENT_EVIDENCE_SOURCE")
        self.assertEqual(len(o["rows"]),2)
        self.assertEqual({x["description"] for x in o["rows"]},
                         {"A source payment","A second source"})
        self.assertNotIn("B source payment",str(o))
        self.assertTrue(o["financial_apply_locked"])
        self.assertFalse(o["financial_writes"])
        self.assertFalse(o["central_postgresql_connected"])
        self.assertEqual(o["reconciliation_status"],"NOT_CALCULATED")

    def test_two_actual_owner_scoped_rows_b_never_reads_a(self):
        resp=self.call(headers={"X-Offline-Test-Account":"test-owner-B"})
        self.assertEqual(resp.status_code,200)
        self.assertEqual(len(resp.json["rows"]),1)
        self.assertEqual(resp.json["rows"][0]["description"],"B source payment")
        self.assertNotIn("A source payment",str(resp.json))

    def test_pagination_cannot_switch_owners(self):
        first=self.call(api.ROUTE+"?limit=1")
        self.assertEqual(first.status_code,200)
        second=self.call(api.ROUTE+"?limit=1&after="+str(first.json["next_after"]))
        self.assertEqual(second.status_code,200)
        self.assertEqual(len(first.json["rows"]),1)
        self.assertEqual(len(second.json["rows"]),1)
        self.assertNotEqual(first.json["rows"][0]["receipt_id"],
                            second.json["rows"][0]["receipt_id"])
        self.assertEqual(self.call(api.ROUTE+"?limit=1&after="+str(
            second.json["next_after"])).json["rows"],[])

    def test_no_account_or_claim_is_denied(self):
        for identity in ("anonymous","not-approved","disabled"):
            with self.subTest(identity=identity):
                res=self.call(headers={"X-Offline-Test-Account":identity})
                self.assertEqual(res.status_code,403)

    def test_owner_spoof_and_unknown_query_are_denied(self):
        for path,header in (
            (api.ROUTE+"?owner_uid=test-owner-B",{}),
            (api.ROUTE+"?pg_role=all",{}),
            (api.ROUTE+"?limit=1&limit=100",{}),
            (api.ROUTE+"?after=-1",{}),
            (api.ROUTE+"?limit=101",{}),
            (api.ROUTE+"?limit=abc",{}),
            (api.ROUTE,{"X-Owner-Uid":"test-owner-B"}),
            (api.ROUTE,{"X-Pg-Role":"admin"}),
        ):
            with self.subTest(path=path,header=header):
                res=self.call(path,headers=header)
                self.assertEqual(res.status_code,400)

    def test_all_other_methods_are_denied(self):
        for method in ("POST","PUT","PATCH","DELETE","HEAD","OPTIONS"):
            with self.subTest(method=method):
                res=self.call(method=method)
                self.assertEqual(res.status_code,405)

    def test_flag_disabled_fails_closed(self):
        os.environ.pop(api.FLAG,None)
        res=self.call()
        self.assertEqual(res.status_code,503)
        self.assertFalse(res.json["financial_writes"])

    def test_missing_saved_ledger_does_not_create_database(self):
        self.db.unlink()
        resp=self.call()
        self.assertEqual(resp.status_code,503)
        self.assertFalse(self.db.exists())

    def test_read_only_connection_refuses_inserts(self):
        with closing(api._open_existing_ledger_readonly()) as conn:
            self.assertEqual(conn.execute("PRAGMA query_only").fetchone()[0],1)
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute(
                    f"INSERT INTO {api.TABLE}(owner_uid) VALUES ('unauthorized')")
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute(
                f"SELECT count(*) FROM {api.TABLE}").fetchone()[0],3)

    def test_private_sqlite_permissions_required(self):
        self.db.chmod(0o644)
        self.assertEqual(self.call().status_code,503)

    def test_missing_source_table_fails_without_auto_schema_creation(self):
        with sqlite3.connect(self.db) as conn:
            conn.execute(f"DROP TABLE {api.TABLE}")
        self.assertEqual(self.call().status_code,503)
        with sqlite3.connect(self.db) as conn:
            self.assertIsNone(conn.execute(
                "SELECT name FROM sqlite_master WHERE name=?",
                (api.TABLE,)).fetchone())

    def test_readonly_reader_has_no_excel_runtime_dependency(self):
        src=(ROOT/"staging/aws_login_v150/r31_permanent_owner_evidence_readonly.py").read_text("utf-8")
        ledger=(ROOT/"staging/aws_login_v150/payment_received_ledger.py").read_text("utf-8")
        uploader=(ROOT/"staging/aws_login_v150/payment_evidence_upload.py").read_text("utf-8")
        # Inspect actual Python import statements, not comments: the source
        # documents openpyxl but does not import that runtime dependency.
        imported=set()
        for node in ast.walk(ast.parse(src)):
            if isinstance(node,ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node,ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertFalse(
            imported & {"payment_evidence_upload","payment_received_ledger","openpyxl"},
            "Stage 1 read-only import must not require Excel dependencies"
        )
        self.assertEqual(api.TABLE,"payment_received_evidence_v1")
        self.assertIn('TABLE="payment_received_evidence_v1"',ledger)
        self.assertIn('info.st_uid != os.geteuid()',uploader)
        self.assertIn('stat.S_IMODE(info.st_mode) != 0o700',uploader)

    def test_unsafe_directory_permissions_are_refused(self):
        self.base.chmod(0o755)
        self.assertEqual(self.call().status_code,503)

    def test_stable_default_disabled_source_registration(self):
        src=(ROOT/"staging/aws_login_v150/app.py").read_text("utf-8")
        self.assertIn('os.environ.get("SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED")',src)
        self.assertIn("app.register_blueprint(owner_evidence_readonly)",src)
        self.assertIn("financial_data_connected=False",src)
        self.assertIn("financial_execution_enabled=False",src)

if __name__=="__main__":
    unittest.main()

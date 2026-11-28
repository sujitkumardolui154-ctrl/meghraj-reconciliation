"""Minimal offline tests for central PostgreSQL source discovery.

Fake Docker lines/env only. No AWS, no PostgreSQL, no secrets or bank records.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location(
    "r31_pg_source_inventory",
    HERE/"verify_r31_central_pg_source_inventory_readonly.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class InventoryTests(unittest.TestCase):
    def test_qa_dbs_are_not_misclassified_as_central_pg(self):
        containers=m.parse_containers(
            b"sbi-r3114-private-postgres|postgres:16\n"
            b"sbi-synthetic-postgres-38-31|postgres:16\n"
            b"sbi-login-workspace-app|sbi-login:1\n"
        )
        hint,count=m.inventory(containers,["SBI_PAYMENT_EVIDENCE_DIR="])
        self.assertEqual(hint,"ABSENT_IN_CURRENT_LOGIN")
        self.assertEqual(count,0)

    def test_local_nonqa_database_is_only_an_unverified_candidate(self):
        containers=m.parse_containers(
            b"some-postgres|postgres:16\n"
            b"sbi-r3114-private-postgres|postgres:16\n"
        )
        hint,count=m.inventory(containers,["PGHOST=redacted","PGDATABASE=redacted"])
        self.assertEqual(hint,"PRESENT_UNVERIFIED")
        self.assertEqual(count,1)

    def test_database_url_value_is_never_returned(self):
        value="private-password-DO-NOT-PRINT"
        hint,count=m.inventory([],["DATABASE_URL="+value])
        self.assertEqual(hint,"PRESENT_UNVERIFIED")
        self.assertNotIn(value,hint)

    def test_secret_and_qa_hostnames_are_not_reported_as_authorized(self):
        hints,n=m.inventory([],
          ["SBI_R31_11_4_RUNTIME_ENABLED=private-firebase-rls-auth-acceptance-v1"])
        self.assertEqual(hints,"ABSENT_IN_CURRENT_LOGIN")
        self.assertEqual(n,0)

    def test_malformed_docker_metadata_fails_closed(self):
        with self.assertRaises(m.Blocked):
            m.parse_containers(b"no separator")
        with self.assertRaises(m.Blocked):
            m.inventory([],["BROKEN_NO_EQUALS"])

    def test_sql_probe_is_strictly_readonly_and_metadata_only(self):
        sql=m.SQL.read_text("utf-8")
        self.assertIn("BEGIN TRANSACTION READ ONLY;",sql)
        self.assertIn("ROLLBACK;",sql)
        self.assertIn("session_user <> 'sbi_pr129_report_login'",sql)
        self.assertIn("current_database() <> 'sbi_reconciliation_main'",sql)
        self.assertIn("pg_catalog.pg_class",sql)
        self.assertIn("R31_CENTRAL_PG_EMPLOYEE_OWNER_RLS=NOT_VERIFIED",sql)
        self.assertNotIn("FROM sbi.invoice_financial_summary",sql)
        self.assertNotIn("FROM sbi.payment_financial_summary",sql)
        self.assertNotIn("ALTER ROLE",sql)

if __name__=="__main__":
    unittest.main()

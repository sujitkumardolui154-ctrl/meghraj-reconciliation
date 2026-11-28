"""R31 narrowly scoped host PG16 central metadata-read-only test cases.

All tests use synthetic local catalog/pg_lsclusters output; no live PG call.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location(
    "r31_central_host_catalog",
    HERE/"verify_r31_host_postgres_main_catalog_readonly.py"
)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def good():
    return {
        "db_readonly_identity":True, "pg16":True,
        "restricted_report_roles":1,"report_memberships":1,
        "expected_summary_objects":2,"summary_objects_selectable":2,
        "summary_objects_with_write_grants":0,
        "summary_objects_rls_flags":0,"owner_column_names":0,
    }

class HostCatalogTests(unittest.TestCase):
    def test_16_main_online_host_pg_is_accepted(self):
        self.assertTrue(m.pg_cluster_status(
            b"Ver Cluster Port Status Owner Data directory Log file\n"
            b"16 main 5432 online postgres /var/lib/postgresql/16/main /dev/null\n"))

    def test_offline_or_wrong_cluster_stops_without_fallback(self):
        for content in (
            b"16 main 5432 down postgres /var/lib/postgresql/16/main /dev/null\n",
            b"16 main 5433 online postgres /var/lib/postgresql/16/main /dev/null\n",
            b"16 staging 5432 online postgres /var/lib/postgresql/16/staging /dev/null\n",
        ):
            with self.subTest(content=content),self.assertRaises(m.Blocked):
                m.pg_cluster_status(content)

    def test_exact_pg_catalog_readonly_sql_not_finance_table_select(self):
        s=m.CATALOG_SQL
        self.assertIn("BEGIN READ ONLY;",s)
        self.assertIn("ROLLBACK;",s)
        self.assertIn("current_database()='sbi_reconciliation_main'",s)
        self.assertIn("has_table_privilege(r.oid,rel.oid,'SELECT')",s)
        self.assertIn("'sbi_pr129_report_login'",s)
        self.assertNotIn("FROM sbi.invoice_financial_summary",s)
        self.assertNotIn("FROM sbi.payment_financial_summary",s)
        self.assertNotIn("UPDATE sbi.",s)
        self.assertNotIn("ALTER ROLE",s)

    def test_expected_restricted_reader_catalog_passes(self):
        self.assertEqual(m.validate_catalog(good()),good())

    def test_db_identity_wrong_or_pg_version_changed_fails(self):
        for field in ("db_readonly_identity","pg16"):
            val=good()
            val[field]=False
            with self.subTest(field=field),self.assertRaises(m.Blocked):
                m.validate_catalog(val)

    def test_writer_grants_fail_closed(self):
        val=good()
        val["summary_objects_with_write_grants"]=1
        with self.assertRaises(m.Blocked):
            m.validate_catalog(val)

    def test_missing_catalog_keys_fail_closed(self):
        val=good()
        del val["report_memberships"]
        with self.assertRaises(m.Blocked):
            m.validate_catalog(val)

    def test_local_socket_not_remote_or_docker(self):
        # Verify tool code uses the existing host socket and existing
        # postgres user. No new credentials or host network attachment.
        with patch.object(m,"safe_run",side_effect=[
            b"16 main 5432 online postgres /var/lib/postgresql/16/main /dev/null\n",
            (b'{"db_readonly_identity":true,"pg16":true,'
             b'"restricted_report_roles":1,"report_memberships":1,'
             b'"expected_summary_objects":2,"summary_objects_selectable":2,'
             b'"summary_objects_with_write_grants":0,'
             b'"summary_objects_rls_flags":0,"owner_column_names":0}\n')
        ]) as stub:
            result=m.host_catalog()
        self.assertEqual(result,good())
        cmd=stub.call_args_list[1].args[0]
        self.assertIn("/var/run/postgresql",cmd)
        self.assertIn("sbi_reconciliation_main",cmd)
        self.assertEqual(cmd[:4],["sudo","-n","-u","postgres"])

if __name__=="__main__":
    unittest.main()

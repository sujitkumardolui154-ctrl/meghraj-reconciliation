"""R31 combined stages 1-4: only new fail-closed source/metadata tests."""
from __future__ import annotations

from contextlib import redirect_stdout
import importlib.util
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "stages1_4", HERE / "r31_stages1_4_combined.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def metadata_fixture():
    def obj(name):
        return {
            "schema_name": "public", "object_name": name,
            "relation_type": "view", "rls_enabled": False,
            "rls_forced": False, "view_security_invoker": False,
            "report_reader_select": True, "column_count": 2,
            "columns": [
                {"name": "branch_code", "type": "text"},
                {"name": "taxable_amount", "type": "numeric(18,2)"}
            ],
        }
    return {
        "schema_only": True, "financial_rows_accessed": False,
        "app_deployed": False, "central_employee_rls_verified": False,
        "objects": [obj("invoice_financial_summary"),
                    obj("payment_financial_summary")]
    }


def sql_output(data=None):
    if data is None:
        data = metadata_fixture()
    return ("\n".join([
        "R31_CENTRAL_SUMMARY_SCHEMA_IDENTITY=PASS_READONLY_POSTGRES16",
        json.dumps(data),
        "R31_CENTRAL_SUMMARY_EMPLOYEE_ISOLATION=NOT_ESTABLISHED",
        "R31_CENTRAL_SUMMARY_APP_CONNECTION=NOT_CONFIGURED",
        "R31_CENTRAL_SUMMARY_FINANCIAL_APPLY=LOCKED",
        "R31_CENTRAL_SUMMARY_PRODUCTION_RELEASE=BLOCKED",
    ]) + "\n").encode("utf-8")


class CombinedStages14Tests(unittest.TestCase):
    def test_one_new_combined_module_is_present_and_prior_qa_reused(self):
        r = g.safe_source_contract()
        self.assertEqual(len(r["existing_evidence"]), 8)
        self.assertEqual(r["baseline"]["financial_apply"], "LOCKED")
        self.assertEqual(r["baseline"]["live_two_owner_central_pg"], "NOT_TESTED")
        self.assertTrue(r["restrictions"]["no_historical_qa_suite_replay"])

    def test_schema_metadata_only_does_not_forge_rls_approval(self):
        result = g.validate_sql_result(sql_output())
        self.assertEqual(result["object_count"], 2)
        self.assertEqual(result["column_count"], 4)
        self.assertFalse(result["mapping_approved"])
        self.assertFalse(result["employee_scoped_rls_accepted"])

    def test_schema_rejects_falsely_claimed_live_acceptance(self):
        for change in [
            {"financial_rows_accessed": True},
            {"app_deployed": True},
            {"central_employee_rls_verified": True},
            {"schema_only": False}
        ]:
            x = metadata_fixture()
            x.update(change)
            with self.subTest(change=change), self.assertRaises(g.Blocked):
                g.validate_sql_result(sql_output(x))

    def test_schema_rejects_missing_unapproved_or_duplicated_objects(self):
        x = metadata_fixture()
        x["objects"][0]["report_reader_select"] = False
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(sql_output(x))
        x = metadata_fixture()
        x["objects"][1]["object_name"] = "invoice_financial_summary"
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(sql_output(x))
        x = metadata_fixture()
        x["objects"][0]["relation_type"] = "foreign_table"
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(sql_output(x))

    def test_schema_rejects_injected_column_and_missing_columns(self):
        x = metadata_fixture()
        x["objects"][0]["columns"][0]["name"] = "owner_uid; DROP TABLE"
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(sql_output(x))
        x = metadata_fixture()
        x["objects"][0]["column_count"] = 100
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(sql_output(x))

    def test_schema_rejects_unexpected_status_or_secret_leakage_shape(self):
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(b"secret")
        x = sql_output().replace(b"NOT_ESTABLISHED",b"PASS")
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(x)
        with self.assertRaises(g.Blocked):
            g.validate_sql_result(b"\xff" + sql_output())

    def test_aws_command_exact_local_catalog_only_never_replays_old_suites(self):
        with patch.object(g, "command", return_value=sql_output()) as run:
            result = g.read_existing_pg_catalog()
        self.assertEqual(result["object_count"], 2)
        args = run.call_args[0][0]
        self.assertEqual(args[:4], ["sudo", "-n", "-u", "postgres"])
        self.assertEqual(args[4], "psql")
        self.assertIn("ON_ERROR_STOP=1", args)
        self.assertIn("/var/run/postgresql", args)
        self.assertIn("sbi_reconciliation_main", args)
        self.assertEqual(args[-1], str(g.SQL))
        self.assertNotIn("docker", " ".join(args))
        self.assertNotIn("git push", " ".join(args))
        self.assertNotIn("CREATE ROLE", " ".join(args))

    def test_git_source_uses_unchanged_prior_approved_sql_blob(self):
        sha = "f" * 40
        with patch.object(g, "command",
                          side_effect=[(sha+"\n").encode(), b"",
                                       (g.EXPECTED_SQL_BLOB+"\n").encode()]):
            g.pin_source(sha)
        with patch.object(g, "command",
                          side_effect=[(sha+"\n").encode(), b"",
                                       b"0"*40]):
            with self.assertRaises(g.Blocked):
                g.pin_source(sha)

    def test_production_remains_blocked_even_after_valid_sql(self):
        reuse = g.safe_source_contract()
        p = g.combined_decision(reuse,g.validate_sql_result(sql_output()))
        self.assertEqual(p["stage1"], "PASS_CATALOG_METADATA_ONLY")
        self.assertTrue(p["stage2"].startswith("BLOCKED"))
        self.assertTrue(p["stage3"].startswith("BLOCKED"))
        self.assertTrue(p["stage4"].startswith("BLOCKED"))
        self.assertEqual(p["historical_test_suites_reexecuted"],0)
        self.assertEqual(p["financial_apply"],"LOCKED")
        self.assertEqual(p["production_release"],"BLOCKED")
        self.assertEqual(p["actual_deployment"],"NOT_PERFORMED")

    def test_source_only_gate_honestly_flags_stage1_not_run(self):
        reuse = g.safe_source_contract()
        p = g.combined_decision(reuse,None)
        self.assertEqual(p["stage1"],"PENDING_AWS_READONLY_SCHEMA_CHECK")
        self.assertEqual(p["live_database_queries"],0)
        self.assertEqual(len(p["remaining_real_approvals"]),5)

    def test_cli_source_only_never_runs_sql_and_exits_blocked(self):
        sha = "f"*40
        with patch.object(g,"pin_source"), patch.object(g,"read_existing_pg_catalog") as pg:
            with redirect_stdout(StringIO()) as out:
                rc=g.main(["--source-sha",sha,"--mode","source-only"])
        self.assertEqual(rc,2)
        pg.assert_not_called()
        self.assertIn("R31_COMBINED_STAGE1_SCHEMA=PENDING_AWS_READONLY_SCHEMA_CHECK",
                      out.getvalue())
        self.assertIn("STOP=R31_COMBINED_APPROVAL_AND_PERMANENT_INTEGRATION_REQUIRED",
                      out.getvalue())

    def test_cli_aws_mode_parses_only_readonly_metadata_but_never_approves(self):
        sha = "f"*40
        with patch.object(g,"pin_source"), \
             patch.object(g,"read_existing_pg_catalog",
                          return_value=g.validate_sql_result(sql_output())):
            with redirect_stdout(StringIO()) as out:
                rc=g.main(["--source-sha",sha,"--mode","aws-readonly-schema"])
        self.assertEqual(rc,2)
        value=out.getvalue()
        self.assertIn("R31_COMBINED_STAGE1_SCHEMA=PASS_CATALOG_METADATA_ONLY",value)
        self.assertIn("R31_COMBINED_STAGE2_SOURCE_AUTHORIZATION=BLOCKED",value)
        self.assertIn("R31_COMBINED_PRODUCTION_RELEASE=BLOCKED",value)
        self.assertNotIn("branch_code",value)
        self.assertNotIn("taxable_amount",value)

    def test_source_sql_never_reads_bank_tables_or_writes(self):
        sql=g.SQL.read_text("utf-8")
        self.assertIn("BEGIN TRANSACTION READ ONLY;",sql)
        self.assertIn("ROLLBACK;",sql)
        self.assertIn("pg_catalog.pg_attribute",sql)
        self.assertNotIn("CREATE ROLE",sql.upper())
        self.assertNotIn("GRANT SELECT",sql.upper())
        self.assertNotIn("SELECT * FROM",sql.upper())


if __name__ == "__main__":
    unittest.main()

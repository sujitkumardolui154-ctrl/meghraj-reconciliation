# R31 — Host PostgreSQL Main Report Catalog PASS (Operator-Reported)

Date: 2026-11-29 IST. Source: operator's AWS terminal output; no independent AWS access or database modification.

```text
OK
=== R31 HOST PG16 CENTRAL MAIN CATALOG READONLY VERIFICATION ===
R31_HOST_CATALOG_SOURCE_AND_FINANCE_LOCKS=PASS_PINNED
R31_HOST_PG16_MAIN=PASS_ONLINE_PORT_5432
R31_HOST_CENTRAL_MAIN_DB=PASS_CORRECT_DB_READONLY_TRANSACTION
R31_HOST_REPORT_RESTRICTED_LOGIN=PASS
R31_HOST_REPORT_READER_MEMBERSHIP=PRESENT
R31_HOST_FINANCE_SUMMARY_OBJECTS_FOUND=2
R31_HOST_FINANCE_SUMMARY_OBJECTS_SELECTABLE=2
R31_HOST_FINANCE_SUMMARY_WRITE_GRANTS=ZERO
R31_HOST_FINANCE_SUMMARY_RLS_FLAGS_COUNT=0
R31_HOST_FINANCE_SUMMARY_OWNER_COLUMN_NAMES_COUNT=0
R31_HOST_CENTRAL_PG_EMPLOYEE_TENANT_AUTHORIZATION=NOT_VERIFIED
R31_HOST_CENTRAL_PG_LOGIN_CONNECTION=NOT_CONFIGURED
R31_HOST_CENTRAL_PG_DATA_ROWS=NOT_ACCESSED
R31_HOST_CENTRAL_PG_APPLICATION_DEPLOYMENT=NOT_PERFORMED
R31_HOST_CENTRAL_PG_PERMANENT_REPORT_SOURCE=CATALOG_SHAPE_FOUND_ONLY
R31_HOST_FINANCIAL_APPLY=LOCKED
R31_HOST_PRODUCTION_RELEASE=BLOCKED
```

## Interpretation

The existing host PostgreSQL 16 main cluster and central `sbi_reconciliation_main` database are available and have two SELECT-able summary objects for `sbi_pr129_report_login`. The report role has no INSERT/UPDATE/DELETE/TRUNCATE grants on either of those objects, and is a member of `sbi_report_reader`. No finance rows were read.

**Mandatory unresolved trust boundary:** Neither of the two summary objects had FORCE RLS flagged; neither had a detected standard owner/tenant column. This does not prove universally absent tenancy controls, but the inspected objects alone do not demonstrate per-Firebase-employee isolation. **Do not expose either raw summary object directly to multiple non-admin Firebase employees.** No employee data route is enabled and the current login container has no central PG client configuration.

## Minimum next action

Inspect just the metadata/schema definitions (relation kind, schema, column names and column data types) of these two known objects using the pre-approved local postgres socket and a read-only transaction, then design a reviewed employee-authorized reporting view or service. No additional broad historical QA, no database changes, no test fixture injection and no temporary app deployment.

`R31_HOST_CENTRAL_CATALOG=PASS_REPORTED`
`R31_HOST_EMPLOYEE_ISOLATION=NOT_PROVEN`
`R31_CENTRAL_LOGIN_APP_CONNECTION=NOT_CONFIGURED`
`R31_PERMANENT_RELEASE=NOT_AUTHORIZED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`

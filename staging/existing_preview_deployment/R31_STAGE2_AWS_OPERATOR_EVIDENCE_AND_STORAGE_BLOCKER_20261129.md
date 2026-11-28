# R31 Stage 2 — AWS Operator Preflight Receipt (2026-11-29 IST)

Evidence source: operator-provided AWS terminal output after running the exact Stage 2 source-pinned review. This is **reported evidence**, not an independent AWS session or deployment authorization.

```text
Ran 8 tests in 0.005s

OK
=== R31 STAGE 2 PERMANENT READONLY SECURITY AND ROLLBACK PREFLIGHT ===
R31_STAGE2_SOURCE_AND_FINANCE_LOCKS=PASS_PINNED
R31_STAGE2_EXISTING_IMAGE=PASS_EXACT_BASELINE_AND_ROLLBACK_IMAGE_PRESENT
R31_STAGE2_EXISTING_LOGIN=PASS_NONPRIVILEGED_READONLY_UNPUBLISHED
R31_STAGE2_NEW_PERMANENT_ROUTE=NOT_DEPLOYED
R31_STAGE2_PRIVATE_LEDGER_DIRECTORY=NOT_CONFIGURED_IN_EXISTING_LOGIN
R31_STAGE2_PRIVATE_LEDGER_PERSISTENCE=NOT_VERIFIED
R31_STAGE2_EXISTING_CADDY_FINGERPRINT=REUSE_PRIOR_OPERATOR_PASS
R31_STAGE2_SECURITY_APPROVAL=NOT_GRANTED_BY_METADATA
R31_STAGE2_PERMANENT_DEPLOYMENT=NOT_PERFORMED
R31_STAGE2_CURRENT_RUNTIME_STORAGE=NOT_READY_FOR_PERMANENT_READ_ONLY_API
R31_STAGE2_FINANCIAL_APPLY=LOCKED
R31_STAGE2_PRODUCTION_RELEASE=BLOCKED
```

## Exact interpretation

**PASS:** 8/8 new mock metadata tests; pinned source and financial locks; running login under original pinned image with read-only, nonprivileged, unpublished service; original image is locally present as rollback artifact. Reuse prior Caddy fingerprint operator PASS; do not claim the Stage 2 command rehashed Caddy.

**BLOCKER:** The existing login container does not have `SBI_PAYMENT_EVIDENCE_DIR` in its runtime configuration. The existing `payment_evidence_upload.py`, `payment_received_reports.py` and Stage 1 `r31_permanent_owner_evidence_readonly.py` all require this private source directory; the old `payment_evidence_upload._connection()` can create SQLite tables, but Stage 1 deliberately refuses to create any data/schema. This current container therefore does not meet the Stage 1 read-only source API prerequisite.

Absence of an environment setting is **NOT** evidence that no payment data exists anywhere on the host, in a separate volume, in a connected Postgres database, or in archived files. Do not guess where the data resides, create a fresh empty ledger and call it complete, or populate new customer/financial rows.

**Architecture mismatch to resolve before release:** Stage 1's API reads an existing owner-filtered SQLite payment evidence ledger; it does not connect to central PostgreSQL `sbi_reconciliation_main`, which is the proposed long-term shared read-only finance source. The PostgreSQL RLS QA database and the production main database are not interchangeable. Before any Stage 3 permanent deployment, operators must select and verify one persistent authorized data source, its actual schema/ownership boundary, its read-only credentials or existing private ledger configuration, and its rollback path. Do not silently repoint the isolated QA adapter to production Postgres.

## Minimal next actions, not extra QA

1. **No repeat** of 8/8 tests, prior two-user Firebase HTTPS, prior PostgreSQL RLS catalog, Stage 1 source tests or previous Caddy baseline unless a relevant boundary changes.
2. Decide the actual permanent read-only source: (a) existing owner-scoped SQLite payment evidence with approved persistent mount, after verifying it already exists, **or** (b) central PostgreSQL with a separate actual schema/role/RLS read-only review. The owner has requested a single permanent application, not a temporary deployment.
3. If (a) is selected, the application operator reviews whether the private evidence ledger exists elsewhere and its ownership/mode. Only an approved permanent deployment may configure the necessary mount/path. Do not create a new database merely to pass the preflight.
4. If (b) is selected, design/develop the real PostgreSQL read-only connector against a verified schema and permitted access path. The old QA synthetic route is not the permanent business-data API.
5. Perform the minimum real employee A/B access tests **after** authorized permanent integration, using appropriate synthetic fixtures if tenant separation cannot otherwise be proved, and confirm financial locks and rollback.

```text
R31_STAGE2_OFFLINE_TESTS=8_OF_8_PASS
R31_STAGE2_EXISTING_IMAGE_AND_SOURCE=PASS_OPERATOR_REPORTED
R31_STAGE2_CURRENT_PRIVATE_SQLITE_DIRECTORY=NOT_CONFIGURED
R31_STAGE2_PRIVATE_LEDGER_PERSISTENCE=NOT_VERIFIED
R31_STAGE2_SECURITY_APPROVAL=NOT_GRANTED
R31_STAGE3_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
R31_REAL_EMPLOYEE_HTTPS_TENANT_ISOLATION=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

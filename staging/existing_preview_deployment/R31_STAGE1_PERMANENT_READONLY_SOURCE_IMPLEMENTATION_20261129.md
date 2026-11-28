# R31 Stage 1 Permanent Owner-Scoped Read-Only API
Date: 2026-11-29 IST. SOURCE-ONLY, NOT DEPLOYED.
Existing canonical URL: https://sbi-preview.13-232-241-221.sslip.io/login
No temporary app deployment, no new domain, no new hosting platform.

Implementation: default-disabled GET /api/payment-evidence/owner-source-rows from the existing private SQLite payment evidence ledger. The owner UID comes only from Firebase-authenticated g.dil_user. Strict read-only SQLite connection mode=ro plus PRAGMA query_only=ON; no CREATE TABLE or financial writes. Limits/offset, spoofed role or owner, methods and unsafe DB permissions are validated.

Crucial: this is persisted PAYMENT SOURCE EVIDENCE, not reconciled/settled payment data, not the isolated PostgreSQL RLS QA database, and NOT central PostgreSQL financial integration. Source data remains NOT_CALCULATED. Never infer that successful SQLite tests satisfy the mandatory real HTTPS PostgreSQL A/B test.

Source tests cover A/B owner separation in an offline SQLite file, unknown/disabled user, forged owner, non-GET methods, pagination, disabled flag, missing DB/schema, RO write rejection. Prior Firebase 2-user, RLS catalog, AWS Caddy and 11/11 synthetic QA source tests are reused.

Before a permanent in-place release, independent operator review must verify existing private ledger storage ownership/modes, source SHA/image digest, Firebase middleware and URL, acceptable data visibility, rollback and locks. This document is not AWS deployment authorization.

R31_STAGE1_REAL_LEDGER_SOURCE=DEVELOPED_NOT_DEPLOYED
R31_CENTRAL_POSTGRESQL_DATA_CONNECTED=NO
R31_QA_POSTGRESQL_REAL_HTTPS_A_B=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED

## 2026-11-29 targeted AWS import failure and correction

Operator supplied the result `ModuleNotFoundError: No module named 'openpyxl'` while importing the Stage 1 test. **No Stage 1 tests ran** in that attempt. This is a development environment dependency error, not a bank/database defect.

The permanent **read-only source reader** has been decoupled at import time from `payment_evidence_upload.py` and `payment_received_ledger.py`. Those upload/ledger modules import openpyxl for XLSX operations; simply reading already-persisted SQLite source evidence does not require workbook processing.

The new reader pins the existing table name (`payment_received_evidence_v1`) and performs the same strict private directory ownership/mode checks as the existing uploader, without importing it or invoking its schema-creating connection helper. The focused unit suite now checks the table-name contract and refusal of unsafe directory permissions. This is a **source patch only**. No AWS service, PostgreSQL role, Firebase configuration or private ledger has been altered.

The overall application image still installs `openpyxl` from its approved `requirements.txt` for Excel upload functionality. Do **not** delete that dependency from the full application or modify the running production Python environment. The standalone source-read offline tests need Flask only.

`R31_STAGE1_CORRECTED_TESTS=AWAITING_AWS_OPERATOR_OUTPUT`  
`FINANCIAL_APPLY=LOCKED`  
`PRODUCTION_RELEASE=BLOCKED`

## Operator PASS evidence — 2026-11-29 IST

Operator terminal excerpt for commit `650cd7045bcd6788b3065016ea1f1f08cde4773f`:

```text
Ran 1 test in 0.021s
OK
R31_STAGE1_IMPORT_REGRESSION=PASS
```

Earlier operator screenshot at commit `464273c996478051c5105775afa5635b9480fded` reported `Ran 14 tests` and `FAILED (failures=1)`, with the failure trace matching a static assertion that searched a Python source comment for `import openpyxl`. The test assertion was replaced with Python AST-based import analysis; no runtime API code changed between these two commits.

**Result:** all 14 targeted Stage 1 cases have passed across these two test executions (13 on the earlier revision, 1 corrected regression on the later revision). This is NOT a claim that 14 tests ran together on the final revision, nor a live Firebase/AWS/PostgreSQL acceptance. No GitHub Actions run was available when the source receipt was prepared.

`R31_STAGE1_TARGETED_OFFLINE_QA=PASS_COMBINED_OPERATOR_EVIDENCE`
`R31_STAGE1_LIVE_HTTPS_API=NOT_TESTED`
`R31_STAGE1_PERMANENT_AWS_DEPLOYMENT=NOT_PERFORMED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`

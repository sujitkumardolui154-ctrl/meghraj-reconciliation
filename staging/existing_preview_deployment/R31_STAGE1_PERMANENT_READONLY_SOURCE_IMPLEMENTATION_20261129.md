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

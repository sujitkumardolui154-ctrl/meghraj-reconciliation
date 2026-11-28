# R31 — The One Remaining Essential End-to-End HTTPS Test

Date: 2026-11-29 IST
Existing URL: https://sbi-preview.13-232-241-221.sslip.io/login
Scope: **Exactly two already approved non-admin Firebase QA users** and the **isolated R31.11.4 PostgreSQL QA database**.
Mandatory scope only; optional private broker architecture and historical test replays are excluded from this branch's work.

## Current status — cannot honestly mark E2E PASS yet

| Prerequisite | Status |
|---|---|
| Two independently authenticated Firebase test accounts on existing HTTPS URL | PRIOR OPERATOR PASS |
| Protected Firebase→PostgreSQL owner mappings | PRIOR OPERATOR-ATTESTED PASS |
| QA PostgreSQL forced-RLS roles/policies | PRIOR CATALOG PASS |
| Single-route candidate fake auth+DB tests | 11/11 PRIOR OFFLINE PASS |
| Existing AWS/Caddy/login/QA PG isolation | PRIOR OPERATOR PASS |
| Single-route handler deployed and securely connected to QA PG | **NO** |
| Explicit route/network/credentials runtime authorization | **NOT GRANTED** |
| Two committed synthetic-only QA fixtures visible across separate PG sessions | **NO** |
| DBA fixture/cleanup authorization | **NOT GRANTED** |
| Real HTTPS A↔B data isolation | **NOT TESTED** |

**The end-to-end test is mandatory for an actual tenant isolation claim. A private broker service is optional.** A direct restricted-role integration is possible only with a reviewed and explicitly approved narrow network/credential change. Do not flip the old broad private staging flag, expose PostgreSQL, copy secrets into GitHub or redeploy the existing login merely to get HTTP 200.

## Schema cross-check: two markers are compatible with historical rollback-only fixtures

The source file `staging/aws_login_v150/r31_11_4d2_rollback_rls_acceptance.sql` already defines matching QA-only row shapes:
- Two `sbi.import_batches` rows with `source_kind='payment'` and owner UIDs selected from `r311_auth.role_owner_map` by the two approved roles.
- Two `sbi.payment_source_rows` rows with `source_row_number=1`, original JSON's `SOL ID` values `QA-A` and `QA-B`, and QA-only descriptions.
- Two `sbi.payments` rows with `credit_paise=100` for QA-A and `200` for QA-B.
- Two `sbi.payment_source_status_v1` rows with `source_status='QA_SYNTHETIC'`.
- The read-only view `sbi.payment_received_source_v1` exposes these fields to the appropriate restricted LOGIN role under forced RLS.

The original rollback-only SQL intentionally never commits its fixtures; that is correct for SQL isolation QA but **does not** supply the rows to a separate HTTPS request. Do not run the historical SQL expecting it to provision HTTP-visible records. A minimal **separately approved synthetic fixture and reliable cleanup plan** must preserve the isolated QA database's zero-row baseline after acceptance.

## Exactly what to authorize before running the harness

**A. Operator-controlled single-route QA deployment — not yet authorized.** Approve one short-lived, default-disabled GET endpoint under the existing application hostname; explicit non-admin QA cohort; only the isolated R31.11.4 QA DB and restricted roles; no financial source/production DB access, no publicly published PG port and no broad QA sync/write route; no secrets in login logs. Record existing login image and Caddy fingerprints and a rollback operator. The exact app-to-DB network and credential exposure must be reviewed as appropriate for the selected architecture.

**B. DBA-controlled temporary synthetic fixtures — not yet authorized.** Approve only two uniquely bounded, non-customer QA markers committed into `sbi_r31_11_4_auth_qa_20261126`, with limited lifetime, full removal of only those fixture rows (respecting FK order), checks for zero residue and safe rollback on failure. Never use a financial production/staging database. No real SBI/customer names or payment records.

Only then should the two users enter credentials into the **AWS terminal**, hidden and never copied to chat/GitHub.

## Real HTTPS acceptance runner (does not provision a runtime or database)

Script: `staging/existing_preview_deployment/r31_two_owner_real_https_acceptance.py`.

The script is source-pinned to an exact clean Git revision and existing sslip.io URL; requires an interactive local approval phrase confirming the two independent prerequisites above; signs in the same two QA accounts **only to obtain independent fresh HTTPS sessions**; checks:
1. Anonymous QA endpoint returns HTTP 401.
2. Two different non-admin Firebase sessions are verified via existing `/auth/me`.
3. The locally confirmed **employee mapped to `r3113_login_a`** must see **exactly `QA-A`**; the locally confirmed **employee mapped to `r3113_login_b`** must see **exactly `QA-B`**. Neither may receive the other's marker or an empty result. The operator must identify the two role mappings from the existing protected approval record **before** running the test; the script cannot discover the correct order from the public endpoint.
4. Query/header owner/role spoofing returns HTTP 400.
5. Unsupported HEAD/OPTIONS/POST/PUT/PATCH/DELETE return HTTP 405.
6. All financial execution fields in every success response are false.
7. Uniform public failures, no output of UIDs/emails/tokens/cookies/source rows.

**A green test is scoped to the one QA endpoint and those two fixtures.** It does not prove every production financial API is secure, that session revocation on a previously expired cookie works, or that cleanup occurred. The separate DBA cleanup and zero-row verification are REQUIRED before completing the milestone.

### Safety check before you execute

Do not run this harness until the authorized single route actually exists and both temporary fixture rows are available. The current deployment lacks the route and fixtures, so executing now can only produce an expected STOP and needlessly repeat user login.

After both are approved, and from a clean detached commit-pinned AWS worktree:

```bash
python3 -B -u staging/existing_preview_deployment/r31_two_owner_real_https_acceptance.py \
  --source-sha <EXACT_REVIEWED_40_CHAR_COMMIT>
```

No env password, browser cookie, Firebase token or account email is included in command arguments. The CLI asks for two approved QA-A and QA-B employee email/password pairs in their preapproved PostgreSQL role order only on the operator's terminal.

### Required post-test completion

The DBA independently removes every temporary QA fixture from the isolated test DB, verifies `sbi.import_batches`, `sbi.payment_source_rows`, `sbi.payments` and `sbi.payment_source_status_v1` return to **zero rows**, and records cleanup status without customer data. Recheck the existing Caddy fingerprint and live image / rolling back the QA route per approved change plan. The QA route must not remain enabled indefinitely.

```text
R31_REAL_TWO_USER_HTTPS_TENANT_ISOLATION=NOT_TESTED
R31_QA_ROUTE_DEPLOYMENT=NOT_AUTHORIZED
R31_QA_FIXTURE_WRITES=NOT_AUTHORIZED
R31_QA_FIXTURE_CLEANUP=NOT_EXECUTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

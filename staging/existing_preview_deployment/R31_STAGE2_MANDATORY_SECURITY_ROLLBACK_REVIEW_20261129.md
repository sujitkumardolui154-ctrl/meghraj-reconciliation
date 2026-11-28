# R31 Stage 2 — Mandatory Security and Rollback Review

Date: 2026-11-29 IST. Source-only development; zero AWS runtime changes.

## Reused PASS evidence

- Stage 1 operator AWS: previous 14 cases included one false-positive source-comment test; 13 other cases passed. After assertion fix (commit 650cd7045bcd6788b3065016ea1f1f08cde4773f): `Ran 1 test in 0.021s`, `OK`, `R31_STAGE1_IMPORT_REGRESSION=PASS`. Composite Stage 1 targeted offline evidence: 14 of 14 cases passed across two executions, not one combined run.
- AWS runtime read-only baseline previously PASSED: login running, no host ports, read-only root filesystem, QA PostgreSQL isolated with no PG port exposed, login not connected to QA PG, QA secrets absent from login, Caddy fingerprint matched.
- Firebase real two non-admin logins and QA PostgreSQL role catalog PASS within earlier tested scopes. Do not replay unchanged tests.

## What this Stage 2 check adds

- Exact existing login image digest still matches the earlier rollback baseline and the image remains locally available (not a rehearsed rollback).
- New owner-evidence source registration, SQLite owner filter, default-disabled route and candidate image reviewed at a pinned source SHA.
- Existing login metadata discloses whether the private `SBI_PAYMENT_EVIDENCE_DIR` setting exists and whether its directory has a persistent Docker bind/volume mount. Never output the private path or environment values. A missing or unmounted ledger is a legitimate blocker: metadata PASS cannot manufacture real financial source evidence.
- Existing source/app Caddy and finance lock policy remain unchanged; no network/DB writes.

Source: `verify_r31_stage2_permanent_readonly_preflight.py`; offline unit: `test_r31_stage2_permanent_readonly_preflight.py`.

## Not proven by a successful preflight

- Actual SQLite file/directory ownership or 0700/0600 modes, source table rows, approved employee visibility, or permission to show evidence.
- That the current deployed image contains the new Stage 1 handler, because it DOES NOT.
- Real Firebase HTTPS own/cross-owner access for the new route.
- Financial PostgreSQL tenant RLS, finance Apply, or production release.
- Rollback execution or security approval; an image present in Docker is only a necessary prerequisite.

## Minimum remaining Stage 2 decisions

1. Operations/security owner accepts permanent deployment of the *source-only* evidence reader, the existing evidence-store ownership/permissions and data visibility boundaries, and the image rollback plan.
2. Confirm a permanent source-of-truth data pathway. The new endpoint reads the existing private SQLite payment evidence ledger, NOT central PostgreSQL. Do not mark finance PostgreSQL integration complete.
3. Maintain unchanged canonical sslip.io HTTPS and Firebase session middleware; require only targeted live two-employee own-record negative checks after permanent deployment.

## Run safety

The script performs Git and Docker metadata reads only. It does not `docker run`, build/restart any image, mount credentials, alter Caddy, access the private SQLite file, or access a PostgreSQL database. Source-pinned operator execution is a future separate step, not performed by committing these files.

R31_STAGE2_READONLY_PREFLIGHT=PREPARED_NOT_RUN
R31_STAGE2_INDEPENDENT_SECURITY_APPROVAL=PENDING
R31_STAGE2_ROLLBACK_EXECUTION=NOT_TESTED
R31_STAGE3_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED

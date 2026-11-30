# Stage 16 — Owner Isolation and RLS preservation

**Date:** 2026-12-01 (Asia/Kolkata)
**Status:** Archive of operator-reported test results and code candidates. **NOT a deployment approval.**

This archival branch was forked from commit `ef15c39c1c3a8359a48b38e61d98b9785e18bd45` of `feature/u5j28-gst-invoice-issue-month-20261129`. Existing Git history, QA tests and application code on that branch were not replaced.

## Purpose
Preserve Stage 16 development artifacts and operator-supplied terminal evidence during AWS development. Source files here reconstruct code **shared in the conversation**; they are not byte-for-byte attestations of the AWS `/tmp` files. The working AWS originals remain the authoritative copy until checksums or a sanitized export are compared. Do not treat anything here as executable production migration.

## Tracked records
- `QA_EVIDENCE.md` — chronology, outcome and exact acceptance limitations for Stage 16.
- `stage16_28_rls_candidate.sql` — disposable-only candidate SQL from the Stage 16 conversation; destructive against nonempty tables, **do not execute on main/staging**.
- `sbi_stage16_32_owner_binding.py`, `sbi_stage16_33_scoped_read.py`, `sbi_stage16_38_route.py`, `sbi_stage16_44_connector.py` — stage-specific code candidates shared in the conversation, preserved for review, not integration approval.
- `Dockerfile.stage16` and `APP_INTEGRATION_PATCH.md` — Stage 16 image-build and route-registration provenance.

## Security invariants
- **FINANCIAL_APPLY=LOCKED; PRODUCTION_RELEASE=BLOCKED.**
- No writes performed by this archival action to the actual PostgreSQL databases or running AWS application.
- Do not upload `firebase-owners-private.json`, any Firebase UID, bearer token, cookie, role password, .env file, /run/secrets contents, QA row contents, or bank/customer data to this public repository.
- Real signed Firebase session E2E with two owners, end-to-end restricted PG login binding, real HTTPS ingress, deployment and rollback/post-release acceptance are **pending**.
- Running original QA suites after integration changes is still necessary; preserving PASS reports is not a substitute.
- No private QA deployment or production changes are authorized by the presence of these files.

## Known review risks before deployment
1. `stage16_28_rls_candidate.sql` targets a deliberately minimal disposable schema. Adding NOT NULL `owner_uid` columns requires a separately approved strategy for real schemas and rows; verify actual FKs and view definitions.
2. The `sbi_stage16_32_owner_binding.py` code independently verifies the signed session; the route and same-transaction owner checks should be reviewed for duplicate identity calls, error handling and connection semantics.
3. The `sbi_stage16_44_connector.py` candidate is **hard-pinned to disposable DB** and local loopback. It cannot be pointed at a live DB by an environment change.
4. In the prior Stage 16.44 source patch, the route was gated disabled by default and connector failed closed before a later candidate implementation. Verify exact candidate image digest, the pinned Git revision, and rollback before any deployment.

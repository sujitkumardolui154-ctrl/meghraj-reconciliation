# R31 Mandatory QA Only — Simplified Acceptance Record

Date: 2026-11-29 IST
Application: https://sbi-preview.13-232-241-221.sslip.io/login
Branch purpose: minimize repeated and optional tests, while preserving real tenant isolation and financial safety.

## Owner decision

**Only essential tests.** Do not treat a private RLS broker, new hosting platform, new domain, repeated historical offline tests, or every earlier proposed review sub-stage as mandatory. The broker is optional architecture, not a compulsory product feature. The existing single-route candidate may use a direct restricted database connection **only with a safely reviewed network/credential integration**; no connection is authorized by this record.

## Already passed — reuse evidence; no rerun unless the relevant source/runtime changes

| Mandatory scope | Existing operator evidence | Status |
|---|---|---|
| Two distinct non-admin employees log in via the existing real HTTPS Firebase endpoint | R31 real two-user Firebase HTTPS receipt | PASS — previously reported |
| Same two identities correspond to protected Firebase→QA PostgreSQL owner mappings | R31 approved identity-to-PG mapping receipt | PASS — operator-attested |
| Dedicated QA PostgreSQL roles, forced-RLS policies, no bypass/writer privilege, no published DB port | 6/6 catalog tests and runtime metadata check | PASS — catalog/metadata only |
| Single-route developer regressions deny unauthorized users/methods and reject non-synthetic data | 11/11 fake-Firebase/fake-DB tests | PASS — offline only |
| Existing app/Caddy baseline unchanged, login not connected to QA PG and no QA role secret mount | R31 runtime metadata PASS, login image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5` | PASS — before integration |

## The minimum remaining mandatory real-world acceptance

**M1 — Controlled read-only route integration.** An explicitly authorized operator must approve a secure, least-privilege way for a narrowly scoped single route to reach only the dedicated QA PostgreSQL role(s). Keep existing URL and Caddy. No broad `SBI_R31_PRIVATE_STAGING_ENABLED`, no production financial role, no public PostgreSQL port, no database secret in GitHub/logs. Capture the exact original image/Caddy baseline and a usable rollback path. Source-only preparation does not give deployment authority.

**M2 — Two synthetic QA markers.** In the isolated QA database ONLY, an authorized DBA/test owner creates *temporary non-customer A/B records* visible to distinct PostgreSQL connections. They must have exact expected `QA-A` / `QA-B` marker identity. Transaction-local ROLLBACK fixtures alone are insufficient for a separate HTTP session. No real SBI/customer/invoice/payment source data.

**M3 — Real HTTPS A/B isolation.** On the *existing hostname*, using two independently authenticated approved non-admin Firebase QA accounts, verify:
1. A sees QA-A but not QA-B.
2. B sees QA-B but not QA-A.
3. Client-supplied `owner_uid`, `pg_role` headers/query cannot switch identity.
4. Anonymous, non-QA, disabled/revoked sessions and unsupported write methods cannot access the source (scope limited to required negative tests).
5. Actual database connection uses the approved restricted PostgreSQL login, read-only transaction and forced RLS; there is no shared-role fallback or write.
6. No live financial endpoint becomes enabled.

**M4 — Clean up and unchanged production.** Explicitly delete *only* temporary synthetic fixtures with separate authorized DBA procedure; independently verify the isolated QA tables return to zero rows. Confirm current login functions, approved Caddy fingerprint, rollback path, and `FINANCIAL_APPLY=LOCKED` / `PRODUCTION_RELEASE=BLOCKED`.

**The real HTTPS A/B check is NOT TESTABLE YET:** the current running login image has not had the dedicated QA route enabled or confirmed; no real A/B fixtures exist. Never convert an HTTP 401 into route-registration proof or empty rowsets into isolation proof.

## Explicitly optional/out of the mandatory-only path

- Private RLS broker service (Option B), unless explicitly selected later as the reviewed safest integration.
- Additional hosting platform, purchased domain, `*.ts.net` hostname, or new public proxy.
- Re-running unchanged past 11/11 or 6/6 offline QA.
- Untethered additional review milestones and large historical QA suites.
- Historical external mTLS design tests **unless a security policy/approved exposure design actually requires mTLS or equivalent controls**. Any risk acceptance remains a security decision, not an automatic waiver.

## Exact current status

```text
R31_MANDATORY_ALREADY_PASSED=FIREBASE_TWO_USERS_MAPPING_PG_RLS_CATALOG_OFFLINE_SOURCE_RUNTIME_METADATA
R31_MANDATORY_REMAINING=REAL_TWO_WAY_HTTPS_RLS_WITH_SYNTHETIC_FIXTURES_AND_CLEANUP
R31_QA_ROUTE_DEPLOYED=NO
R31_QA_FIXTURE_WRITES_AUTHORIZED=NO
R31_REAL_HTTPS_A_B_ACCEPTANCE=NOT_TESTED
R31_FINANCIAL_APPLY=LOCKED
R31_PRODUCTION_RELEASE=BLOCKED
```

This file records the **smallest defensible test path**, not a financial release decision or a runtime change authorization.

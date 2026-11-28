# R31 — Default-Disabled Single-Route In-Place RLS Candidate (Source Only)

Prepared: 2026-11-29 (IST)
Approval status: **SOURCE DEVELOPMENT ONLY — NOT APPROVED FOR AWS DEPLOYMENT**.

Canonical existing login: https://sbi-preview.13-232-241-221.sslip.io/login
Host: Existing Lightsail instance, existing Firebase login, existing Caddy.
New platform/domain: NONE.
Live Docker image/Caddy/QA PostgreSQL/IAM: UNCHANGED.
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`

## Reused passed evidence (do not repeat unchanged QA)

- Existing-host Firebase A/B real non-admin password authentication, HTTPS secure session and exact Origin/CSRF negative checks.
- Existing private PostgreSQL QA container `sbi-r3114-private-postgres`, database `sbi_r31_11_4_auth_qa_20261126`, roles `r3113_login_a/b`, two protected owner mappings and four forced RLS policies, no tenant DML grants and zero QA payment rows.
- Operator-attested pair of HTTPS QA employee identities corresponds to the protected Firebase→PG binding receipt.
- Prior R31.11.4F in-process Firebase→PG candidate remains separate, not counted as existing-host real HTTPS A/B enforcement.
- Original source review identified the **broad private staging flag** also registers a POST receipt-sync route. It must NOT be enabled on the public-facing login just to expose RLS.

## New exact source-only candidate

- `staging/aws_login_v150/r31_inplace_single_route_qa.py` — one explicit API path: `GET /api/r31-private-qa/tenant-rls-source-r3114`. All other supported wire methods, including HEAD/OPTIONS, return 405 from the handler. No new financial application methods.
- `staging/aws_login_v150/app.py` — adds a new, **independent**, default-disabled `SBI_R31_INPLACE_RLS_ENABLED=inplace-single-route-tenant-qa-v1` feature gate. This candidate also requires the already-reviewed R31.11.4 adapter flag. It refuses startup if either broad `SBI_R31_PRIVATE_STAGING_ENABLED` or the obsolete R31.11.3 adapter flag is set. **No feature flag is enabled by this commit.**
- `staging/aws_login_v150/r31_11_4_runtime_rls_adapter.py` — **unchanged** existing protected Firebase UID → dedicated PostgreSQL restricted LOGIN mapping, `SET TRANSACTION READ ONLY`, four forced-RLS checks, no customer DB fallback. The new endpoint verifies the role belongs to only the A/B QA pair.
- `Dockerfile.r31_inplace_single_route_candidate` — review-only in-place login image candidate, pinned non-root UID10001, supports Flask/Firebase and psycopg, copies only the new R31.11.4 QA source/adapter, **does not copy** `r31_stage_blueprint.py` or old R31.11.3 adapter. No image build, Docker change, migration or deployment was executed by this source commit.

### Data-exposure constraints

The new endpoint returns only fixed non-sensitive QA **marker values** `QA-A` and `QA-B`; it never returns a payment amount, real SOL ID, customer branch, owner UID, database role, Firebase email, token or source row. Any unexpected value, more than one visible QA fixture, wrong QA role-marker correspondence, unapproved account or unmapped user fails closed. HTTP query arguments, body and headers asserting a role/tenant are refused.

Because the current QA database is **empty**, a successful read gives `fixture_state=EMPTY_CANNOT_PROVE_ISOLATION`. That is **NOT** real tenant-isolation PASS. Cross-connection A/B acceptance needs independently authorized synthetic QA-only fixtures, committed in the isolated QA database solely for a short agreed test period, then strictly removed with zero-row verification. R31.11.4D2's prior rollback-local fixtures cannot be used to prove a new HTTP connection sees the correct rows.

### Offline tests

`staging/aws_login_v150/test_r31_inplace_single_route_candidate.py` uses fake Firebase session identity and mocked PostgreSQL adapter functions. It tests:
- Default denial without two exact opt-in flags, and refusal of broad QA staging flags.
- Middleware anonymous denial; rejected master/admin, unverified, disabled and unauthorized users.
- GET returns only safe synthetic marker, never real values.
- Wrong marker, owner/role spoof, suspicious extra query and unapproved DB role are denied.
- HEAD/OPTIONS/POST/PUT/PATCH/DELETE deny without DB access.
- Source shows dedicated QA DB, read-only transaction, and no broad staging module in candidate image.
- Empty records explicitly report *not proven*.

**Test pass is offline/mock only.** It cannot justify modifying the existing login image, Caddy, network or QA database.

## Work still requiring owner/security approval

1. Independently review the source delta and exact flag interactions; review that all existing login/UI/report routes are preserved under the same Caddy hostname.
2. Approve the QA cohort, account claim checks, rate limiting, data-retention/logging requirements and precise method/path exposure for the **public-internet-addressable** existing URL.
3. Approve minimal private network access between the same-host login runtime and **isolated QA DB**, protected mode-0600 UID10001 secrets, non-root process and no Docker socket. This is a material trust boundary; a public-facing container may not simply join the private QA network.
4. Approve temporary *synthetic only* A/B records visible across real HTTP↔DB connections, with exclusive fixture namespace, bounded TTL, cleanup owner, backup/incident constraints and post-test zero rows.
5. Approve existing application rollback image digest, Caddy fingerprint, deployment owner, monitoring and security reviewer sign-off. Avoid new app hosting/domains.
6. Only after explicit approval, plan controlled in-place rollout and real HTTPS A→A/B and B→B/A tests, forged owner denial, anonymous/method/origin negatives, revoked sessions and actual request/database RLS binding. Review historical 22 external mTLS cases or approved replacement; no waiver.
7. Never release invoice/GST/reconciliation financial writes by a QA pass.

## Reviewer outcome codes

`R31_SINGLE_ROUTE_SOURCE_CANDIDATE=PREPARED_NOT_DEPLOYED`
`R31_SINGLE_ROUTE_EXISTING_HTTPS_RLS=NOT_TESTED`
`R31_SINGLE_ROUTE_SYNTHETIC_FIXTURES=NOT_AUTHORIZED_OR_INSERTED`
`R31_SINGLE_ROUTE_INPLACE_DEPLOYMENT=APPROVAL_REQUIRED`
`R31_SINGLE_ROUTE_FINANCIAL_APPLY=LOCKED`
`R31_SINGLE_ROUTE_PRODUCTION_RELEASE=BLOCKED`


## Source-only verification, no deployment

The additional `verify_r31_single_route_source_only.py` audits the exact worktree SHA, original `sslip.io/login` policy, source syntax, default-off startup guards, dedicated QA Postgres pin, and candidate-image exclusion of the broad staging module. It makes no Docker, database, Firebase or HTTPS calls.

Run it from a clean SHA-pinned detached worktree:

```bash
python3 -B -u staging/existing_preview_deployment/verify_r31_single_route_source_only.py \
  --source-sha <EXACT_REVIEWED_40_CHARACTER_GIT_COMMIT>
```

If Flask and Firebase Admin imports are already available in the chosen **QA development Python environment**, run only:

```bash
python3 -B -m unittest discover -s staging/aws_login_v150 \
  -p 'test_r31_inplace_single_route_candidate.py' -v
```

Offline tests mock the Firebase verification and PostgreSQL adapter; they do not reach either external system. As of writing, **AWS operator execution and GitHub Actions success are not yet evidenced**.

### Known limitations requiring separate approvals before a runtime trial

- Full running AWS app import / URL-map precedence with the `/api/<path:route>` catchall has **not** been accepted in a container on the current Lightsail environment. Source-level checks are not sufficient.
- The existing public hostname's IPv4/IPv6 network reachability, TLS routing/mTLS replacement decision, QA route allowlist, rate limits, staff scope and monitoring must be separately approved.
- The proposed candidate image still preserves existing application-side report/upload routes. The phrase "single-route" refers to the **one additional RLS QA endpoint**, not the removal of all existing application endpoints.
- The original `r31_11_4_runtime_rls_adapter.py` remains unchanged. A future security review must confirm secret mount isolation and the new public-facing runtime's private QA database access boundary before authorizing any network attachment.
- Synthetic marker fixtures must be explicitly authorized and cleaned up; no real customer or bank financial rows are allowed.

Do **not** set the new feature flag on the running login container, attach it to a PostgreSQL private network, modify Caddy, mount secrets, or deploy the candidate Dockerfile based only on this source review.

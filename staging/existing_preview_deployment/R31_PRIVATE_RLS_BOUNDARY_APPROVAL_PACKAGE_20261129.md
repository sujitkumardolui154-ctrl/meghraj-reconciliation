# R31 — Private RLS Trust Boundary Approval Package

**Prepared:** 2026-11-29 IST  
**Status:** REVIEW PACKAGE — NO OPERATOR, SECURITY, DBA OR DEPLOYMENT APPROVAL RECORDED  
**Owner-requested application:** https://sbi-preview.13-232-241-221.sslip.io/login  
**Hosting:** Existing AWS Lightsail host, existing Caddy, existing Firebase authentication, existing PostgreSQL QA database. No domain purchase or new cloud hosting platform.

## Executive decision

**Recommendation for review: Option B, a private same-host read-only RLS broker.** Do **not** deploy this design or enable the current direct-PostgreSQL single-route candidate merely because its offline tests passed. Option B needs a **new source-only broker-specific security implementation and independent review** before any runtime authorization.

The current public-facing login container must remain **not connected** to `sbi-r3114-private-isolated`, with **no protected QA PostgreSQL role secrets** mounted. Broad `SBI_R31_PRIVATE_STAGING_ENABLED` must not be turned on: source review showed that it also registers a writable QA receipt-sync route.

## 1. Prior evidence accepted only within its tested scope

| Evidence | Reported result | What it does **not** prove |
|---|---|---|
| Two non-admin Firebase QA users on existing HTTPS login, secure cookies and exact-Origin negatives | Operator PASS | Backend cross-tenant data isolation |
| Protected real Firebase user identity correspondence to restricted QA PG owner map | Operator-attested PASS | That HTTPS requests traverse that mapping |
| Isolated QA PostgreSQL 16 RLS catalog: forced RLS, two logins/maps, no financial source write grants, zero payment rows | Operator PASS | Cross-owner filtering with visible real HTTP fixtures |
| In-place source review | Operator PASS | Public route deployed or privately reachable |
| One-route candidate fake-auth/fake-database regression | 11/11 operator PASS | Existing HTTPS-to-Postgres test |
| Existing runtime security metadata | Operator PASS | Authorized network connection or security sign-off |
| Existing login image ID | `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5` | Rollback tested |
| Caddy configuration SHA-256 | `61d14b20bd57ce7ba4e6150324bddacefa186e5196b40c19fd57827907b0877b` | Internet/private ingress policy accepted |

**No previously passed test needs repeating unless a relevant source/runtime security boundary changes.**

## 2. Trust boundaries for proposed Option B

```text
Internet / employee browser
    │ existing HTTPS / original hostname only
    ▼
Existing Caddy  ──> Existing Firebase login application
                         │ (independently validated Firebase session)
                         │ only one reviewed R31 QA GET handler
                         │ NO DB password, NO QA PG network membership
                         ▼
             proposed authenticated UNIX-domain socket
             (private same-host; no TCP listener; restricted peer)
                         │
                         ▼
            Proposed non-root private RLS broker
              - independently checks Firebase session-cookie
                with check_revoked=True and live approved user state
              - permits only the two mapped, verified, non-admin QA users
              - protects private DB role binding + mode-0600 QA secrets
              - refuses user-specified owner UID/PG role and all writes
                         │ isolated private QA DB-only network
                         ▼
              sbi-r3114-private-postgres
              DB: sbi_r31_11_4_auth_qa_20261126
              forced RLS, separate restricted read-only LOGIN roles
```

**Architectural inference / recommendation**, not existing code: server-to-server identity must be proven at the broker, not accepted from `X-Owner-Uid`, `X-Pg-Role`, an unverified internal header, or a caller-supplied JWT field. Preferred security contract: pass the existing signed Firebase session cookie only through a rigorously access-controlled private local channel; the broker itself re-verifies the cookie with Firebase Admin (`check_revoked=True`), fetches current user/claims, and binds exactly that UID to a protected QA role. Do not log, echo, persist or put cookie values in URLs. A purpose-built delegated service assertion is an alternative only after a separate cryptographic protocol and threat-model review; signing a self-asserted UID from the login container is insufficient.

**UDS-specific approval points:** which operating-system user owns the socket, whether peer credentials are reliably verified across containers/user namespaces, whether the login process has only socket-client permission, whether any unrelated process can connect, and whether socket sharing undermines filesystem/container isolation. No anonymous TCP, no Caddy route to broker, no Docker socket, no public port, no role secrets in login image.

**Credential ownership caveat:** previous QA DB secret files were sealed for app UID 10001. A proposed separate broker principal must have an independently approved, least-privilege secret-delivery/provisioning plan. Do not simply copy or `chmod` the existing secret files or put passwords in container environment variables.

## 3. Minimal request contract to approve before writing broker code

| Control | Proposed restriction |
|---|---|
| Public path | Existing origin only; one named `/api/r31-private-qa/tenant-rls-source-r3114` acceptance path; disabled by default |
| Methods | Exact GET handling; HEAD, OPTIONS, POST, PUT, PATCH and DELETE refused without DB access |
| Session | Existing Firebase secure cookie verified with revocation; broker verifies it independently; email verified; non-admin `dil_dashboard` test user |
| Identity | Only two existing protected approved QA UIDs; never any user/request-supplied role or owner |
| Internal channel | Restricted, authenticated local UDS or independently peer-reviewed equivalent; no public listener; explicit timeout/size/rate limits |
| Broker operation | One fixed `read_qa_synthetic_marker` operation, no arbitrary SQL, file path, role, URL or database parameter |
| Database | Only QA DB on `sbi-r3114-private-postgres`; distinct restricted login roles; transaction READ ONLY; forced RLS identity checks |
| Response | Only `QA-A` or `QA-B` fixed synthetic marker, or `EMPTY_CANNOT_PROVE_ISOLATION`; no bank rows, money, emails, UIDs, tokens |
| Failure | Fail closed with uniform public error; no backup data source, admin credential or alternate reporting path |
| Logging | Structured status codes/request IDs, redacted; no secret values, cookies, private UID or customer rows |
| Other routes | Existing login/report/UI behavior unchanged; legacy QA sync/write route stays disabled |
| Financial actions | Financial Apply and production release remain locked regardless of QA outcome |

**Critical change from the 11/11 candidate:** `r31_inplace_single_route_qa.py` currently calls the PostgreSQL adapter **directly**. Option B requires a separately reviewed implementation replacing that direct call with a broker channel. The earlier 11/11 result **does not cover** a broker or any new authentication protocol.

## 4. Threat model and required mitigations

| Threat | Security requirement | Owner of evidence |
|---|---|---|
| Internet attacker finds QA route | Employee-specific access controls, agreed IPv4/IPv6 reachability, rate limiting, abuse monitoring; reject anonymous and non-cohort users | Security reviewer |
| Login-container compromise | No QA DB network path and no QA DB passwords; broker requires independently verified Firebase session and authenticated local peer | Security + DevOps |
| Forged UID or role in query/header | Ignore/reject every client-provided owner/role; derive identity from broker-verified cookie only | Developer + QA |
| Replay/stolen session cookie | Secure HttpOnly SameSite cookie handling, revoked-session checks, short request lifetime, protected UDS, no credential logs | Security |
| Untrusted local process calls broker | OS-enforced socket permissions and verified peer identity; fail closed on unexpected peer | DevOps |
| Broker compromise | Non-root, read-only filesystem, minimal mounts, only QA DB connection, RLS forced with least privilege | DBA + DevOps |
| Privileged PostgreSQL fallback | Reject role with BYPASSRLS/superuser; verify current DB, session_user, read-only transaction and forced RLS | DBA + QA |
| Real financial records leak through QA route | Only committed synthetic QA fixture markers accepted; all unexpected data denied and not logged | Developer + QA |
| Uncommitted fixtures give false PASS | Two separately visible committed synthetic-only rows in QA DB with timed cleanup and postcheck | DBA + QA |
| Rollback loses existing login | Preserve exact existing image digest, Caddy SHA and pre/post route checks; rehearsed restore by named operator | Operations |
| Accidental broad staging enablement | Legacy `SBI_R31_PRIVATE_STAGING_ENABLED` forbidden in public login; single-route gate default OFF | Developer + Security |

## 5. Required approvals — nobody is deemed to have signed

| ID | Required decision | Responsible approver | Current state |
|---|---|---|---|
| AP-01 | Select Option B or explicitly accept Option A risks | Business owner + security owner | PENDING |
| AP-02 | Internet/employee access policy for existing sslip.io hostname | Security owner | PENDING |
| AP-03 | Broker UDS peer identity, authentication and cookie verification design | Independent security reviewer | PENDING |
| AP-04 | QA database access and role-secret delivery/ownership | DBA + security owner | PENDING |
| AP-05 | Source code diff and negative tests for new broker contract | Developer + independent reviewer | NOT DEVELOPED |
| AP-06 | Temporary synthetic fixture lifecycle; cleanup/backup/rollback | DBA + QA owner | PENDING |
| AP-07 | In-place change/rollback plan with current image/Caddy baseline | Operations owner | PENDING |
| AP-08 | Controlled deployment to the same hostname | Named deployment approver | NOT AUTHORIZED |
| AP-09 | Actual A↔B HTTPS enforcement and session/network negative acceptance | Independent QA + security reviewer | NOT TESTED |
| AP-10 | Legacy 22 external mTLS cases or approved equivalent-control exception | Security owner | NOT APPROVED |

**This document requests approval; it does not grant any of it.** A GitHub edit or a successful offline check is not a substitute for independent reviewer approval and a change ticket. Do not record passwords, Firebase tokens, user emails/UIDs or real bank data in any approval artifact.

## 6. Approval evidence packet to be attached later

- Change/decision ticket ID, owner and named independent reviewer identity stored in controlled organizational system (may cite ticket IDs in GitHub; do not copy secrets).
- Signed architecture choice and threat model.
- Approved host/route/IPv4/IPv6/Caddy exposure inventory and compensating controls.
- Reviewed internal peer-auth protocol, broker/test cohort and QA DB network diagrams.
- Restricted secret delivery/mount/rotation and non-root principal evidence.
- Synthetic test fixture permission, timebox, backup impact, cleanup authority and post-run zero-row checks.
- Source SHA, image digest, Caddy fingerprint, safe change window and tested rollback sequence.
- Exact A→A, A→B denial, B→B, B→A denial; negative header/method/session tests; no financial writes.

## 7. Decision outcome

`R31_BOUNDARY_ARCHITECTURE=OPTION_B_RECOMMENDED_NOT_APPROVED`  
`R31_PRIVATE_BROKER_IMPLEMENTATION=NOT_DEVELOPED`  
`R31_RUNTIME_BOUNDARY_APPROVAL=NOT_GRANTED`  
`R31_DEPLOYMENT_AUTHORIZATION=NOT_GRANTED`  
`R31_SYNTHETIC_FIXTURE_AUTHORIZATION=NOT_GRANTED`  
`R31_TWO_OWNER_REAL_HTTPS_RLS=NOT_TESTED`  
`FINANCIAL_APPLY=LOCKED`  
`PRODUCTION_RELEASE=BLOCKED`

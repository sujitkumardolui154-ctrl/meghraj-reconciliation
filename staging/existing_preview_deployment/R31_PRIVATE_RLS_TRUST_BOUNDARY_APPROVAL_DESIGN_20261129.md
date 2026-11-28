# R31 — Same-Lightsail Read-Only Tenant RLS Boundary: Architecture Decision Review

Date: 2026-11-29 IST  
Classification: **Proposed security architecture / approval design only. Not an implementation or deployment authorization.**  
Existing employee URL: **https://sbi-preview.13-232-241-221.sslip.io/login**  
Additional public domain, Route53 zone, new hosting platform: **NOT REQUIRED**.  
Current live image: `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`  
Current QA PostgreSQL: `sbi-r3114-private-postgres` on `sbi-r3114-private-isolated`; **no published PG ports**.  
Existing Caddy baseline: `61d14b20bd57ce7ba4e6150324bddacefa186e5196b40c19fd57827907b0877b`.

## 1. Security decision to make — before enabling any route

**Do not directly attach the publicly addressable login container to the isolated PostgreSQL QA network or mount both R31.11.4 owner role passwords into that public-facing container.** That would expand the blast radius of a web-app compromise beyond the currently verified isolated boundary. Passing source tests does not approve this change.

Two same-host options for independent security assessment:

| Option | Meaning | Tradeoff |
|---|---|---|
| A. Single-process RLS route in existing login | The proposed new GET handler directly runs protected restricted-role PostgreSQL transactions inside the login process | Fewer moving parts, but public web workload needs network access to isolated DB and both QA role secrets. **Not recommended as the default security design**. Requires explicit risk acceptance. |
| B. Private internal read-only RLS broker (preferred for review) | Keep the existing login/Caddy and public URL; a separately isolated, non-public same-Lightsail process/broker accesses the dedicated QA PG. Login forwards only a server-verified, narrowly authorized request through an independently approved authenticated internal channel | Preserves the public-login-to-DB separation. Adds an internal service/process and service-auth trust boundary, but **does not require another hosting platform or domain**. Requires design review, tests, and operator approval. |

**Option B is a recommended architecture to review, not an authorized new deployment.** Neither option is automatically permitted.

### Conceptual request path for Option B

`employee browser -> EXISTING sslip.io HTTPS/Caddy -> EXISTING Firebase login session validator -> approved single QA GET path -> authenticated, non-public service-to-service channel -> same-host private RLS broker -> dedicated isolated QA PostgreSQL`

Requirements for that channel:
- Never trust `owner_uid`, `pg_role`, `X-Owner-Uid`, `X-Pg-Role`, client JWT fields, or an unauthenticated internal header as authority.
- Identity must be independently validated or cryptographically attested between processes (strict audience, freshness/expiry and replay protection); authorization must be bound to the exact two approved QA users/roles.
- Protected restricted PostgreSQL role secrets should be accessible only to the broker's non-root principal and absent from the public login container; no privileged DB fallback.
- No broker public host port, Caddy reverse proxy to broker, unrestricted Docker network join or Docker socket mount.
- If a Unix-domain socket or internal connection is proposed, verify peer service identity, filesystem/container access rights, replay/misrouting behavior and whether other same-host containers can send forged requests.
- Broker queries only `sbi_r31_11_4_auth_qa_20261126`, with independent restricted logins, `default_transaction_read_only=on`, `SET TRANSACTION READ ONLY`, `session_user` and forced-RLS verification; no other PG targets.
- The QA API returns only fixed synthetic markers and explicit `EMPTY_CANNOT_PROVE_ISOLATION` when empty; no invoice, bank, SOL, payment, email, UID or amount output.
- Any failure of Firebase/session, broker authentication, PG role binding, RLS enforcement or logging must fail closed. No shared-report fallback.
- Authenticate GET with existing Firebase secure session. For state-changing endpoints retain exact Origin/CSRF enforcement; negative-method and cross-origin acceptance must explicitly cover the new route.

### Endpoint registration

Do **not** enable the legacy `SBI_R31_PRIVATE_STAGING_ENABLED` on the existing public login: it would also register a QA receipt-sync POST route. Source candidate branch `feature/sbi-r31-inplace-single-route-candidate-20261129` prepared a new default-disabled, single-route QA blueprint and passed 11 offline mock tests. It targets the database directly; adapting it to a broker is a **new peer-reviewed source delta**, and the existing 11/11 PASS must not be misrepresented as coverage of that future delta.

The existing `/api/<path:route>` deny handler must continue to reject all unapproved financial methods. Review Flask route precedence under the exact deployed image before authorization.

## 2. Mandatory infrastructure approval evidence

**S2 — Network/ingress**: capture existing Caddy/host trust boundary (do not paste full sensitive configs); verify IPv4, IPv6, TLS hostname and any allowed office/VPN/mobile client access. Firebase authorization is not itself a network-private frontend. Explicitly authorize either employee-only network restrictions or internet-reachable Firebase-protected services with risk controls, rate limits, account disable/revocation and monitoring.

**S4 — Secrets/private service**: independently approve broker process ownership (non-root), software bill of materials, QA role secret ownership/modes, read-only mounts, no public port, no Docker socket, isolated PG attachment, service-to-service authorization and rollback. The existing baseline indicates that the *login* currently holds no R31 PG secrets and is not attached to the QA network; preserve until a reviewed change is authorized.

**S8 — Synthetic fixture lifecycle**: temporary committed A/B records in **dedicated QA database only**, with signed data design, a unique run marker, no customer rows, short scheduled cleanup, pre/post counts and reliable rollback on partial failure. *A transaction-local uncommitted fixture cannot be read through a separate HTTP database session.* Do not create fixtures based on this design alone.

**S9 — Release/change control**: record deployer, independent security reviewer, approved time window, exact source/image digest, Caddy fingerprint, container/network/secret mounts before and after, sign-off, monitoring and rollback. Production financial writes never unlocked by QA results.

## 3. Two-owner real HTTPS acceptance matrix (future, not run)

| Case | Required outcome |
|---|---|
| A session requests own QA fixture | Exactly synthetic QA-A, and no B evidence |
| A session attempts B | No B fixture in data or response |
| B session requests own QA fixture | Exactly synthetic QA-B, and no A evidence |
| B session attempts A | No A fixture in data or response |
| Any authenticated non-cohort user, master/admin, revoked/expired user | Denied, no database read |
| Anonymous / forged UID, role, headers, query, bad Origin / session | Denied, no private source data |
| POST/PUT/PATCH/DELETE/HEAD/OPTIONS and financial APIs | No finance execution; method denial as reviewed |
| Network/credential fault, broken private broker, stale DB mapping | Fail closed, no fallback to shared/production |
| After cleanup | Zero remaining QA fixture/source rows, unchanged Caddy and pre-existing production resources |

**A/B tests must use actual independent HTTPS sessions and independent PostgreSQL connections; mock 11/11 offline QA is not sufficient.** Each test should assert no other owner's marker appears, not merely HTTP 200 and an empty list.

## 4. Change-control decision record (not yet approved)

- Owner scope: existing Lightsail/URL only, **recorded**.
- Design alternative: **Option B recommended for security review**, not chosen/approved by the user and security owner.
- Network and secret bridge: **NOT AUTHORIZED**.
- RLS broker source delta: **NOT DEVELOPED OR TESTED**.
- Temporary QA fixture writes: **NOT AUTHORIZED**.
- Existing public hostname privacy/security: **NOT ACCEPTED**.
- Real external HTTPS A/B tenant RLS: **NOT TESTED**.
- Legacy 22 external mTLS cases: **0/22 executed; requires explicit equivalent-control decision, not automatic waiver**.
- Financial Apply: **LOCKED**.
- Production Release: **BLOCKED**.

## 5. Immediate safe next activity

Obtain a **separate source-only security design review** of Option B vs. A and preserve the existing AWS baseline; no AWS execution required merely to accept this document. If the organization approves Option B, develop a non-public broker source proposal and its offline security tests on a new GitHub branch. Source design review and tests must precede independent approval of any deployment, any PostgreSQL fixture writes, and real same-URL HTTPS A/B tests.

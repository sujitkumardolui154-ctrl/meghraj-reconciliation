# R31 — Trust Boundary Decision & Change Authorization Form

**This is a blank approval template. No approvals have been provided by saving it.**  
Use the organization's independently controlled change/security approval process. Store only non-secret ticket references in GitHub.

**Existing application**: https://sbi-preview.13-232-241-221.sslip.io/login  
**Existing AWS login image**: `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`  
**Caddy config baseline SHA256**: `61d14b20bd57ce7ba4e6150324bddacefa186e5196b40c19fd57827907b0877b`  
**QA DB**: `sbi_r31_11_4_auth_qa_20261126`, isolated, no public PG port.  
**Production database and financial Apply**: Out of scope; **LOCKED**.  
**Production release**: **BLOCKED**.

## A. Architecture-only decision (does not permit running anything)

- [ ] Choose Option B: private same-host RLS broker with independent Firebase cookie verification; no QA DB secrets/network access in public login
- [ ] Or separately request Option A risk acceptance: public login connects directly to protected QA DB (not recommended)
- [ ] Review the threat model and the existing 11/11 **offline-only** QA limit
- [ ] Confirm employee-browser URL and Lightsail host will not change
- [ ] Confirm broad staging flag remains disabled
- [ ] Confirm broker proposal requires **new peer-reviewed source code** and offline tests before any runtime change
- [ ] Record the architecture review decision and evidence in an approved change ticket

Architecture change request ID: **PENDING**  
Business owner decision: **PENDING**  
Independent security reviewer decision: **PENDING**  
Review date: **PENDING**

**Permitted after separate architecture-only approval:** Source-only design/development and isolated fake-auth tests.  
**Still forbidden:** Any AWS deployment, Docker network attachment, protected credential mount, Caddy edit, DB/QA fixture write, Firebase account/claim change, or production financial action.

## B. Runtime trust-boundary authorization (separate later decision)

- [ ] Approved exact service-to-service identity authentication and broker peer validation
- [ ] Approved broker's independent Firebase session validation, revocation checks, two-user QA allowlist and rejection of caller-supplied UID/role
- [ ] Approved user namespace/Unix socket or equivalent authenticated connection, file modes and no unrelated-container access
- [ ] Approved non-root broker, read-only root FS, no Docker socket/public listener, restricted internal PG-only network
- [ ] Approved **new** broker secret ownership/delivery; old UID10001 secrets never copied or chmod-relaxed
- [ ] Approved fixed one-operation synthetic-only read API, timeouts, rate limiting and uniform fail-closed errors
- [ ] Approved Caddy/network/TLS IPv4 and IPv6 ingress policy for multi-location employees
- [ ] Approved unchanged legacy login and failed-closed financial write routes
- [ ] Recorded rollback owner, image/source digests, Caddy fingerprint, monitoring and change window

Security/network/DBA review ticket: **PENDING**  
Security reviewer signoff: **PENDING**  
DBA signoff: **PENDING**  
Operations rollback signoff: **PENDING**  
Runtime change authorization: **NOT GRANTED**

## C. Real two-owner HTTPS test authorization (separate later decision)

- [ ] DBA approves two **synthetic-only**, uniquely labeled, committed QA DB test fixtures visible across separate connections
- [ ] DBA approves bounded fixture lifecycle and reliable cleanup, backup exposure check and post-test zero-row proof
- [ ] Approved Firebase QA employees A/B and independent test operator
- [ ] Define A own/A denied B; B own/B denied A; admin, third user, bad/revoked session, forged UID/role, unsupported method, network failures
- [ ] QA evidence will exclude credentials and real financial rows
- [ ] Rollback checks verify no change in original login functionality, Caddy, production databases or release locks
- [ ] Security owner resolves external mTLS 0/22 gap or explicitly approves equivalent controls

QA fixture/acceptance change ticket: **PENDING**  
DBA fixture authorization: **NOT GRANTED**  
Independent QA acceptance: **NOT TESTED**  
Security release authority: **NOT GRANTED**

## Default final decision

**R31_PRIVATE_RLS_ARCHITECTURE_APPROVAL=PENDING**  
**R31_PRIVATE_RLS_RUNTIME_APPROVAL=NOT_GRANTED**  
**R31_PRIVATE_RLS_FIXTURE_APPROVAL=NOT_GRANTED**  
**R31_PRIVATE_RLS_HTTPS_TWO_OWNER=NOT_TESTED**  
**FINANCIAL_APPLY=LOCKED**  
**PRODUCTION_RELEASE=BLOCKED**

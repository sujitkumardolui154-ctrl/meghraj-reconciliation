# R31 — Same-Host Single-Route Runtime Security Readiness (Read-Only)

Date: 2026-11-29 (IST)
Application target: **https://sbi-preview.13-232-241-221.sslip.io/login**
Status: **AWAITING AWS READ-ONLY INVENTORY + INDEPENDENT SECURITY APPROVAL**
Financial Apply: **LOCKED**
Production Release: **BLOCKED**

## Operator-reported prior milestone — do not repeat

The operator completed the targeted fake-auth / fake-DB **single-route source-candidate tests**:

```text
Ran 11 tests in 0.132s
OK
R31_SINGLE_ROUTE_TARGETED_OFFLINE_TESTS=PASS
```

This is a successful 11/11 **offline** result. It does **not** demonstrate live PostgreSQL role usage through the existing public HTTPS application or authorize feature flags, network attachment, Caddy changes, fixtures or deployment.

The preceding standalone source checker output was not included in the operator excerpt. Do not silently mark that separate source checker as PASS based only on the final two lines.

## Narrow new check, not a replay of historical QA

`verify_r31_runtime_security_baseline_readonly.py` reads **metadata only** from:
- The one existing running Docker container whose name contains `sbi-login-workspace`.
- `sbi-r3114-private-postgres` and `sbi-r3114-private-isolated`.
- The existing Caddy container `aws_lightsail-caddy-1` configuration fingerprint, compared in memory to the previously documented SHA-256 baseline.
- The exact SHA-pinned Git worktree and existing `sslip.io/login` deployment-target policy.

It checks that the **current login container has not already been attached to the isolated QA PostgreSQL network or mounted the protected QA PostgreSQL role credentials**, and that the QA PG is still isolated with no published ports. It reports the existing login image ID (rollback identification) and flags if the login has published ports or lacks a read-only root filesystem. It **does not** open secret file contents or print Docker environment/inspect output.

The Caddy fingerprint is an **observation**, not an automatic change, and any difference from the old baseline requires separate review. This script makes no live HTTP login, DB connection/SQL query, Firebase call or container/cloud modification.

### Source-side targeted tests

`test_r31_runtime_security_baseline_readonly.py` is the new small offline suite with synthetic Docker metadata. It tests normal baseline, published QA DB port, inappropriate login-to-QA-network attachment, credential mounting, privileged state, external PG network, Caddy drift and reported published-login-port review.

## Independent approvals still required — NO automatic promotion

1. **S1 — exact running image and rollback owner.** Record existing login image ID, change owner, source revision, rollback image digest and Caddy baseline before a rollout.
2. **S2 — browser entrypoint network exposure.** Existing `sslip.io` URL is public-resolvable; authorize the remote employee access policy (network restriction or accepted internet-reachable authenticated service with controls). Check IPv4/IPv6 paths and explicit source restrictions.
3. **S3 — security review of the one-route code delta.** The new RLS QA feature flag is separate and default-OFF. Never enable `SBI_R31_PRIVATE_STAGING_ENABLED` on the existing login runtime, because it also registers writable staging QA receipt-sync routes.
4. **S4 — credential and network separation.** The isolated R31.11.4 PostgreSQL stores the protected two-role map and 0600 secrets; authorize the new public-facing login workload's access path, non-root runtime and secret-mount permissions. Simply joining the existing login container to `sbi-r3114-private-isolated` without approval is not permitted.
5. **S5 — controlled synthetic HTTP fixture lifecycle.** Earlier QA database has zero source/payment rows. Real A/B HTTPS acceptance must use approved, test-only owner-tagged rows visible to separate connections, followed by verified cleanup and zero-row postcheck. Prior uncommitted rollback-local fixtures cannot prove HTTP isolation. No real SBI/customer rows.
6. **S6 — real same-URL HTTPS acceptance.** Verify QA A→A and B→B own fixtures; A denied B, B denied A; forged owner/role, anonymous, wrong methods, revoked session, Origin and CSRF negative results; no real financial writes.
7. **S7 — independent sign-off and release.** An approved security/operations reviewer must accept any mTLS replacement or exception (historical 22 external mTLS cases not executed) and authorize a separate deployment. No inference of signoff from a green source test.

**Production RLS has not been enabled; the main reconciliation database must not be targeted.**

## AWS invocation

Use the exact, separately reviewed 40-character commit SHA from the feature branch, in a clean detached AWS worktree. Run only the new targeted metadata baseline script and its offline tests. Never copy, paste, print or share the local Firebase credentials, secret volumes, app environment variables or PostgreSQL role passwords.

A read-only PASS establishes **current baseline state**, not permission to attach the current public login to PostgreSQL. Stop if any `STOP=R31_RUNTIME_...` line occurs. If Caddy drifts, stop for manual review even if the script returns its observation status.

Only share `R31_RUNTIME_...` and `STOP=R31_RUNTIME_...` status lines; the optional Docker image SHA-256 identifier may be shared as a deployment metadata reference.

## Explicit no-release state

`R31_RUNTIME_HTTPS_RLS_TWO_WAY=NOT_TESTED`  
`R31_RUNTIME_NETWORK_BRIDGE_APPROVAL=NOT_GRANTED`  
`R31_RUNTIME_SECRET_MOUNT_APPROVAL=NOT_GRANTED`  
`R31_RUNTIME_SYNTHETIC_HTTP_FIXTURES=NOT_APPROVED`  
`FINANCIAL_APPLY=LOCKED`  
`PRODUCTION_RELEASE=BLOCKED`

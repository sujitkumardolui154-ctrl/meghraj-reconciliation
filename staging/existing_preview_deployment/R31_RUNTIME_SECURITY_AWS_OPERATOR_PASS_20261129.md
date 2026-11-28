# R31 — Existing Lightsail Runtime Security Baseline PASS (Operator-Reported)

Date: 2026-11-29 IST
Existing login: https://sbi-preview.13-232-241-221.sslip.io/login
Evidence scope: AWS Lightsail terminal output provided by operator. This document is an operator receipt, not an independent penetration test, audit signoff, or deployment authorization.

## Operator output

```text
R31_RUNTIME_SOURCE_AND_URL=PASS_PINNED
R31_RUNTIME_LOGIN_RUNNING=PASS
R31_RUNTIME_PG_ISOLATION=PASS_PRIVATE_NO_PUBLIC_PORTS
R31_RUNTIME_LOGIN_PG_NETWORK=SEPARATE_NO_UNAPPROVED_ATTACHMENT
R31_RUNTIME_QA_ROLE_SECRETS=NOT_MOUNTED_IN_CURRENT_LOGIN
R31_RUNTIME_LOGIN_HOST_PORTS=NONE
R31_RUNTIME_LOGIN_READONLY_FS=TRUE
R31_RUNTIME_CADDY_FINGERPRINT=PASS_MATCH_PRIOR_READONLY_BASELINE
R31_RUNTIME_EXISTING_LOGIN_IMAGE_ID=sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5
R31_RUNTIME_NEW_SINGLE_ROUTE=NOT_ENABLED_OR_DEPLOYED_BY_THIS_AUDIT
R31_RUNTIME_NETWORK_BRIDGE_APPROVAL=NOT_GRANTED
R31_RUNTIME_SECRET_MOUNT_APPROVAL=NOT_GRANTED
R31_RUNTIME_SYNTHETIC_HTTP_FIXTURES=NOT_APPROVED
R31_RUNTIME_TWO_OWNER_HTTPS_RLS=NOT_TESTED
R31_RUNTIME_MODE=READONLY_METADATA_ONLY
R31_RUNTIME_FINANCIAL_APPLY=LOCKED
R31_RUNTIME_PRODUCTION_RELEASE=BLOCKED
```

## What this actually proves

The current app container is running, with a read-only filesystem and no published host ports. The isolated R31.11.4 QA PostgreSQL container is running with no published database ports; it remains on its designated internal, non-attachable network. The login container is **not** attached to that QA network and does **not** currently mount the R31.11.4 role secrets. The active Caddy configuration SHA256 equals the previously recorded fingerprint. The running image ID is recorded for change/rollback review.

The output does **not** prove that the existing `sslip.io` hostname is reachable only by employees, that the proposed R31 endpoint is deployed, that IPv4/IPv6 entrypoint restrictions are adequate, or that A/B cross-tenant HTTP filtering works. No exposed host ports on the login container does not imply the Caddy HTTPS frontend is private.

## Previous PASS results to reuse (within tested scope)

- Two distinct non-admin Firebase QA accounts authenticated over real HTTPS and received secure login sessions.
- The operator-confirmed pair matched protected Firebase→QA PostgreSQL owner map.
- Isolated QA PostgreSQL has two restricted login roles, two mappings, four forced-RLS tables/policies and zero synthetic payment rows; catalog check passed.
- Same-host source review passed; revealed the old broad staging flag would also expose a QA receipt-sync write route.
- New default-off single-route source candidate's 11 offline fake-auth/fake-DB tests passed.

## Outstanding gating decisions — not implicitly approved

1. Identity/network security authority for the public-internet-reachable existing hostname, including mobile/remote staff access, IPv4/IPv6, TLS, method/path allowance, monitoring and independent security signoff.
2. Acceptable service-to-service trust boundary that allows the reviewed QA-only read route to query the dedicated private PostgreSQL instance, **without** merely granting the public login container access to private DB network/role secrets.
3. Protected credential delivery and restricted role use by a non-root, isolated runtime. Do not copy role passwords into GitHub, logs or public web images.
4. DBA approval for temporary **synthetic-only** A/B fixture records in the dedicated QA database, including visible-across-connections test duration, cleanup, audit, post-test zero rows, backup retention impact and rollback.
5. In-place change/rollback control referencing the exact existing image ID and Caddy baseline. No production financial release.
6. Two-owner real external HTTPS A→A/B and B→B/A positive/negative authorization tests, expired/revoked session, spoofing, method, origin and network checks. Historical 22 external mTLS checks remain unexecuted absent independently approved equivalent control.

## Non-negotiable state

`R31_REAL_TWO_OWNER_RLS_HTTPS=NOT_TESTED`  
`R31_INPLACE_DEPLOYMENT=NOT_AUTHORIZED`  
`R31_QA_FIXTURES=NOT_APPROVED`  
`FINANCIAL_APPLY=LOCKED`  
`PRODUCTION_RELEASE=BLOCKED`

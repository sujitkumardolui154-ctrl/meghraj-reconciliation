# B12.6 — Stage #4 Reports rollback preservation contract (review-only)

**Owner direction (2026-12-01 IST):** Main GitHub repository and existing authorized AWS Lightsail evidence only. **Do not use Private QA.** Reuse passed exact-scope QA. No deployment, service change, credential disclosure, financial write or production release authorized by this document.

## Target identity

- Lightsail instance: `sbi-reconciliation-stage`, region `ap-south-1`, public IPv4 `13.232.241.221` (read-only AWS GetInstance succeeded).
- Original Reports container: `sbi-reports-main-6d320a1d0368`, original immutable Docker image ID `sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f`, image tag `sbi-reporting-main:6d320a1d0368`.
- Operator Stage #4 runtime evidence: Reports running, restart `unless-stopped`, mounts count `1` (RO 1 / RW 0), network count `1`, privileged false.
- Caddy container: `aws_lightsail-caddy-1` running, mounts `3` (RO 1 / RW 2), networks count `2`, privileged false.
- Sanitized Reports mount-spec digest: `89828d965acdc43cfee0edd51da20b057929ef8b9ebb64c9ba1ed4993c071b5d`.
- Sanitized Caddy mount-spec digest: `67106943530ac10f9499b93f7191b146228fcab1aadca243ea385bc526731eda`.
- Original Reports rollback image `FOUND` on selected Docker daemon.
- `ROLLBACK_EXECUTION=NOT_PERFORMED`. Printed financial lock lines are not independent runtime authorization tests.

## Critical incompatibility

`staging/aws_lightsail/isolated_rollback_drill.sh` targets a different container, `sbi-agent-stage`, and requires **zero mounts** and a `127.0.0.1:18082` loopback stage. This is incompatible with the currently verified Reports target, which has a read-only mount, existing SSLIP Caddy routing and distinct environment. **Never execute the historical drill as a Reports rollback**.

`staging/aws_backend_readonly/stage_release_root.sh` similarly targets the separate backend read-only staging network and does not restore Reports.

## Stage #4 acceptance steps

1. Before a future image replacement, require the original Reports container and Caddy both running on the exact existing daemon; immutable image IDs and existing rollback image available.
2. Independently validate the preserved Reports read-only mount contract and original Caddy RO/RW mounts, without copying credentials or mount paths to GitHub/chat.
3. Verify Reports and Caddy share exactly the intended Docker network, existing Caddy reverse proxy still routes the SSLIP login/dashboard/Bulk Report upstream to Reports while leaving Pipeline untouched, and no additional Docker/DB ports are published. Accept prior evidence where exact and current.
4. Engineer a Reports-specific **host-local**, controlled rollback that captures **and safely retains** original create options, image, environment/secret mount references and network alias; uses no raw config output; requires approved maintainer, preserved image and explicit fail-closed health/route probes before any change.
5. Review a non-production rollback rehearsal or equivalent documented recovery proof before recommending a live change. Replacing a running container may require stopping/removing the old container; **do not automatically perform this** under the no-new-permanent-container requirement.
6. Upon an **authorized** later release, verify unchanged host routing, mounted source, authentication, Bulk Report/Pipeline, denied writes and ability to restore original exact image/config. Stage #16 and #34 require separate actual post-release evidence.

## Evidence sufficiency

**PASS (limited):** AWS instance and snapshot existence, Reports original image and running container, Caddy running, mount/network counts, mount fingerprint capture, nonprivileged containers, original image present.

**NOT CERTIFIED:** exact Reports restore executor, active recovery procedure, current effective Caddy+Firebase route/tenant scope and simulated/real rollback demonstration. Neither a snapshot nor the old incompatible rollback script certifies those.

`STAGE_04=PARTIAL_EVIDENCE_NOT_CERTIFIED`  
`STAGE_06=ON_HOLD`  
`FINANCIAL_APPLY=LOCKED`  
`PRODUCTION_RELEASE=BLOCKED`

**Source:** Main project issue #253 and earlier release plan `staging/aws_login_v150/B12_PERSONAL_BROWSER_RELEASE.md`. No Private QA used or referenced as an evidence authority.

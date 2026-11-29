# R31 Stage 4 — Minimal Original-UI Image Build SUCCESS, Immutable Runtime Rollback Preflight NEXT

Date: 2026-11-29 IST. This is an evidence note based on operator-provided AWS Lightsail terminal screenshot, not direct server access.

## Operator-confirmed minimal Docker build

```text
R31_MINIMAL_V2_STAGE=OWNER_APPROVAL_PASS
R31_MINIMAL_V2_STAGE=CONTEXT_STARTED
R31_MINIMAL_V2_STAGE=CONTEXT_COPIED
R31_MINIMAL_V2_STAGE=PRIVATE_LOG_CREATED
R31_MINIMAL_V2_STAGE=DOCKER_BUILD_RUNNING
R31_MINIMAL_V2_STAGE=DOCKER_BUILD_RETURNED
R31_MINIMAL_V2_DOCKER_BUILD_EXIT_STATUS=ZERO
R31_MINIMAL_V2_STAGE=IMAGE_INSPECT
R31_MINIMAL_V2_STAGE=COMPLETE
R31_MINIMAL_CANDIDATE_IMAGE_BUILD=PASS
R31_MINIMAL_CANDIDATE_IMAGE_ID=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_MINIMAL_CANDIDATE_SOURCE_REVISION=PASS_PINNED_40CHAR_SHA
R31_MINIMAL_CANDIDATE_NONROOT_USER=PASS_10001_10001
R31_MINIMAL_ORIGINAL_LOGIN=STILL_RUNNING_UNCHANGED
R31_MINIMAL_BUILD_LOG=ROOT_ONLY_0600
R31_MINIMAL_NEW_APP_CONTAINER=NOT_CREATED
R31_MINIMAL_POSTGRES_MOUNTS=NOT_ADDED
R31_MINIMAL_CADDY_FIREBASE=UNCHANGED
R31_MINIMAL_PERMANENT_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

**Accepted scope:** Minimal original-UI source branch `feature/sbi-r31-minimal-image-build-v2-guarded-20261129`, build source commit `5c3164375b06decc07a48e51ade095b1c28c68ee`, candidate tag `sbi-r31-dbstatus-minimal:5c3164375b06`. This builds from original AWS image source `0d60f11f4ababea3b4d39f784dcb4949ac050ead` with the exact 18 original copy sources plus a single default-OFF administrator metadata blueprint. The private build log remains root-owned 0600. The old image and prior broad candidate must not be deleted or retagged.

The Docker image build is complete, but **nothing is deployed**: current AWS Firebase login remains on original image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`; no new application container or PostgreSQL mounts exist. Image labels and logs corroborate local build but do not attest end-to-end live behavior.

## One next mandatory read-only acceptance

Run source-only `r31_minimal_original_runtime_rollback_readiness_readonly.py` from a pinned clean Git checkout on the **existing AWS host**. It verifies that original container image and security profile still match the operator-approved baseline, the new immutable minimal image still matches its digest and source label, and a root-only private original container/image/network inspect backup (0700 parent/generation, 0600 files) exactly matches the currently running *static* original container configuration and existing Docker network identity. It verifies original bind mount *sources exist*, without printing paths or reading content.

It prints finite status codes only. It **cannot reconstruct or execute rollback** or authorize a cutover. Original host Firebase secrets, environment values and network names must stay private. If a drift STOP appears, do not force the deployment.

## Still required before any container replacement

1. Privately construct and review a **fully executable original-runtime rollback command** preserving original Docker image, one network and service DNS alias, two existing bind mounts, 11 environment variables, one tmpfs, restart `unless-stopped`, nonroot `10001:10001`, read-only root filesystem and any additional security/resource flags in the protected HostConfig. Preserving inspect JSON alone is **not** an executable rollback. Backup all persistent owner-workspace data as appropriate, with separate authorization.
2. Approve an exact replacement launch retaining all original configuration plus only two additional read-only mounts: private PostgreSQL socket `/var/run/postgresql`, root-side conninfo at `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo`; and two nonsecret status env flags. No new domain or public DB port, no extra financial permissions.
3. Explicit, separate live cutover permission. Validate Firebase administrator `dil_dashboard=true,dil_admin=true`, nonadmin and anonymous HTTPS behavior and original login/UI parity. On any failure, execute the *approved* rollback; do not bypass checks. Existing private U5J Invoice/Credit/GST application remains separate and untouched.

```text
R31_MINIMAL_IMAGE_BUILD=PASS_OPERATOR_REPORTED
R31_MINIMAL_IMAGE_ID=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_MINIMAL_RUNNING_APP=UNCHANGED_OPERATOR_REPORTED
R31_MINIMAL_ROLLBACK_READINESS_PREFLIGHT=PREPARED_NOT_RUN
R31_EXECUTABLE_ROLLBACK=NOT_PREPARED_OR_EXECUTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_REAL_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

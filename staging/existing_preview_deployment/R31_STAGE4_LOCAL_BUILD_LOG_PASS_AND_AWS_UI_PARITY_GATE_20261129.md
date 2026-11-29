# R31 Stage 4 — Local Image Build Record Corroborated; AWS Login UI Source Parity Pending

Date: 2026-11-29 IST. Operator provided exact terminal evidence; source-only follow-up prepared. No active container was changed.

```text
R31_STAGE4_LOG_REVIEW_SYNTAX=PASS
R31_STAGE4_LOG_REVIEW_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING
R31_STAGE4_CANDIDATE_IMAGE_ID=PASS_UNCHANGED_REPORTED_DIGEST
R31_STAGE4_CANDIDATE_IMAGE_SOURCE=PASS_PINNED_BUILD_SHA
R31_STAGE4_PRIVATE_BUILD_LOG=PASS_ROOT_ONLY_READ_IN_MEMORY
R31_STAGE4_PRIVATE_BUILD_LOG_CONTENT=NOT_DISCLOSED
R31_STAGE4_PRIVATE_LOG_IMAGE_DIGEST=PASS_MATCHES_CANDIDATE
R31_STAGE4_PRIVATE_LOG_IMAGE_TAG=PASS_MATCHES_CANDIDATE
R31_STAGE4_IMAGE_LOCAL_BUILD_RECORD=CORROBORATED_NOT_ATTESTED
R31_STAGE4_IMAGE_RELEASE_APPROVAL=STILL_REQUIRED
R31_STAGE4_RUNTIME_PARITY_ROLLBACK=STILL_REQUIRED
R31_STAGE4_DOCKER_MODIFICATIONS=NONE
R31_STAGE4_CANDIDATE_REBUILD=NOT_PERFORMED
R31_STAGE4_PERMANENT_CUTOVER=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## What is proven

The private local Docker log, on-host candidate tag and immutably reported digest all agree: `sbi-r31-dbstatus-permanent:5668d2f652c5` → `sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555`. Candidate Docker config claims the pinned build source `5668d2f652c5e7ecc143604c44814f7122a852bf`, nonroot UID 10001 and Gunicorn. Original login is still running from `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`. No rebuild, Docker modifications, PostgreSQL binds or cutover were performed. This is local provenance corroboration, **not independent cryptographic attestation**.

## Distinguish TWO application surfaces

**R31 Stage 4** changes only the existing AWS Lightsail login application in `staging/aws_login_v150` and its Caddy path `/control-tower/*`, preserving private PostgreSQL metadata-reader scope only. It is **not** authorization to merge or replace the separate **U5J.27 private-multisite** dashboard.

Approved **U5J.27** source revision `04a8b4b1d8959c5a84b063e601f862622a82b875` and `staging/private_multisite/U5J27_UI_REGRESSION_FIX_20261129.md` explicitly require: a **new top-level Invoice & Credit Note tab**, two nested `Generate / Find Invoice` and `Generate / Find Credit Note` tabs; `GST Report` stays within Reports; legacy Supervisor API Monitoring is removed from UI; feature-disabled messages remain honest without unlocking financial writes. This private app uses distinct QA/private access and must not be replaced by the R31 AWS status candidate.

At the R31 build revision, `dashboard_source/index.html` contains the AWS `Invoice Data & Excel Upload` view under Database Update, but lacks the U5J dedicated private `dil-documents-button`, `ig-doc-invoice-panel` and `ig-doc-credit-panel` elements. This is a **difference between distinct applications**, not by itself proof of a regression in the currently running AWS service. Do not silently substitute the U5J private app's layout for the AWS app, nor assert U5J accepted layouts are in the R31 image.

## One changed-scope source parity check (read-only)

`r31_stage4_existing_aws_ui_source_parity_readonly.py` validates existing Docker image labels and live immutable image IDs, extracts original image's 40-char source Git SHA **only** from image metadata, and compares original AWS login Dockerfile COPY paths and Git blob hashes against the pinned R31 candidate's COPY paths and blob hashes. It does **not** read Docker filesystem layers, run a container, query PostgreSQL or print environment values. It prints counts of old/new/removed/modified package files and safe names of changed critical AWS UI files.

If the original image's source commit is unavailable locally, fail closed and obtain approved source evidence. If original COPY sources were dropped or AWS UI assets changed, require explicit diff review; do not deploy the candidate solely because the image build succeeded. Source parity does not replace authenticated live HTTP and browser UI checks after final release.

## Remaining gates, no repeating historical QA

1. Changed-scope AWS UI source parity.
2. Private **executable** rollback plan from root-owned original Docker inspect, not merely an inspect backup. Preserve the original immutable image, exact two mounts, eleven env entries, one tmpfs, network alias, command, restart policy, Firebase and Caddy.
3. Approved permanent in-place cutover replacing only existing AWS login with two new **read-only** host PG socket/DSN binds and admin-only metadata feature flags.
4. Stage 5: real HTTPS administrator/nonadministrator/anonymous status access; existing original AWS login and protected tabs remain functional. No direct finance access, no write enablement.

```text
R31_STAGE4_EXISTING_CANDIDATE_LOCAL_BUILD_RECORD=CORROBORATED_OPERATOR_REPORTED
R31_STAGE4_AWS_SOURCE_UI_PARITY=SOURCE_READY_NOT_RUN
R31_U5J_PRIVATE_MULTISITE=OUTSIDE_THIS_RELEASE_SCOPE
R31_STAGE4_EXECUTABLE_ROLLBACK=NOT_APPROVED_OR_TESTED
R31_STAGE4_PERMANENT_CUTOVER=NOT_PERFORMED
R31_STAGE5_HTTPS_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

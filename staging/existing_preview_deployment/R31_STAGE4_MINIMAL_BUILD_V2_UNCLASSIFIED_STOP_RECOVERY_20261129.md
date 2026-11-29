# R31 Stage 4 — Minimal Image Build Phase Classified; New Guarded Build V2

Date: 2026-11-29 IST. Operator-supplied terminal evidence:

```text
R31_MINIMAL_LOG_PHASE_SYNTAX=PASS
R31_MINIMAL_LOG_PHASE_SOURCE=PASS_PINNED_CLEAN
R31_MINIMAL_LOG_PHASE_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING
R31_MINIMAL_LOG_PHASE_CANDIDATE_TAG=ABSENT
R31_MINIMAL_LOG_PHASE_PRIVATE_LOG=PASS_ROOT_0600_READ_MEMORY_ONLY
R31_MINIMAL_LOG_PHASE_PRIVATE_LOG_CONTENT=NOT_DISCLOSED
R31_MINIMAL_LOG_PHASE_SEEN_BUILD_CONTEXT=YES
R31_MINIMAL_LOG_PHASE_SEEN_BASE_IMAGE=YES
R31_MINIMAL_LOG_PHASE_SEEN_DEPENDENCIES=YES
R31_MINIMAL_LOG_PHASE_SEEN_COPY_SOURCES=YES
R31_MINIMAL_LOG_PHASE_RECOGNIZED=4
R31_MINIMAL_LOG_PHASE_FAILURE_CATEGORIES=NONE_RECOGNIZED
R31_MINIMAL_LOG_PHASE_SUCCESS_MARKERS=NOT_CORROBORATED
R31_MINIMAL_LOG_PHASE_NEXT_ACTION=UNCLASSIFIED_STOP_KEEP_PRIVATE_LOG
R31_MINIMAL_LOG_PHASE_PREVIOUS_EXIT_CODE=NOT_CAPTURED
R31_MINIMAL_LOG_PHASE_DOCKER_MODIFICATIONS=NONE
R31_MINIMAL_LOG_PHASE_LOG_MODIFICATIONS=NONE
R31_MINIMAL_LOG_PHASE_IMAGE_BUILD=NOT_PERFORMED
R31_MINIMAL_LOG_PHASE_PERMANENT_CUTOVER=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Exact interpretation

The prior attempt got as far as Docker base-image/dependency/COPY context phases but has **no verified successful export and no tagged image**. Its private root-only 0600 log is nonempty, and must remain preserved. The previous failure's exit status and cause are unverified. Absence of recognized error strings is not proof of success. The original AWS login remains running from immutable sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5.

An attempted same-SHA rerun is prohibited because the existing protected log is opened exclusively; manually deleting or overwriting the old log or image is prohibited. Previous source-parity QA (original 18 files + one admin-only module) passed.

## New scoped V2 build operator

`staging/existing_preview_deployment/r31_minimal_original_ui_build_image_v2_guarded.py` is an explicitly new image-build-only operator script, based on the same previously accepted strict source and original login/backup checks. It uses only 19 Git source files (exact original 18 plus reviewed metadata-status module), never broad repository context or host secrets. The script prints safe phase markers after source, original runtime, backup, candidate-tag check, typed build-only approval, temporary context creation, source copy, protected private-log creation, Docker build start/return, and immutable image verification. It reports Docker build return as ZERO/NONZERO, sanitizes known filesystem exception types and records the stage of any unexpected error; **never prints raw exception text, private build logs, Docker env values or mount source paths**.

The new branch commit has a **different source SHA**, hence a distinct new image tag `sbi-r31-dbstatus-minimal:<new SHA first 12>` and independent root-only 0600 build log. It does not overwrite the prior candidate `sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555` or the previous failed-build log. A collision at the new tag or log remains a hard STOP.

The only state change, **after typed approval**, is adding the new Docker image and private build log on the same AWS host. The operator must explicitly authorize `AUTHORIZE_R31_MINIMAL_ORIGINAL_UI_IMAGE_BUILD_ONLY`; the approval never authorizes an AWS container replacement, Caddy configuration change, PostgreSQL mount/role edit or finance release. Source branch is current original AWS login commit 0d60f11f4ababea3b4d39f784dcb4949ac050ead with only one default-OFF status blueprint hook, and a new original-18-files+metadata Dockerfile.

## Remaining release gates

An image build PASS remains insufficient for production. Preserve original private Docker container/image/network backup (protected but not executable rollback), privately validate exact original launch profile and rollback procedure, approve only one permanent in-place AWS login replacement (one network, Caddy alias, existing two bind mounts, 11 runtime env values, tmpfs, restart and Firebase) plus two read-only socket/secret mounts and nonsecret status flags, followed by live HTTPS Firebase administrator/nonadmin/anonymous access acceptance. Existing U5J private invoice-credit-note/GST interface is a different application and stays untouched.

```text
R31_MINIMAL_PREVIOUS_BUILD_TAG=ABSENT_OPERATOR_REPORTED
R31_MINIMAL_PREVIOUS_BUILD_LOG=ROOT_ONLY_PRESERVED
R31_MINIMAL_NEW_BUILD=SOURCE_ONLY_NOT_EXECUTED
R31_STAGE4_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_RUN
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

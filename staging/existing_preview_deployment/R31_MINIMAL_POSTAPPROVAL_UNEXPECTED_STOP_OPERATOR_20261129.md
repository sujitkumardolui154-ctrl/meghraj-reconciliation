# R31 Stage4 — Minimal Build: Unexpected Stop After Operator Approval (29 Nov 2026)

## Evidence from AWS terminal screenshot

The operator twice ran the pinned minimal original-UI image build command, with a passing source syntax check and the same successful checks before the authorization prompt:

```text
R31_MINIMAL_BUILD_SCRIPT_SYNTAX=PASS
R31_MINIMAL_IMAGE_BUILD_SOURCE=PASS_PINNED_CLEAN
R31_MINIMAL_ORIGINAL_UI_SOURCE_PARITY=PASS_18_ORIGINAL_PLUS_ONE_MODULE
R31_MINIMAL_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING
R31_MINIMAL_PRIVATE_ROLLBACK_EVIDENCE=PASS_HOST_ROOT_ONLY
R31_MINIMAL_IMAGE_TAG=NEW_UNOCCUPIED
R31_MINIMAL_BUILD_CONTEXT=ONLY_19_ALLOWED_SOURCE_FILES
R31_MINIMAL_IMAGE_BUILD_CONTAINS_SECRETS=NO
R31_MINIMAL_EXISTING_DOCKER_IMAGES=NOT_DELETED_OR_RETAGGED
STOP_R31_MINIMAL_IMAGE_BUILD=UNEXPECTED_OPERATOR_REVIEW_REQUIRED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

The authorization text was visually wrapped over two terminal rows. The operator text is likely correct because an invalid response should cause the specific `BUILD_ONLY_OWNER_APPROVAL_MISSING` stop, not the generic unexpected exception. **No definitive error class, Docker build result or private log details were emitted.** We must not infer that Docker build never started or that the candidate image was created.

## Original build script's missing error distinction

The source's post-approval path attempts to create a private log file at `/var/backups/sbi-r31-dbstatus-runtime/minimal-image-build-af47124d1b77.log` using `O_EXCL`. If an earlier invocation left this file, a subsequent invocation raises `FileExistsError` and is reported by the generic top-level `except Exception` clause as `UNEXPECTED_OPERATOR_REVIEW_REQUIRED`. This is a **plausible diagnosis**, not yet established by the screenshot. Other prebuild filesystem faults may produce the same generic stop. Do not delete, rename or overwrite the private log to bypass the protection.

## One next activity — read-only host diagnosis

Run the source-pinned `r31_minimal_build_postapproval_stop_readonly.py`. It checks that the original login remains on the original image, whether the minimal candidate image tag exists, and whether the root-owned 0600 log is present. If present, it reads a bounded copy privately in memory solely to classify whether recognizable build-failure markers exist; **no log content or Docker environment/secret values are printed**. If the log is already present, restarting the old command with the same SHA would predictably stop at the exclusive log create; a new, separately authorized build needs a distinct immutable source SHA/tag and its own log.

The diagnostic does **not** create/delete Docker images, build contexts, containers, log files, Firebase keys or PostgreSQL mounts. It does not run SQL. Its result should determine whether the next stage is repair of Docker build failure versus a new collision-free build command.

## Unchanged release locks

```text
R31_MINIMAL_SOURCE_PARITY=PASS_OPERATOR_REPORTED
R31_MINIMAL_ORIGINAL_LOGIN=PASS_UNCHANGED_OPERATOR_REPORTED
R31_MINIMAL_BUILD_RESULT=UNKNOWN_AFTER_GENERIC_EXCEPTION
R31_MINIMAL_PRIVATE_BUILD_LOG=NOT_YET_INSPECTED
R31_MINIMAL_CANDIDATE_IMAGE=NOT_CONFIRMED
R31_MINIMAL_PERMANENT_CUTOVER=NOT_PERFORMED
R31_EXECUTABLE_ROLLBACK=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

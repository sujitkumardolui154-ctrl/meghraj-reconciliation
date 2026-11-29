# R31 Stage 4 — Private Minimal Image Build Log Present; Candidate Tag Absent

Date: 2026-11-29 IST. Operator supplied AWS Lightsail screenshot after executing `r31_minimal_build_postapproval_stop_readonly.py`.

## Exact observed output

```text
R31_MINIMAL_DIAG_SYNTAX=PASS
R31_MINIMAL_DIAG_SOURCE=PASS_PINNED_CLEAN
R31_MINIMAL_DIAG_OLD_LOGIN=PASS_UNCHANGED_RUNNING
R31_MINIMAL_DIAG_CANDIDATE_TAG=ABSENT
R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG=PRESENT_ROOT_0600
R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_CONTENT=NOT_DISCLOSED
R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_SIZE=NONEMPTY
R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_CLASS=BUILD_OUTPUT_PRESENT_NO_CLASSIFIED_FAILURE
R31_MINIMAL_DIAG_LOG_NAME_COLLISION=WOULD_BLOCK_SAME_SHA_RERUN
R31_MINIMAL_DIAG_PREVIOUS_DOCKER_BUILD_ATTEMPT=UNDETERMINED
R31_MINIMAL_DIAG_DOCKER_WRITES=NONE
R31_MINIMAL_DIAG_LOG_WRITES=NONE
R31_MINIMAL_DIAG_REBUILD=NOT_PERFORMED
R31_MINIMAL_DIAG_APP_CUTOVER=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Interpretation

Previous guarded build attempts had passed exact original-UI parity (18 original + one status module), verified the original login container remained on unchanged image and private runtime backup exists, and obtained typed build-only authorization. Both attempts reported `STOP_R31_MINIMAL_IMAGE_BUILD=UNEXPECTED_OPERATOR_REVIEW_REQUIRED` without a specific exception class.

The diagnostic confirms that **no candidate image exists under the attempted immutable tag**, while its protected 0600 build log exists and contains output. The original login is intact. The old builder uses exclusive `O_EXCL` creation for that same log filename; attempting the same SHA again would collide. However, the screenshot does **not** independently prove what caused the initial failure, whether Docker build ran to its final stage, or that an untagged intermediate layer exists. The earlier script's failure heuristic recognizes only limited failure markers, so `BUILD_OUTPUT_PRESENT_NO_CLASSIFIED_FAILURE` is not equivalent to a successful build.

## One next read-only changed-scope check

The GitHub script `r31_minimal_private_build_phase_readonly.py` is a bounded (8 MiB), symlink-safe read-only parser of that exact existing private log. It validates root:root parent mode 0700, file mode 0600 and hard-link count, reads in memory, and prints only finite classifications for Docker BuildKit/classic build phases and common errors (package/network, build-context, host disk, process killed, cancellation). It never prints source log lines, raw package messages, tokens or credentials, and it leaves the original login, candidate tag, Caddy, PostgreSQL socket/role and financial data untouched.

If no error category is recognized, report it as **unclassified**, not success or proof the app was built. Stop before any new build or same-SHA retry until the evidence is reviewed. Do not delete, overwrite, publish, or paste the private Docker log.

## Unchanged security locks

```text
R31_MINIMAL_ORIGINAL_UI_PARITY=PASS_PREVIOUS_GITHUB_CI
R31_MINIMAL_OLD_LOGIN=PASS_OPERATOR_REPORTED
R31_MINIMAL_CANDIDATE_TAG=ABSENT
R31_MINIMAL_PRIVATE_BUILD_LOG=PRESENT_ROOT_ONLY
R31_MINIMAL_DOCKER_BUILD_SUCCESS=NOT_VERIFIED
R31_MINIMAL_LOG_FAILURE_DETAIL=CLASSIFICATION_PENDING
R31_MINIMAL_OLD_LOG=DO_NOT_DELETE_OR_OVERWRITE
R31_MINIMAL_DOCKER_RETRY=NOT_AUTHORIZED
R31_EXECUTABLE_ROLLBACK=NOT_VERIFIED
R31_PERMANENT_INPLACE_CUTOVER=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

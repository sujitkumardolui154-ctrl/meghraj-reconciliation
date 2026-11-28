# R31 Stage 4 — False Container-Name STOP, No Runtime Change

Date: 2026-11-29 IST. Operator terminal output:

```text
R31_STAGE4_PRECHECK_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_HOST_SECRET_FILE=PASS_UID10001_MODE0600_SIZE_ONLY
R31_STAGE4_HOST_SECRET_PARENTS=PASS_ROOT_0700
R31_STAGE4_SECRET_CONTENT=NOT_READ
STOP_R31_STAGE4=EXISTING_LOGIN_CONTAINER_NAME_CHANGED
FINANCIAL_APPLY=LOCKED
```

## Diagnosis and narrowly scoped fix

This was a **read-only Stage 4 preflight stop** after successful source and secret-metadata checks. The Stage 4 preflight required an **exact Docker container name** `sbi-login-workspace` while the already-passed Stage 3 preflight selected exactly one running container **containing** the same service identifier. Docker Compose commonly prefixes/suffixes names. The operator output itself **does not disclose the actual name**; hence it is not evidence of a container being replaced or image changed.

The Stage 4 script was changed to reuse the previously accepted unique Compose-compatible name selection: obtain running names; filter those containing `sbi-login-workspace`; **require exactly one**; inspect that exact name; additionally confirm the inspect response's own container name agrees; still enforce original SHA256 image digest, nonroot `10001:10001`, read-only root filesystem, not privileged, running instance, no existing PostgreSQL binds or database-status env keys, and the original secret ownership/mode. Multiple matches or any drift remain a hard STOP. No names, raw Docker environment values, mounts, passwords or secret contents are printed.

This change is **source-only**. No Docker image was built, no container restarted, no database accessed, no new secrets generated, no HBA edited. Stage 3 successful evidence remains accepted and must not be repeated.

## Next required action

Fetch the updated SHA-pinned Stage 4 source as a **new clean detached worktree**; run `python3 -B ... --source-sha EXACT_NEW_SHA` as root. The existing prior worktree remains pinned to the original source and must not be edited or reused with a different expected SHA. The script still performs only a new Stage 4 read-only preflight.

Do not re-run the secret-staging script; it intentionally refuses overwrite.

## Locks

```text
R31_STAGE3_SECRET=CREATED_OPERATOR_REPORTED
R31_STAGE4_FALSE_CONTAINER_NAME_STOP=SOURCE_FIX_PREPARED
R31_STAGE4_PREFLIGHT=AWAITING_RERUN_WITH_FIXED_SOURCE
R31_STAGE4_RUNNING_LOGIN=UNCHANGED_OPERATOR_REPORTED
R31_STAGE4_PG_SOCKET_BIND=NOT_DEPLOYED
R31_STAGE4_DBSTATUS_SECRET_BIND=NOT_DEPLOYED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

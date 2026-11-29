# R31 Stage 4 — Existing Immutable Candidate Image Tag Collision

Date: 2026-11-29 IST. Operator reported:

```text
R31_STAGE4_BUILD_SCRIPT_SYNTAX=PASS
R31_STAGE4_BUILD_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING
R31_STAGE4_BUILD_PRIVATE_ROLLBACK_EVIDENCE=PASS_ROOT_ONLY
STOP_R31_STAGE4_BUILD=IMAGE_TAG_ALREADY_EXISTS_STOP
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Explanation and accepted effect

The guarded image-only builder tests the tag `sbi-r31-dbstatus-permanent:5668d2f652c5` using `docker image inspect` before extracting the allowlisted context, prompting for authorization, writing a build log or running Docker build. That tag already resolves to an image. The guard **stopped without building, retagging, deleting, starting or replacing any container**. This is an **image tag collision**, NOT a failed PostgreSQL authentication or proof of image integrity.

No rerun of prior Phase B SCRAM, Stage 3 socket and secret, or Stage 4 private original-container backup is needed.

## Next mandatory read-only action

Run `r31_stage4_existing_candidate_tag_readonly.py` from the separately pinned clean source. It inspects only the tag's Docker image metadata and the original login's Docker container metadata. It verifies:

- The original login is uniquely identified, running with original verified image ID `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`, nonroot read-only, no ports, unchanged one network/two mounts/11 environment entries.
- The existing candidate tag names a *different* immutable image with a valid sha256 ID; its `org.opencontainers.image.revision` label and `SBI_SOURCE_SHA` environment entry exactly match the **original image build source** `5668d2f652c5e7ecc143604c44814f7122a852bf`.
- The candidate image's nonroot runtime user, workdir, Gunicorn command, 8080/tcp image declaration, no baked DB Status / R31 staging flags and no obvious credential environment-key names.
- Whether a protected root-owned 0600 previous build log exists for that exact candidate tag. The script does **not read or upload the log** or inspect sensitive environment variable values.

Possible result:

```text
R31_STAGE4_EXISTING_TAG_SOURCE=PASS_MATCHES_PREVIOUS_BUILD_COMMIT
R31_STAGE4_EXISTING_TAG_UID=PASS_10001_10001
R31_STAGE4_EXISTING_TAG=METADATA_MATCH_ONLY_PROVENANCE_REVIEW_PENDING
```

It also prints the candidate image's immutable ID for subsequent review and the private build log status. **A matching label is not proof of image provenance; a matching tagged image must not be considered fully authorized for deployment solely from this metadata inspection.** If a STOP appears, do NOT delete or overwrite the tag; a new, separately approved collision-free immutable build tag may be used later if necessary.

The existing Docker runtime, Firebase login, Caddy, PostgreSQL role, private conninfo and original root-only rollback evidence remain unchanged. The private rollback backup does not yet constitute an executable rollback; a vetted cutover and rollback sequence still requires explicit authorization.

## Retained locks

```text
R31_STAGE4_EXISTING_IMAGE_TAG=REVIEW_PENDING
R31_STAGE4_NEW_IMAGE_BUILD=NOT_PERFORMED_BY_FAILED_ATTEMPT
R31_STAGE4_ORIGINAL_LOGIN=UNCHANGED_OPERATOR_REPORTED
R31_STAGE4_ORIGINAL_RUNTIME_BACKUP=CREATED_OPERATOR_REPORTED
R31_STAGE4_PERMANENT_INPLACE_CUTOVER=BLOCKED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_EXECUTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

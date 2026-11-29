# R31 Stage 4 — Candidate Image Metadata PASS; Private Build Log Provenance Pending

Date: 2026-11-29 IST. Evidence supplied by the AWS operator; no image rebuild or runtime change was performed.

```text
R31_STAGE4_IMAGE_REVIEW_SYNTAX=PASS
R31_STAGE4_IMAGE_REVIEW_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING
R31_STAGE4_EXISTING_TAG=FOUND
R31_STAGE4_EXISTING_TAG_SOURCE=PASS_MATCHES_PREVIOUS_BUILD_COMMIT
R31_STAGE4_EXISTING_TAG_UID=PASS_10001_10001
R31_STAGE4_EXISTING_TAG_APP_COMMAND=PASS_GUNICORN
R31_STAGE4_EXISTING_TAG_ENV=PASS_NO_DBSTATUS_OR_STAGING_FLAGS
R31_STAGE4_EXISTING_TAG_IMAGE_ID=sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555
R31_STAGE4_EXISTING_TAG_BUILD_LOG=FOUND_PRIVATE_NOT_READ
R31_STAGE4_EXISTING_TAG=METADATA_MATCH_ONLY_PROVENANCE_REVIEW_PENDING
R31_STAGE4_EXISTING_TAG_REBUILD=NOT_PERFORMED
R31_STAGE4_APP_CUTOVER=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Exact meaning

The existing local image `sbi-r31-dbstatus-permanent:5668d2f652c5` references a valid immutable Docker image digest `sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555`. The image labels and build revision environment variable claim source commit `5668d2f652c5e7ecc143604c44814f7122a852bf`. Nonroot UID, app working directory, Gunicorn process and absence of database-status/staging activation keys were verified. The original public-login application remains running on its prior image. The private build-log file exists but was not opened, so no provenance acceptance is yet justified.

An image source label is self-reported; it is **not independent proof** of source-to-image reproducibility, presence of every approved UI feature, or safe deployment.

## One new private, read-only activity

Review only the previously found local build log through `r31_stage4_private_build_log_provenance_readonly.py` from a new pinned Git source commit. It runs as root on the **existing AWS Lightsail host**, verifies the existing original container remains running and the exact old/candidate image IDs still match, checks the log's owner root, mode 0600, regular-file type, hard-link count and a size cap, reads its bytes **in memory only**, and checks for recognized BuildKit or classic Docker build output containing both:

- An image-build digest that exactly matches the candidate image ID; and
- A successful tag action naming `sbi-r31-dbstatus-permanent:5668d2f652c5`.

It prints only finite PASS/NOT_CORROBORATED status fields and never the log content or private environment values. An absent/mismatched record yields `STOP_R31_STAGE4_LOG_REVIEW=BUILD_LOG_PROVENANCE_NOT_CORROBORATED`; do not delete or overwrite the image. If the log corroborates the candidate, this is local corroboration **not an independent cryptographic build attestation**. A pinned source build, parity checks with the live UI and a privately verified rollback procedure are still required before any permanent in-place cutover.

## No historical QA replay; no financial release

```text
R31_STAGE4_OLD_LOGIN=PASS_OPERATOR_REPORTED
R31_STAGE4_EXISTING_CANDIDATE_IMAGE_METADATA=PASS_OPERATOR_REPORTED
R31_STAGE4_PRIVATE_BUILD_LOG=FOUND_NOT_YET_PROVEN
R31_STAGE4_LOG_PROVENANCE_REVIEW=SOURCE_READY_NOT_RUN
R31_STAGE4_IMAGE_REBUILD=NOT_NEEDED_UNLESS_PROVENANCE_FAILS
R31_STAGE4_ORIGINAL_ROLLBACK_EVIDENCE=ROOT_ONLY_BACKUP_CREATED
R31_STAGE4_PERMANENT_INPLACE_CUTOVER=BLOCKED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_RUN
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

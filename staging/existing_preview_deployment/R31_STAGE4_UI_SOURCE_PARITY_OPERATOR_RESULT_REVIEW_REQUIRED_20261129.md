# R31 Stage 4 — AWS Candidate vs Original Source Change Review: Operator PARITY STOP

Date: 2026-11-29 IST. The operator ran the pinned, read-only source parity review and returned:

```text
R31_STAGE4_PARITY_SYNTAX=PASS
R31_STAGE4_PARITY_INSPECTOR_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_PARITY_EXISTING_AWS_LOGIN=PASS_UNCHANGED_RUNNING
R31_STAGE4_PARITY_OLD_IMAGE_SOURCE=VALID_40CHAR_GIT_SHA
R31_STAGE4_PARITY_CANDIDATE_IMAGE_SOURCE=PASS_MATCHED_BUILD_SHA
R31_STAGE4_PARITY_OLD_DOCKER_COPY_FILES=18
R31_STAGE4_PARITY_NEW_DOCKER_COPY_FILES=26
R31_STAGE4_PARITY_REMOVED_FILES=0
R31_STAGE4_PARITY_NEW_FILES=8
R31_STAGE4_PARITY_MODIFIED_FILES=9
R31_STAGE4_PARITY_CHANGED_UI_FILES=dashboard_source/dashboard_theme.css,dashboard_source/index.html,staging/aws_login_v150/tower_theme.css,staging/aws_login_v150/workspace_ui.html
R31_STAGE4_PARITY_U5J_PRIVATE_MULTISITE=OUTSIDE_AWS_LOGIN_RELEASE_SCOPE
R31_STAGE4_PARITY_SOURCE_ONLY=NOT_IMAGE_FILESYSTEM_ATTESTED
R31_STAGE4_PARITY_RELEASE_DECISION=BLOCKED_PENDING_SOURCE_CHANGE_REVIEW
R31_STAGE4_PARITY_ROLLBACK_EXECUTION=NOT_TESTED
R31_STAGE4_DOCKER_MUTATIONS=NONE
R31_STAGE4_PERMANENT_CUTOVER=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Significance

The R31 candidate has eight additional source files and zero removed Dockerfile COPY paths; however, **nine original packaged source files changed**, including four UI/template/style files. A superset of COPY file paths does NOT prove feature parity. The candidate must not be deployed until changed original source files have been reviewed against the source revision recorded in the *running original AWS login image*. The protected original rollback metadata backup remains available but is not an executable rollback.

### One safe source-identity extraction

The operator's parity script read and validated the old image's `org.opencontainers.image.revision` as a 40-hex Git commit, but deliberately did not print that SHA. Before performing an accurate GitHub source diff, the operator may use:

```bash
sudo docker image inspect sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5 \
  --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' \
  | grep -E '^[0-9a-f]{40}$'
```

This displays **only the public Git revision label**, never raw Docker inspect, Firebase env, private mount sources, database DSN, password or network coordinates. Use the returned revision for a GitHub source-to-source diff against build commit `5668d2f652c5e7ecc143604c44814f7122a852bf`, explicitly reviewing all nine modified original files and four changed UI files. No historical finance QA reruns.

### Distinct application guard

The U5J.27 private-multisite application and its approved Invoice & Credit Note top-level tab plus GST Report placement are **separate from this existing AWS login**, not bundled in the R31 candidate image. Do not silently overwrite U5J or claim its features are in R31.

## Unchanged locks

```text
R31_STAGE4_ORIGINAL_AWS_LOGIN=RUNNING_UNCHANGED_OPERATOR_REPORTED
R31_STAGE4_CANDIDATE_LOCAL_IMAGE_BUILD_LOG=CORROBORATED
R31_STAGE4_SOURCE_PARITY=BLOCKED_PENDING_NINE_CHANGED_FILE_REVIEW
R31_STAGE4_EXECUTABLE_ROLLBACK=NOT_TESTED
R31_STAGE4_PERMANENT_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

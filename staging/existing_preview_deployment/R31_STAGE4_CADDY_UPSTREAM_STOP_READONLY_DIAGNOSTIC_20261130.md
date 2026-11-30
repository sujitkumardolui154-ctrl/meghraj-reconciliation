# R31 Stage 4 — STOP: Exact Mounted Caddy Upstream Pattern Not Verified

Date: 2026-11-30 IST. Operator reported the following **real AWS read-only** output, after source syntax validation and unchanged original runtime/rollback backup checks:

```text
R31_CADDY_HANDOFF_SCRIPT_SYNTAX=PASS
R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_ROLLBACK_READINESS_ORIGINAL_NETWORKS=ONE_ALIAS_PRESENT
R31_ROLLBACK_READINESS_ORIGINAL_BINDS=TWO_ONE_READONLY
R31_ROLLBACK_READINESS_ORIGINAL_ENV_COUNT=11
R31_ROLLBACK_READINESS_ORIGINAL_TMPFS_COUNT=1
R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT
R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL
R31_ROLLBACK_READINESS_BACKUP_CONTENT=NOT_DISCLOSED
R31_ROLLBACK_READINESS_PRIOR_IMAGE=PASS_AVAILABLE_IMMUTABLE
R31_ROLLBACK_READINESS_ORIGINAL_MOUNT_SOURCES=PASS_PRESENT_NOT_READ
R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT
STOP_R31_CADDY_HANDOFF=CADDY_LOGIN_UPSTREAM_NOT_EXACTLY_ONE
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## What this does and does not establish

The original running SBI Firebase login, minimal status-only candidate image, host mounts and root-protected original runtime backup are intact. The read-only check reached the *mounted host Caddyfile* and did not find **exactly one** line matching the strict regular expression `^\\s*reverse_proxy\\s+sbi-login-workspace:8080\\s*$`. **It does not prove a broken site, wrong DNS, zero upstreams or a security incident**. The source Caddyfile in `staging/aws_login_v150/Caddyfile.workspace` contains exactly one matching line, but the mounted live file can differ. Historical repository variants `Caddyfile.control_tower_tab` and `Caddyfile.control_tower` refer to different, older login upstreams; it would be unsafe to assume which version is active.

## Next: one read-only private classification

Run the new `r31_caddy_live_mount_structure_diagnostic_readonly.py` in a pinned clean Git worktree on the AWS host. It:
- Reuses the already approved exact original login/image/backup checks;
- Reads the previously inspected **mounted** Caddyfile only, with bounded non-symlink file read, but prints **no Caddyfile content, upstream values, hostnames, domains, network names, mount sources or secrets**;
- Classifies the mounted file as exact known repository workspace/control-tower source or custom, and prints counts of expected direct login upstream, other proxy directives, variable/import syntax, recognized historical upstream and login matcher;
- Verifies Caddy container and original login share one private Docker bridge network, original alias remains uniquely assigned among running containers, and both reserved future rollback names remain unused;
- Never changes Docker/Caddy configuration, sends network traffic, queries PostgreSQL or invokes any financial operation.

The output separates a formatting-only strict pattern mismatch from a different active mounted route. A successful **diagnostic** does not mean that actual Caddy in-memory runtime config, its DNS cache, Firebase HTTPS login or cutover rollback has been verified.

**Do not change the Caddyfile, reload Caddy, stop/rename the original login, or release the new image** on the basis of this STOP. Review the classification first and prepare a focused follow-up for the exact observed syntax while retaining the original login/Caddy routing.

```text
R31_SQLITE_BACKUP_MEMORY_RESTORE=PASS_OPERATOR_REPORTED
R31_CADDY_HANDOFF_STRICT_UPSTREAM=STOP_PATTERN_MISMATCH
R31_CADDY_MOUNTED_CONFIG_CLASS=READONLY_DIAGNOSTIC_PENDING
R31_CADDY_LOADED_RUNTIME_CONFIG=NOT_VERIFIED
R31_CADDY_LIVE_DNS_REBIND=NOT_TESTED
R31_RETAINED_ORIGINAL_LIVE_ROLLBACK=NOT_TESTED
R31_MINIMAL_IMAGE=BUILT_NOT_LAUNCHED
R31_INPLACE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

# B12.8 — AWS Systems Manager remote command access setup (Lightsail)

**Scope:** prepare one-time, least-privilege Systems Manager access for `sbi-reconciliation-stage`, without changing its existing SSLIP/Caddy, Docker runtime, PostgreSQL, Firebase, financial Apply, or 34-task deployment state. **Live IAM changes, hybrid activation, agent registration, SSM SendCommand and Session Manager access are NOT executed.**

## 0. Live AWS API findings — 2026-11-30 IST

Read-only AWS plugin calls confirmed:
- AWS account `146415808408`, region `ap-south-1`.
- Lightsail `sbi-reconciliation-stage` is **running**, blueprint `ubuntu_24_04`, static public IP present.
- `ssm:DescribeInstanceInformation`: **0** managed nodes.
- `ssm:DescribeActivations`: **0** hybrid activations.
- IAM `ListRoles`: **4** IAM roles, **no role with a dedicated SSM hybrid trust**. The relevant role `SBI-Firebase-WIF-Stage` does not trust `ssm.amazonaws.com`; do not repurpose it.
- AWS STS returned `arn:aws:iam::146415808408:root` as the connector caller. **Do not use this root identity as the future remote command operator.** Set up a separate permission-scoped role/operator and use that identity for remote commands. Root identity presence is a security blocker for enabling arbitrary command execution through the connector.

These checks establish AWS **control-plane access** only. There is no shell session, no managed node registration, no agent status inspection, and no proof of SendCommand access.

## 1. Why a hybrid activation

Lightsail is **not** an EC2 managed instance in SSM. Follow AWS's **Hybrid and Multicloud managed node** method: create an SSM service role trusted by `ssm.amazonaws.com`, one activation, and register the Linux node using SSM Agent. The node receives a managed-instance ID beginning `mi-` and can then be addressed by read-only SSM Describe* operations. See:
- https://docs.aws.amazon.com/systems-manager/latest/userguide/hybrid-activation-managed-nodes.html
- https://docs.aws.amazon.com/systems-manager/latest/userguide/hybrid-multicloud-service-role.html
- https://docs.aws.amazon.com/systems-manager/latest/userguide/hybrid-multicloud-ssm-agent-install-linux.html
- https://docs.aws.amazon.com/systems-manager/latest/userguide/ssm-agent-restrict-root-level-commands.html

**Billing:** AWS documents that, effective September 30, 2026, Session Manager and Run Command on hybrid managed nodes use pay-as-you-go pricing. Obtain cost approval before enabling this service.

## 2. First operator action — READ-ONLY agent preflight

Run `b12_8_ssm_agent_readonly_preflight.sh` on existing Lightsail browser terminal, using a reviewed immutable GitHub commit. This checks:
- host OS/architecture (Ubuntu 24.04 expected);
- SSM Agent Snap/DEB installation status and systemctl `is-active` only;
- possible registration-file presence (existence only; **no contents**);
- DNS resolution for `ssm.ap-south-1.amazonaws.com` and `ssmmessages.ap-south-1.amazonaws.com` (DNS is **not** proof of outbound HTTPS);
- whether noninteractive sudo is available.

No install, agent restart, credential inspection, network opening, IAM modification, Docker or database access occurs.

**Gate B12.8.1:** host/agent inventory review. Check for existing agent configuration *before* starting any new installation or registration. If registration appears present but AWS lists 0 managed nodes, diagnose safely—do not force re-registration.

## 3. IAM service role — change approval REQUIRED

A named AWS administrator may create a dedicated `SBI-B128-SSM-HybridAgent` **service role** with:
- Trust relationship for AWS principal `ssm.amazonaws.com` only.
- AWS managed policy `AmazonSSMManagedInstanceCore`, scoped to managed-node agent operation. Do not attach `AdministratorAccess`, financial DB policies, unrelated S3 bucket permissions, or broad role assumption to this service role.
- Do not modify the current Firebase WIF role or existing database/report roles.

The service role lets the managed node communicate with Systems Manager; it is **not** the operator's command-execution IAM role.

**Gate B12.8.2:** security owner reviews the new role's trust and attached policies before activation. The connected AWS root identity must be replaced by narrowly scoped credentials for SendCommand/StartSession actions.

## 4. Hybrid activation — change approval REQUIRED

With the approved service role in place, create exactly one **Hybrid Activation** in `ap-south-1`:
- Instance limit: **1**.
- Default instance name: `sbi-reconciliation-stage`.
- Short expiration: typically **24 hours**.
- IAM service role: `SBI-B128-SSM-HybridAgent`.
- Record activation ID and code in an **approved private local secret store**, never in ChatGPT, GitHub, screenshots or command history.
- Do not publish activation code, session tokens, private SSH keys or AWS access keys.

The activation code is a sensitive temporary registration credential. No activation has been created in this milestone by ChatGPT.

**Gate B12.8.3:** activation exists with correct region, expiry, registration limit and service role; preserve it securely.

## 5. Agent registration — change approval REQUIRED

For Ubuntu 24.04 use the official AWS hybrid-node `ssm-setup-cli` registration process (or documented Snap registration if an existing compatible Snap agent is already installed). **Do not blindly reinstall or restart an active agent**. Check exact architecture, existing registration state and authorized outbound HTTPS first.

Use activation credentials only locally and privately. Before enabling remote execution, independently verify that the registered `mi-` node maps to this Lightsail server (hostname, tags and identity) and that `PingStatus=Online` using read-only `ssm:DescribeInstanceInformation`.

**Gate B12.8.4:** managed node online, exact identity bound, approved registration, stable agent, no impact to application.

## 6. Remote command IAM policy — separate security gate

SSM Agent typically executes Linux commands as **root**. Any identity that can use generic `ssm:SendCommand` with `AWS-RunShellScript` potentially gains root access. Therefore:
- Create a **separate, restricted operator IAM role** for SSM remote commands. Do not use root credentials.
- Restrict `ssm:SendCommand` to the **single approved `mi-` managed node** and a reviewed **custom SSM Command document** with fixed safe QA checks, not arbitrary shell scripts. Scope `GetCommandInvocation`, `ListCommandInvocations` and read-only inspection accordingly.
- Deny or omit `ssm:StartSession` initially. Do not give broad access to `AWS-RunShellScript`, all managed nodes, IAM mutations, SQL migrations, Docker deploys, or financial Apply.
- Consider approved command output logging into a **private** account-owned CloudWatch log group/S3 store, with sanitation; source GitHub repository is **PUBLIC**.
- Require CloudTrail audit, change owner, rollback and per-command approval.
- Verify that the AWS plugin can use this restricted principal, rather than the presently reported **root** caller. The existence of AWS API connectivity alone is **not** permission to send commands.

**Gate B12.8.5:** IAM, document, node tag identity, audit, and connector permission boundary approved.

## 7. First test via connector — AFTER approvals

First SSM command should be a harmless fixed informational check (such as `hostname` and read-only agent metadata), **not** deployment, financial execution or a shell with arbitrary arguments. Using AWS plugin's SSM `SendCommand` and `GetCommandInvocation` may then allow ChatGPT to obtain sanitized output directly once an online `mi-` managed node and appropriate IAM are available. There is currently no connected SSH/shell tool.

**Gate B12.8.6:** command invocation accepted, correct target ID, output returned without secrets, verified IAM/operator identity and no AWS application changes.

## 8. Reconciliation project interaction

B12.8 is an auxiliary *access capability* project, not approval for B12.6 production, Stage R31 engine financial logic, invoice finalization, DB migrations or security bypass. Do not change the 34 existing task statuses solely because B12.8 documentation or its read-only preflight is completed.

**Continued restrictions:** `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`, no financial writes, no public DB ports, no Caddy changes, and no unapproved automation.

## Result acceptance checklist

- [x] AWS control-plane read-only identity verified
- [x] Lightsail Ubuntu 24.04 instance discovered
- [x] Existing SSM managed nodes and activation inventory verified as zero
- [x] Dedicated SSM hybrid role absent identified
- [x] Root caller security issue detected and recorded
- [ ] Local SSM Agent read-only preflight on Lightsail
- [ ] Security-approved least-privilege hybrid service role
- [ ] Owner-approved one-node activation and private credential handling
- [ ] Agent registration on Lightsail; managed node `mi-` online
- [ ] Separate limited SSM command operator, approved document and audit controls
- [ ] Safe read-only SSM command through AWS plugin, output/identity independently verified

**Last GitHub update is preparation only; no role/activation/agent or managed node was modified.**

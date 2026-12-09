# Agent permission matrix (template)

Agree this with the user **before** provisioning. Recommended default: the first
row only. Record the confirmed version in the repository's documentation.

| Environment | Resource scope | Operations | Role / permission | Reason | Approved by / date |
| --- | --- | --- | --- | --- | --- |
| dev, PR previews | `<resource group / namespace>` | read (no secrets, no exec) | `<Reader>` + `<cluster user>` + `<namespace view>` | debugging without changing shared infra | |
| dev (optional) | `<scope>` | write | `<role>` | agent may fix dev | |
| staging / other (optional) | `<scope>` | read | `<role>` | compare behavior | |
| production | `<scope>` | **writes: strongly discouraged** | `<role>` | exact scope and actions must be confirmed explicitly | |

Notes to review with the user:

- "Read" can expose data: Key Vault secrets, database contents, logs, `pod exec`,
  workload identities. Exclude them unless explicitly consented.
- Avoid subscription-wide roles, cluster-admin, role-assignment rights and
  anything that lets the agent widen its own access.

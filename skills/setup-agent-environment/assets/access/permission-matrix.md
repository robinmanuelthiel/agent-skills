# Agent permission matrix (template)

Agree this with the user **before** provisioning, and record the confirmed version in
the repository's documentation. The matrix is cloud agnostic; each cloud section below
(or registry) shows how its rows translate into concrete scopes and roles.

## Matrix

| Environment | Resource scope | Operations | Permission | Reason | Approved by / date |
| --- | --- | --- | --- | --- | --- |
| dev, PR previews | `<scope>` | read (no secrets, no exec) | `<role>` | debugging without changing shared infrastructure (**recommended default, only this row**) | |
| dev (optional) | `<scope>` | write | `<role>` | agent may fix dev | |
| staging / other (optional) | `<scope>` | read | `<role>` | compare behavior | |
| production | `<scope>` | **writes strongly discouraged** | `<role>` | exact scope and actions confirmed explicitly | |

Review with the user:

- "Read" can expose data: secret stores, database contents, logs, `pod exec`, workload
  identities. Exclude them unless explicitly consented.
- Avoid account- or subscription-wide roles, cluster-admin, role-assignment rights and
  anything that lets the agent widen its own access.

## Azure

| Matrix row | Resource scope | Typical permission |
| --- | --- | --- |
| dev, PR previews: read | Resource group of the dev environment | `Reader` |
| AKS, read | Cluster, plus namespace | `Azure Kubernetes Service Cluster User Role` on the cluster; `Azure Kubernetes Service RBAC Reader` on the namespace (Azure RBAC clusters) or a Kubernetes `view` RoleBinding (Kubernetes RBAC) |
| dev: write | Specific resources or namespace | The narrowest built-in role that covers the agreed operations (for example `Azure Kubernetes Service RBAC Writer` on the dev namespace); not `Contributor` on the resource group |
| Logs (sensitive read, opt-in) | Log Analytics workspace | `Log Analytics Reader` |
| Secret values (sensitive read, opt-in) | Single Key Vault | `Key Vault Secrets User` |
| Container images: read | Azure Container Registry | `AcrPull` |

Rows map to `role_assignments` in `assets/access/terraform/azure-agent-identity/`.
Avoid `Owner`, `Contributor`, `User Access Administrator` and subscription scope.

## JFrog Artifactory

| Matrix row | Resource scope | Typical permission |
| --- | --- | --- |
| Private packages: read | The local, remote and virtual repositories restores use | A dedicated group with **Read** (and Annotate only if needed) on those repositories, targeted by the OIDC identity mapping |
| Publish packages (opt-in, discouraged) | Single dev repository | Deploy/Cache on that repository only; never Delete or Manage |

Rows map to `read_group` in `assets/access/terraform/jfrog-agent-oidc/`.

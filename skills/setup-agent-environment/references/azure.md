# Azure and Kubernetes

Only configure Azure when the repository and user need it. Confirm tenant,
subscription, exact dev/preview resource boundaries and the requested operations; do
not infer them from naming conventions. Follow the repository's IaC, or use Terraform
(`assets/access/terraform/azure-agent-identity/`) if it has no convention. Use a
separate provisioning principal and inspect a plan before applying.

## Identity

Create a dedicated identity for the agent; never reuse a developer, CI or deployment
identity. The Terraform template supports two modes:

| `auth_mode` | Use when | How the agent signs in |
| --- | --- | --- |
| `managed_identity` | Self-hosted Azure VM | Identity attached to the VM; `az login --identity --client-id <id>`; no secret |
| `client_secret` | Hosted environment without federation (for example the cloud sandbox) | Service principal with an expiring secret stored as a platform secret; `az login --service-principal` |

The secret mode needs explicit user consent (see [access.md](access.md)); keep the
rotation period short and document the owner. Store the secret by piping
`terraform output -raw client_secret` into the platform's secret script; never print
it or put it in a tfvars file, logs or source.

## Permissions

Grant the smallest scopes and actions that cover the agreed permission matrix.
Read-only on dev/preview is the recommendation, not an automatic subscription-wide
Reader assignment. Management-plane Reader does not include data, Key Vault secrets,
database contents, registry artifacts or Kubernetes objects; identify those separately
and obtain explicit consent for sensitive reads. Avoid credentials, role-assignment
management and identity impersonation. Warn strongly and get explicit confirmation
before any production write grant.

## AKS

| Cluster mode | Grant |
| --- | --- |
| Azure RBAC for Kubernetes | `Azure Kubernetes Service Cluster User Role` on the cluster plus an Azure RBAC reader role scoped to the namespace |
| Kubernetes RBAC with Entra ID | Cluster User Role plus a Role/RoleBinding for the identity's object ID in the namespace |
| Local accounts only | Do not use admin credentials; report the prerequisite (enable Entra integration) |

Inspect with `az aks show --query aadProfile`. Connect with a non-admin kubeconfig:
`az aks get-credentials`, then `kubelogin convert-kubeconfig -l azurecli` (or `-l msi`
on a VM with managed identity). Account for private clusters and network rules; a
hosted environment cannot reach a private API server, which is a reason to self-host.

Built-in edit/write roles, pod exec, workloads and service accounts may permit reading
secrets or escalating privileges indirectly; namespace scope alone is not a complete
isolation boundary. For dynamically created preview namespaces, let trusted deployment
automation add and remove narrowly scoped grants; never give the agent namespace
creation or role-management rights. Preserve production and shared namespaces.

Read [verification.md](verification.md) before claiming success.

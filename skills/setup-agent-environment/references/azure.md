# Azure and Kubernetes

Only configure Azure when the repository and user need it. Confirm tenant,
subscription, exact dev/preview resource boundaries and the requested operations;
do not infer them from naming conventions. Follow the repository's IaC, or use
Terraform if it has no established convention. Use a separate provisioning
principal and inspect a plan before applying.

Prefer a dedicated user-assigned managed identity with GitHub OIDC federation,
or a dedicated application/service principal where it fits the existing design.
Bind issuer, audience and subject to verified agent-session claims; see
[GitHub federation guidance](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure)
and the [Azure Login documentation](https://github.com/Azure/login). Never
assume an environment subject works just because an ordinary workflow does.
If safe federation or refresh cannot be verified, report the blocker rather than
silently switching to a long-lived secret.

Grant the smallest scopes and actions that cover the agreed permission matrix.
Dev/preview read-only is the recommendation, not an automatic subscription-wide
Reader assignment. Azure management-plane Reader does not imply access to data,
Key Vault secrets, database contents, registry artifacts, or Kubernetes objects.
Identify those separately and obtain explicit consent for sensitive reads.
Avoid credentials, role-assignment management and identity impersonation.
Warn strongly and get explicit confirmation before any production write grant.

For AKS, inspect whether the cluster uses Azure RBAC or Kubernetes RBAC and
configure the matching authorization model. Grant non-admin cluster-user access
to retrieve credentials where appropriate, plus only the approved namespace and
resource permissions. Verify role semantics and effective access, not just
role names. Built-in edit/write capabilities, pod exec, workloads and service
accounts may permit reading secrets or escalating privileges indirectly.
Namespace scope alone is not a complete isolation boundary.

For dynamically created preview namespaces, use trusted deployment lifecycle
automation to add and remove narrowly scoped grants; never give the agent
namespace creation or role-management rights to bootstrap itself. Do not assume
a native Kubernetes RoleBinding works with Azure RBAC on every cluster. Verify
the principal and actual effective authorizer. Preserve production and shared
namespaces.

Install `az`, `kubectl` and `kubelogin` only when needed, using compatible
versions; connect with non-admin kubeconfig. Account for private AKS networking
and firewall rules. Verify that `az` and `kubectl` continue working from the
agent after setup, including token refresh; do not print tokens or cache
credentials. Read [verification](verification.md) before claiming success.

## Choosing the AKS authorization model

| Cluster mode | Grant |
| --- | --- |
| Azure RBAC for Kubernetes | `Azure Kubernetes Service Cluster User Role` on the cluster (to fetch credentials) plus an Azure RBAC reader role scoped to the namespace |
| Kubernetes RBAC with Entra ID | Cluster User Role plus a Role/RoleBinding for the identity's object ID in the namespace |
| Local accounts only | Do not use admin credentials; report the prerequisite (enable Entra integration) |

Inspect with `az aks show --query aadProfile`. Templates for the identity and role
grants: `assets/access/terraform/azure-agent-identity/`.

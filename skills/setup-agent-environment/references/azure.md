# Azure and Kubernetes

Only configure Azure when the repository and user need it. Confirm tenant,
subscription, exact dev/preview resource boundaries and the requested operations; do
not infer them from naming conventions. Follow the repository's IaC, or use Terraform
(`assets/access/terraform/azure-agent-identity/`) if it has no convention. Use a
separate provisioning principal and inspect a plan before applying.

## Identity

Create a dedicated **user-assigned managed identity** for the agent with federated
credentials bound to the GitHub repository. It also serves private registries such as
Azure Artifacts and ACR (template:
`assets/access/terraform/azure-agent-identity/`). Never reuse a developer, CI or
deployment identity and never create client secrets for it.

- Issuer, audience and subject come from the agent's real token claims; the template
  requires explicit subjects starting with `repo:OWNER/NAME:` and rejects wildcards.
- The agent signs in with the federated token (for example
  `az login --service-principal --username <client-id> --tenant <tenant-id> --federated-token <token>`);
  document how it obtains the token in the agent instructions, never the token itself.
- Verify sign-in and token refresh inside an agent session before claiming success.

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
`az aks get-credentials`, then `kubelogin convert-kubeconfig -l azurecli`. Account for private clusters and network rules; a
hosted environment cannot reach a private API server, which is a reason to self-host.

Built-in edit/write roles, pod exec, workloads and service accounts may permit reading
secrets or escalating privileges indirectly; namespace scope alone is not a complete
isolation boundary. For dynamically created preview namespaces, let trusted deployment
automation add and remove narrowly scoped grants; never give the agent namespace
creation or role-management rights. Preserve production and shared namespaces.

## Azure Artifacts feeds

Feed access is an **Azure DevOps permission**, not Azure RBAC; a role assignment does
not grant it. Use the same federated identity, no PATs:

1. Add the identity to the Azure DevOps organization and grant a feed role
   (`assets/access/terraform/azure-agent-identity/azure-artifacts.tf`): **Feed Reader**
   when every needed package is already in the feed, **Feed and Upstream Reader**
   (`collaborator`) when restores pull new versions through upstream sources. Never
   Contributor or Owner by default. Check project vs organization scope of the feed.
2. In the session, after the federated sign-in, get a short-lived Azure DevOps token:
   `az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798 --query accessToken -o tsv`
   (the Azure DevOps application ID). It lasts about an hour; long sessions refresh it
   by running the command again.
3. Hand the token to the package manager without writing it into committed files:

   | Package manager | Mechanism |
   | --- | --- |
   | npm, pnpm, Yarn (npm protocol) | User-level `~/.npmrc` entry `//pkgs.dev.azure.com/ORG/[PROJECT/]_packaging/FEED/npm/registry/:_authToken=${TOKEN}` for the feed URL in the repository's `.npmrc` |
   | NuGet / dotnet | `VSS_NUGET_EXTERNAL_FEED_ENDPOINTS` with the feed URL and the token as password, read by the Azure Artifacts Credential Provider (install it) |
   | pip, uv | Index URL from the environment (for example `PIP_INDEX_URL`) with the token, never in `pip.conf` in the repository; or `artifacts-keyring` |
   | Maven, Gradle | User-level `settings.xml` / `gradle.properties` server credentials with the token |

   Write these steps into the agent instructions (the platform module says where).
   Verify the exact syntax against the current Azure Artifacts documentation for the
   package manager.
4. Network: allow `pkgs.dev.azure.com` (and `*.pkgs.visualstudio.com` for legacy
   URLs), `login.microsoftonline.com`, and the package download hosts the feed
   redirects to (for example `*.vsblob.visualstudio.com`); refine from blocked-host
   warnings.
5. Verify: a clean restore succeeds in a real session; publishing to the feed is
   denied.

Read [verification.md](verification.md) before claiming success.

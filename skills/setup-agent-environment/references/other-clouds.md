# AWS, GCP and other clouds

No template yet. Apply the model from [access.md](access.md) and [azure.md](azure.md):
a dedicated identity for the agent trusted through **federated credentials** bound to
the repository, a separate provisioner, and the permission matrix from
`assets/access/permission-matrix.md`. No access keys or service account keys.

| Cloud | Federated identity |
| --- | --- |
| AWS | IAM role trusted via an OIDC identity provider, trust policy pinned to the verified `sub` and `aud` of the agent's tokens |
| GCP | Workload Identity Federation pool and provider with an attribute condition on the repository, impersonating a dedicated service account |

Grant read-only roles scoped to named resources. Verify effective permissions and
denied operations as in [verification.md](verification.md). Check the provider's
current documentation before provisioning.

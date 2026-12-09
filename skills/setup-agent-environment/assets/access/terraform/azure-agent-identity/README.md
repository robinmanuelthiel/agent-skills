# azure-agent-identity (template)

A dedicated user-assigned managed identity for the cloud agent, trusted through
federated credentials bound to the GitHub repository. No secrets are created.

Copy into the repository's infrastructure folder (or adapt to its IaC convention) and
fill `terraform.tfvars` from the confirmed permission matrix and the **verified** OIDC
subject of the agent's tokens. Review `terraform plan` before `apply`, using a
provisioning principal that is **not** the agent identity. Then provide `client_id`,
the tenant ID and the subscription ID to the agent through the platform module.

Revoke with `terraform destroy`.

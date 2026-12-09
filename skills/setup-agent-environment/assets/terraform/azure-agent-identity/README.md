# azure-agent-identity (template)

Copy into the repository's infrastructure folder (or adapt to its IaC convention)
and fill `terraform.tfvars` from the confirmed permission matrix. Run `terraform plan`
and review scope before `apply`, using a provisioning principal that is **not** the
agent identity. Afterwards store `client_id` (plus tenant and subscription IDs) as
Agents **variables**; none of them are secrets. Revoke with `terraform destroy`.

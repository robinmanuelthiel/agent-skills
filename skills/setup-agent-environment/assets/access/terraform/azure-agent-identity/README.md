# azure-agent-identity (template)

Copy into the repository's infrastructure folder (or adapt to its IaC convention) and
fill `terraform.tfvars` from the confirmed permission matrix. Review `terraform plan`
before `apply`, using a provisioning principal that is **not** the agent identity.

- `auth_mode = "managed_identity"`: attach `managed_identity_id` to the self-hosted
  agent VM. No secret exists.
- `auth_mode = "client_secret"`: store the secret without printing it, for example
  `terraform output -raw client_secret | ../../../platforms/github/set-agents-config.sh OWNER/REPO AZURE_CLIENT_SECRET`
  (plus `AZURE_CLIENT_ID` and `AZURE_TENANT_ID`). Re-apply before `secret_rotation_days`
  passes to rotate, then update the stored secret (`FORCE=1`). Terraform state contains
  the secret: use an encrypted, access-controlled backend.

Revoke with `terraform destroy`.

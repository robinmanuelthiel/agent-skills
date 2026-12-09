# AWS, GCP and other clouds

No template yet; apply the same model as [azure.md](azure.md): a dedicated identity
for the agent, GitHub OIDC federation instead of stored keys, a separate provisioner,
and the permission matrix from `assets/access/permission-matrix.md`.

- **AWS:** IAM role trusted via the GitHub OIDC provider, trust policy pinned to the verified `sub` and `aud`; attach read-only policies scoped to named resources; use `aws-actions/configure-aws-credentials`.
- **GCP:** Workload Identity Federation pool/provider with an attribute condition on the repository, a dedicated service account with narrowly scoped viewer roles; use `google-github-actions/auth`.

Verify subject/claims, effective permissions and denied operations as in [verification.md](verification.md). If unsure of current provider behavior, check the provider's documentation first.

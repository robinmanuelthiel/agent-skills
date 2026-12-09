# Access: permission model, identities and registries

Optional module, independent of the agent platform. Run it only when discovery shows
the agent needs cloud, cluster or private-registry access. A toolchain-only setup
skips it and gets no identity.

## Ask the user to choose

Use structured multiple-choice questions where the client supports them (one batch,
only for decisions discovery left open). Recommendation first, always an "Other",
context from discovery in the question text.

| Question | Options (recommended first) |
| --- | --- |
| Access to dev and PR previews | Read-only; read + write on dev; none |
| Access to other environments | None; read on staging; read on other named environments |
| Production | No access; read; **write** (strong warning, then confirm exact scope) |
| Sensitive reads (multi-select) | None; logs; secret values; pod exec |
| Provisioning | Terraform in this repo (if no convention); existing IaC convention; manual instructions only |

## Authentication

Use **federated credentials**: a dedicated workload identity in the cloud that trusts the agent's OIDC tokens for this repository. When the
repository is on GitHub, bind the federated credential to the GitHub repository.
No client secrets, keys or long-lived tokens for cloud access.

- Bind issuer, audience and subject to the **verified** claims of the agent's tokens
  (the platform module says how to read them in a real session without printing the
  token); never use wildcards or trust
  forks and arbitrary pull requests.
- If the platform cannot provide a token that binds trust safely, stop and report the
  blocker; do not switch to a stored secret.

## Then

1. Fill `assets/access/permission-matrix.md` from the answers, show it, and get a final
   confirmation before provisioning. If an answer widens access beyond the
   recommendation, first explain the consequences (transitive privileges, blast radius).
2. Provision per [azure.md](azure.md) (template: `assets/access/terraform/azure-agent-identity/`)
   (the only cloud with a template so far); private packages per [registries.md](registries.md)
   (JFrog template: `assets/access/terraform/jfrog-agent-oidc/`).
   Use a separate provisioning principal; never give the agent the identity that
   provisions its own privileges.
3. Hand the identifiers the agent needs to sign in to the platform module (its
   configuration mechanism, network allowlist and instructions).
4. Verify per [verification.md](verification.md).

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
| Authentication | Offer only what the chosen environment supports, see below |
| Provisioning | Terraform in this repo (if no convention); existing IaC convention; manual instructions only |

## Authentication by environment

Prefer passwordless. Whether that is possible depends on where the agent runs; the
platform module states what its environments support.

| Environment | Recommended | Fallback |
| --- | --- | --- |
| Hosted environment with no federated sign-in (for example the Copilot cloud sandbox) | No cloud access, if the task allows it | Dedicated principal with a short-lived, read-only secret stored as a platform secret; explicit user consent |
| Self-hosted VM in the same cloud | Host identity attached to the VM (Azure managed identity, AWS instance role, GCP service account) | none needed |
| Self-hosted host without a cloud identity (for example a codespace) | Treat like the hosted case | |

For a secret-based principal: expiry of 90 days or less, a named owner, documented
rotation, read-only scope, and the reminder that the agent and everything it runs can
read the secret. Never reuse a developer or deployment credential.

## Then

1. Fill `assets/access/permission-matrix.md` from the answers, show it, and get a final
   confirmation before provisioning. If an answer widens access beyond the
   recommendation, first explain the consequences (transitive privileges, blast radius).
2. Provision per [azure.md](azure.md) (template: `assets/access/terraform/azure-agent-identity/`)
   or [other-clouds.md](other-clouds.md); private packages per [registries.md](registries.md).
   Use a separate provisioning principal; never give the agent the identity that
   provisions its own privileges.
3. Hand the identifiers and any secret to the platform module (its secrets mechanism,
   network allowlist and instructions).
4. Verify per [verification.md](verification.md).

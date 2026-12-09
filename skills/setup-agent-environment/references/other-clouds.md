# AWS, GCP and other clouds

No template yet. Apply the model from [access.md](access.md) and [azure.md](azure.md):
a dedicated identity for the agent, a separate provisioner, and the permission matrix
from `assets/access/permission-matrix.md`.

| Cloud | Self-hosted VM (passwordless) | Hosted without federation (secret fallback) |
| --- | --- | --- |
| AWS | Instance profile role on the agent's EC2 host | Dedicated IAM user or role with read-only policies on named resources; short-lived access keys, rotation, owner |
| GCP | Dedicated service account attached to the VM | Service account key only if unavoidable; prefer no access |

Grant read-only roles scoped to named resources. Verify effective permissions and
denied operations as in [verification.md](verification.md). Check the provider's
current documentation before provisioning.

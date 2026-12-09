# Private package and image registries

Discover the actual package manager, lockfile, feeds, registry hosts and CI restore
behavior. Keep credentials scoped to the required registry host and repository; do not
send them to a public fallback registry or put them in committed configuration.

- **Credential:** prefer the agent's federated identity where the registry supports it;
  the cloud module describes the steps (for Azure Artifacts and ACR: [azure.md](azure.md)). Otherwise use a
  dedicated, read-only token with expiry, rotation and an owner, stored as a platform
  secret. Do not reuse a developer or deployment token. No publish, push,
  delete or admin rights by default.
- **Network:** add the registry host to the platform's allowlist.
- **Usage:** tell the agent how to authenticate in the repository's agent instructions
  using the credential provider or a temporary user-level configuration that reads the
  secret from the environment; never write the token into committed files.
- **Install hooks:** treat npm lifecycle scripts and other install hooks as untrusted
  code that can read the environment, including secrets.

Test a real authenticated restore/pull in an agent session, then check that publishing
or push is denied when read-only was requested. Distinguish authentication failures
from network or package-resolution failures without printing credential values.

## Cloud agent environment

The GitHub Copilot cloud agent runs in **GitHub Actions mode** and is prepared by
[`.github/workflows/copilot-setup-steps.yml`](.github/workflows/copilot-setup-steps.yml)
(it takes effect once merged to the default branch).

- **Tools:** `<runtime/SDK, az, kubectl, ...>`
- **Identity:** `<dedicated federated identity name>`, scope `<resources>`, access `<read-only / matrix link>`. No long-lived secrets.
- **Configuration:** repository **Settings → Agents → Secrets and variables** (names: `<list names only>`).
- **Runner:** `<GitHub-hosted | self-hosted group/labels>`
- **Setup logs:** Actions run of the agent session → `copilot-setup-steps` job.
- **Owner / revocation:** `<team>`; remove the identity's role assignments and federated credential (`terraform destroy` in `<path>`) to revoke.

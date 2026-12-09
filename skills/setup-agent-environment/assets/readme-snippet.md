## Cloud agent environment

The GitHub Copilot cloud agent runs in `<the cloud sandbox | the self-hosted custom environment HOST-NAME>`.

- **Setup instructions for the agent:** `<AGENTS.md | .github/copilot-instructions.md>` (toolchain, restore, verification commands)
- **Identity:** `<dedicated identity name>`, scope `<resources>`, access `<read-only / link to permission matrix>`, sign-in via federated credentials bound to `<OWNER/REPO>` (no secrets)
- **Agents secrets:** identifiers only, in repository **Settings → Secrets and variables → Agents** (names: `<list names only>`)
- **Internet access:** firewall on; added hosts `<list>`
- **MCP servers:** `<servers and allowed tools>`
- **Owner / revocation:** `<team>`; remove the identity, its federated credentials and role assignments (`terraform destroy` in `<path>`), deregister the host if self-hosted.

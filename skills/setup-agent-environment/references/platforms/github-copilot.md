# GitHub Copilot cloud agent

Scope: the cloud agent's **cloud sandbox** (GitHub-hosted) and, when self-hosting is
wanted, a **custom environment** (a host you run). Sessions that run in GitHub Actions
are out of scope: do not create or edit `copilot-setup-steps.yml`. If one exists,
leave it and note that it does not affect cloud sandbox sessions.

## Volatile facts (recheck before relying on them)

Recorded December 2026 from GitHub Docs ("About cloud sandboxes", "Create a custom
environment", "Configure secrets and variables", "Customize the firewall",
"Configure MCP servers"). Platform behavior changes; verify before acting.

- The cloud sandbox has **no documented setup file, image or setup script**. Tools are
  installed by the agent at runtime; the repository steers this through its
  instructions and the firewall allowlist.
- In the cloud sandbox only Agents **secrets** are available, not Agents variables.
- Cloud access uses federated credentials bound to the repository. GitHub's cloud
  sandbox pages do not document **how the agent obtains an OIDC token, nor its issuer
  and subject**. This is the first thing to establish in a real session; until it
  is, federated cloud and registry access is unverified, and the skill reports it as
  a blocker rather than falling back to stored secrets.
- Cloud sandboxes are governed by the **Copilot in the cloud** policy (org or
  enterprise); they are billed for compute, memory and snapshot storage.
- Custom environments are installed with the prerelease Copilot CLI and need a
  Copilot license plus access to custom environments. Secrets, firewall and MCP
  behavior in custom environments are not documented.
- The session environment is chosen when a session starts and cannot be changed later.

## Questions for this platform

Ask only what discovery cannot answer. Recommendation first, always allow "Other".

| Question | Options (recommended first) |
| --- | --- |
| Where should the agent run? | Cloud sandbox (GitHub-hosted); self-hosted custom environment on a dedicated Linux machine |
| Settings scope | Repository; organization |
| How to set Agents secrets (only if access or MCP needs secrets) | Terraform, with the identity; script `set-agents-config.sh`; manually in the settings |
| Internet access | Firewall on with the recommended allowlist plus required hosts; custom rules only; firewall off (strongly discouraged) |
| MCP servers | Recommended set from discovery (multi-select); defaults only; custom |

Recommend the cloud sandbox unless discovery shows a need it cannot meet: private
network access or tools that cannot be installed at runtime.

## Cloud sandbox

What a repository can configure:

1. **Instructions** so the agent prepares itself (see "Realizing the toolchain").
2. **Agents secrets** (see below), only for access the user agreed in the access module.
3. **Firewall allowlist** for every host the toolchain, private registries and agreed
   cloud endpoints need.
4. **MCP servers** (see below).

### Realizing the toolchain

Start from the parity table ([toolchain.md](../toolchain.md)). In the cloud sandbox
nothing is preinstalled by the repository, so each session prepares itself from the
agent instructions:

- Add an "Agent environment setup" section to the repository's agent instructions
  (`AGENTS.md` or `.github/copilot-instructions.md`, whichever the repository uses;
  create `AGENTS.md` if neither exists). Keep it short and runnable, in order:
  check what is present, install missing tools pinned to the repository's versions,
  authenticate (registries, cloud) from environment variables, restore, then the
  smallest build/test/lint commands that prove the setup.
- Example lines (adapt to the parity table):

  ```sh
  node --version                                   # expect the .nvmrc version
  corepack enable && corepack install              # pnpm/Yarn from packageManager
  curl -fsSL https://dot.net/v1/dotnet-install.sh | bash -s -- --jsonfile global.json
  pnpm install --frozen-lockfile
  pnpm test
  ```

- Add every download host the setup uses (SDK installers, registries) to the
  allowlist when the recommended allowlist does not cover it.
- Reference secrets by environment variable name only (for example `$AZURE_CLIENT_ID`).
- Each session repeats the setup; keep it fast and idempotent, and prefer tools the
  sandbox already has at the right version.

### Environment variables

Only Agents **secrets** reach the cloud sandbox; Agents variables do not. Therefore:

- Non-sensitive defaults needed for build and test: committed test config or
  `.env.example` defaults, or `export` lines in the agent instructions.
- Identifiers for federated sign-in (client, tenant, subscription ID): Agents secrets.
- Credentials without a federated option (for example a read-only registry token):
  Agents secrets, only with the user's consent.
- Values only MCP servers need: Agents secrets named `COPILOT_MCP_*`.

Personal dotfiles (a `.copilot` directory in the user's dotfiles repository) are a
per-user feature; mention them, do not configure them for the repository.

## Self-hosted custom environment

Only when the user chose it. The user owns the host, its tools, updates and lifecycle.

On a dedicated Linux machine, install the Copilot CLI, sign in and register the host:

```sh
npm install -g @github/copilot@prerelease   # or: brew install copilot-cli@prerelease
copilot login
copilot --environment-host "HOST-NAME"
```

Provision the parity table ([toolchain.md](../toolchain.md)) on the host with the
repository's IaC or configuration management, so sessions start with the toolchain
installed; keep the agent instructions as the documented fallback. Use a
host dedicated to the agent: no other workloads, no personal or deployment
credentials, patched, with egress restricted by your own network controls (the
Copilot firewall is not documented for custom environments). Cloud access uses the
same federated identity as the cloud sandbox; see [azure.md](../azure.md).
Users select the host under **Environments** in a client that supports custom
environments. Closing a client does not stop the host; document who stops, updates
and deletes it.

## Agents secrets

- **Location.** Repository level: Settings, Security, Secrets and variables, **Agents** (repo admin).
  Organization level: org owner, with repository access All, Private or Selected.
  The lowest level wins (repository overrides organization).
- Names: letters, digits, underscore; not starting with `GITHUB_` or a digit;
  case-insensitive. Values are exposed to the agent as environment variables, except
  names starting with `COPILOT_MCP_`, which only MCP servers receive. Values are
  masked in session logs.
- The agent does not receive Actions, Codespaces or Dependabot secrets.
- `set-agents-config.sh` and `github.tf` write repository-level secrets. For
  organization-level secrets use
  `gh secret set --app agents --org ORG --visibility selected --repos REPO NAME`
  (value on stdin) and confirm with an org owner first.
- **How secrets are set** (ask unless the prompt already says; see the questions
  table): Terraform via `assets/access/terraform/azure-agent-identity/github.tf`
  (recommended when Terraform provisions the identity: values flow directly from the
  identity, no copy step, removed on destroy); otherwise
  `assets/platforms/github/set-agents-config.sh` (value on stdin, refuses to
  overwrite); otherwise manually in the settings with the names and values listed for
  the user. Before the first Terraform apply, check the names do not already exist:
  Terraform overwrites them. Never overwrite a secret the setup does not own; values
  cannot be read back for comparison.
- For federated cloud access store the identifiers (for example `AZURE_CLIENT_ID`,
  `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`) as Agents **secrets**: they are not
  sensitive, but only secrets reach the cloud sandbox. No cloud credentials.
- Every secret is readable by the agent and by anything it runs; store only what the
  access module agreed (for example a read-only registry token without federation).

## Firewall

Settings, Copilot, **Internet access** ("Copilot in the cloud" section). Organization
settings can enforce the firewall, the recommended allowlist and whether repository
rules are allowed; repository toggles only work when the organization lets
repositories decide.

- Keep the firewall on with the recommended allowlist. Add only hosts that discovery
  proves necessary: SDK and tool download hosts, private registries (for Azure
  Artifacts see [azure.md](../azure.md)), agreed cloud endpoints (for Azure:
  `login.microsoftonline.com`, `management.azure.com`, the AKS API server), and
  documentation hosts. Prefer URL entries (scheme and path limited) over domains.
- Changes apply to new sessions only. Blocked requests are reported in the pull
  request or a comment; use that to refine the list, not to disable the firewall.
- The firewall covers the agent's shell and the built-in Playwright server, not other
  MCP servers. It is not a complete security boundary.
- Ask before turning the firewall off; if the organization enforces settings, report
  what an org owner must change.

## MCP servers

MCP servers are a **GitHub repository setting**, not a file in the repository:
**Settings, Copilot, MCP servers**, field "MCP configuration" (JSON, validated on
save). It is shared by the cloud agent, automations and Copilot code review. No API
is documented, so compose the JSON, give it to the user to paste and save there
(or enter it with their approval in a browser session they control), and set the
referenced `COPILOT_MCP_*` secrets. Never commit the configuration to the repository.

Shape of the setting (replace the examples with the chosen servers):

```json
{
  "mcpServers": {
    "docs": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "tools": ["<read_only_tool_name>"],
      "headers": { "Authorization": "$COPILOT_MCP_DOCS_TOKEN" }
    },
    "internal-api": {
      "type": "local",
      "command": "npx",
      "args": ["-y", "<package>@<pinned-version>"],
      "env": { "API_KEY": "$COPILOT_MCP_INTERNAL_API_KEY" },
      "tools": ["<read_only_tool_name>"]
    }
  }
}
```

- Top-level `mcpServers`; each server needs `tools` (names or `*`) and `type`
  (`local`, `stdio`, `http`, `sse`). Local: `command`, `args`, optional `env`.
  Remote: `url`, optional `headers`.
- Credentials are Agents **secrets** named `COPILOT_MCP_*`, referenced as `$NAME`,
  `${NAME}` or `${NAME:-default}`.
- GitHub and Playwright MCP servers are on by default. GitHub MCP is read-only on the
  current repository; wider access needs a fine-grained PAT
  (`COPILOT_MCP_GITHUB_PERSONAL_ACCESS_TOKEN`) or a GitHub App, stored as secrets.
- Tools only (no resources or prompts); remote servers that require **OAuth** are not
  supported; configured tools run without asking. Code review uses only tools marked
  `readOnlyHint: true`.

### Choosing meaningful servers

Derive candidates from discovery; do not add servers by habit. Every server adds
tools the agent calls unattended, and long tool lists degrade tool selection.

| Evidence in the repository | Candidate |
| --- | --- |
| Web UI or e2e tests | Keep the default Playwright server |
| Needs reads beyond this repository | GitHub MCP with a scoped read-only token or App |
| Azure access agreed in the access module | An Azure MCP server with read-only tools, using the same dedicated identity |
| Library or framework documentation lookups | A documentation server (for example Context7 or Microsoft Learn) |
| Issue tracker or design tool in contributing docs | The vendor's server, read-only tools; OAuth-only servers cannot be used |
| Internal APIs with an MCP server | That server, with a read-only credential |

Pin local packages to a version; allowlist specific read-only tools instead of `*`
unless the user accepts the risk; no write tools by default; no literal credentials
in the JSON. Take tool names from the server's `tools/list`, never guess them.

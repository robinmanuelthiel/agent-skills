# GitHub Copilot cloud agent (Actions mode)

Scope: Copilot cloud agent sessions that run **on GitHub Actions**, prepared by
`.github/workflows/copilot-setup-steps.yml`, on GitHub-hosted or self-hosted runners.
Cloud sandbox sessions and custom environments are out of scope: they ignore the setup
workflow and cannot use federated sign-in. Do not configure them; if the user asks,
explain the difference.

## Volatile facts (recheck before relying on them)

Recorded December 2026 from GitHub Docs ("About cloud sandboxes", "Configure the
development environment for agents on GitHub Actions", "Configure secrets and
variables", "Customize the firewall", "Configure MCP servers", "Configure the runner")
and observed Actions runs. Verify before acting.

- The session's environment (**Cloud** or **Actions**) is chosen when it starts and
  cannot change. Where clients offer the choice, **Cloud is the default**; assigning an
  issue to Copilot runs on Actions. Users must pick **Actions** for this setup to apply.
- Agent sessions run as a `dynamic` workflow run on the pull request's branch.
- `copilot-setup-steps.yml` must be on the default branch, with one job named
  `copilot-setup-steps`. Only `steps`, `permissions`, `runs-on`, `services`, `snapshot`
  and `timeout-minutes` (max 59) are honored for agent sessions; `environment:` is
  ignored there.
- If a setup step fails, the remaining steps are skipped and the agent still starts.
- In Actions mode the agent receives Agents secrets **and** Agents variables, not
  ordinary Actions, Codespaces or Dependabot values. `gh secret set --app agents`
  exists; `gh variable` has no Agents support.
- The organization's runner-type setting (Settings, Copilot, Cloud) sets the default
  runner and whether repositories may override `runs-on`.
- The Copilot firewall is incompatible with self-hosted runners and must be disabled
  for them; self-hosted runners must be Ubuntu x64 or Windows 64-bit.

## Questions for this platform

Ask only what discovery cannot answer. Recommendation first, always allow "Other".

| Question | Options (recommended first) |
| --- | --- |
| Runner | GitHub-hosted (`ubuntu-latest`); larger GitHub-hosted runner; self-hosted runner (existing pool) |
| Existing `copilot-setup-steps.yml` | Merge into it; replace it; leave it and report |
| Settings scope | Repository; organization |
| How to set Agents secrets (if any are needed) | Terraform, with the identity (`github.tf`); script `set-agents-config.sh`; manually in the settings |
| Internet access | Firewall on with the recommended allowlist plus required hosts; firewall off (only for self-hosted runners, with own egress controls) |
| MCP servers | Recommended set from discovery (multi-select); defaults only; custom |

## Setup workflow

Start from `assets/platforms/github/copilot-setup-steps.yml` (adapted from a working
repository setup) and keep only the blocks the parity table and access module need.

- **Toolchain:** one step per parity-table row ([toolchain.md](../toolchain.md)), using
  the official setup actions with the repository's version files
  (`actions/setup-node` with `node-version-file`, `actions/setup-dotnet` with
  `global-json-file`, `actions/setup-python` with `python-version-file`, ...), Corepack
  for pnpm/Yarn, then the repository's own restore command. Use `services:` for
  databases or brokers tests need.
- **Versions:** resolve each action's current major with `gh release view -R OWNER/REPO`;
  pin to a SHA with a version comment if the repository requires it.
- **Permissions:** `contents: read`; add `id-token: write` only for federated sign-in.
  Copilot uses its own token for repository operations.
- **Triggers:** keep `workflow_dispatch` and path-filtered `push`/`pull_request` for
  validation. Never use `pull_request_target`, and do not hand credentials to untrusted
  fork code.
- **Failure handling:** end with a verification step that fails loudly; a failed setup
  still starts the agent in a partially prepared environment. Session setup logs are in
  the session's Actions run.
- **Caching:** only caches that cannot contain credentials (never `~/.npmrc`, Azure CLI
  state or kubeconfig).
- **Agent instructions:** add a short note to `AGENTS.md` or
  `.github/copilot-instructions.md` listing what the setup provides (tools, signed-in
  CLIs) and the commands to build, test and lint, so the agent does not reinstall.

## Federated sign-in (OIDC)

`id-token: write` lets setup steps request a GitHub OIDC token that Azure, JFrog and
other providers exchange for short-lived credentials. The cloud trusts tokens by
issuer (`https://token.actions.githubusercontent.com`), audience and **subject**.

1. **Learn the real subject in an agent session.** Uncomment the diagnostic step in the
   template, merge it, start a session in **Actions** mode, and read the printed claims
   (`sub`, `ref`, `event_name`, `environment`, `job_workflow_ref`). It prints claims,
   never the token. A manual `workflow_dispatch` or push run is not evidence: its
   subject can differ (for example `environment:copilot` in a plain run, while agent
   sessions ignore `environment:`).
2. **Bind trust to a stable subject.** Agent sessions run on changing pull-request
   branches, so a branch-based subject (`ref:refs/heads/...`) changes per session. Options:
   - an exact subject, if the observed one is stable across sessions;
   - a repository OIDC subject template (`PUT /repos/OWNER/REPO/actions/oidc/customization/sub`)
     that yields a stable subject; it affects every workflow in the repository, so
     check existing federated credentials first and get the owner's approval;
   - a provider feature that matches claims by expression (for example JFrog identity
     mappings on `repository` plus other claims; Microsoft Entra flexible federated
     credentials, if available in the tenant).

   Never trust forks, arbitrary repositories or `*` subjects. If no option binds trust
   safely, stop and report the blocker.
3. **Lifetimes.** Tokens obtained during setup must last the session or be refreshable:
   JFrog's exchanged token defaults to 60 seconds (set `expires_in`); Azure access tokens
   last about an hour. Verify that `az` and package restores still work late in a
   session; document the limit if they do not.

Cloud specifics: [azure.md](../azure.md); registries (JFrog example): [registries.md](../registries.md).

## Runners

- **GitHub-hosted** (recommended): `runs-on: ubuntu-latest`, or a larger runner label
  when builds need more resources or Azure private networking.
- **Self-hosted:** only with the user's choice and an existing pool. Use ephemeral,
  single-use runners (Actions Runner Controller or the runner scale set client), set
  `runs-on` to the scale set or labels, and allow outbound access to
  `api.github.com`, `uploads.github.com`, `user-images.githubusercontent.com`, the
  Copilot API host for the plan (`api.individual|business|enterprise.githubcopilot.com`)
  and the standard self-hosted runner hosts. The Copilot firewall must be disabled, so
  replace it with your own egress controls; set proxy variables (`https_proxy`,
  `no_proxy`, `ssl_cert_file`, `node_extra_ca_certs`) through Agents variables or the
  runner image. No residual credentials on the runner; no access to unrelated workloads.
- Respect the organization's runner-type setting; report if repositories may not
  override `runs-on`.

## Agents secrets and variables

- **Location.** Repository: Settings, Security, Secrets and variables, **Agents** (repo
  admin). Organization: org owner, with repository access All, Private or Selected.
  The lowest level wins.
- **Names:** letters, digits, underscore; not starting with `GITHUB_` or a digit.
  Values are exposed as environment variables to setup steps and the agent, except
  `COPILOT_MCP_*`, which only MCP servers receive. Secret values are masked in logs.
- **What goes where:** identifiers for federated sign-in (client, tenant, subscription
  ID, JFrog URL and provider name) as secrets (works with the scripts and Terraform)
  or variables (set in the settings UI); credentials only when no federated option
  exists and the user agreed; non-sensitive build defaults in committed config or the
  workflow's `env:`.
- **How they are set** (ask unless the prompt says): Terraform via
  `assets/access/terraform/azure-agent-identity/github.tf` (recommended when Terraform
  provisions the identity; removed on destroy); otherwise
  `assets/platforms/github/set-agents-config.sh` (value on stdin, refuses to
  overwrite); otherwise manually in the settings. Organization level:
  `gh secret set --app agents --org ORG --visibility selected --repos REPO NAME`, after
  an org owner agrees. Check names before the first Terraform apply (it overwrites);
  never overwrite secrets the setup does not own.

## Firewall

Settings, Copilot, **Internet access**. Organization settings can enforce the
firewall, the recommended allowlist and whether repository rules are allowed.

- Keep the firewall on with the recommended allowlist on GitHub-hosted runners. Add
  only hosts the agent itself needs after setup: private registries (for example the
  Artifactory host), agreed cloud endpoints (`login.microsoftonline.com`,
  `management.azure.com`, the AKS API server), documentation hosts. Prefer URL entries
  over domains.
- The firewall applies to the agent's processes, not to setup steps, and not to MCP
  servers other than the built-in Playwright one. It is not a complete security boundary.
- Changes apply to new sessions; blocked requests are reported in the pull request.
- Ask before turning it off; on self-hosted runners it must be off (see Runners).

## MCP servers

MCP servers are a **GitHub repository setting**, not a file in the repository:
**Settings, Copilot, MCP servers**, field "MCP configuration" (JSON, validated on
save), shared by the cloud agent, automations and Copilot code review. No API is
documented: compose the JSON, give it to the user to paste and save (or enter it with
their approval in a browser session they control), and set the referenced
`COPILOT_MCP_*` secrets. Never commit it. Dependencies of local servers (for example
`uv`, `pipx`) must be installed in the setup workflow.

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

- Each server needs `tools` (names or `*`) and `type` (`local`, `stdio`, `http`, `sse`);
  local: `command`, `args`, optional `env`; remote: `url`, optional `headers`.
- Credentials are `COPILOT_MCP_*` secrets, referenced as `$NAME`, `${NAME}` or
  `${NAME:-default}`.
- GitHub and Playwright MCP servers are on by default; GitHub MCP is read-only on the
  current repository (wider access: fine-grained PAT as
  `COPILOT_MCP_GITHUB_PERSONAL_ACCESS_TOKEN`, or a GitHub App).
- Tools only (no resources or prompts); OAuth-only remote servers are not supported;
  configured tools run without asking; code review uses only `readOnlyHint: true` tools.

### Choosing meaningful servers

Derive candidates from discovery; every server adds tools the agent calls unattended.

| Evidence in the repository | Candidate |
| --- | --- |
| Web UI or e2e tests | Keep the default Playwright server |
| Needs reads beyond this repository | GitHub MCP with a scoped read-only token or App |
| Azure access agreed in the access module | An Azure MCP server with read-only tools, using the signed-in identity |
| Library or framework documentation lookups | A documentation server (for example Context7 or Microsoft Learn) |
| Issue tracker or design tool in contributing docs | The vendor's server, read-only tools; no OAuth-only servers |
| Internal APIs with an MCP server | That server, with a read-only credential |

Pin local packages; allowlist specific read-only tools instead of `*` unless the user
accepts the risk; no write tools by default; no literal credentials in the JSON; take
tool names from the server's `tools/list`.

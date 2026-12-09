# GitHub.com Actions sessions

## Volatile facts (recheck before relying on them)

Recorded when this skill was written (December 2026). Verify against the linked docs:

- `copilot-setup-steps` job honors only `steps`, `permissions`, `runs-on`, `services`, `snapshot`, `timeout-minutes` (max 59); `environment` is ignored.
- Setup workflow must be on the default branch.
- Agents secrets/variables exist at repo and org level; `gh secret set --app agents` is available.
- Copilot's integrated firewall is incompatible with self-hosted runners.
- The OIDC subject for agent sessions must be inspected, not assumed (a legacy `environment:copilot` subject may no longer apply).

Recheck [GitHub's setup documentation](https://docs.github.com/en/enterprise-cloud@latest/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment)
and [Agents configuration](https://docs.github.com/en/enterprise-cloud@latest/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables)
when using this skill: platform behavior changes.

## Questions for this platform

Ask only when the user chose GitHub Copilot in Actions mode and discovery cannot answer:

| Question | Options (recommended first) |
| --- | --- |
| Runner | GitHub-hosted; self-hosted existing pool; self-hosted new pool |
| Existing setup workflow | Merge into it; replace it; leave it and report |
| Agents settings scope | Repository; organization |
| MCP servers | Recommended set from discovery (multi-select); none beyond the defaults; custom |
| MCP authentication | Servers without credentials; scoped read-only tokens as `COPILOT_MCP_` secrets |

Self-hosted needs the prerequisites in "GitHub-hosted and self-hosted runners" below.
Other platforms (for example Claude Code cloud environments) have their own modules
and questions; do not ask GitHub runner questions for them.

## Execution mode and workflow

The setup workflow applies to Copilot sessions running on GitHub Actions, not
Cloud sandbox or custom environment sessions. Explain how to select Actions
mode in the user's client; where a choice exists, Cloud may be the default.
The workflow must exist on the default branch for agent sessions to use it.

Create or merge `.github/workflows/copilot-setup-steps.yml`, with one job named
`copilot-setup-steps`. GitHub currently supports `steps`, `permissions`,
`runs-on`, `services`, `snapshot`, and `timeout-minutes` (maximum 59) on that
job; other job settings, including `environment`, are ignored. Use minimum
permissions: `contents: read` for checkout and `id-token: write` only for OIDC.
Copilot gets a separate token for its own operations.

Choose triggers intentionally. A normal workflow run and an agent session have
different secret availability and may have different OIDC claims. Do not expose
credentials to untrusted pull-request code, or use `pull_request_target` to run
untrusted code. Ensure dependency lifecycle hooks cannot receive unnecessary
cloud credentials. Review whether Copilot code review reuses these setup steps;
use an appropriately minimal dedicated review setup where needed.

If a setup step fails, GitHub skips remaining steps but starts the agent anyway.
Make failures explicit; document how the user can see setup logs.

## Agents configuration

GitHub now provides repository- and organization-level **Agents** secrets and
variables. Legacy `copilot` Actions environment values were migrated to
repository-level Agents settings; do not create a new legacy environment just to
pass configuration to the agent. Preserve it if another workflow still uses it.
Agents values are exposed as environment variables to the agent and its setup
steps; `COPILOT_MCP_` values are restricted to MCP servers. The agent does not
receive ordinary Actions secrets and variables. Keep normal workflow validation
credentials separate from runtime agent credentials.

Use variables for non-sensitive values, secrets for credentials, and the most
restricted repository scope. Check organization-level precedence and existing
names before changing anything. Never overwrite an existing secret unless the
owner explicitly requests it or the setup owns it; secret values cannot be read
back for comparison.

Prefer repository-native IaC if its released provider supports **Agents**
resources; do not substitute Actions environment resources. Otherwise use the
documented [Agents variables API](https://docs.github.com/en/rest/agents/variables)
and [Agents secrets API](https://docs.github.com/en/rest/agents/secrets).
Check current CLI capabilities: `gh secret set --app agents -R OWNER/REPO NAME`
reads the secret from standard input. Avoid `--body`, shell history, and logs
for secret values. For variables, use the Agents API if the installed `gh`
does not support Agents variables. Read current values before create/update,
handle pagination and API errors, and do not expose secrets in API request
arguments. Secret API writes require public-key encryption with LibSodium.

For a repository-level variable, list pages with
`gh api --paginate 'repos/OWNER/REPO/agents/variables?per_page=30'`, or read
one with `gh api repos/OWNER/REPO/agents/variables/NAME`. Create it with
`gh api --method POST repos/OWNER/REPO/agents/variables -f name=NAME -f value=VALUE`;
update an existing owned variable with
`gh api --method PATCH repos/OWNER/REPO/agents/variables/NAME -f value=VALUE`.
Use these only for non-sensitive values and verified targets. Treat 403,
network failure, and other errors as errors, not as evidence a variable is
absent. Check the current REST API version and authentication requirements.

Use a separate operator/provisioner to configure GitHub and cloud resources.
Use existing credentials when sufficient; when ongoing automation needs a
credential, prefer a repository-restricted GitHub App with only the required
permissions and short-lived installation tokens. Do not assume the built-in
workflow token can administer repository secrets. Never expose the App private
key or provisioning token to the agent.

## GitHub-hosted and self-hosted runners

Recommend a GitHub-hosted runner; ask before selecting self-hosted. Check
repository and organization policies and actual platform/architecture support.
When using self-hosted, use the selected runner group/labels or scale-set name
in `runs-on`; verify repository access and availability. Prefer ephemeral,
single-use runners without residual credentials or access to unrelated workloads.
Limit metadata-service, internal network, and host identity access.

GitHub documents that Copilot's integrated firewall is incompatible with
self-hosted runners and must be disabled for them. Verify replacement network
controls, allowed Actions/Copilot endpoints, DNS, registry/cloud connectivity,
proxy and CA requirements first. Obtain confirmation before changing firewall
settings; if the user or administrator cannot provide adequate controls, stop
and report the prerequisite. Do not silently weaken network policy. Windows
also has firewall limitations; check current documentation.

Prefer an existing pool. If none exists, explain prerequisites and ask whether
to provision runner infrastructure or choose GitHub-hosted instead. Do not
create a runner pool or change organization policies without the required
authorization.

## Federation and lifecycle

OIDC requires `id-token: write`, but that permission alone grants no Azure
access. It permits requesting tokens: constrain who can request them and what
the cloud trusts. Establish the **actual** issuer, audience and subject for the
agent session and any intended ordinary workflow runs. Do not assume a legacy
`environment:copilot` subject or broaden trust to arbitrary PRs. Inspect claims
without printing or persisting bearer tokens. If supported claims cannot bind
trust safely, stop and report the limitation.

Verify the login state and token refresh in the agent process after setup. An
action's post-job cleanup may remove credentials; turning cleanup off without
establishing an isolated lifecycle and teardown can leak credentials, especially
on self-hosted runners. Never place Azure CLI state, kubeconfig or registry
tokens in caches or snapshots.

## MCP servers

Configured per repository in **Settings, Copilot, MCP servers** (JSON, validated on
save); the same configuration is shared by the cloud agent, automations and Copilot
code review. As of this writing there is no documented API for it: give the user the
JSON to paste, or confirm a current API first. Template: `assets/platforms/github/mcp-config.json`.

Facts (recheck against GitHub's page "Configure MCP servers for your repository"):

- Top-level `mcpServers`; each server needs `tools` (list of names or `*`) and `type` (`local`, `stdio`, `http`, `sse`). Local: `command`, `args`, optional `env`. Remote: `url`, optional `headers`.
- Secrets and variables are Agents values whose names **must start with `COPILOT_MCP_`**; reference them as `$NAME`, `${NAME}` or `${NAME:-default}`. Set them with `assets/platforms/github/set-agents-config.sh`.
- The GitHub and Playwright MCP servers are on by default. GitHub MCP uses a token read-only to the current repository; wider access needs a fine-grained PAT (`COPILOT_MCP_GITHUB_PERSONAL_ACCESS_TOKEN`) or a GitHub App.
- MCP **tools** only (no resources or prompts); remote servers requiring **OAuth** are unsupported; configured tools run without asking for approval. Code review only uses tools marked `readOnlyHint: true`.
- Firewall: allowlist blocked hosts (for example `api.github.com`) instead of disabling the firewall.

### Choosing meaningful servers

Derive candidates from discovery; do not add servers by habit. Every server adds
tools the agent can call unattended, and a larger tool list degrades tool selection.

| Evidence in the repository | Candidate |
| --- | --- |
| Web UI or e2e tests | Keep default Playwright |
| Needs reads beyond this repository (other repos, org issues) | GitHub MCP with a scoped read-only token or App |
| Azure or AKS access agreed in the access module | An Azure MCP server, allowlisting read-only tools only, using the same dedicated identity (never a second, broader one) |
| Library or framework documentation lookups | A documentation MCP server (for example Context7 or Microsoft Learn) |
| Issue tracker or design tool referenced in contributing docs | The vendor's MCP server, read-only tools; OAuth-only servers cannot be used |
| Internal APIs with an MCP server | That server, via a read-only credential |

Rules: pin local packages to a version; allowlist specific read-only tools instead
of `*` unless the user explicitly accepts the risk; no write tools by default; no
credentials in the JSON, only `COPILOT_MCP_` references; never reuse a developer
token. Test by asking the agent session to call each tool, and confirm write
tools are absent. Do not claim a tool exists without checking the server's
`tools/list`.

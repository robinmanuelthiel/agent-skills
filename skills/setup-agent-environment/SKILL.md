---
name: setup-agent-environment
description: Set up or repair a repository's cloud coding-agent environment, including tools, dependency restoration, private registries, dedicated cloud identities, scoped permissions, and verification. Use when asked to prepare a repository for an agent, configure Copilot setup steps or agent secrets, or grant an agent access to development infrastructure. Currently supports GitHub.com Copilot Actions sessions.
license: MIT
compatibility: Authenticated GitHub CLI and repository administration access are needed to configure GitHub; cloud access requires the relevant provider tools and provisioning permissions.
---

# Set up an agent environment

Goal: a working, **least-privilege** environment for this repository, not a generic
tool inventory. Platform support is modular: the generic workflow below applies to
every platform; platform specifics live in `references/platforms/`.

| Platform | Status |
| --- | --- |
| GitHub.com Copilot in GitHub Actions (hosted or self-hosted runners) | Supported: [github.md](references/platforms/github.md) |
| Copilot Cloud sandbox / custom environments | Different mechanism: explain, do not claim this workflow configures them |
| Claude Code cloud environments, others | Not implemented; reuse steps 1, 2, 5 and 6 and add a module under `references/platforms/` |

## Stop and ask before

Never proceed past these without an explicit user answer:

1. Choosing the platform, but only when it is not clear from the prompt or context.
2. Changing the runner type or creating a runner pool (GitHub only; see its module).
3. Granting anything beyond read-only on dev and PR previews.
4. Any **production** write grant: warn strongly, confirm exact scope and actions.
5. Disabling a firewall or changing organization policy.
6. Overwriting an existing secret, identity or role assignment you do not own.
7. Falling back to a long-lived secret because federation cannot be made safe: report the blocker instead.

## How it is used

The skill adapts to what is asked; there is no flag. It has three independent parts:
**platform setup** (the agent's runtime environment), **access** (permissions,
identities, registries; optional) and **verification**.

| User says | Runs |
| --- | --- |
| "Set up this repo for the Copilot agent" | Discover, platform, access only if needed, verify, document |
| "Copilot can't run `dotnet restore`" | Discover, platform (toolchain), verify; no access module |
| "Let the agent debug dev in Azure" | Discover, access (permission model), update platform setup, verify, document |
| "Run the agent on our self-hosted runners" | Platform module, runner section only |
| "Also let it deploy to dev" | Access with an updated matrix; existing grants preserved |
| "Is the agent setup still correct?" | Discover and verify; no changes without approval |

Example:

> **User:** Set up the Copilot agent for this repo. It needs to debug our Azure dev environment.
> **Skill (platform):** Which runner? (1) GitHub-hosted (2) Self-hosted. An existing `copilot-setup-steps.yml` is present: merge or replace?
> **Skill (access):** Found AKS `aks-dev` and PR namespaces `pr-*`. Which access on dev and PR previews? (1) Read-only (recommended) (2) Read + write on dev (3) None. Sensitive reads (logs, secrets, pod exec)? (default none)
> **User:** Hosted, merge. Read + write on dev, logs too.
> **Skill:** Matrix: dev read+write on namespace `dev`, logs readable, no secrets, no exec, production untouched. Write rights include deleting pods. Confirm to apply?

## Resources

| File | Use when |
| --- | --- |
| [references/platforms/github.md](references/platforms/github.md) | Platform setup for GitHub Copilot (workflow, Agents settings, runners, MCP servers, OIDC claims) |
| [references/access.md](references/access.md) | The agent needs cloud, cluster or registry access (permission questions) |
| [references/azure.md](references/azure.md), [other-clouds.md](references/other-clouds.md), [registries.md](references/registries.md) | Provisioning details for access |
| [references/verification.md](references/verification.md) | Before claiming success |
| `assets/platforms/github/` | `copilot-setup-steps.yml` (toolchain base), `set-agents-config.sh` and `mcp-config.json` |
| `assets/access/` | Permission matrix, Azure identity Terraform, Azure setup steps |
| `assets/readme-snippet.md` | The documentation entry |

## Steps

### 1. Discover (read-only)

- Read repository instructions, docs, manifests, lockfiles, SDK version files, CI, existing setup steps, IaC and deployment config.
- Identify build/test/lint commands, tool versions, package sources, dev and preview environments, and existing identity and permission conventions.
- Inspect secret **names and metadata**, never values.
- Decide whether cloud, Kubernetes or private registries are really needed. A toolchain-only repo needs no access module.
- Verify host, repository, default branch, existing agent configuration and org policies. Do not infer ownership of environments or namespaces from names.

### 2. Choose the platform

Infer the platform from the request and context first: the user naming it ("Copilot",
"Claude Code"), existing `.github/workflows/copilot-setup-steps.yml` or agent config,
the repository host. If it is clear, state it in one line and continue without asking.
Ask only when it is genuinely ambiguous or unstated and not inferable. Only the
supported platform in the table above can be configured; explain the others.

### 3. Set up the platform environment

Follow the platform module (GitHub: [references/platforms/github.md](references/platforms/github.md)). It owns that platform's own questions (for GitHub: runner, existing workflow, settings scope, MCP servers), the setup workflow, platform configuration, MCP server configuration and its limits. Install SDKs/tools using the repository's lockfiles and restore commands; do not upgrade the app to suit the runner. For each GitHub Action used, resolve the latest major with `gh release view -R OWNER/REPO` (SHA pin if the repo requires it); do not copy versions from examples.

### 4. Set up access (only if needed)

Follow [references/access.md](references/access.md): ask the permission-model questions, agree the matrix, provision the identity, add the access steps to the platform setup. Prefer short-lived federation and a dedicated identity; never use the provisioning credentials for the agent or put them in logs, source or caches. Authenticate to private registries before restoring.

### 5. Verify

Follow [references/verification.md](references/verification.md). A normal workflow run is not proof of agent behavior; verify in a real agent session, or report **configured, not runtime-verified** with the missing check.

### 6. Document and report

Add the `assets/readme-snippet.md` entry (adapted) to the README or existing development docs: where setup lives, how to select the mode, tools, identity scopes, configuration location, verification, owner, revocation. No credential values. Report changes, evidence and prerequisites without claiming untested setups work.

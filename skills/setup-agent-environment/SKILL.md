---
name: setup-agent-environment
description: Set up or repair the hosted environment of a cloud coding agent for a repository, including toolchain instructions, secrets, network allowlist, MCP servers, optional self-hosted environments, dedicated least-privilege federated cloud identities and verification. Use when asked to prepare a repository for a cloud coding agent, configure agent secrets, firewall or MCP servers, run the agent on your own host, or grant an agent access to development infrastructure. Currently supports the GitHub Copilot cloud agent.
license: MIT
compatibility: Authenticated GitHub CLI and repository administration access are needed to configure GitHub; cloud access requires the relevant provider tools and provisioning permissions.
---

# Set up an agent environment

Goal: a working, **least-privilege** environment for the agent on this repository,
not a generic tool inventory. The steps below are platform independent; everything
specific to one agent platform lives in its module under `references/platforms/`.

| Platform | Module |
| --- | --- |
| GitHub Copilot cloud agent (cloud sandbox; self-hosted custom environments) | [github-copilot.md](references/platforms/github-copilot.md) |

## Stop and ask before

Never proceed past these without an explicit user answer:

1. Choosing the platform, but only when it is not clear from the prompt or context.
2. Choosing a self-hosted environment or creating hosts (the platform module recommends the hosted default).
3. Granting anything beyond read-only on dev and PR previews.
4. Any **production** write grant: warn strongly, confirm exact scope and actions.
5. Storing any credential (for example a registry token). Cloud access uses federated credentials only: report a blocker instead of falling back to a secret.
6. Disabling a firewall or changing organization policy.
7. Overwriting an existing secret, identity or role assignment you do not own.

## How it is used

The skill adapts to what is asked; there is no flag. It has three independent parts:
**platform setup** (the agent's environment), **access** (permissions, identities,
registries; optional) and **verification**.

| User says | Runs |
| --- | --- |
| "Set up this repo for the cloud agent" | Discover, platform, access only if needed, verify, document |
| "The agent can't build / restore packages" | Discover, platform (instructions, allowlist), verify; no access module |
| "Let the agent debug dev in Azure" | Discover, access (permission model, federated identity), platform (identifiers, allowlist), verify, document |
| "Run the agent on our own machine" | Platform module, self-hosted section |
| "Add useful MCP servers" | Discover, platform module, MCP section |
| "Also let it deploy to dev" | Access with an updated matrix; existing grants preserved |
| "Is the agent setup still correct?" | Discover and verify; no changes without approval |

Example:

> **User:** Set up the Copilot cloud agent for this repo. It needs to debug our Azure dev environment.
> **Skill:** Platform: GitHub Copilot cloud agent. Where should it run? (1) Cloud sandbox (recommended) (2) Self-hosted VM (3) Codespace.
> **User:** Cloud sandbox.
> **Skill:** Found AKS `aks-dev` and PR namespaces `pr-*`. Access on dev and PR previews? (1) Read-only (recommended) (2) Read + write on dev (3) None. Sensitive reads (logs, secrets, pod exec)? (default none). The agent gets a managed identity with federated credentials bound to this repository; no secrets.
> **User:** Read + write on dev, logs too.
> **Skill:** Matrix: dev read+write on namespace `dev`, logs readable, no secrets, no exec, production untouched. Write rights include deleting pods. Confirm to apply?

## Resources

| File | Use when |
| --- | --- |
| [references/platforms/github-copilot.md](references/platforms/github-copilot.md) | GitHub Copilot cloud agent: environments, secrets, firewall, MCP servers, self-hosting |
| [references/access.md](references/access.md) | The agent needs cloud, cluster or registry access (permission questions, auth by environment) |
| [references/azure.md](references/azure.md), [other-clouds.md](references/other-clouds.md), [registries.md](references/registries.md) | Provisioning details for access |
| [references/verification.md](references/verification.md) | Before claiming success |
| `assets/platforms/github/` | `mcp-config.json`, `devcontainer.json` (codespace host), `set-agents-config.sh` |
| `assets/access/` | Permission matrix, Azure identity Terraform |
| `assets/readme-snippet.md` | The documentation entry |

## Steps

### 1. Discover (read-only)

- Read repository instructions, docs, manifests, lockfiles, SDK version files, CI, IaC and deployment config, and any existing agent configuration.
- Identify build/test/lint commands, tool versions, package sources, network endpoints, dev and preview environments, and existing identity and permission conventions.
- Inspect secret **names and metadata**, never values.
- Decide whether cloud, Kubernetes or private registries are really needed. A toolchain-only repo needs no access module.
- Verify host, repository, default branch and org policies. Do not infer ownership of environments or namespaces from names.

### 2. Determine the platform

Infer it from the request and context: the agent the user names, existing agent
configuration, the repository host. If it is clear, state it in one line and continue.
Ask only when it is not inferable. Only platforms with a module can be configured.

### 3. Set up the platform environment

Follow the platform module. It owns that platform's questions (where the agent runs,
settings scope, network access, MCP servers), how tools get installed, its secrets
mechanism, network allowlist, MCP configuration, self-hosting and limits. Use the
repository's own versions and restore commands; do not upgrade the application to
suit the environment.

### 4. Set up access (only if needed)

Follow [references/access.md](references/access.md): ask the permission-model
questions, agree the matrix, provision a dedicated managed identity with federated
credentials bound to the repository using a separate provisioner, and hand the
identifiers to the platform module. Never put provisioning credentials
in the agent environment, logs, source or state you do not control.

### 5. Verify

Follow [references/verification.md](references/verification.md): verify in a real
agent session in the chosen environment, or report **configured, not
runtime-verified** with the missing check.

### 6. Document and report

Add the `assets/readme-snippet.md` entry (adapted) to the README or existing
development docs. No credential values. Report changes, evidence and prerequisites
without claiming untested setups work.

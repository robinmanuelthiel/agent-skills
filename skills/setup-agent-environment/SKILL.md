---
name: setup-agent-environment
description: Set up or repair a cloud coding agent's environment for a repository so it matches local development - required SDKs and tools (for example pnpm or a .NET SDK), environment variables, private package registries (for example JFrog Artifactory) and cloud access with federated credentials (no stored secrets), plus secrets, network allowlist, MCP servers, runners and verification. Use when asked to prepare a repository for a cloud coding agent, write or fix copilot-setup-steps.yml, make the agent able to build, test or restore packages, add tools, secrets or environment variables to the agent environment, configure its firewall, MCP servers or self-hosted runners, or grant an agent access to development infrastructure such as Azure or AKS. Currently supports the GitHub Copilot cloud agent in GitHub Actions mode.
license: MIT
compatibility: Authenticated GitHub CLI and repository administration access are needed to configure GitHub; Terraform and provider access (for example Azure, JFrog) are needed to provision identities.
---

# Set up an agent environment

Goal: a working, **least-privilege** environment in which the agent can do what a
developer does locally on this repository. The steps below are platform independent;
everything specific to one agent platform lives in its module under
`references/platforms/`.

| Platform | Module |
| --- | --- |
| GitHub Copilot cloud agent, **Actions mode** (`copilot-setup-steps.yml`; GitHub-hosted or self-hosted runners) | [github-copilot.md](references/platforms/github-copilot.md) |

## Stop and ask before

Never proceed past these without an explicit user answer:

1. Choosing the platform, but only when it is not clear from the prompt or context.
2. Using self-hosted or larger runners, or changing organization runner settings.
3. Granting anything beyond read-only on dev and PR previews.
4. Any **production** write grant: warn strongly, confirm exact scope and actions.
5. Storing any credential (for example a registry token). Cloud and registry access use
   federated credentials; report a blocker instead of falling back to a secret.
6. Changing a repository-wide OIDC subject template, disabling the firewall, or
   changing organization policy.
7. Overwriting an existing setup workflow, secret, identity or role assignment you do not own.

## How it is used

The skill adapts to what is asked; there is no flag. It has three independent parts:
**platform setup** (the agent's environment and tools), **access** (permissions,
identities, registries; optional) and **verification**.

| User says | Runs |
| --- | --- |
| "Set up this repo for the cloud agent" | Discover (parity table), platform, access if needed, verify, document |
| "The agent is missing pnpm / an SDK / a CLI" | Discover (parity table), platform (setup steps), verify |
| "The agent must restore from our Artifactory" | Discover, access (registry trust), platform (setup steps, secrets), verify |
| "Let the agent debug dev in Azure" | Discover, access (permission model, federated identity), platform, verify, document |
| "Run the agent on our self-hosted runners" | Platform module, runners section |
| "Add useful MCP servers" | Discover, platform module, MCP section |
| "Also let it deploy to dev" | Access with an updated matrix; existing grants preserved |
| "Is the agent setup still correct?" | Discover and verify; no changes without approval |

Example:

> **User:** Set up the Copilot cloud agent for this repo. It needs to debug our Azure dev environment.
> **Skill:** Platform: GitHub Copilot cloud agent (Actions mode). Found Node 20 with pnpm 9 (`packageManager`), a private npm registry on Artifactory in `.npmrc`, and AKS `aks-dev` with PR namespaces `pr-*`. Runner? (1) GitHub-hosted (recommended) (2) Self-hosted. Access on dev and PR previews? (1) Read-only (recommended) (2) Read + write on dev (3) None. Sensitive reads (logs, secrets, pod exec)? (default none). How should identifiers be stored as Agents secrets? (1) Terraform (recommended) (2) Script (3) Manually.
> **User:** GitHub-hosted, read + write on dev, logs too, Terraform.
> **Skill:** Plan: setup steps for Node, pnpm, Artifactory (OIDC, read-only group), Azure login and AKS; Azure identity with federated credentials, dev namespace write, logs readable, no secrets, no exec, production untouched. Write rights include deleting pods. First the real OIDC subject must be read from one agent session. Confirm to apply?

## Resources

| File | Use when |
| --- | --- |
| [references/platforms/github-copilot.md](references/platforms/github-copilot.md) | GitHub: setup workflow, federated sign-in, runners, secrets and variables, firewall, MCP servers |
| [references/toolchain.md](references/toolchain.md) | Always: inventory local development requirements into a parity table |
| [references/access.md](references/access.md) | The agent needs cloud, cluster or registry access (permission questions, federated authentication) |
| [references/azure.md](references/azure.md) | Azure identity, RBAC, AKS, ACR |
| [references/registries.md](references/registries.md) | Any private package or image registry (JFrog Artifactory example) |
| [references/verification.md](references/verification.md) | Before claiming success |
| `assets/platforms/github/copilot-setup-steps.yml` | Starting point for the setup workflow |
| `assets/platforms/github/set-agents-config.sh` | Set Agents secrets when Terraform does not |
| `assets/access/permission-matrix.md` | The matrix to agree with the user (agnostic, plus a section per cloud or registry) |
| `assets/access/terraform/azure-agent-identity/` | Azure identity with federated credentials and role assignments; optional `github.tf` sets the Agents secrets |
| `assets/access/terraform/jfrog-agent-oidc/` | JFrog OIDC integration and read-only identity mapping |

Maintainers extending the skill (new platforms, clouds or registries) read [README.md](README.md) first.

## Steps

Collect the open questions from the platform module and the access module and ask
them in as few batches as possible, as multiple choice with the recommendation first.
Skip every question the prompt or discovery already answers.

### 1. Discover (read-only)

- Build the **parity table** of everything local development needs (SDKs, package managers, CLIs, services, environment variables, private registries) per [references/toolchain.md](references/toolchain.md).
- Read existing agent configuration (setup workflow, instructions, settings), CI, IaC and deployment config.
- Identify network endpoints, dev and preview environments, and existing identity and permission conventions.
- Inspect secret **names and metadata**, never values.
- Decide whether cloud, Kubernetes or private registries are really needed. A toolchain-only repo needs no access module.
- Verify host, repository, default branch and org policies. Do not infer ownership of environments or namespaces from names.

### 2. Determine the platform

Infer it from the request and context: the agent the user names, existing agent
configuration, the repository host. If it is clear, state it in one line and continue.
Ask only when it is not inferable. Only platforms with a module can be configured.

### 3. Set up the platform environment

Follow the platform module to realize the parity table. It owns that platform's
questions (runner, existing configuration, settings scope, how secrets are set,
network access, MCP servers), the environment definition (for GitHub: the setup
workflow), secrets and variables, network allowlist, MCP configuration and limits.
Use the repository's own versions and restore commands; do not upgrade the
application to suit the environment.

### 4. Set up access (only if needed)

Follow [references/access.md](references/access.md): ask the permission-model
questions, agree the matrix, establish the real OIDC subject of agent sessions,
provision dedicated identities with federated trust (cloud and registries) using a
separate provisioner, and store the identifiers with the secrets method the user
chose. Never put provisioning credentials in the agent environment, logs, source or
state you do not control.

### 5. Verify

Follow [references/verification.md](references/verification.md): verify in a real
agent session in the mode the platform module requires, or report **configured, not
runtime-verified** with the missing check.

### 6. Document and report

Add a short section to the README, or to the existing development docs if the
repository documents elsewhere: that a cloud agent environment exists, where it is
defined (for GitHub: the setup workflow, and that sessions must be started in
**Actions** mode), tools provided, identities and agreed permissions, secret
**names**, allowlist additions, MCP servers, owner and how to revoke. No credential
values. Then report changes, evidence and prerequisites without claiming untested
setups work.

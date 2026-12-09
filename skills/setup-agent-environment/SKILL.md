---
name: setup-agent-environment
description: Set up or repair the hosted environment of a cloud coding agent for a repository so it matches local development - required SDKs and tools (for example pnpm or a .NET SDK), environment variables, private package registries such as Azure Artifacts, secrets, network allowlist, MCP servers, optional self-hosted environments, dedicated least-privilege federated cloud identities and verification. Use when asked to prepare a repository for a cloud coding agent, make the agent able to build, test or restore packages, add tools, secrets or environment variables to the agent environment, configure its firewall or MCP servers, run the agent on your own host, or grant an agent access to development infrastructure. Currently supports the GitHub Copilot cloud agent.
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
| "The agent can't build / is missing pnpm or an SDK" | Discover (parity table), platform (instructions, allowlist), verify; no access module |
| "The agent must restore from our private feed" | Discover, access (registry identity), platform (instructions, allowlist), verify |
| "Let the agent debug dev in Azure" | Discover, access (permission model, federated identity), platform (identifiers, allowlist), verify, document |
| "Run the agent on our own machine" | Platform module, self-hosted section |
| "Add useful MCP servers" | Discover, platform module, MCP section |
| "Also let it deploy to dev" | Access with an updated matrix; existing grants preserved |
| "Is the agent setup still correct?" | Discover and verify; no changes without approval |

Example:

> **User:** Set up the Copilot cloud agent for this repo. It needs to debug our Azure dev environment.
> **Skill:** Platform: GitHub Copilot cloud agent. Where should it run? (1) Cloud sandbox (recommended) (2) Self-hosted Linux machine.
> **User:** Cloud sandbox.
> **Skill:** Found AKS `aks-dev` and PR namespaces `pr-*`. Access on dev and PR previews? (1) Read-only (recommended) (2) Read + write on dev (3) None. Sensitive reads (logs, secrets, pod exec)? (default none). Found a private npm feed on Azure Artifacts in `.npmrc`. The agent gets a dedicated identity with federated credentials bound to this repository, Feed Reader on that feed; no secrets.
> **Skill:** How should the identity's IDs be stored as Agents secrets? (1) By Terraform, together with the identity (recommended) (2) With the script (3) Manually in the settings.
> **User:** Read + write on dev, logs too. Terraform.
> **Skill:** Matrix: dev read+write on namespace `dev`, logs readable, no secrets, no exec, production untouched. Write rights include deleting pods. Confirm to apply?

## Resources

| File | Use when |
| --- | --- |
| [references/platforms/github-copilot.md](references/platforms/github-copilot.md) | GitHub Copilot cloud agent: environments, secrets, firewall, MCP servers, self-hosting |
| [references/toolchain.md](references/toolchain.md) | Always: inventory local development requirements into a parity table |
| [references/access.md](references/access.md) | The agent needs cloud, cluster or registry access (permission questions, federated authentication) |
| [references/azure.md](references/azure.md), [registries.md](references/registries.md) | Provisioning details for access (Azure RBAC, AKS, Azure Artifacts, other registries) |
| [references/verification.md](references/verification.md) | Before claiming success |
| `assets/access/permission-matrix.md` | The matrix to agree with the user (agnostic, plus a section per cloud) |
| `assets/access/terraform/azure-agent-identity/` | Azure identity with federated credentials and role assignments; optional `azure-artifacts.tf` (feed access) and `github.tf` (Agents secrets) |
| `assets/platforms/github/set-agents-config.sh` | Set Agents secrets when Terraform does not |

Maintainers extending the skill (new platforms or clouds) read [README.md](README.md) first.

## Steps

Collect the open questions from the platform module and the access module and ask
them in as few batches as possible, as multiple choice with the recommendation first.
Skip every question the prompt or discovery already answers.

### 1. Discover (read-only)

- Read repository instructions, docs, manifests, lockfiles, SDK version files, CI, IaC and deployment config, and any existing agent configuration.
- Build the **parity table** of everything local development needs (SDKs, package managers, CLIs, services, environment variables, private registries) per [references/toolchain.md](references/toolchain.md).
- Identify network endpoints, dev and preview environments, and existing identity and permission conventions.
- Inspect secret **names and metadata**, never values.
- Decide whether cloud, Kubernetes or private registries are really needed. A toolchain-only repo needs no access module.
- Verify host, repository, default branch and org policies. Do not infer ownership of environments or namespaces from names.

### 2. Determine the platform

Infer it from the request and context: the agent the user names, existing agent
configuration, the repository host. If it is clear, state it in one line and continue.
Ask only when it is not inferable. Only platforms with a module can be configured.

### 3. Set up the platform environment

Follow the platform module to realize the parity table. It owns that platform's questions (where the agent runs,
settings scope, how secrets are set, network access, MCP servers), how tools get
installed, its secrets mechanism, network allowlist, MCP configuration, self-hosting
and limits. Settings that depend on access (identifiers, cloud hosts in the
allowlist) are completed after step 4. Use the
repository's own versions and restore commands; do not upgrade the application to
suit the environment.

### 4. Set up access (only if needed)

Follow [references/access.md](references/access.md): ask the permission-model
questions, agree the matrix, provision a dedicated identity with federated
credentials bound to the repository (including private registry access) using a separate provisioner, and store the
identifiers with the secrets method the user chose. Never put provisioning credentials
in the agent environment, logs, source or state you do not control.

### 5. Verify

Follow [references/verification.md](references/verification.md): verify in a real
agent session in the chosen environment, or report **configured, not
runtime-verified** with the missing check.

### 6. Document and report

Add a short section to the README, or to the existing development docs if the
repository documents elsewhere, saying that a cloud agent environment exists and
where it is defined: environment (hosted or self-hosted host), where the agent
instructions live, identity and agreed permissions, secret **names**, allowlist
additions, MCP servers, owner and how to revoke. No credential values. Then report
changes, evidence and prerequisites without claiming untested setups work.

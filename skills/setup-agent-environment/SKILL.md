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

1. Choosing or changing the runner type (recommend GitHub-hosted; self-hosted only with the prerequisites in the GitHub reference).
2. Granting anything beyond **read-only on dev and PR previews**.
3. Any **production** write grant: warn strongly, confirm exact scope and actions.
4. Disabling the firewall, changing org policy or creating a runner pool.
5. Overwriting an existing secret, identity, or role assignment you do not own.
6. Falling back to a long-lived secret because federation cannot be made safe: report the blocker instead.

## How it is used

The skill adapts to what is asked; there is no flag. Typical entry points:

| User says | Mode | What runs |
| --- | --- | --- |
| "Set up this repo for the Copilot agent" | Full setup | Steps 1 to 6 |
| "Copilot can't run `dotnet restore` / reach our feed" | Repair, toolchain and registry | 1, 4, 5 only; no identity |
| "Let the agent debug dev in Azure" | Add cloud access | 1, 2, 3, 4, 5, 6 with the matrix |
| "Also let it deploy to dev" / "read staging" | Extend permissions | 2 (updated matrix), 3, 5; existing grants preserved |
| "Run the agent on our self-hosted runners" | Runner change | 2 and the self-hosted section of the GitHub reference |
| "Is the agent setup still correct?" | Audit | 1 and 5; no changes without approval |

Questions the skill asks back, only when discovery cannot answer them:

- The step 2 multiple-choice questions (runner, dev access, other environments, production, sensitive reads, authentication, provisioning), each with a recommended option.
- "Which tenant/subscription and which resource group or namespace count as dev?" when names are ambiguous.
- "Should the agent be able to read Key Vault secrets, logs or exec into pods?" (off unless confirmed)
- "Production write access was requested: confirm the exact scope and actions. This is risky." only if asked for.
- "No private-network connectivity or firewall controls found for the self-hosted runner: provide them, or switch to GitHub-hosted?"
- "A setup workflow already exists. Merge into it or replace it?"

Example exchange:

> **User:** Set up the Copilot agent for this repo. It needs to debug our Azure dev environment.
> **Skill:** Found a .NET 8 app, an Azure Container Registry, AKS `aks-dev` and PR namespaces `pr-*`. Which access should the agent have on dev and PR previews? (1) Read-only (recommended) (2) Read + write on dev (3) None. Which runner? (1) GitHub-hosted (recommended) (2) Self-hosted. Should it read Key Vault secrets, logs or exec into pods? (default: none)
> **User:** Read + write on dev, logs too. Hosted runner.
> **Skill:** Matrix: dev read+write on namespace `dev`, logs readable, no secrets, no exec, production untouched. Note: write rights include deleting pods. Confirm to apply?

## Resources

| File | Use when |
| --- | --- |
| [references/platforms/github.md](references/platforms/github.md) | Always for GitHub: workflow rules, Agents settings, OIDC, runners, volatile facts |
| [references/azure.md](references/azure.md) | The agent needs Azure or AKS |
| [references/other-clouds.md](references/other-clouds.md) | AWS, GCP or another cloud |
| [references/registries.md](references/registries.md) | Private packages or images |
| [references/verification.md](references/verification.md) | Before claiming success |
| `assets/copilot-setup-steps.yml` | Starting point for the setup workflow |
| `assets/terraform/azure-agent-identity/` | Starting point for identity, federation, role grants |
| `assets/permission-matrix.md` | The matrix to agree in step 2 |
| `assets/scripts/set-agents-config.sh` | Safely set Agents variables and secrets |
| `assets/readme-snippet.md` | The documentation entry in step 6 |

## Steps

### 1. Discover (read-only)

- Read repository instructions, docs, manifests, lockfiles, SDK version files, CI, existing setup steps, IaC and deployment config.
- Identify build/test/lint commands, tool versions, package sources, dev and preview environments, and existing identity and permission conventions.
- Inspect secret **names and metadata**, never values.
- Decide whether cloud, Kubernetes or private registries are really needed. A toolchain-only repo gets no identity.
- Verify GitHub host, repository, default branch, session execution mode, existing agent config, code-review setup and org policies. Do not infer ownership of environments or namespaces from names.

### 2. Ask for the runner and permission model

Do not present a finished proposal for approval. Ask the user to choose, using
structured multiple-choice questions where the client supports them (one batch,
only for decisions discovery left open). Mark the recommendation, keep an "Other"
option, and add context from step 1 (detected clouds, environments, namespaces).

| Question | Options (recommended first) |
| --- | --- |
| Runner | GitHub-hosted (recommended); self-hosted existing pool; self-hosted new pool |
| Access to dev and PR previews | Read-only (recommended); read + write on dev; none (toolchain only) |
| Access to other environments | None (recommended); read on staging; read on other named environments |
| Production | No access (recommended); read; **write** (strong warning, then confirm exact scope) |
| Sensitive reads | None (recommended); logs; Key Vault/secret values; pod exec (multi-select) |
| Authentication | Federated identity, no secrets (recommended); scoped read token (for registries without federation) |
| Identity provisioning | Terraform in this repo (recommended if no convention); existing IaC convention; manual instructions only |

Then fill `assets/permission-matrix.md` from the answers, show it, and get a final
confirmation before provisioning. If an answer widens access beyond the
recommendation, explain the consequences (transitive privileges, blast radius) first.
Never give the agent the identity that provisions its own privileges.

### 3. Provision

- Follow the repository's IaC and auth conventions; otherwise use `assets/terraform/azure-agent-identity/` (Terraform). Review the plan and isolate intended changes before applying. Reuse owned resources; reruns must not duplicate.
- Prefer short-lived federated credentials and a dedicated identity. If safe provisioning is blocked, report the exact missing privilege.
- Never put provisioning credentials in the agent environment, logs, source control or caches.

### 4. Build the environment

- Start from `assets/copilot-setup-steps.yml`; install SDKs/tools using the repository's lockfiles and restore commands. Do not upgrade the app to suit the runner.
- Authenticate to private registries **before** restoring ([registries.md](references/registries.md)).
- For each action used, resolve the latest major with `gh release view -R OWNER/REPO` (use a SHA and version comment if the repo requires pinning). Do not copy versions from examples.
- Configure Agents variables/secrets as described in the GitHub reference, using `assets/scripts/set-agents-config.sh`.

### 5. Verify

Follow [verification.md](references/verification.md). A normal workflow run is not proof of agent behavior; verify in a real Actions-backed agent session, or report **configured, not runtime-verified** with the missing check.

### 6. Document and report

Add the `assets/readme-snippet.md` entry (adapted) to the README or the existing development docs: where setup lives, how to select Actions mode, tools, identity scopes, configuration location, verification, owner, revocation. No credential values. Report changes, evidence and prerequisites without claiming untested setups work.

---
name: setup-agent-environment
description: Set up or repair a repository's cloud coding-agent environment, including tools, dependency restoration, private registries, dedicated cloud identities, scoped permissions, and verification. Use when asked to prepare a repository for an agent, configure Copilot setup steps or agent secrets, or grant an agent access to development infrastructure. Currently supports GitHub.com Copilot Actions sessions.
license: MIT
compatibility: Authenticated GitHub CLI and repository administration access are needed to configure GitHub; cloud access requires the relevant provider tools and provisioning permissions.
---

# Set up an agent environment

Prepare a working, least-privilege environment for the repository, not a generic
tool inventory. GitHub.com Copilot running in GitHub Actions is supported, on
GitHub-hosted or self-hosted runners. Cloud sandbox and custom environment
sessions are different: explain the distinction and do not claim this workflow
configures them. Other agent platforms are not implemented yet.

Read only the references needed for the repository:

| Reference | Use when |
| --- | --- |
| [GitHub](references/github.md) | Configuring Copilot, Agents settings, OIDC, or runners |
| [Azure and Kubernetes](references/azure.md) | The agent needs Azure or AKS access |
| [Registries](references/registries.md) | Restoring private dependencies or images |
| [Verification](references/verification.md) | Validating behavior, access boundaries, and cleanup |

## 1. Discover

Read repository instructions, developer documentation, manifests, lockfiles,
SDK version files, CI, existing setup steps, infrastructure and deployment
configuration. Identify supported build, test and lint commands; SDK and tool
versions; package sources; dev and preview environments; and existing identity
and permission conventions. Inspect secret names and metadata, not values.
Determine whether Azure, Kubernetes, private registries, or other services are
actually needed; do not create an identity for a toolchain-only setup.

Verify the GitHub host, repository, default branch, session execution mode,
existing agent configuration, code-review setup, and organizational policies.
Do not infer environment or namespace ownership from names alone. Inspect the
existing setup before editing; preserve unrelated configuration and users.

## 2. Agree on the runner and permissions

Ask whether to use GitHub-hosted or self-hosted Actions runners. Recommend
GitHub-hosted runners by default: they reduce maintenance and avoid exposing a
private network. Self-hosted runners may be appropriate for private connectivity
or existing infrastructure; follow the safety prerequisites in the GitHub
reference. Do not silently change the runner type or create a billable pool.

Recommend **read-only access to dev and PR deployments**: it supports debugging
without changing shared infrastructure. Ask the user to confirm or request
different access. Record a matrix of environment, resource scope, operations,
roles, and reason. Offer separately scoped dev/preview writes or reads of
other environments when needed. Production writes are particularly dangerous:
strongly warn and obtain explicit confirmation of the exact scope and actions
before granting them. Do not silently broaden existing permissions.

Read access is not necessarily safe: logs, secrets, data, pod exec and workload
identities can expose credentials or sensitive information. Explain the effects
of requested operations and transitive privileges. Avoid subscription-wide
roles, cluster-admin and admin kubeconfigs by default. Never give the agent
the identity used to provision its own privileges.

## 3. Implement

Follow the repository's existing infrastructure-as-code and authentication
conventions; use Terraform for new infrastructure when no convention exists.
Inspect the plan and isolate the intended changes before applying. Reuse
owned resources when safe; avoid duplicates on reruns. If safe provisioning
is blocked, report the exact missing privilege or approval instead of granting
broader permissions or silently switching authentication methods.

Install repository-compatible SDKs, tools and dependencies, using its lockfiles
and existing restore commands. Configure private registry authentication before
restoring. Reuse existing caches only when they cannot contain credentials.
Do not upgrade the application just to prepare the runner.

For each GitHub Action used, verify the current latest major release with
`gh release view -R OWNER/REPO` and choose that major version. If the repository
requires immutable SHA pins, use the SHA of that release and annotate its
version. Do not copy stale versions from examples.

For GitHub Actions sessions, configure the setup workflow and **Agents** secrets
and variables as described in [GitHub](references/github.md). Configure cloud
access only when requested, preferring short-lived federated credentials and
a dedicated identity. Follow [Azure](references/azure.md) for Azure/AKS and
[registries](references/registries.md) for private package access.

When authorized, apply the reviewed, scoped changes and configure GitHub.
Respect runtime approval decisions. Never place provisioning credentials in
the agent environment, logs, source control, or build caches.

## 4. Verify and document

Follow [verification](references/verification.md): check workflow and IaC,
test dependency restoration and effective permissions, and verify in a real
Actions-backed agent session that authentication survives setup and remains
usable for the session. Test denied permissions safely and distinguish denial
from network or login failure. An ordinary workflow run is not proof of an
agent session's behavior.

If merging to the default branch, credentials, a runner, or an actual session
is unavailable, report exactly what remains unverified. Setup failures can
leave the agent running in a partially prepared environment.

Add a short entry to the README or the existing development documentation:
where setup lives, how to select Actions mode, tools and identity scopes,
configuration location, verification, ownership and revocation. Never include
credential values. Report changes, evidence, and prerequisites without claiming
an untested setup works.

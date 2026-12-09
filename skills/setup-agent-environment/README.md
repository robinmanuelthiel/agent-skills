# Extending setup-agent-environment

Maintainer notes. Read this before adding a coding-agent platform, a cloud, or
anything else to this skill. Agents using the skill do not need this file.

## Layout

| Path | Contains | Scope |
| --- | --- | --- |
| `SKILL.md` | Generic steps, stop-and-ask rules, resource index | Platform and cloud agnostic |
| `references/platforms/<platform>.md` | Everything specific to one agent platform | One platform |
| `references/toolchain.md` | Inventory of local development requirements (parity table) | Platform agnostic |
| `references/access.md` | Permission questions, federated authentication model | Cloud agnostic |
| `references/<cloud>.md` | Identity, roles and cluster access for one cloud | One cloud |
| `references/registries.md`, `references/verification.md` | Cross-cutting guidance | Agnostic |
| `assets/platforms/<platform>/` | Scripts and templates for one platform | One platform |
| `assets/access/permission-matrix.md` | Agnostic matrix plus one section per cloud | Shared |
| `assets/access/terraform/<cloud>-agent-identity/` | Identity template for one cloud | One cloud |
| `assets/access/terraform/<registry>-agent-oidc/` | OIDC trust template for one registry | One registry |

Keep `SKILL.md` free of platform and cloud details; it only links to modules.

## Adding an agent platform

1. Research the platform's current documentation; do not rely on memory.
2. Create `references/platforms/<platform>.md` with the same sections as
   `github-copilot.md`: scope and out-of-scope modes, dated volatile facts, the
   platform's own questions, the environment definition and how each row of the
   parity table is realized (tools, environment variables), federated sign-in
   (how sessions obtain OIDC tokens and their subjects), runners or hosts, secrets,
   network allowlist, MCP servers, limits.
3. Put platform scripts and templates under `assets/platforms/<platform>/`.
4. Add one row to the platform table and the resources table in `SKILL.md`; update
   the frontmatter `description` so the skill triggers for the new platform.
5. State how the platform's tokens are federated (issuer, subject) so the cloud
   modules can bind trust to them.

## Adding a cloud

1. Create `references/<cloud>.md` mirroring `azure.md`: dedicated identity with
   **federated credentials** bound to the repository (no keys or secrets),
   least-privilege roles, cluster access, sensitive reads, and how the identity
   authenticates to that cloud's package and image registries.
2. Add `assets/access/terraform/<cloud>-agent-identity/` with the same interface
   where possible (`github_repository`, `federated_subjects`, role/permission map,
   optional secrets file for the platform) and validate it (`terraform validate`).
3. Add a `## <Cloud>` section to `assets/access/permission-matrix.md` that maps the
   agnostic matrix rows to that cloud's scopes and roles.
4. Link the new reference from `references/access.md` and the resources table in
   `SKILL.md`; add firewall hosts for the cloud to the platform modules.

## Adding a registry

1. Keep `references/registries.md` generic; add a `## Example: <Registry>` section
   only for registries with a worked setup (JFrog Artifactory is the reference).
2. Prefer OIDC trust issued by the registry; add
   `assets/access/terraform/<registry>-agent-oidc/` if the registry has a Terraform
   provider for it, and validate it.
3. Add a `## <Registry>` section to `assets/access/permission-matrix.md`.
4. Add setup steps for the token exchange to the platform's setup template, as an
   OPTIONAL block.

## Rules for every change

- Recommendations first, explicit user choice for anything that widens access.
- Federated credentials only for cloud access.
- Mark facts that can change as volatile, with the date they were checked.
- Keep the skill free of company-specific names, hosts and identifiers.

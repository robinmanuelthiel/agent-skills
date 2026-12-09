# Private package and image registries

Works for any registry (JFrog Artifactory, Nexus, GitHub Packages, cloud registries,
self-hosted feeds). Discover the actual package manager, lockfile, feeds, registry hosts
and CI restore behavior from the parity table ([toolchain.md](toolchain.md)).

## Authentication, in order of preference

1. **OIDC federation:** the registry trusts the platform's OIDC token (bound to the
   repository and verified subject) and issues a short-lived, read-only token. No
   stored credential. Check the registry's documentation for GitHub OIDC support.
2. **Cloud identity:** the registry accepts the agent's cloud identity (for example
   Azure Container Registry with `AcrPull` for the federated Azure identity).
3. **Read-only token** (last resort, user consent): dedicated, scoped to the needed
   repositories, with expiry, rotation and an owner, stored as a platform secret.
   Never a developer's or a deployment token.

Grant read only by default: no publish, push, delete or admin rights. Include remote or
virtual repositories (proxies of public registries) only if restores go through them.

## Configuration rules

- Write credentials to **user-level** configuration (for example `~/.npmrc`,
  `~/.nuget/NuGet/NuGet.Config`, `~/.m2/settings.xml`, `pip` environment variables),
  never into committed files; keep the repository's committed registry URLs.
- Do not send registry credentials to a public fallback registry.
- Never cache credential files or authenticated Docker config.
- Treat install hooks (npm lifecycle scripts and similar) as untrusted code that can
  read the environment.
- Add the registry host to the platform's network allowlist if the agent itself
  restores after setup.

## Example: JFrog Artifactory with GitHub OIDC

1. **Provision trust** with `assets/access/terraform/jfrog-agent-oidc/` (or the JFrog UI:
   Administration, General, Manage Integrations, OpenID Connect):
   - an OIDC integration of type `GitHub` with issuer
     `https://token.actions.githubusercontent.com`;
   - an identity mapping whose claims match the repository (and the verified subject),
     issuing a token scoped to an existing **read-only group** for exactly the needed
     repositories;
   - `expires_in` long enough for the whole agent session (JFrog's default is 60 s).
2. **Exchange the token in setup steps** with `jfrog/setup-jfrog-cli` (`JF_URL` plus
   `oidc-provider-name`; requires `id-token: write`). It configures the JFrog CLI and
   exposes the exchanged token as the `oidc-token` output (verify the output names for
   the action version you use).
3. **Hand it to the package manager** at user level, for example npm/pnpm:
   `npm config set --location=user "//HOST/artifactory/api/npm/REPO/:_authToken" "$TOKEN"`;
   for NuGet, Maven, pip or Docker use the JFrog CLI configuration commands
   (`jf npmc`, `jf mvnc`, `jf pipc`, `jf docker login`) or the package manager's
   user-level credentials. Verify the exact syntax against JFrog's current documentation.
4. **Store identifiers** (`JFROG_URL`, `JFROG_OIDC_PROVIDER_NAME`) as Agents secrets or
   variables; they are not credentials.

## Verify

Run a clean restore/pull in a real agent session, then check that publish or push is
denied when read-only was agreed. Distinguish authentication failures from network or
package-resolution failures without printing credential values.

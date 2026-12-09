# Toolchain and environment parity

Goal: everything a developer needs locally to build, test and lint the repository is
also available to the agent. This file is platform agnostic: it produces a **parity
table**; the platform module says how each row is realized (for example instructions
and allowlist entries in a hosted sandbox, or provisioning on a self-hosted host).

## 1. Inventory what local development requires

Read the evidence, not assumptions. Typical sources:

| Evidence | Tells you |
| --- | --- |
| README, CONTRIBUTING, `docs/`, existing agent instructions | Documented setup steps and commands |
| `.nvmrc`, `.node-version`, `package.json` `engines` and `packageManager` | Node version; package manager and version (for example `pnpm@9.x` via Corepack) |
| Lockfiles (`pnpm-lock.yaml`, `yarn.lock`, `package-lock.json`, `packages.lock.json`, `poetry.lock`, `uv.lock`, `go.sum`, `Cargo.lock`) | Package manager and exact restore command |
| `global.json`, `*.csproj` `TargetFramework`, `Directory.Build.props` | .NET SDK version and workloads |
| `.python-version`, `pyproject.toml`, `requirements*.txt` | Python version and tooling (pip, uv, poetry) |
| `go.mod`, `rust-toolchain.toml`, `.java-version`, Gradle/Maven wrappers | Other SDK versions |
| `.tool-versions`, `mise.toml`, `.devcontainer/`, `Dockerfile` | Pinned tools developers already use (evidence only; do not adopt the mechanism) |
| `Makefile`, `Taskfile.yml`, `justfile`, `package.json` scripts | Build, test, lint, codegen commands and the CLIs they call |
| CI workflows | Setup steps, tool versions, services and env vars that CI needs |
| `.npmrc`, `nuget.config`, `pip.conf`, `.yarnrc.yml`, `settings.xml` | Private registries (see [registries.md](registries.md)) |
| `docker-compose.yml`, test containers | Services tests need (database, broker) |
| `.env.example`, `.env.sample`, config schemas | Environment variables |

## 2. Build the parity table

One row per requirement. Show it to the user when it contains anything that needs a
decision (secrets, services, skipped items).

| Requirement | Version / source | Needed for | Realization | Network hosts | Secret / variable |
| --- | --- | --- | --- | --- | --- |
| Node.js | 20.x from `.nvmrc` | build, test | install command or preinstalled check | registry, Node download host | none |
| pnpm | `packageManager` field | restore | `corepack enable && corepack install` | registry | none |
| .NET SDK | `global.json` | build, test | install script with `--jsonfile global.json` | SDK download host, NuGet | none |
| Private feed | `.npmrc` | restore | authenticated per [registries.md](registries.md) | feed hosts | identity or token |
| `API_BASE_URL` | `.env.example` | tests | non-sensitive default | none | variable (see platform module) |

Rules:

- Use the repository's versions and its own restore and build commands. Do not
  upgrade the application, change lockfiles or switch package managers.
- Prefer version managers the repository already uses (Corepack for pnpm/Yarn,
  `global.json` for .NET, the repository's Python tool); otherwise the vendor's
  official installer pinned to the required version.
- Check what the environment already provides before installing; skip what matches.
- Only what build, test, lint and the agreed debugging need. No editors, GUI tools or
  personal tooling.
- Services (databases, brokers): use what the platform supports (for example a
  container runtime, if available); otherwise document which tests the agent cannot
  run and why. Never point tests at shared environments without explicit consent.
- Tests or tools that need data or credentials the agent must not have: list them as
  skipped with the reason.

## 3. Classify environment variables

| Kind | Example | Where it goes |
| --- | --- | --- |
| Non-sensitive default needed for build/test | `NODE_ENV=test`, a public endpoint | Committed defaults (`.env.example`, test config) or the agent instructions; platform variables where the platform delivers them |
| Identifier for federated access | client ID, tenant ID | The platform's mechanism for values the agent can read (see platform module) |
| Credential (registry token, API key) | `NPM_TOKEN` | Platform secret, only if no federated option exists and the user agreed |
| Only for MCP servers | MCP API key | The platform's MCP-only secret mechanism |
| Production or personal values | real customer endpoints, personal tokens | Never |

## 4. Hand over

Give the platform module the parity table: it writes the instructions, network
allowlist, secrets and (self-hosted) provisioning. Verification then runs the
documented setup, restore, build, test and lint in a real agent session.

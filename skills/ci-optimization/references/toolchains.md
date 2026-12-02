# Toolchains, linters and build steps

Evaluate a tool change when the current command is a measured bottleneck. Check the pinned
binary, framework/runtime constraints and required behavior; measure whole-job feedback time,
not advertised command ratios. Keep the previous tool available until compatibility is proven.

## Tool candidates by ecosystem (not automatic drop-in replacements)

| Ecosystem   | Existing tool/work             | Candidate                                       | Verify before adopting                     |
| ----------- | ------------------------------ | ----------------------------------------------- | ------------------------------------------ |
| JS/TS lint  | ESLint                         | Oxlint, type-aware tools where supported        | File coverage, plugins/custom rules, ignores, severity |
| JS/TS fmt   | Prettier                       | Oxfmt, Biome                                    | Parsers/plugins, file types, check-only invocation |
| TS types    | `tsc`                          | Maintained native compilers, `bun check`         | Compiler/framework diagnostics, project references, declarations/emission |
| JS tests    | Jest                           | Vitest, `bun test`                              | Discovery, hooks/mocks/timers, transforms, isolation, coverage/reporters |
| JS install  | npm                            | pnpm, Bun                                      | Lockfile behavior, lifecycle scripts, native dependencies |
| JS bundling | webpack                        | Vite, Rspack, esbuild, tsdown                    | Framework/plugin support, artifact/configuration equivalence |
| E2E         | Playwright                     | Compatible forks such as Flashwright            | Isolation, timing/waits/assertions, browsers, traces, maintenance |
| Python      | flake8 + black + isort, pip     | Ruff, uv, pytest-xdist                          | Rule/plugin and lockfile parity; worker state |
| Rust        | Cold `cargo`, linker           | sccache, mold/lld, cargo-nextest                 | Targets/features, test inventory, cache compatibility |
| Go          | Uncached `go test`              | setup-go cache, gotestsum                       | Required race/platform coverage and actual cached work |
| .NET        | Repeated restore/build         | Reuse matching restore/build, bounded MSBuild workers | Exact configuration/framework/RID; `--no-build` only after matching build |
| Java/Kotlin | Gradle/Maven                   | Build/configuration cache, bounded parallelism | Task inputs, plugin cache support, worker memory |
| Any         | Full typecheck                 | Project graph/affected targets                  | Reverse dependencies and broad fallback on unknown inputs |

Adoption rule: trial on a bounded lane, measure time and prove required behavior before
replacing a required gate. Check command availability in the installed binary, not only in
current docs; a same-named package script can shadow a built-in. Framework/template checks
and declaration emission must remain covered even when a no-emit checker is faster.

## Make project rules executable

Turn mechanically checkable project rules into active lint/analyzer rules or CI checks.
Demonstrate one violation fails and compliant code passes. Keep semantic architecture/design
rules in review or behavioral tests when no sound automated equivalent exists:

> Automate rules that can be checked reliably; retain review for those that cannot.

Linter per language:

| Language   | Linter            | Notes                                              |
| ---------- | ----------------- | -------------------------------------------------- |
| JS/TS      | `oxlint`          | Start from `@cloudflare/oxlint-config` (builds on `@nkzw/oxlint-config`; type-aware rules via `tsrs`) |
| Python     | `ruff`            | Replaces flake8, isort, pyupgrade, black           |
| Rust       | `clippy`          | `-D warnings` in CI                                |
| Go         | `golangci-lint`   | Enable `govet`, `staticcheck`, `errcheck` at least |
| PHP        | `phpstan`         | Raise level incrementally                          |
| Swift      | `swiftlint`       |                                                    |
| Kotlin     | `ktlint`, `detekt`|                                                    |
| SQL        | `sqlfluff`        |                                                    |
| Dockerfile | `hadolint`        | Catches layer and apt mistakes                     |
| YAML       | `yamllint`        |                                                    |
| Workflows  | `actionlint`, `zizmor` | Syntax/expressions; security of workflow files |
| Shell      | `shellcheck`      |                                                    |
| C#/.NET    | Roslyn analyzers, StyleCop, `dotnet format --verify-no-changes` | Analyzers come from `Directory.Build.props`/package refs; confirm container and CI builds import them |

Caution: lint configs and "skills" from unknown sources have shipped with prompt injection
or key exfiltration. Prefer configs from large maintainers (Cloudflare, Biome, Astral) and
read any install script.

## Local-first checks

Deterministic failures (format, lint, a focused test, types where fast enough) should reach
the author before a remote round trip. Pre-commit or pre-push hooks for people and agents;
CI runs the same checks because a skipped hook is not proof.

## Profile the build before guessing

Look for repeated parsing/project creation, schema compilation, code generation and restore.
A conservative prefilter can skip provably irrelevant inputs before an expensive transform;
retain false positives and verify syntax/output equivalence rather than risk false negatives.

| Tool      | Profiler                                                                  |
| --------- | ------------------------------------------------------------------------- |
| Vite      | `vite build --profile`, plugin timing in the build report                 |
| webpack   | `speed-measure-webpack-plugin`, `--profile --json`                        |
| TypeScript| `tsc --extendedDiagnostics`, `--generateTrace`                            |
| .NET      | `dotnet build -bl` + MSBuild Structured Log Viewer                        |
| Rust      | `cargo build --timings`                                                   |
| Gradle    | `--profile`, `--scan`                                                     |
| Go        | `go build -x`, `go test -cpuprofile`                                      |
| Docker    | `--progress=plain`, `docker history`, `dive`                              |
| Node      | `node --cpu-prof`, `NODE_DEBUG`                                           |

Build once per process: a backend that compiles the app in `globalSetup` and hands the
result to every test file saves the compile per worker; an app built once per workflow and
shared as an artifact saves it per job.

## Prebuilt environments

When install + toolchain setup is a fixed 1–3 minutes per job, bake it: a dev container or
CI image with the SDKs, browsers and global tools installed, rebuilt weekly or on lockfile
change, and used as the job `container:` or as the runner image. Measure pull time against
the install time it replaces.

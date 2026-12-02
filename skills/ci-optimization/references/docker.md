# Container image builds

Two separate problems: a Dockerfile that invalidates too much on small changes, and a CI job
that throws the layer cache away between runs. Fix both; either one alone is worth little.

## Dockerfile layout

**Order layers by how often they change.** Base image → system packages → dependency manifests
→ dependency restore → source → build. A source edit must not re-run the restore.

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY tsconfig.json angular.json ./
COPY src ./src
RUN npm run build -- --output-path=/dist
```

Rules:

- Copy manifests alone first (`package.json` + lockfile, `*.csproj` + `Directory.*.props` +
  `nuget.config`, `go.mod` + `go.sum`, `requirements.txt`/`poetry.lock`/`uv.lock`,
  `Cargo.toml` + `Cargo.lock`, `pom.xml`/`build.gradle*`), restore, then copy source.
- Copy the **complete** restore graph, not just the project file: imported
  `Directory.Build.props/targets`, `Directory.Packages.props`, `NuGet.config`, `global.json`,
  lockfiles, generator inputs and whatever supplies RID/configuration properties. A
  Dockerfile that copies only the `.csproj` restores a different graph from the solution:
  repository-wide analyzers, warnings-as-errors and documentation generation silently
  vanish from the container build. Verify the analyzers actually load inside the image
  (one deliberate violation must fail the container build too).
- Copy only what the build reads. `COPY . .` makes a README edit rebuild the application.
  Keep a strict `.dockerignore`: `.git`, `node_modules`, `bin`, `obj`, `dist`, `target`,
  docs, tests the image does not run, IDE folders, the Dockerfiles themselves.
- One `COPY` per directory that changes at a different rate. Runtime config files that
  belong to a later stage (`nginx.conf`) are copied in that stage, not the build stage.
- After an explicit restore, build with `--no-restore` (.NET) or the equivalent, so the build
  step cannot silently repeat the restore when a layer misses.
- Restore with the same configuration you publish (`dotnet restore -p:Configuration=Release`
  when publishing Release) or the publish step restores again.
- Tests that run inside the image build belong in their own stage, so a test-only change
  does not invalidate the publish layers, and the runtime stage depends on the test stage
  only when tests must gate the image. Restore per consumer as well: the test project's
  manifests go into a stage derived from the app restore, so a test-dependency edit
  re-restores only the test graph:

```dockerfile
FROM sdk AS restore            # app + library manifests → dotnet restore app.csproj
FROM restore AS test-restore   # + test manifests → dotnet restore tests.csproj
FROM restore AS publish        # + app source → dotnet publish --no-restore
FROM test-restore AS test      # + app and test source → dotnet test --no-restore
COPY --from=publish /out /out  # the image now depends on green tests
FROM runtime                   # COPY --from=test /out .
```

  The split is a trade, not a free win: publish and test now compile the shared code twice,
  so a source-only change can get slightly slower (the two stages compete for CPU on a
  small runner) while test-only and config-only changes get much faster. Decide by the
  change mix the repository actually sees, and measure both scenarios before and after.

  Running tests in the Dockerfile gives caching but hides logs and cannot shard. If the
  suite is large, run tests in a CI job and keep the Dockerfile for building only. BuildKit
  builds only the stages the final target reaches: a Dockerfile that *contains* a test stage
  proves nothing unless the final target depends on it or CI builds it as an explicit
  `--target`. Check this again after every stage refactor.
- `--no-build` only when the exact tests, target frameworks, configuration and RID were
  already built in that stage; Debug/Release output is not reusable work. Test and publish
  outputs may legitimately differ; share package downloads rather than `bin`/`obj` across
  differing configurations.

- BuildKit cache mounts (`RUN --mount=type=cache,target=/root/.npm npm ci`, likewise for
  `/root/.nuget/packages`, `/root/.cache/pip`, `/go/pkg/mod`, `/usr/local/cargo/registry`)
  keep package stores across builds on the **same builder**. Their contents are not part of
  the exported layer cache, so on fresh hosted runners they need separate persistence; see
  "Where does the restore run?" below before adding them.
- System packages: one `RUN apt-get update && apt-get install -y --no-install-recommends …
  && rm -rf /var/lib/apt/lists/*`. Never a bare `apt-get update` layer.
- Pin base images by tag at least, by digest for cache stability and reproducibility. A
  moving `latest` invalidates everything whenever upstream publishes.
- Smaller runtime bases (slim, alpine, chiseled, distroless) pull and push faster; keep the
  SDK in the build stage only.
- Lint with `hadolint`; it catches most of the above.

**Verify locally before touching CI:** build twice and check that the second run reports
cached steps; then change one file per scenario (source, test, manifest, runtime config) and
record for each `RUN` step whether it was cached or executed, plus the wall time. Compare
against the same scenarios on the old Dockerfile, warm cache, same machine. Expect some
scenarios to get slower; the point is that the frequent ones get faster.

## Persisting the cache in CI (the part most pipelines miss)

A fresh hosted runner has no previous job's local layer cache. Dockerfile ordering can still
help within one job: several images on the same builder may share layers. Splitting them
onto fresh VMs can lose that reuse unless a persistent backend replaces it.

**Establish what actually runs before touching cache flags.** Inspect the builder driver,
Buildx/BuildKit versions, image store, context, platforms, targets, outputs and cache flags
of the real command; an action version alone does not tell you how it behaves on the current
runner image.

- `docker/build-push-action` defaults to the **Git context**: it reads the ref, so files
  changed or generated after checkout, including an edited `.dockerignore`, are ignored.
  Use an explicit path context (`context: .`) when those files are intended build inputs;
  keep the Git context when reproducibility from the ref is the point. Either way, verify
  which SHA was built.
- The `docker` driver loads final images into the daemon automatically; a
  `docker-container` builder leaves results in its cache unless an output is requested.
  `push: false` does not mean "no local image", and switching drivers can break existing
  `docker rmi` cleanup.
- `type=gha` needs the GitHub cache service API v2: the v1 API was retired in April 2025.
  Docker documents Buildx ≥ 0.21 and BuildKit ≥ 0.20 as minimums, plus Engine ≥ 28 with the
  containerd image store when using the `docker` driver. Treat these as historical
  minimums, not pins; old `build-push-action` majors and ad-hoc `docker build` calls predate
  them, so upgrade the action and add `setup-buildx-action` before adding a gha cache.

```yaml
- uses: docker/setup-buildx-action@v4
- uses: docker/build-push-action@v7
  with:
    context: .
    file: src/api/Dockerfile
    push: ${{ github.event_name != 'pull_request' }}
    tags: ${{ env.REGISTRY }}/api:${{ env.VERSION }}
    cache-from: type=gha,scope=api
    cache-to: type=gha,scope=api,mode=max
```

- `type=gha` stores layers in the Actions cache. Give each image/target/platform its own
  compatible scope; check the configured quota and eviction. Verify builder/driver support.
  Scopes keyed on the commit SHA never hit; a single mutable scope shared by concurrent
  writers races and loses layers.
- A cache hit can be slower than a cold build for large, low-reuse layers: compare
  restore + build + export against the cold time on a representative source change, not
  only on an unchanged rebuild.
- `mode=max` exports intermediate stages (restore layers), not only the final image layers.
  Measure its extra export cost against the restore/build work reused.
- `type=registry,ref=<registry>/api:buildcache,mode=max` stores the cache next to the image.
  Check registry quota, retention and storage/transfer cost. It can suit many images or
  large layers.
- `type=inline` embeds cache metadata in the pushed image; only `min` mode, so it misses
  intermediate stages. Fine for single-stage images.
- `type=local` with `actions/cache` works but grows unbounded; use `reset=true` or prune.
- Check event/ref/token/backend read/write behavior; prefer trusted writers and a correct
  miss fallback. `ignore-error=true` hides all cache-export failures, not just expected
  permission errors. Make optional cache failures visible; don't hide unexplained broken reuse.
- Multi-image repositories: `docker/bake-action` builds all targets from one HCL/compose
  file with per-target cache; or a matrix, one image per job (parallel, fresh disk each).
- Shared base stages across images (same SDK + same shared library restore) can be built once
  as an internal base image, pushed by digest, and used as `FROM` by the others.
- Don't cache whole images as `docker save` tarballs in `actions/cache`: the layer cache
  does the same job at layer granularity, and a multi-GB tarball restore is usually slower
  than the build it replaces. To hand a built image to another job in the same workflow,
  push it and pull by digest, or export it as an artifact.
- Prefer the official Docker actions (`docker/build-push-action`, `docker/bake-action`) over
  a manual `run: docker buildx build` step: the actions pass the Actions cache endpoint and
  token to BuildKit themselves, a plain shell step does not see those runtime variables and
  the `gha` export silently fails or needs extra plumbing. Passing
  `ghtoken=${{ github.token }}` lets BuildKit check cache entries via the API without
  hitting rate limits.

**Official references** (the exact inputs and current minimums live here, not in this file;
third-party helpers are named only where these pages recommend them, so judge their trust
from the source, not from this skill):

- Docker — Cache management with GitHub Actions (`gha`, registry, inline, local examples,
  write restrictions per event): <https://docs.docker.com/build/ci/github-actions/cache/>
- Docker — `gha` backend parameters (`scope`, `mode`, `timeout`, `ghtoken`, `version`):
  <https://docs.docker.com/build/cache/backends/gha/>
- Docker — registry backend: <https://docs.docker.com/build/cache/backends/registry/>
- Docker — cache mounts and layer optimization: <https://docs.docker.com/build/cache/optimize/>
- Docker — sharing a built image between jobs:
  <https://docs.docker.com/build/ci/github-actions/share-image-jobs/>
- Docker — multi-platform builds by digest + manifest merge:
  <https://docs.docker.com/build/ci/github-actions/multi-platform/>
- GitHub — dependency caching reference (`actions/cache`, access restrictions, quota and
  eviction): <https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching>
- GitHub — Actions limits (cache size per repository among them):
  <https://docs.github.com/en/actions/reference/limits>
- Official Docker actions, with their inputs: <https://github.com/docker/setup-buildx-action>,
  <https://github.com/docker/build-push-action>, <https://github.com/docker/bake-action>
  (many images from one bake/compose file with per-target cache),
  <https://github.com/docker/login-action>
- Persisting `RUN --mount=type=cache` contents on hosted runners (Docker's documented
  workaround, with the helper action it recommends and a full example):
  <https://docs.docker.com/build/ci/github-actions/cache/#cache-mounts>

## Where does the restore run? Which cache helps?

Package caches (`~/.npm`, `~/.nuget/packages`, pip, Go modules, Cargo registry) and layer
caches solve different problems, and only some of them reach a restore that runs inside the
image build. Pick by where the restore runs:

| Restore runs… | Cache that reaches it | Behavior | Choose when |
| --- | --- | --- | --- |
| As a job step (`npm ci`, `dotnet restore` on the runner) | `setup-*` cache or `actions/cache` on the package store (Node/Python opt-in: the installed tree, `references/github-actions.md`) | Incremental: a lockfile change downloads only new packages | The image copies prebuilt output, or tests/lint run outside Docker |
| Inside the Dockerfile, layer cache only | `cache-to`/`cache-from` with `mode=max` (gha or registry) | All-or-nothing: unchanged manifests reuse the whole restore layer; any manifest change restores cold | Default. Already free once layers are ordered and a backend is configured |
| Inside the Dockerfile, `RUN --mount=type=cache` | Builder-local state; on hosted runners only with explicit persistence (the cache-mount workaround Docker's Actions docs describe, or a persistent/remote builder) | Incremental like a job-level store, but adds an action, transfer time and trust surface | Manifest churn is high enough that cold restores dominate after the layer cache is in place |
| In the job, then `COPY` the store/`node_modules` into the image | Job-level cache + context copy | Incremental, but couples runner platform to image base (native modules, glibc vs musl, arch) | Pure-managed packages and identical platforms only; verify a native dependency before adopting |
| In a pre-warmed internal base image (`FROM registry/app-deps:<lockfile-hash>`) | Registry; rebuilt only when the lockfile changes | Zero restore time per image; one extra image to maintain | Many images share one dependency set |

Rules:

- Start with the layer cache row; measure how often the restore layer actually misses
  (manifest changes per week) before adding cache mounts or a dependency image.
- Verify a hit by the remaining restore time, not by the configured flag: a `CACHED` restore
  step in one job, or "Cache restored from key" followed by a full download, both mean the
  wrong thing is cached.
- Package stores keyed on lockfiles stay valid across source changes; keyed on project
  files alone (no lockfiles) they miss on every dependency edit, which is still better than
  no cache. Adding lockfiles to get better keys is a reviewed dependency change, not a
  speed tweak.
- Inside the Dockerfile, cache the store and reinstall from it; the job-level `node_modules`
  cache (`references/github-actions.md`) only serves restores that run as job steps. Never
  cache `bin`/`obj`.

## Build many images in parallel

A composite action or a job that runs `build-push-action` ten times builds the images one
after another: wall time is the sum, and retained images/layers accumulate on one disk.
Measure per-image duration, setup and reuse from the log, then trial fan-out or small groups:

```yaml
jobs:
  image:
    strategy:
      fail-fast: false
      matrix:
        include:
          - { name: web, file: apps/web/Dockerfile }
          - { name: api, file: services/api/Dockerfile }
          - { name: worker, file: services/worker/Dockerfile }
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v7
      - uses: docker/setup-buildx-action@v4
      - uses: docker/login-action@v4
        if: inputs.push == 'true'
        with: ...
      - uses: docker/build-push-action@v7
        with:
          file: ${{ matrix.file }}
          push: ${{ inputs.push }}
          tags: ${{ env.REGISTRY }}/${{ matrix.name }}:${{ env.VERSION }}
          cache-from: type=gha,scope=${{ matrix.name }}
          cache-to: type=gha,scope=${{ matrix.name }},mode=max
  images-ok:            # single required check for branch protection
    needs: image
    if: always()
    runs-on: ubuntu-slim
    steps:
      - run: test "${{ needs.image.result }}" = "success"
```

- Idealized wall time ≈ slowest image + setup, with enough available runners and comparable
  work. Queueing, lost shared layers, cold pulls and registry/cache traffic can dominate;
  benchmark equivalent work before claiming a gain.
- Runner time ≈ sum + N × setup before billing adjustments. Decide which
  the team is buying; for PR feedback it is almost always wall time.
- Each job has its own disk/memory, which reduces accumulation. A single image can still
  exhaust either. Preserve existing cleanup until peaks and remaining consumers establish
  that it can be removed; do not infer that a matrix eliminates all resource failures.
- A dynamic matrix from a paths filter builds only the images whose inputs changed
  (`references/github-actions.md`, Parallelization). Shared libraries map to every image
  that includes them.
- `fail-fast: false`: one broken image must not cancel the others' results.
- Jobs that need the image afterwards (an e2e job) pull it by digest or download an artifact
  (`outputs: type=docker,dest=…` + `upload-artifact`) rather than rebuilding.

**Alternative: `docker buildx bake` in one job.** A bake file (HCL, JSON or compose) with one
target per image builds all targets concurrently in a single builder, with per-target
`cache-from`/`cache-to`, and `docker/bake-action` drives it from one step. Setup is paid once
and shared stages (same SDK base, same shared-library restore) are deduplicated by BuildKit;
in exchange, every image shares one runner's CPU, memory and disk. Choose bake when images
are many and small, or when shared stages dominate; choose a matrix when images are large,
memory-hungry, or when the sequential job already hit disk or memory limits.

## Build once, promote by digest

Rebuilding the same source for the PR check, the preview deployment and the release pays the
build three times and deploys three different binaries. Build once, test that artifact, and
move its immutable digest through the lanes:

- Promote only when source, configuration, architecture, environment settings and
  qualification match; a PR merge-commit image is not automatically valid for a later
  default-branch SHA, and build-time environment baking makes promotion impossible until
  configuration moves to runtime.
- A changed-only release still needs a complete manifest: every unchanged image gets a
  known-compatible digest recorded with the release. Never let stale mutable tags
  masquerade as a coherent release.
- Verify provenance and permissions: the lane that pushes to the production registry must
  not be the lane that runs untrusted PR code with push credentials.
- Tag the digest, don't rebuild from the tag: `docker buildx imagetools create -t release:x
  registry/app@sha256:…` re-tags without a rebuild.

## Pushing and disk hygiene

- Inspect builder driver/store/output semantics. A `docker-container` builder normally needs
  explicit `load` for local consumers; the `docker` driver can load automatically. Changing
  drivers can invalidate existing cleanup assumptions. Avoid unnecessary local loads/exports.
- Release job-owned images after their last consumer/verified push where useful. Removing
  tags may not reclaim builder cache; pruning can destroy layers the next image needs.
  Cleanup after all images cannot prevent an earlier peak. Global prune is not appropriate
  on shared/self-hosted hosts; limit cleanup to owned resources on disposable runners. For
  a dedicated builder, bound the cache with a GC policy (`buildkitd.toml` `[worker.oci]`
  `gc = true`, `gckeepstorage`) instead of clearing it after each image.
- Before any prune, confirm consumers, pushes, artifact uploads and cache exports are
  complete; cleanup on failure cannot recover a run killed before the step ran, and a
  missing tag must not mask the original error.
- Multi-platform: build each platform on its native runner (amd64 and arm64 jobs), push by
  digest, then create the manifest list with `docker buildx imagetools create`. Avoid QEMU
  except for tiny images.

## Measuring

- `docker build --progress=plain` shows `CACHED` per step; `time` the whole build in the
  cold, warm, source-change and test-change scenarios.
- `docker history <image>` and `dive` show which layer is large and why.
- In CI, compare the build step's duration on a run with cache against a run without it
  (first run after a cache-key change is cold by definition; measure the second).
- Track image size: a smaller image pushes, pulls and starts faster on every deployment.

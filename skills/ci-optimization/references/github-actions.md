# GitHub Actions patterns

Concrete patterns for workflow YAML. Each heading maps to a rung of the ladder in `SKILL.md`.

## Triggers and concurrency (rung A)

**One run per event.** `on: [push, pull_request]` runs twice for every push to a PR branch.
Use `pull_request` for PRs and `push` only for the default branch and tags:

```yaml
on:
  pull_request:
  push:
    branches: [main]
    tags: ["v*"]
```

**Cancel superseded runs.** Group by workflow and ref; cancel on PRs, not on main, so every
default-branch commit still gets verified:

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

**Path filters that keep required checks reporting.** A workflow skipped by `on.paths` never
reports, so a required check stays "Expected" and blocks the merge. Either filter inside the
job (the job runs, decides in one second, and reports success) or use the paths filter plus a
tiny always-run job with the same check name. Job-level filtering:

```yaml
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      src: ${{ steps.filter.outputs.src }}
    steps:
      - uses: dorny/paths-filter@ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d # v4.0.3
        id: filter
        with:
          filters: |
            src:
              - "src/**"
              - "Dockerfile*"
  build:
    needs: changes
    if: needs.changes.outputs.src == 'true'
    runs-on: ubuntu-latest
    steps: ...
```

Prefer this over putting `if: steps.changes.outputs.src == 'true'` on every step of one job:
a skipped step still runs on an allocated runner, and a step that frees disk space before the
filter wastes a minute on every unrelated PR.

`dorny/paths-filter` is the common third-party filter action; pin it to a commit SHA like
any third-party action, or replace it with a dependency-free step
(`git diff --name-only "$BASE_SHA" "$HEAD_SHA"` against the event's merge base, mapped to
outputs in a few lines of shell or Python). The filter is only as good as its path map:
shared libraries, lockfiles, CI and action definitions must select every dependent job.

**Choose path filters for jobs, affected selection for dependency-aware tasks.**

- Use [`dorny/paths-filter`](https://github.com/dorny/paths-filter) when a small, explicit
  set of globs is enough to decide whether an independent job should run (for example,
  Terraform validation on changes to `infra/**` or its shared inputs). It reports which
  filters matched; it does not infer dependencies.
- In an existing Nx workspace, prefer [`nx affected`](https://nx.dev/docs/features/ci-features/affected)
  for builds, lint and tests that must follow project dependencies. For example, changing
  `libs/ui` can require checking `apps/shop` even when no file under `apps/shop` changed.
  With globs, you must encode that relationship yourself. Configure the correct Git base
  and head for CI and verify that Nx models shared inputs and downstream dependencies.
- The two can coexist: use path filters for independent jobs outside Nx and
  `nx affected -t lint test build` inside the Nx job. Do not put an app-directory-only
  filter in front of the Nx job: it can skip the job before Nx sees a shared change.
  Do not introduce Nx just for a handful of independent path guards. For a new affected
  selector, start in shadow mode and run the broader checks when the diff or graph is
  uncertain (see [Affected tests](tests.md)).

**Stage separation.** Decide which checks a PR actually needs before merge, which small
guards main needs on every push, and which broad validation can run on a schedule against a
named revision:

```yaml
on:
  pull_request:          # required answer for this change
  push:
    branches: [main]     # small smoke + protocol guards
  schedule:
    - cron: "0 * * * *"  # full matrix, release validation, CodeQL
  workflow_dispatch:
```

Rules for moved checks: the scheduled job records which commit it validated, its failures go
to someone who can fix them, and release gates attach to the version being shipped. An old
green run is not proof for a newer commit.

**Admission delay for expensive main pushes.** When agents or busy teams push several times a
minute, a small admission/gate job can delay a more expensive downstream job. A `sleep` step
already occupies its own runner; it cannot delay allocation of that same runner. Use only
when completion/cancellation semantics permit it, not as a default delay on PR feedback.

**Review bots and heavy scans.** Give automated code review one pass per PR and re-runs on
request. Move CodeQL and similar scans off every push to a schedule with result reuse for
unchanged categories; keep the PR security checks that are required.

## Checkout (rung C)

- `actions/checkout` defaults to `fetch-depth: 1`. Keep it unless the job needs history.
- Diff-based selection needs the merge base. Use a blobless clone instead of full history:
  `fetch-depth: 0` + `filter: blob:none`, or fetch only the base ref
  (`git fetch --depth=1 origin $BASE_SHA`).
- `submodules: false` unless used; `sparse-checkout` for monorepo jobs that touch one folder.
- `persist-credentials: false` unless a later step pushes.

## Dependency caching (rung C)

**Use the setup action's cache first.** `setup-node` (`cache: npm|pnpm|yarn`), `setup-python`
(`cache: pip|poetry|pipenv`), `setup-go` (on by default), `setup-java` (`cache: gradle|maven`),
`setup-dotnet` (`cache: true`, needs `packages.lock.json`). These cache the package store and
key it on the lockfile. This is GitHub's documented approach and the default for every
ecosystem, Node included:

```yaml
- uses: actions/setup-node@v7
  with:
    node-version-file: .nvmrc
    cache: npm
- run: npm ci --no-audit --no-fund
```

`setup-node` caches only the store (`~/.npm`, the pnpm or Yarn store) and by design never
`node_modules` (<https://github.com/actions/setup-node#caching-global-packages-data>), so
`npm ci` still runs on every hit, building `node_modules` from local archives instead of
the registry. Since v5 it also caches npm automatically when `package.json` declares
`packageManager`; set `package-manager-cache: false` only where no cache is wanted.

### Opt-in: cache `node_modules` (recommend, then ask; Node and Python only)

GitHub advises against caching `node_modules` because "it can break across Node versions
and won't work with `npm ci`" (<https://github.com/actions/cache/blob/main/examples.md#node---npm>).
This option is faster but more complex and harder to read than the default, so it is the
user's choice, like switching runner providers. Recommend it only when a measurement shows
the install is a relevant share of the job's time (typically pipelines targeting a few
minutes, run often). Trial it once on a separate branch to measure the saving per job, then
present that number, the extra workflow steps, GitHub's warning and the fallback, and ask
before changing the real workflow (`SKILL.md`, Workflow step 6). Restoring the installed tree and skipping the install is faster
because most install time goes into writing tens of thousands of files, and `npm ci`
deletes and rewrites `node_modules` on every run. The setup below handles both of GitHub's
reasons: the Node version, OS and architecture are part of the key, and `npm ci` runs only
on a miss, when there is no tree to delete. Measure both variants on the project before
claiming a gain.

Why this exists for Node and Python but not for NuGet, Maven, Gradle, Go or Cargo: npm and
pip copy every package out of the store into a project-local tree (`node_modules`, `.venv`)
and build native code for the current runtime (npm install scripts, pip source builds); a
`.venv` also links to its interpreter by absolute path. That copy is the slow part, so
caching the tree can save real time, but it is only valid for the exact runtime version, OS
and architecture. The other ecosystems build directly from the shared store: `dotnet
restore` or Gradle only write small metadata that points into it, so there is no large copy
to skip and nothing runtime-specific to go stale. Their store cache already is the fast
option.

```yaml
- uses: actions/setup-node@v7
  id: node
  with:
    node-version-file: .nvmrc
    package-manager-cache: false
- name: OS release for the cache key
  id: os
  shell: bash
  run: |
    if [ -r /etc/os-release ]; then . /etc/os-release; echo "release=$ID-$VERSION_ID" >> "$GITHUB_OUTPUT"
    else echo "release=$ImageOS" >> "$GITHUB_OUTPUT"; fi
- uses: actions/cache@v6
  id: node-modules
  with:
    path: node_modules
    key: node-modules-${{ steps.os.outputs.release }}-${{ runner.arch }}-node${{ steps.node.outputs.node-version }}-${{ hashFiles('package-lock.json') }}
- if: steps.node-modules.outputs.cache-hit != 'true'
  run: npm ci --no-audit --no-fund
```

#### Choosing the key

A store cache holds downloaded archives that work on any runtime, so its key only needs the
lockfile. A `node_modules` (or `.venv`) cache holds the installed result, including native
code compiled during the install (`node-gyp` addons such as `better-sqlite3`, `bcrypt` or
`sharp`, prebuilt binaries picked for one platform, pip source builds). That result is only
valid on the runtime it was built on, so the key must contain everything the installed
result depends on. Every part also costs one cache miss when it changes, which is the
intended behavior: one slower run that installs and saves a fresh tree.

| Key part | Example | Why it is in the key | What happens without it |
| --- | --- | --- | --- |
| OS and OS release | `ubuntu-24.04`, `alpine-3.20` | Native binaries link against the system C library. `runner.os` is only `Linux`, so without the release, jobs on different images share one cache: a matrix over Ubuntu versions, a `container:` job next to a runner job, Alpine next to Debian. Binaries built on an older glibc run on a newer one, so a plain `ubuntu-latest` upgrade is harmless; the reverse and glibc vs musl are not | Alpine restoring a glibc tree: `Error relocating … symbol not found`. An older image restoring a tree compiled on a newer one: `` version `GLIBC_2.33' not found `` |
| CPU architecture | `X64`, `ARM64` | Native binaries are compiled for one instruction set | Wrong-architecture binaries when moving to arm64 runners |
| Exact Node version | `node20.18.1` | Each Node major has its own native ABI (`NODE_MODULE_VERSION`: 18=108, 20=115, 22=127, 24=137); the exact version is the safe choice and costs one miss per Node release. With `.nvmrc` set to `20`, the resolved version changes silently, so read it from the `setup-node` output | "compiled against a different Node.js version using NODE_MODULE_VERSION 108. This version of Node.js requires NODE_MODULE_VERSION 115" after a Node upgrade |
| Lockfile hash | `hashFiles('package-lock.json')` | Defines which packages are installed | Stale or missing packages after a dependency change |
| Extra install inputs, when present | `.npmrc`, `patches/` | Change what gets installed or patched | Old registry settings or unpatched packages |

How to get the parts: the `setup-node` output `node-version` gives the exact resolved
version. The OS step reads `/etc/os-release` on Linux, which on `container:` jobs is the
container's OS, so a `container:` job is covered too (glibc vs musl). It falls back to the
`ImageOS` variable of GitHub-hosted macOS and Windows runners (`macos15`, `win25`); on
self-hosted macOS or Windows runners, put the OS version in the key yourself. `setup-python`
does the same for its pip cache: it adds the Linux distribution and release to the key
because pip can build native wheels. A missing part does not heal by itself; see the
fallback rule below.

Rules:

- No `restore-keys`, and skip the install only on an exact hit (`cache-hit == 'true'`). A
  miss runs `npm ci` and the post step saves the new tree under the new key. If partial
  hits are wanted, the install cannot be skipped: run `pnpm install --frozen-lockfile`, or
  `npm install` followed by `git diff --exit-code package-lock.json` (`npm install` keeps
  the existing tree but does not fail on a lockfile mismatch).
- Keep `setup-node`'s store cache off: no `cache:` input and `package-manager-cache: false`.
  Otherwise every run downloads a second archive.
- Install scripts that write outside `node_modules` are skipped on a hit. Cache their
  directories under the same key (`~/.cache/Cypress`, `~/.cache/ms-playwright`,
  `~/.cache/puppeteer`) or run their install command (`npx cypress install`).
- Workspaces: cache every `node_modules` (`path: '**/node_modules'`) under the root lockfile.
- A restored tree is code that runs in the job. Same trust rules as every other cache:
  restore-only for untrusted work, write from trusted workflows.
- Go back to the default store cache when the opt-in causes problems: native-module or
  missing-binary errors that a fuller key does not fix, a tree so large that restore is not
  faster than install, or eviction that makes hits rare. A broken cache does not heal while
  its key is unchanged; delete it (`gh cache delete <key>`) or change the key prefix.
- Python: same rules and key for `.venv`, with the exact Python version
  (`setup-python` output `python-version`) instead of the Node version; the pip/uv cache via
  `setup-python` stays the default.
- Restores inside a Dockerfile follow `references/docker.md` instead.

**NuGet, Maven, Gradle, Go and Cargo have no opt-in.** NuGet (`~/.nuget/packages`) and the
others have no separate installed tree to cache: the store is what the build uses, restore
stays incremental and is safe across SDK, OS and architecture changes. Use the `setup-*`
cache or `actions/cache` on the store, and never cache build output (`bin`/`obj`,
`target`).

### Store caches and rules for every cache

**`actions/cache` for everything else.** Key on the lockfile, add `restore-keys` for partial
hits, and cache the download/store directory rather than build output that changes every
commit:

```yaml
- uses: actions/cache@v6
  with:
    path: ~/.nuget/packages
    key: nuget-${{ runner.os }}-${{ hashFiles('**/*.csproj', '**/Directory.Packages.props') }}
    restore-keys: nuget-${{ runner.os }}-
```

Rules that make hits real:

- Check the repository's configured cache quota and retention/eviction rules (10 GB is a
  default, not a universal maximum). An often-evicted cache may provide little reuse. Check
  `gh api repos/{owner}/{repo}/actions/cache/usage` and `gh cache list`.
- PR runs can restore caches from the default branch but not from other PRs. Warm the cache
  on `push` to main so every new PR starts with a hit.
- Access depends on event/ref/token/backend policy. A restore-only policy for untrusted
  work is a deliberate design choice, not a universal restriction of an event name. Never
  use privileged default-branch events to run untrusted code merely to populate a cache.
- Verify in the log: "Cache restored from key …" and the remaining install time. A hit
  followed by a 3-minute `npm install` means the wrong directory is cached.
- Split `actions/cache/restore` and `actions/cache/save` when the save should happen even if
  tests fail, or should be skipped on PRs from forks.
- Installed trees (`node_modules`, `.venv`) need the runtime version, OS and architecture in
  the key and no `restore-keys` (see "Opt-in: cache `node_modules`" above).
- Treat caches as untrusted input when an untrusted job could write them. Restore-only for
  fork PRs; write from trusted workflows.

**Install flags that save seconds every run:** `npm ci --no-audit --no-fund --prefer-offline`,
`pnpm install --frozen-lockfile`, `pip install --no-deps -r requirements.txt` with a lockfile
(or `uv sync`), `dotnet restore` once then `--no-restore` on build/test/publish
(`--locked-mode` only where valid `packages.lock.json` files and an update process exist),
`DOTNET_CLI_TELEMETRY_OPTOUT=1`, `DOTNET_NOLOGO=1`, `DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1`.
A speed task is not permission to change dependency resolution: adding lockfiles or locked
restores is its own reviewed change.

**Job-level caches do not reach a restore that runs inside a Dockerfile.** `setup-node`,
`setup-dotnet` and `actions/cache` populate directories on the runner; a `RUN npm ci` or
`RUN dotnet restore` inside BuildKit never sees them. Decide first where the restore runs,
then pick the cache: `references/docker.md`, "Where does the restore run?".

**Nothing is mounted into a hosted runner.** Every Actions cache is a tarball downloaded at
job start and uploaded at the end, so restore time grows with cache size: a multi-GB store
can take longer to restore than the install it replaces. Measure restore + remaining install
against the cold install. Persistent volumes that are attached rather than downloaded exist
only on self-hosted runners or with third-party runner providers (a spend decision).

## Jobs and artifacts (rung D)

- `needs` only where an output is consumed. Every edge is critical-path length.
- Build once, then share: `actions/upload-artifact` + `download-artifact`, or a pushed image
  by digest. Artifacts cost upload/download time; for small outputs a rebuild can be cheaper.
- Always set `timeout-minutes` per job. A hung job on a 6-hour default timeout is the most
  expensive job in the account.
- Reusable workflows (`workflow_call`) and composite actions remove copy-pasted setup, which
  is where stale cache keys and missing timeouts hide. A composite action that loops over
  ten builds is still one job: it cannot parallelize. Put the loop in a matrix instead and
  call the composite action once per item.
- Pin third-party actions to a commit SHA; keep first-party actions on major tags.
- Use the latest major of every action you add or touch, in workflows and in examples
  (`gh release view -R <owner>/<repo> --json tagName`). Read the release notes for removed
  inputs and runtime requirements before bumping; report outdated majors found in an audit
  (old majors run on deprecated Node runtimes and miss cache/backend fixes).
- Write timings to `$GITHUB_STEP_SUMMARY` for the steps you are optimizing so the next person
  does not need to parse logs.

## Parallelization (rung E)

Steps inside a job always run one after another. Parallelism comes from jobs (independent
jobs or a `matrix`) or from tools inside a step (test workers, `buildx bake`, `make -j`).

**Find the critical path first.** Wall time of a workflow = queue time + the longest chain of
`needs` edges. List jobs with their durations, draw the chain, and work on the longest job in
it; shortening a job outside the chain changes nothing for the author waiting.

**Independent checks start together.**

```yaml
jobs:
  lint: ...
  typecheck: ...
  unit: ...
  build: ...         # no `needs` on lint: build starts at t=0, not after lint
```

Serialize only when a cheap gate fails often enough to pay back the delay it adds to every
green run. When each job is short, measure the alternative: one job with one install
running the four commands can beat four jobs that each pay 90 s of setup.

**N similar builds: a matrix, one item per job.**

```yaml
jobs:
  image:
    strategy:
      fail-fast: false
      matrix:
        name: [web, api, worker, scheduler, notifications, reports]
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v7
      - uses: ./.github/actions/build-image      # the per-image steps, once
        with:
          name: ${{ matrix.name }}
```

Ideal model: wall time approaches the slowest item plus setup when enough runners are
available. Each job has its own disk/RAM/CPU, reducing accumulation on one runner, but one
image may still exceed its limits. Queue time, cache/registry traffic and lost within-job
layer reuse can reduce the gain. Cost model: runner time ≈ sum of items + N × setup, so
a matrix of ten 30-second items
with 60 s setup each is slower in total minutes than one job — fine when wall time is the
goal, not when the account is minute-constrained.

**Dynamic matrix: only the affected items.**

```yaml
jobs:
  plan:
    runs-on: ubuntu-latest
    outputs:
      images: ${{ steps.set.outputs.images }}
    steps:
      - uses: actions/checkout@v7
      - uses: dorny/paths-filter@ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d # v4.0.3
        id: filter
        with:
          filters: |
            web: [apps/web/**]
            api: [services/api/**, libs/**]
            worker: [services/worker/**, libs/**]
      - id: set
        env:
          CHANGED_IMAGES: ${{ steps.filter.outputs.changes }}
        run: |
          python3 - <<'PY'
          import json, os
          images = json.loads(os.environ["CHANGED_IMAGES"])
          if (not isinstance(images, list)
              or any(not isinstance(name, str) or name not in {"web", "api", "worker"} for name in images)
              or len(images) != len(set(images))):
              raise SystemExit("Invalid image plan")
          with open(os.environ["GITHUB_OUTPUT"], "a") as output:
              output.write("images=" + json.dumps(images, separators=(",", ":")) + "\n")
          PY
  image:
    needs: plan
    if: needs.plan.result == 'success' && needs.plan.outputs.images != '[]'
    strategy:
      fail-fast: false
      matrix:
        name: ${{ fromJSON(needs.plan.outputs.images) }}
    ...
```

Shared inputs (a shared library, the base Dockerfile, the lockfile, CI config) must map to
every dependent item; the path map above is only illustrative. Include those dependencies
and event-appropriate diff/base handling in the real planner. When uncertain, build everything.

**Fan in to one required check.** Branch protection wants a stable check name, and a matrix
produces one check per item. Add an aggregate job and make only that one required:

```yaml
  images-ok:
    needs: [plan, image]
    if: always()
    runs-on: ubuntu-slim
    steps:
      - name: Validate image result against the plan
        env:
          PLAN_RESULT: ${{ needs.plan.result }}
          IMAGES_JSON: ${{ needs.plan.outputs.images }}
          IMAGE_RESULT: ${{ needs.image.result }}
        run: |
          python3 - <<'PY'
          import json, os
          if os.environ["PLAN_RESULT"] != "success":
              raise SystemExit("Image planner did not succeed")
          images = json.loads(os.environ["IMAGES_JSON"])
          if (not isinstance(images, list)
              or any(not isinstance(name, str) or not name for name in images)
              or len(images) != len(set(images))):
              raise SystemExit("Invalid image plan")
          expected = "success" if images else "skipped"
          if os.environ["IMAGE_RESULT"] != expected:
              raise SystemExit("Image result does not match the valid plan")
          PY
```

A "planning job" is the upstream `plan` job: it determines the affected images and emits
the matrix. It must succeed even for an intentionally empty plan. A failed/cancelled planner,
missing/malformed output, failed/cancelled image job or unexpected skip must fail the gate.
Validate those paths, plus `success + [] + skipped` and `success + nonempty + success`.

**Caps and limits.**

- `strategy.max-parallel` caps the fan-out when items share a resource (registry rate
  limit, one test database, a license server) or when the account's concurrency limit would
  make the rest queue anyway. Hosted-runner concurrency is a per-account total (roughly
  20 on Free up to several hundred on Enterprise; check the docs for the plan). A matrix of
  40 on a 20-slot account runs in two waves and blocks every other workflow meanwhile.
- `fail-fast: false` for tests and image builds (see every failure); `true` where one failure
  makes the rest pointless.
- `concurrency` groups serialize deployments to the same environment while builds stay
  parallel.

**Parallelism inside one job.** Cheaper than a matrix because setup is paid once, but it
shares one runner's CPU, memory and disk — the sequential-loop-in-one-job failure mode with
more pressure. Use it for items that are small relative to setup:

- `docker buildx bake` builds every target of a bake/compose file concurrently in one builder
  (`docker/bake-action`), with per-target cache.
- Test runners: workers = `nproc`; shards still go to separate jobs.
- Shell: `xargs -P "$(nproc)"`, or background processes with `&` and `wait`; remember
  `set -e` does not catch failures of backgrounded commands, so check `wait $pid` exit codes.
- Build tools: `make -j`, `cargo build` (parallel by default), `dotnet build -m`, Gradle
  `--parallel`, `pnpm -r --parallel`, `nx run-many --parallel`.

**Deploys.** Independent services deploy in parallel (matrix over services, or
`helm upgrade --wait` in background processes), serialized per environment through a
`concurrency` group; a smoke test fans in afterwards.

## Runners (rung E)

Standard GitHub-hosted Linux runners: ~14 GB of free SSD, 2–4 vCPU and 8–16 GB RAM depending
on plan and repository visibility, plus a 1-vCPU `ubuntu-slim` label for lightweight jobs.
Check the current table in the GitHub docs before sizing.

- Tiny jobs (labelers, path filters, status checks): `ubuntu-slim` or the smallest label.
- Memory-heavy jobs (webpack/Angular builds, large .NET solutions, many Docker builds):
  larger runners (`ubuntu-latest-8-cores`-style labels configured by the org) or third-party
  runners (Blacksmith, Depot, Namespace, Runtime, boat.dev) that bill per second and start
  warm. Compare cost × time, not just price. Size after removing waste and benchmark
  equivalent work on the actual runner class; paid or third-party runners need spend
  approval and a measured benefit, not a marketing ratio.
- arm64 images: build on an arm64 runner (`ubuntu-24.04-arm` and larger-runner equivalents)
  instead of QEMU emulation, then merge manifests. Emulated builds are 5–20× slower.
- Self-hosted runners keep caches and images warm but need patching, isolation and capacity.

### Moving off GitHub-hosted runners (recommend, then ask)

Switching to a third-party runner provider (Blacksmith, Depot, Namespace, WarpBuild, Ubicloud
and others) or to self-hosted runners is beyond optimization: code and secrets run on another
vendor's machines, which brings a contract, billing and app installation. Recommend it only
when the evidence supports it, and ask the user before changing any `runs-on:` label.

- Recommend it when, after removing waste, the critical path is still bound by CPU, disk,
  network or queue time on GitHub-hosted runners, or when the per-minute cost dominates.
- Use [RunnersBench](https://runnersbench.com/) as a shortlist source. It runs the same
  benchmark weekly on many providers (CPU, memory, disk, download, `actions/cache`, cold and
  cached Docker builds, a Redis build, queue time, price per build). Read the metric that
  matches the bottleneck, not the overall ranking.
- Its numbers are a synthetic workload at one size (4 vCPU Linux, smallest Apple Silicon
  Mac); compliance claims are the providers' own statements. Confirm with a trial of the
  repository's own slowest job on the shortlisted runner.
- Check billing granularity: per-minute providers round every job up, which matters for many
  short jobs; per-second providers do not.
- Check what the user's organization needs: data residency, compliance, network access to
  private resources, IP allowlists, macOS/arm64 availability and the GitHub plan's included
  minutes that would go unused.
- In the recommendation, name the expected gain as a hypothesis, the cost estimate, the
  trial plan and the rollback (switch the label back).

## Disk, memory and CPU limits (rung F)

Standard runners run out of resources on real workloads. Diagnose the failure class first;
each class has its own evidence and its own experiment, and a guess in the wrong class
(bigger runner for a network wait, cleanup step for a mid-build peak) costs money for nothing.

| Symptom | Evidence to obtain | Experiment |
| --- | --- | --- |
| `No space left on device`, late build/export failure, `tar` errors | Free blocks **and inodes** on the actual Docker, temp and artifact mounts; layer/cache growth; when the peak occurs | Avoid local loads and duplicate exports, release results after their last consumer, split image groups, bound builder cache |
| Killed / exit 137, runtime heap failure | Cgroup OOM counters and peaks, kernel evidence if permitted, peak RSS, runtime heap diagnostics and configured limits | Reduce nested workers, cap concurrent images/stages, fix leaks; resize only if justified |
| Long build with high CPU load | Effective core quota, utilization/throttling, runnable workers, per-phase timing | Match workers to cores; parallelize across VMs or remove repeated compilation |
| Low CPU with long restore or push | Network, dependency, registry and cache timings, retries, artifact bytes | Improve reuse, context size or registry locality; more CPU will not fix waiting |
| Old failure, no logs left | Record the missing evidence explicitly; inspect workaround commits | Add low-overhead telemetry to an authorized future run; do not invent a root cause |

Exit 137 alone does not prove OOM; a timeout alone does not prove CPU exhaustion; a cleanup
commit proves someone had a problem, not which one.

**Read-only boundary diagnostics** (Linux runners; guard the Docker commands with an
availability check). Capture before the first heavy step, between phases, before and after
export or cleanup, and on failure:

```bash
date -u; nproc; free -m
df -h / "${RUNNER_TEMP:-/tmp}"; df -i / "${RUNNER_TEMP:-/tmp}"
docker system df; docker buildx du
```

A short sampling loop or `/usr/bin/time -v` reveals peaks that boundary readings miss;
`time -v` on the Docker CLI measures the client, not the BuildKit daemon, so sample the
worker or cgroup too. Effective cgroup limits can be lower than host `nproc` and RAM. Don't
let expensive `du` runs become the new bottleneck, don't dump environment variables or
container configuration, and preserve the original exit status when adding diagnostic
traps: a successful cleanup must never turn a failed build green.

**Disk decisions**

- Where is the space: final images, dangling/intermediate layers, BuildKit cache, package
  stores, workspaces or artifacts? Removing image tags may free little while cache still
  references the layers; pruning shared layers makes the next image slower.
- Cleanup after all images helps later steps, not a peak during image five. Prefer not
  loading, releasing each job-owned result after its verified push/last consumer, or
  separate disposable jobs. Bound the builder cache with a GC policy for a dedicated builder
  rather than clearing it after each image.
- Building many images sequentially in one job accumulates everything on one disk; a matrix
  gives each image its own runner, but a single large image can still exhaust it.
- Preserve existing cleanup (including tool-cache deletion) until measured headroom and a
  replacement are validated. Unconditional tool-cache deletion costs time and can remove
  SDKs a later step needs; gate it narrowly and inspect dedicated cleanup actions before
  adopting one. Never transplant it to self-hosted or shared runners.
- Inspect actual mounts before moving Docker's data root or workspaces; another mount is
  not guaranteed to have more room.
- Don't download artifacts the job does not use; set artifact `retention-days` low for
  intermediate outputs.

**Memory decisions**

- Cap worker counts to the runner: Jest/Vitest `--maxWorkers`/`--max-threads`, Playwright
  `workers`, `dotnet build -m:2`, `GOMAXPROCS`, Gradle `org.gradle.workers.max`. Test runners
  that default to "cores − 1" behave on laptops and thrash on 2-vCPU runners.
- Budget all levels together: matrix width × build processes × compiler/test workers ×
  BuildKit stage concurrency (`max-parallelism` via `buildkitd-config-inline` in
  `docker/setup-buildx-action`). Parallel jobs on separate VMs differ from parallel images
  on one VM.
- Adjust tool heap limits only within measured headroom, accounting for other processes.
  Raising a heap limit beyond available RAM makes kills worse, not rarer.
- Don't run a Compose stack, a build and a test suite on the same standard runner at once;
  split into jobs or move to a larger runner.
- A swap file (some cleanup actions can create one) turns an OOM kill into a slow job; use
  it as a bridge, not a fix.

**CPU decisions**

- Emulated architectures (QEMU) and software rendering for browsers burn CPU; use native
  runners and headless browsers with video/trace only on failure.
- A job pinned at 100% CPU for its whole duration is a candidate for a larger runner or a
  split; a job at 20% CPU is waiting on something, and a larger runner will not help.

## Observability

- Use the optional collector and interpretation in `references/history.md` for attempt/job
  elapsed times and data gaps. Obtain actual billed usage/rates separately if cost is in scope.
- `gh run rerun <id> --failed` reruns only failed jobs; use it instead of full reruns.
- Organization and enterprise owners have Actions usage metrics and performance metrics
  pages with queue time, run time and failure rate per workflow.
- Keep a short changelog of CI changes with their measured effect, so regressions have a
  starting point.

## Merge queue

With a merge queue, PR checks can be the minimum needed to review, and the queue runs the
full required set on the merged result. That moves the broad suite off every PR revision
without making it optional.

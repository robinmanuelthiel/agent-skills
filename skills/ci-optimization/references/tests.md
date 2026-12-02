# Test suites

Tests are usually the longest part of the critical path, and the part that grows fastest in
repositories where agents write code. Work in this order: delete waste, push tests down to
the cheapest level, cut per-test setup, select what the change can affect, then shard and
balance what remains.

## 1. Delete waste first

A test earns its place when it protects a behavior contract and a believable bug would make
it fail. Everything else is maintenance surface and CI minutes. Typical waste in agent-grown
suites: tests that restate the implementation, one test per trivial branch with fresh heavy
state each, duplicate assertions already implied by another, mocks of things that were never
going to be called, and suites that stay green when the behavior they name is broken.

Audit rule for each test: name the behavior it protects, name the bug that would fail it, and
name the single strongest owner for that contract. Remove duplicates slowest-first, and prove
each removal by breaking the behavior and watching a remaining test go red. Never delete the
only regression guard for a behavior to make a failure disappear.

Use repository-specific runtime/setup budgets where useful. Test-line counts and unchanged
coverage percentages alone do not establish useful protection, waste or a safe deletion.

## 2. Push each test down to the fastest level that proves it

Ladder, fastest first: pure function → service with fakes → route handler / component →
database round trip → browser. For each slow test, try the fastest rung that can prove the
same thing. What stays at a slow level:

| Level         | Stays for                                                     |
| ------------- | ------------------------------------------------------------- |
| Browser       | One journey per critical flow; what needs a real browser      |
| Route handler | Each status code once, wiring of each outside service         |
| Service       | Each outcome once, and what lands in the fakes                |
| Round trip    | SQL behavior, filter edges, locks                             |
| Pure function | Every decision, calculation, parse and edge case              |

Extract a pure function when a branch or calculation hides inside a service; test it there.

## 3. Price and cut setup

The setup cost sits at three levels. Put each cost at the highest level that can carry it:

| Level | Paid                 | Measure                            | Belongs here                                        |
| ----- | -------------------- | ---------------------------------- | --------------------------------------------------- |
| Run   | once per invocation  | whole setup and startup cost       | compile the app, migrate once and snapshot the DB   |
| File  | once per test file   | imports and `beforeAll` cost       | import the app, start it from the snapshot          |
| Test  | every test           | setup versus behavioral execution | one request, one call, one round trip               |

Fixes in order of preference:

1. Prepare once per run and copy per test (database template/snapshot, fixture template).
    Preserve isolation and measure preparation/copy cost.
2. Replace a real dependency with a fake where the test's level allows.
3. Share a real fixture across a file only when every test in it is read-only; document it.

Other setup wins: load the runtime once and reset state per test (`isolate: false` in Vitest
lanes that reset mocks and handles; keep isolation for process, DB and E2E lanes); narrow
fixtures that start only the parts of the app the test uses; warm-up moved into `beforeAll`
because tests also run shuffled; no `sleep` — wait for a condition; in-memory or tmpfs
databases for unit-level round trips; container reuse (Testcontainers reuse, one compose
stack per job, not per file).

Price a change before making it: new test count × per-test setup cost. Fresh expensive state
per example can increase CI time even if a many-core laptop barely changes.

## 4. Run only what the change can affect (PRs)

Select deterministically from the diff. Same revision, same diff, same rules → same
selection, with a recorded reason per selected file.

1. Changed test files always run.
2. Changed production files select their owning tests (sibling/directory convention or an
    explicit owner map) and the tests of every module that imports them (reverse imports,
    with package aliases resolved).
3. Fixtures, generated files and data read from disk need explicit owners or recorded
    dependencies (`addWatchFile`); "no import found" is not a reason to skip.
4. Shared, deleted, renamed, config, lockfile, CI or unknown inputs widen the selection to
    the full suite. Missing metadata rejects the narrowed plan rather than running nothing.
5. A fixed smoke set always runs.
6. Main pushes, scheduled runs and releases run the full suite; PRs get the selection. A
    repository variable switches selection off without a code change.

Validate before trusting: shadow mode (record what would be skipped while still running
everything) and backtests (restore the revision before a past bug, replay its diff, confirm
the selector picks the test that catches it and that the test fails). If history is unavailable,
start with shadow mode, representative change cases and deliberate faults; do not treat missing
history as permission to skip unknown dependencies.

Also select by language owner: a change touching only TypeScript inputs must not start the
Rust, Go or .NET toolchain and its tests; shared or unknown inputs keep both.

Tooling by ecosystem (all need the merge base available in the checkout):

| Ecosystem        | Options                                                                  |
| ---------------- | ------------------------------------------------------------------------ |
| JS/TS            | `vitest --changed origin/main`, `jest --changedSince=origin/main`, `nx affected -t test`, `turbo run test --filter=...[origin/main]`, custom planner on the import graph |
| Python           | `pytest-testmon`, `pytest --picked`, monorepo tools (Pants, Bazel)       |
| .NET             | `dotnet-affected`, project-graph filtering of `dotnet test` per changed project |
| Go               | Build/reverse the package graph (including test dependencies); select changed packages and transitive consumers; `go list -deps` alone is the wrong direction |
| Java/Kotlin      | Gradle incremental test + build cache, Bazel `rdeps`                     |
| Polyglot         | Bazel/Buck/Pants dependency graphs; or a diff → owners script             |

## 5. Shard, pack and balance

Sharding splits the suite into N batches; parallelism decides how many batches run at once.
They are different decisions.

- Too many shards: each job repeats checkout, install and startup for little work. Trial
  a few widths against actual setup cost, available concurrency and the feedback/cost goal.
- Balance by recorded time, not by file count. Record durations on main and use them to
  split: Playwright blob reporter + `merge-reports`, Jest custom `testSequencer` or
  `jest-split`/`split-tests` actions, Vitest `--shard` with a timings-based list,
  `pytest-split --durations-path`, CircleCI/Buildkite timing splits, Bazel `shard_count`.
  Use one timing snapshot per run, handle new/unknown tests conservatively, and verify each
  selected test runs exactly once per required configuration.
- Pack isolated suites separately (gateway, agent, DB) and everything else into fewer jobs.
- Inside a shard, workers = vCPU count; a database per worker; `fullyParallel` in Playwright
  so sharding happens at test level.

```yaml
strategy:
  fail-fast: false
  matrix:
    shard: [1, 2, 3, 4]
steps:
  - run: npx playwright test --shard=${{ matrix.shard }}/${{ strategy.job-total }}
```

## 6. Flaky tests

"Flaky" is a diagnosis, not a default. Classify each failed attempt first (product or test
error, resources, infrastructure, dependency or registry, cancellation); a same-SHA rerun
that passes may have had different external inputs, not a nondeterministic test. Retries
hide flakes and multiply cost (a retry re-pays setup). Track flake rate per test; quarantine
with a label and a deadline, fix the cause (shared state, timing, order), or delete. Reruns
in CI: `gh run rerun <id> --failed`, never the full workflow.

## 7. End-to-end and browser tests

- Fewer journeys: one per critical flow; push edge cases down to route or component tests.
- Run against a built app, not a dev server; headless; video and trace `retain-on-failure`.
- Reuse authentication state (Playwright `storageState`) instead of logging in per test.
- Cache the browser binaries keyed on the framework version (`~/.cache/ms-playwright`), or
  use the official Playwright container image.
- Flashwright is a Playwright-compatible fork, not guaranteed behavioral parity. Check its
  exact version's context recycling, animation waits, assertion timing and execution order;
  compatibility/isolation switches may change the gain. Validate required browsers, reports,
  traces and deliberately failing cases before replacing the runner.
- Mobile/desktop simulators: trim background services (for example SimSlim on iOS) without
  trimming the behavior under test.

## 8. Measure tests

- Slowest tests and files: `vitest run --reporter=verbose`, Jest `--verbose` with a reporter
  that prints durations, `pytest --durations=25`, `go test -json` + `gotestsum`, `dotnet test
  --logger trx` and parse durations, Playwright HTML/JSON report.
- Report CPU time (user + sys), not only wall time, when the laptop has more cores than CI.
- Put the before/after table (per category: count, total, slowest, over budget) in the PR.

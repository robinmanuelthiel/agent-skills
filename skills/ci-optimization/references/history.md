# Optional GitHub Actions history analysis

Use history when it helps the requested optimization. A new repository, inaccessible CI,
expired logs or another CI provider does not block the rest of the skill. Inspect/profile
the current build and use a bounded representative trial when authorized. The collector's
150-run default is a configurable sample target, not a prerequisite or a benchmark requirement.

## Collect

Requires Python 3.9+ and authenticated GitHub CLI. The helper makes only GET requests; it
does not rerun workflows, change caches or modify the repository. Raw evidence can contain
private code/logs, so use an empty private directory outside the skill and don't commit it.

```bash
python3 <skill-dir>/scripts/collect_actions.py \
  --repo OWNER/REPO --workflow build.yaml --limit 150 \
  --out <private-empty-evidence-directory> --logs failed \
  --build-job 'Build' --build-step 'Compile|Build images'
```

- Select the workflow by exact id, name, path or filename. Ambiguous names are rejected.
- Runs and jobs are paginated; each run's attempts `1..run_attempt` are collected. A rerun
  is not a new run, and looking only at the latest attempt loses failure/retry cost.
- `--build-job` and `--build-step` are repeatable **full-match regexes**, combined as OR
  within each flag. Match the actual names, including matrix suffixes where needed.
- Select steps that genuinely perform compilation/image construction, not an always-running
  action wrapper, path filter or successful gate whose internal build can still be skipped.
  An executed marker proves that selected work ran, not that all repository targets ran.
- Without selectors the helper still collects evidence but leaves successful build status
  unknown. With job selectors alone, a green job still does not prove compilation ran.
- `--logs none|failed|all` controls downloads. Inspect representative passing logs too when
  needed; nested composite-action phases are not visible in API step metadata.

### Without Python

When Python is unavailable, `gh` alone gives a first read-only look. Its built-in `--jq`
needs no separate `jq` install, also on Windows (adapt line continuations to the shell):

```bash
gh run list -R OWNER/REPO --workflow build.yaml --limit 50 \
  --json databaseId,attempt,conclusion,event,headBranch,createdAt
gh run view RUN_ID -R OWNER/REPO --json jobs \
  --jq '.jobs[] | .name as $j | .steps[] | select(.conclusion != "skipped")
        | [$j, .name, .startedAt, .completedAt] | @tsv'
```

`gh run view` shows the latest attempt unless `--attempt N` is given. This is enough to find
the slow job or step in a handful of runs. It does not classify executed versus skipped
builds or compute percentiles, so apply the rules below by hand and label the sample size.

## Output and interpretation

`manifest.json`, `runs.json` and `attempts.json` preserve collection context/raw evidence;
`jobs.json` and `steps.json` contain elapsed timings. `errors.json` preserves unavailable
metadata/logs, including expired logs. HTTP 410 is missing evidence, not success.

`baseline.json` includes:

- Requested/collected run counts, expected/complete attempts, date range, missing metadata
  and log-error count. The API's available total is in `manifest.json`. Collection does not
  imply human inspection; report the number actually inspected separately.
- Every attempt's outcome and classification: executed-build success, skipped-build success
  (**no-op candidate**), unknown, failed/cancelled, or unfinished/waiting. A jobless success,
  missing step inventory or missing selector match is unknown, not a zero-second build.
- p50/p90 for successful executed builds only, with sample count and the **nearest-rank**
  method (`sorted[ceil(p*n)-1]`). Missing timings are excluded, never filled with zero.
- Selected-job/step durations, and job cohorts separated by name, runner labels, event,
  branch, executed marker set and initial/rerun scope. Partial reruns are not full builds.
- A sum of observed unique-job seconds across attempts: runner wall time, **not** billed
  minutes or CPU time. Failed and retried jobs are already included; don't add them twice.

The aggregate build time is the span from the first selected executed job's `started_at`
to the last one's `completed_at`, including gaps. It is not the full workflow critical path
or time from change creation to required result. `updated_at` is never an end timestamp;
rerun metadata can retain an old start. Reconstruct dependencies and queue/approval delays
from workflow revisions and job boundaries. Job creation-to-start is only a dispatch proxy.

Check whether skipped builds were intended by a successful, valid plan before calling them
legitimate no-ops. Stratify by workflow/toolchain era, affected targets and cold/warm cache
state using raw data/logs. Similar mixed revisions and small samples can support an initial
ranking; they do not prove a change caused an improvement. State limits without blocking
the first useful experiment. A snapshot is non-atomic; reconcile active reruns if necessary.

### Config eras: never mix runs across a CI change

A sample that spans a workflow edit measures two different pipelines. Split the sample at the
change:

- Find the boundaries: `git log --follow -- .github/workflows/`, plus runner labels,
  toolchain pins and shared composite actions those workflows consume.
- When enough post-change runs exist, measure only those. When they do not, the numbers
  describe the previous configuration — label them as such, name the change and date, and
  re-audit once the new config has accumulated runs. Never present a previous-era figure as
  the current pipeline.
- Correlate timing shifts with these edits before attributing them to code or cache changes;
  a runner-image, matrix or toolchain change can dominate everything else.
- After an optimization merges, keep the pre-change sample as the "before" reference and
  verify against new post-change runs instead of extending the old sample.

## Read the attempts, not just the numbers

The collector gives counts and timings; the causes are in the logs and the history.

1. **Every failed or timed-out attempt:** read the error and its context, classify the
   cause (product/compiler/test, resources, infrastructure, dependency or registry,
   cancellation) and link run, attempt and job. Same-SHA reruns can still have different
   external inputs; "flaky" needs evidence.
2. **Representative passing runs:** fastest, typical, slowest, cold and warm cache, and the
   runs before and after relevant workflow changes. Open nested composite-action logs: one
   API step can hide ten image builds. Note actual cache hits, downloads, restores,
   compiles, tests, exports and pushes.
3. **Workaround history:** cleanup steps, retry loops, runner or concurrency changes.
   Correlate them with failures where logs still exist. A cleanup commit suggests someone
   hit a limit; it is not proof of OOM or disk exhaustion, and not a reason to keep or
   remove the cleanup without measuring.
4. **Coverage statement:** report `requested / available / inspected`, the date range,
   missing attempts, empty step inventories and unavailable logs. Collected is not
   inspected; say how many runs a human (or you) actually read.

## Refine classification offline

After reviewing actual step names, regenerate only `baseline.json` without network access:

```bash
python3 <skill-dir>/scripts/collect_actions.py \
  --out <existing-evidence-directory> --summarize-only \
  --build-job 'Build' --build-step 'Compile|Build images'
```

Do not bundle evidence, source histories or repository-specific findings with the skill.
Keep those in the repository's audit report; update the reusable procedure as new insights arise.

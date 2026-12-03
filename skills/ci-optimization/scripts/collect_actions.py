#!/usr/bin/env python3
"""Read-only GitHub Actions history snapshot. Requires Python 3.9+ and authenticated gh."""

import argparse
from collections import Counter, defaultdict
import datetime as dt
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path


def get(endpoint, binary=False):
    # GET only. Argument lists avoid shell interpretation of repository/workflow names.
    for retry in range(3):
        result = subprocess.run(
            ["gh", "api", "--method", "GET", endpoint], capture_output=True, timeout=120
        )
        if binary and result.returncode and b"pass --allow-escape-sequences" in result.stderr:
            # Some gh versions protect terminals from ANSI in logs. Capture bytes to a file,
            # never print them. Use the documented option only when that protection is hit.
            result = subprocess.run(
                ["gh", "api", "--allow-escape-sequences", "--method", "GET", endpoint],
                capture_output=True, timeout=120
            )
        if result.returncode == 0:
            return result.stdout if binary else json.loads(result.stdout)
        error = result.stderr.decode(errors="replace").strip()
        if retry < 2 and re.search(r"HTTP (429|50[0234])", error):
            time.sleep(2 ** (retry + 1))
            continue
        raise RuntimeError(error or "gh api failed")


def pages(endpoint, key):
    page = 1
    while True:
        data = get(f"{endpoint}?per_page=100&page={page}")
        values = data[key]
        yield from values
        if len(values) < 100:
            break
        page += 1


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def seconds(start, end):
    if not start or not end:
        return None
    try:
        value = (dt.datetime.fromisoformat(end.replace("Z", "+00:00"))
                 - dt.datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()
        return value if value >= 0 else None
    except (ValueError, TypeError):
        return None


def distribution(values):
    """Nearest-rank percentiles; missing timings never become zero-length samples."""
    values = sorted(value for value in values if value is not None)
    return {"samples": len(values),
            "p50_seconds": values[math.ceil(len(values) * .5) - 1] if values else None,
            "p90_seconds": values[math.ceil(len(values) * .9) - 1] if values else None}


def summarize(runs, attempts, errors, requested, build_jobs=(), build_steps=()):
    """Classify only explicit build markers. No DAG or intent inference from a green run."""
    job_patterns = [re.compile(pattern) for pattern in build_jobs]
    step_patterns = [re.compile(pattern) for pattern in build_steps]
    metadata_errors = {(error["run_id"], error["attempt"]) for error in errors
                       if error.get("stage") == "metadata"}
    run_index = {run["id"]: run for run in runs}
    expected = {(run["id"], number) for run in runs
                for number in range(1, run.get("run_attempt", 1) + 1)}
    complete, records, cohorts = set(), [], defaultdict(list)
    timed_job_ids, runner_seconds = set(), 0

    for attempt in attempts:
        key = (attempt["run_id"], attempt["attempt"])
        run = run_index.get(key[0], {})
        metadata = attempt.get("run") or {}
        jobs = attempt.get("jobs", [])
        metadata_complete = bool(metadata) and key not in metadata_errors
        if any(job.get("run_attempt", key[1]) != key[1] for job in jobs):
            metadata_complete = False
        if metadata_complete:
            complete.add(key)
        selected = []
        for job in jobs:
            duration = seconds(job.get("started_at"), job.get("completed_at"))
            if duration is not None and job["id"] not in timed_job_ids:
                timed_job_ids.add(job["id"])
                runner_seconds += duration
            if not any(p.fullmatch(job["name"]) for p in job_patterns):
                continue
            markers = [step for step in job.get("steps", [])
                       if any(p.fullmatch(step["name"]) for p in step_patterns)]
            # Job-only success is insufficient: an always-running job may skip its build.
            if job.get("conclusion") == "skipped":
                state = "skipped"
            elif markers and all(step.get("conclusion") == "skipped" for step in markers):
                state = "skipped"
            elif markers and any(step.get("conclusion") == "success" for step in markers) and all(
                    step.get("conclusion") in ("success", "skipped") for step in markers):
                state = "executed"
            else:
                state = "unknown"
            selected.append({"job_id": job["id"], "name": job["name"],
                             "url": job.get("html_url"), "labels": job.get("labels", []),
                             "conclusion": job.get("conclusion"), "build_state": state,
                             "started_at": job.get("started_at"),
                             "completed_at": job.get("completed_at"), "job_seconds": duration,
                             "steps": [{"name": step["name"], "conclusion": step.get("conclusion"),
                                        "seconds": seconds(step.get("started_at"), step.get("completed_at"))}
                                       for step in markers]})

        status, outcome = metadata.get("status"), metadata.get("conclusion")
        if not metadata_complete:
            category = "unknown_metadata"
        elif status != "completed":
            category = "unfinished_or_waiting"
        elif outcome != "success":
            category = outcome or "unknown_outcome"
        elif not selected or any(job["build_state"] == "unknown" for job in selected):
            category = "unknown_build"
        elif all(job["build_state"] == "skipped" for job in selected):
            category = "no_op_candidate"
        elif all(job["conclusion"] in ("success", "skipped") for job in selected):
            category = "executed_build_success"
        else:
            category = "unknown_build"

        executed = [job for job in selected if job["build_state"] == "executed"]
        # Rerun metadata can retain the original run start. Use observed job boundaries.
        span = None
        if executed and all(job["job_seconds"] is not None for job in executed):
            span = seconds(min(job["started_at"] for job in executed),
                           max(job["completed_at"] for job in executed))
        record = {"run_id": key[0], "attempt": key[1], "head_sha": metadata.get("head_sha", run.get("head_sha")),
                  "event": metadata.get("event", run.get("event")),
                  "branch": metadata.get("head_branch", run.get("head_branch")),
                  "url": metadata.get("html_url", run.get("html_url")),
                  "outcome": outcome, "classification": category,
                  "selected_build_span_seconds": span, "selected_jobs": selected}
        records.append(record)
        if category == "executed_build_success":
            # Keep different jobs, executed marker sets, runners and rerun scopes separate.
            for job in executed:
                cohort = (job["name"], tuple(sorted(job["labels"])), record["event"], record["branch"],
                          "initial" if key[1] == 1 else "rerun",
                          tuple(step["name"] for step in job["steps"] if step["conclusion"] == "success"))
                cohorts[cohort].append(job)

    counts = Counter(record["classification"] for record in records)
    missing = expected - complete
    dates = [run["created_at"] for run in runs if run.get("created_at")]
    return {
        "coverage": {"requested_runs": requested, "collected_runs": len(runs),
                     "expected_attempts": len(expected), "attempt_records": len(attempts),
                     "complete_metadata_attempts": len(expected & complete),
                     "runs_with_all_attempt_metadata": sum(
                         all((run["id"], n) in complete for n in range(1, run.get("run_attempt", 1) + 1))
                         for run in runs),
                     "oldest_run_created_at": min(dates) if dates else None,
                     "newest_run_created_at": max(dates) if dates else None,
                     "jobs_without_steps": sum(not job.get("steps") for attempt in attempts for job in attempt.get("jobs", [])),
                     "completed_jobs_without_valid_timing": sum(
                         job.get("status") == "completed" and seconds(job.get("started_at"), job.get("completed_at")) is None
                         for attempt in attempts for job in attempt.get("jobs", [])),
                     "missing_metadata_attempts": [{"run_id": key[0], "attempt": key[1]} for key in sorted(missing)],
                     "log_errors": sum(error.get("stage") == "log" for error in errors)},
        "selectors": {"build_job_fullmatch": list(build_jobs), "build_step_fullmatch": list(build_steps)},
        "percentile_method": "nearest rank: sorted values[ceil(p*n)-1]; seconds; missing values excluded",
        "attempt_classifications": dict(counts),
        "successful_executed_builds": distribution(
            record["selected_build_span_seconds"] for record in records
            if record["classification"] == "executed_build_success"),
        "successful_executed_builds_by_attempt_scope": {
            scope: distribution(record["selected_build_span_seconds"] for record in records
                                if record["classification"] == "executed_build_success"
                                and (record["attempt"] == 1) == (scope == "initial"))
            for scope in ("initial", "rerun")},
        "job_cohorts": [{"job": key[0], "runner_labels": list(key[1]), "event": key[2], "branch": key[3],
                         "attempt_scope": key[4], "executed_build_steps": list(key[5]),
                         "job_elapsed": distribution(job["job_seconds"] for job in jobs)}
                        for key, jobs in cohorts.items()],
        "observed_runner_seconds_all_attempts": runner_seconds,
        "timed_unique_jobs": len(timed_job_ids),
        "notes": [
            "Build markers must perform the actual build; an always-running wrapper can hide skipped compilation.",
            "No-op candidates require plan/gate review to establish that skipping was intentional and valid.",
            "A successful marker proves selected work ran, not that every repository target was built.",
            "Selected build span is first selected executed job start to last completion, including gaps; "
            "it is not the workflow DAG critical path or creation-to-required-result time. updated_at is never used.",
            "Aggregate samples can mix workloads/revisions. Inspect job cohorts and raw logs for workflow era, "
            "target set and cache state. Reruns may execute only a subset of the original jobs.",
            "Runner seconds are summed observed job wall time, not CPU time or billed minutes. "
            "Unavailable timings are omitted, not replaced by zero. Coverage describes collection, not human inspection.",
            "Jobless records and missing step inventories cannot establish executed builds or intentional no-ops."
        ],
        "attempts": records,
    }


def write_baseline(out, runs, attempts, errors, requested, args):
    baseline = summarize(runs, attempts, errors, requested, args.build_job, args.build_step)
    write_json(out / "baseline.json", baseline)
    print(json.dumps({key: baseline[key] for key in (
        "coverage", "attempt_classifications", "successful_executed_builds")}, indent=2))


def collect(args):
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Output must be an empty directory; preserve earlier snapshots separately.")
    root = f"repos/{args.repo}"
    repo = get(root)
    workflows = list(pages(f"{root}/actions/workflows", "workflows"))
    selected = [w for w in workflows if args.workflow in (
        str(w["id"]), w["name"], w["path"], Path(w["path"]).name
    )]
    if len(selected) != 1:
        raise ValueError("Workflow must match exactly one id, name, path or filename: "
                         + ", ".join(f"{w['id']}:{w['path']}" for w in workflows))
    workflow = selected[0]
    write_json(out / "repository.json", {k: repo.get(k) for k in (
        "full_name", "private", "default_branch", "html_url"
    )})
    write_json(out / "workflow.json", workflow)
    default_sha = get(f"{root}/commits/{repo['default_branch']}")["sha"]
    runs, seen = [], set()
    api_total = None
    page = 1
    while len(runs) < args.limit:
        data = get(f"{root}/actions/workflows/{workflow['id']}/runs?per_page=100&page={page}")
        if api_total is None:
            api_total = data["total_count"]
        for run in data["workflow_runs"]:
            if run["id"] not in seen:
                seen.add(run["id"])
                runs.append(run)
                if len(runs) == args.limit:
                    break
        if len(data["workflow_runs"]) < 100:
            break
        page += 1
    write_json(out / "runs.json", runs)
    attempts, errors, job_rows, step_rows = [], [], [], []
    for index, run in enumerate(runs, 1):
        print(f"[{index}/{len(runs)}] run {run['id']}, {run['run_attempt']} attempt(s)", flush=True)
        for number in range(1, run["run_attempt"] + 1):
            attempt = {"run_id": run["id"], "attempt": number, "run": None, "jobs": []}
            endpoint = f"{root}/actions/runs/{run['id']}/attempts/{number}"
            try:
                attempt["run"] = get(endpoint)
                attempt["jobs"] = list(pages(f"{endpoint}/jobs", "jobs"))
                if any(job.get("run_attempt", number) != number for job in attempt["jobs"]):
                    raise RuntimeError("Attempt jobs contain another attempt number; inspect snapshot consistency.")
            except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
                errors.append({"run_id": run["id"], "attempt": number, "stage": "metadata", "error": str(exc)})
            for job in attempt["jobs"]:
                row = {"run_id": run["id"], "attempt": number, "job_id": job["id"],
                       "name": job["name"], "status": job["status"],
                       "conclusion": job.get("conclusion"), "labels": job.get("labels", []),
                       "url": job.get("html_url"), "head_sha": run["head_sha"],
                       "event": run["event"], "branch": run["head_branch"],
                       "job_seconds": seconds(job.get("started_at"), job.get("completed_at")),
                       "created_to_start_seconds": seconds(job.get("created_at"), job.get("started_at"))}
                job_rows.append(row)
                for step in job.get("steps", []):
                    step_rows.append({**row, "step": step["name"], "number": step["number"],
                                      "step_conclusion": step.get("conclusion"),
                                      "step_seconds": seconds(step.get("started_at"), step.get("completed_at"))})
                want_log = args.logs == "all" or (args.logs == "failed" and job.get("conclusion")
                            in ("failure", "timed_out", "action_required", "startup_failure", "cancelled"))
                if want_log and job.get("status") == "completed":
                    try:
                        log_dir = out / "logs"
                        log_dir.mkdir(exist_ok=True)
                        (log_dir / f"{run['id']}-attempt-{number}-job-{job['id']}.log").write_bytes(
                            get(f"{root}/actions/jobs/{job['id']}/logs", binary=True))
                    except (RuntimeError, subprocess.TimeoutExpired) as exc:
                        errors.append({"run_id": run["id"], "attempt": number, "job_id": job["id"],
                                       "stage": "log", "error": str(exc)})
            attempts.append(attempt)
        # Checkpoint: API interruption must not discard the already collected evidence.
        write_json(out / "attempts.json", attempts)
        write_json(out / "errors.json", errors)
    write_json(out / "jobs.json", job_rows)
    write_json(out / "steps.json", step_rows)
    manifest = {"collected_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "repository": args.repo, "workflow_id": workflow["id"], "workflow_path": workflow["path"],
                "requested_runs": args.limit, "api_total_at_start": api_total, "collected_runs": len(runs),
                "default_branch_sha_at_start": default_sha,
                "expected_attempts": sum(run["run_attempt"] for run in runs),
                "collected_attempt_records": len(attempts), "collected_jobs": len(job_rows),
                "errors": len(errors), "logs_mode": args.logs,
                "coverage_note": "Fewer runs available than requested; cause not established."
                if len(runs) < args.limit else "Requested run count collected; logs may still be unavailable.",
                "timestamp_note": "Job/step seconds are elapsed wall time, not CPU time or billed minutes. "
                "created_to_start includes dispatch/provisioning; dependency waits require workflow DAG analysis. "
                "Rerun attempt metadata may include an earlier run start; inspect job timestamps. "
                "A snapshot is not atomic: newly created runs or reruns during collection may require reconciliation."}
    write_json(out / "manifest.json", manifest)
    write_baseline(out, runs, attempts, errors, args.limit, args)
    print(json.dumps(manifest, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", help="owner/repo (required for collection)")
    parser.add_argument("--workflow", help="Exact id, name, workflow path or filename (required for collection)")
    parser.add_argument("--limit", type=int, default=150)
    parser.add_argument("--out", required=True, help="Private output directory: empty for collection, existing for summary")
    parser.add_argument("--logs", choices=("none", "failed", "all"), default="failed")
    parser.add_argument("--build-job", action="append", default=[], help="Full-match regex for build job names; repeatable")
    parser.add_argument("--build-step", action="append", default=[], help="Full-match regex for actual build steps; repeatable")
    parser.add_argument("--summarize-only", action="store_true", help="Recompute baseline.json from --out; no network calls")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("Use a positive --limit")
    if not args.summarize_only and (not args.repo or not args.workflow or not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo)):
        parser.error("Collection requires --repo owner/repo and --workflow")
    if args.build_step and not args.build_job:
        parser.error("Use --build-job with --build-step")
    try:
        for pattern in args.build_job + args.build_step:
            re.compile(pattern)
    except re.error as exc:
        parser.error(f"Invalid build selector: {exc}")
    try:
        if args.summarize_only:
            out = Path(args.out).resolve()
            manifest = json.loads((out / "manifest.json").read_text())
            write_baseline(out, json.loads((out / "runs.json").read_text()),
                           json.loads((out / "attempts.json").read_text()),
                           json.loads((out / "errors.json").read_text()),
                           manifest.get("requested_runs", args.limit), args)
        else:
            collect(args)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"Collection incomplete: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

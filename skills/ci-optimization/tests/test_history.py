"""Offline regression tests: python3 -m unittest discover -s <skill-dir>/tests -v."""

from contextlib import redirect_stdout
import datetime as dt
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest
from unittest.mock import patch


SKILL = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("collector", SKILL / "scripts/collect_actions.py")
collector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(collector)


def timestamp(seconds):
    return (dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=seconds)).isoformat()


def run_record(number=1, attempts=1, outcome="success", status="completed"):
    return {"id": number, "run_attempt": attempts, "status": status, "conclusion": outcome,
            "created_at": timestamp(0), "updated_at": timestamp(86400 * 200),
            "head_sha": "fixture-sha", "event": "push", "head_branch": "main"}


def build_job(number=1, start=10, end=70, state="success", name="Build"):
    return {"id": number, "name": name, "status": "completed", "conclusion": state,
            "started_at": timestamp(start), "completed_at": timestamp(end), "labels": ["linux"],
            "steps": [{"name": "Compile", "number": 1, "conclusion": state,
                       "started_at": timestamp(start), "completed_at": timestamp(end)}]}


def attempt(run, number=1, jobs=None):
    return {"run_id": run["id"], "attempt": number, "run": run,
            "jobs": [build_job(run["id"] * 10 + number)] if jobs is None else jobs}


def summary(runs, attempts, errors=(), jobs=("Build",), steps=("Compile",)):
    return collector.summarize(runs, attempts, errors, 150, jobs, steps)


class BaselineTests(unittest.TestCase):
    def test_skips_unknowns_and_failures_do_not_pollute_build_percentiles(self):
        runs = [run_record(n) for n in range(1, 6)]
        jobs = [build_job(1), build_job(2, state="skipped"), build_job(3),
                build_job(4, state="failure"), build_job(5, name="Other job")]
        jobs[1]["conclusion"] = "success"  # Green wrapper, but actual compilation was skipped.
        jobs[2]["steps"] = []
        runs[3]["conclusion"] = "failure"
        result = summary(runs, [attempt(run, jobs=[job]) for run, job in zip(runs, jobs)])
        self.assertEqual(result["attempt_classifications"], {
            "executed_build_success": 1, "no_op_candidate": 1, "unknown_build": 2, "failure": 1})
        self.assertEqual(result["successful_executed_builds"], {
            "samples": 1, "p50_seconds": 60, "p90_seconds": 60})
        self.assertEqual(result["coverage"]["jobs_without_steps"], 1)

    def test_reruns_use_actual_job_boundaries_and_have_separate_cohorts(self):
        run = run_record(attempts=2)
        attempts = [attempt(run), attempt(run, 2, [build_job(12, start=86400, end=86490)])]
        result = summary([run], attempts)
        self.assertEqual(result["coverage"]["complete_metadata_attempts"], 2)
        self.assertEqual([r["selected_build_span_seconds"] for r in result["attempts"]], [60, 90])
        self.assertEqual(result["successful_executed_builds"]["p90_seconds"], 90)
        self.assertEqual([c["attempt_scope"] for c in result["job_cohorts"]], ["initial", "rerun"])
        self.assertEqual(result["observed_runner_seconds_all_attempts"], 150)

    def test_parallel_jobs_span_is_not_summed_runner_time(self):
        run = run_record()
        result = summary([run], [attempt(run, jobs=[build_job(1, 0, 100), build_job(2, 20, 80)])])
        self.assertEqual(result["successful_executed_builds"]["p50_seconds"], 100)
        self.assertEqual(result["observed_runner_seconds_all_attempts"], 160)

    def test_missing_metadata_excludes_attempt_but_expired_log_does_not(self):
        runs = [run_record(1, attempts=2), run_record(2)]
        errors = [{"run_id": 1, "attempt": 1, "stage": "metadata", "error": "HTTP 404"},
                  {"run_id": 2, "attempt": 1, "stage": "log", "error": "HTTP 410"}]
        result = summary(runs, [attempt(runs[0]), attempt(runs[1])], errors)
        self.assertEqual(result["successful_executed_builds"]["samples"], 1)
        self.assertEqual(result["coverage"]["log_errors"], 1)
        self.assertEqual(result["coverage"]["runs_with_all_attempt_metadata"], 1)
        self.assertEqual(len(result["coverage"]["missing_metadata_attempts"]), 2)

    def test_unknown_and_jobless_successes_are_not_zero_second_builds(self):
        run = run_record()
        for jobs in ([], [build_job()]):
            with self.subTest(jobs=jobs):
                result = summary([run], [attempt(run, jobs=jobs)], jobs=(), steps=())
                self.assertEqual(result["attempt_classifications"], {"unknown_build": 1})
                self.assertIsNone(result["successful_executed_builds"]["p50_seconds"])

    def test_missing_timestamps_are_omitted_not_zero(self):
        run = run_record()
        job = build_job()
        job["completed_at"] = None
        result = summary([run], [attempt(run, jobs=[job])])
        self.assertEqual(result["successful_executed_builds"]["samples"], 0)
        self.assertEqual(result["coverage"]["completed_jobs_without_valid_timing"], 1)

    def test_unfinished_and_cancelled_attempts_are_separate(self):
        runs = [run_record(1, outcome=None, status="queued"), run_record(2, outcome="cancelled")]
        result = summary(runs, [attempt(run, jobs=[]) for run in runs])
        self.assertEqual(result["attempt_classifications"], {"unfinished_or_waiting": 1, "cancelled": 1})

    def test_empty_history_has_no_fabricated_baseline(self):
        result = summary([], [])
        self.assertEqual(result["coverage"]["collected_runs"], 0)
        self.assertEqual(result["successful_executed_builds"]["samples"], 0)
        self.assertIsNone(result["successful_executed_builds"]["p90_seconds"])

    def test_workflow_and_job_pagination_and_all_attempts(self):
        runs = [run_record(n, attempts=2 if n == 200 else 1) for n in range(200, 0, -1)]
        seen = []

        def fake_get(endpoint, binary=False):
            seen.append(endpoint)
            if endpoint == "repos/example/repo":
                return {"full_name": "example/repo", "default_branch": "main"}
            if endpoint.endswith("/commits/main"):
                return {"sha": "default-sha"}
            if "/actions/workflows?" in endpoint:
                return {"workflows": [{"id": 9, "name": "Build", "path": ".github/workflows/build.yaml"}]}
            if "/workflows/9/runs?" in endpoint:
                page = int(endpoint.rsplit("=", 1)[1])
                return {"total_count": 200, "workflow_runs": runs[(page-1)*100:page*100]}
            match = re.search(r"/runs/(\d+)/attempts/(\d+)", endpoint)
            if match:
                run_id, number = map(int, match.groups())
                run = next(run for run in runs if run["id"] == run_id)
                if "/jobs?" not in endpoint:
                    return {**run, "run_attempt": number}
                page = int(endpoint.rsplit("=", 1)[1])
                if run_id == 200 and number == 1:
                    jobs = [build_job(run_id*1000+n, state="skipped", name="Other") for n in range(100)]
                    jobs.append(build_job(999999))
                    return {"jobs": jobs[(page-1)*100:page*100]}
                return {"jobs": [build_job(run_id*10+number)]}
            raise AssertionError(endpoint)

        with tempfile.TemporaryDirectory() as directory, patch.object(collector, "get", fake_get), redirect_stdout(io.StringIO()):
            args = collector.argparse.Namespace(repo="example/repo", workflow="build.yaml", limit=150,
                                               out=directory, logs="none", build_job=["Build"], build_step=["Compile"])
            collector.collect(args)
            out = Path(directory)
            result = json.loads((out / "baseline.json").read_text())
            self.assertEqual(result["coverage"]["collected_runs"], 150)
            self.assertEqual(result["coverage"]["complete_metadata_attempts"], 151)
            self.assertEqual(result["successful_executed_builds"]["samples"], 151)
            self.assertTrue(any("attempts/1/jobs?per_page=100&page=2" in e for e in seen))
            # Reclassification reads only the snapshot, never GitHub.
            with patch.object(collector, "get", side_effect=AssertionError("Unexpected network call")), patch(
                    "sys.argv", ["collector", "--out", directory, "--summarize-only", "--build-job", "Build", "--build-step", "Compile"]):
                self.assertEqual(collector.main(), 0)


class FanInTests(unittest.TestCase):
    def test_actual_documented_gate_fails_closed(self):
        document = (SKILL / "references/github-actions.md").read_text()
        match = re.search(r"- name: Validate image result against the plan.*?run: \|\n(.*?)\n```", document, re.S)
        shell = textwrap.dedent(match.group(1))
        # Execute the documented snippet, not a reimplementation of its logic.
        for planner in ("success", "failure", "cancelled", "skipped", ""):
            for plan in ("[]", '["web"]', "", "null", "{}", "invalid", '[42]', '["web","web"]'):
                for image in ("success", "failure", "cancelled", "skipped", ""):
                    expected = planner == "success" and ((plan == "[]" and image == "skipped") or
                                                         (plan == '["web"]' and image == "success"))
                    with self.subTest(planner=planner, plan=plan, image=image):
                        result = subprocess.run(["bash", "-c", shell], capture_output=True,
                                                env={**os.environ, "PLAN_RESULT": planner,
                                                     "IMAGES_JSON": plan, "IMAGE_RESULT": image})
                        self.assertEqual(result.returncode == 0, expected, result.stderr.decode())


if __name__ == "__main__":
    unittest.main()

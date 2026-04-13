#!/usr/bin/env python3
from collections import defaultdict
import argparse
import json
from pathlib import Path
from pydantic import BaseModel
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import os
import glob

from harbor.models.trial.result import TrialResult
from terminal_bench.parsers.pytest_parser import PytestParser

TIMEOUT_KEYS = {"timeout", "agent_timeout", "test_timeout", "timed_out", "deadline_exceeded"}


def parse_batch_name(batch_dir: Path) -> Tuple[str, str, str]:
    """Parse github-action batch directory name into (agent, task, run_index).

    Examples:
    - github-action-claude-code-4-5-sonnet_hello-world-test_1
    - github-action-terminus-gpt5-2_tbench-task_5

    Agent names may contain underscores; task id and run are always the last two
    underscore-separated segments (same convention as Terminus/Harbor CI).
    """
    agent_run = batch_dir.name.removeprefix("github-action-")
    parts = agent_run.rsplit("_", 2)
    if len(parts) == 3:
        return parts[0], parts[1], parts[2]
    # Very short legacy names
    if len(parts) == 2:
        return parts[0], parts[1], "0"
    return agent_run, "unknown", "0"

def safe_read_json(p: Path) -> Optional[Dict[str, Any]]:
    try:
        with p.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading JSON file {p}: {e}")
        return None


def pass_at_k_estimator(n: int, c: int, k: int) -> float:
    """Calculates 1 - comb(n - c, k) / comb(n, k)."""
    if n - c < k:
        return 1.0
    return float(1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1)))


def get_difficulty(agents_summary: Dict[str, Dict[str, Any]]) -> str:
    # Ignore NOP and Oracle for difficulty calculation
    accuracies = [agent_summary.accuracy for agent, agent_summary in agents_summary.items() if agent not in ["nop", "oracle"]]
    if len(accuracies) == 0:
        return "n/a"
    elif any(accuracy < 0.4 for accuracy in accuracies):
        return "hard"
    elif any(accuracy < 0.6 for accuracy in accuracies):
        return "medium"
    elif any(accuracy < 0.8 for accuracy in accuracies):
        return "easy"
    else:
        return "trivial"


class AgentSummary(BaseModel):
    accuracy: float
    n_runs: int
    n_successes: int
    n_agent_timeouts: int
    n_other_failures: int


class TaskSummary(BaseModel):
    tests_results: Dict[str, List[str]] # test name -> list of "passed" or "failed"
    agents: Dict[str, AgentSummary]
    difficulty: str
    solvable: bool

def get_agents_summary(trial_results: List[TrialResult]) -> AgentSummary:
    is_failures = []
    n_agent_timeouts = 0
    n_other_failures = 0
    for result in trial_results:
        # Consider it a failure if there's an exception or reward < 1.0
        is_failure = result.exception_info is not None or (
            result.verifier_result and result.verifier_result.rewards["reward"] < 1.0
        )
        if is_failure:
            if result.exception_info and result.exception_info.exception_type == "AgentTimeoutError":
                n_agent_timeouts += 1
            else:
                n_other_failures += 1
        is_failures.append(is_failure)
    n_successes = len(trial_results) - sum(is_failures)
    return AgentSummary(
        accuracy=n_successes / len(trial_results),
        n_runs=len(trial_results),
        n_successes=n_successes,
        n_agent_timeouts=n_agent_timeouts,
        n_other_failures=n_other_failures
    )

def parse_pytest_result(test_log_path: str) -> Dict[str, Any]:
    with open(test_log_path, "r") as f:
        test_log = f.read()
    parser = PytestParser()
    try:
        results = parser.parse(test_log)
    except Exception as e:
        print(f"Error parsing test log {test_log_path}: {e}. This happens when pytest doesn't finish gracefully due to timeout, out of memory, etc.")
        results = {}
    return results

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize Harbor trial result.json trees (e.g. jobs/ or difficulty_check_artifact/jobs/)."
    )
    parser.add_argument(
        "--runs-root",
        type=Path,
        default=Path("jobs"),
        help="Directory containing github-action-* batch folders (default: ./jobs)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("summary-of-runs-comment.md"),
        help="Markdown summary output path",
    )
    args = parser.parse_args()
    runs_root = args.runs_root.resolve()
    if not runs_root.exists():
        print(f"No runs directory found at {runs_root}")
        return

    summary: Dict[str, Dict[str, Any]] = defaultdict(dict)

    # Parse result.json (one file per trial under batch/trial_id/)
    result_json_files = glob.glob(str(runs_root / "github-action-*" / "*" / "result.json"))
    all_results: Dict[str, Dict[str, List[TrialResult]]] = defaultdict(lambda: defaultdict(list))
    all_test_results: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for result_json_file in result_json_files:
        path = Path(result_json_file)
        agent, task, _ = parse_batch_name(path.parent.parent)
        print(f"Reading results from {result_json_file} for task {task} with agent {agent}")
        trial_result = TrialResult.model_validate_json(path.read_text())
        all_results[task][agent].append(trial_result)

        # Parse test logs
        test_log_file = path.parent / "verifier" / "test-stdout.txt"
        test_results = parse_pytest_result(test_log_file)
        all_test_results[task][agent].append(test_results)

    for task, results_by_agent in all_results.items():
        agents_summary: Dict[str, AgentSummary] = {}
        tests_results_aggregated = defaultdict(list)
        for agent, trial_results in results_by_agent.items():
            print(f"Trial results for task {task} with agent {agent}: {trial_results}")
            agents_summary[agent] = get_agents_summary(trial_results)

            if agent != "nop" and agent != "oracle":
                test_results_list = all_test_results[task][agent]
                for test_results in test_results_list:
                    for test_name, test_result in test_results.items():
                        tests_results_aggregated[test_name.split(" - ")[0]].append(test_result.value)
        # Check if the task is solvable by the agents (every test must be passed at least once (by any agent run)))
        solvable = all(any(result == "passed" for result in results_by_test) for results_by_test in tests_results_aggregated.values())
        summary[task] = TaskSummary(
            tests_results=tests_results_aggregated,
            agents=agents_summary,
            difficulty=get_difficulty(agents_summary),
            solvable=solvable,
        )

    with open(args.output, "w", encoding="utf-8") as f:
        for task, task_summary in summary.items():
            f.write(f"## Summary of Runs for \"{task}\"\n")
            if set(task_summary.agents) == {"nop", "oracle"}:
                f.write("This task is not tested with any agents as the Oracle solution failed. Please fix the Oracle solution and re-run the tests.\n")
            else:
                f.write(f"### Difficulty: {task_summary.difficulty}\n")
                f.write("| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |\n")
                f.write("|-------------|-----------------|-----------------|------------------------------------|---------------|----------|\n")
                for agent, data in task_summary.agents.items():
                    f.write(f"| {agent} | {data.n_runs} | {data.n_successes} | {data.n_agent_timeouts} | {data.n_other_failures} | {data.accuracy} |\n")

            # Print the tests result
            f.write("<details>\n")
            f.write("<summary>Tests Result</summary>\n\n")
            if task_summary.solvable:
                f.write("✅ This task is solvable by the agents.\n")
            else:
                f.write("⚠️ Some tests are not passed by any agent run. It's not clear if this task is solvable or simply super hard.\n")
            f.write("| Test Name | Successful Runs / Total Runs |\n")
            f.write("|-------------|------------------------------|\n")
            for test_name, test_result in task_summary.tests_results.items():
                f.write(f"| {test_name} | {sum(1 for result in test_result if result == "passed")} / {len(test_result)} |\n")
            f.write("</details>\n\n")
            debug_path = Path(f"debug-output-{task}.json")
            if not debug_path.is_file():
                debug_path = runs_root.parent / f"debug-output-{task}.json"
            debug = safe_read_json(debug_path)
            f.write("### Analysis on Agent Failures\n")
            f.write("| Check       | Outcome  | Explanation              |\n")
            f.write("|-------------|----------|--------------------------|\n")
            if debug and "outcome" in debug and "explanation" in debug:
                outcome = (
                    debug["outcome"]
                    .replace("PASS", "✅ PASS")
                    .replace("FAIL", "❌ FAIL")
                    .replace("NOT_APPLICABLE", "➖ NOT_APPLICABLE")
                )
                f.write(
                    f"| Task Instruction Sufficiency | {outcome} | {debug['explanation']} |\n"
                )
            else:
                f.write(
                    "| Task Instruction Sufficiency | (skipped) | No debug JSON found for this task key. |\n"
                )
        f.write("<!-- test-summary-end -->")
    # Send the difficulty of the last task to $GITHUB_OUTPUT (CI only)
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out and summary:
        _, last_summary = list(summary.items())[-1]
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"difficulty=difficulty:{last_summary.difficulty}\n")
            f.write(f"solvable={last_summary.solvable}\n")

if __name__ == "__main__":
    main()
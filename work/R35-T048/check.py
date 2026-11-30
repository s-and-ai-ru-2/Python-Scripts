"""Focused check runner for R35-T048 (PigeonHole/pigeonhole.py)."""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "PigeonHole")
sys.path.insert(0, ITEM_DIR)

import pigeonhole_test  # noqa: E402


PRECONDITIONS = {
    "signature": "PigeonHole/pigeonhole.py:1 (def pigeonhole_sort(arr))",
    "failure_branch": "PigeonHole/pigeonhole.py:3 (min_val = min(arr) raises ValueError on empty input)",
    "max_scan": "PigeonHole/pigeonhole.py:4 (max_val = max(arr))",
    "range_calc": "PigeonHole/pigeonhole.py:7 (range_val = max_val - min_val + 1)",
    "in_place_write": "PigeonHole/pigeonhole.py:20 (arr[index] = i + min_val)",
}


def collect_fixture_observations():
    mod = pigeonhole_test.load_pigeonhole_module()
    fixtures = [
        {"name": "smallest_supported", "input": [1], "expected": [1]},
        {"name": "distinct", "input": [3, 1, 2], "expected": [1, 2, 3]},
        {"name": "duplicates", "input": [2, 2, 1], "expected": [1, 2, 2]},
        {"name": "already_ordered", "input": [1, 2, 3], "expected": [1, 2, 3]},
        {"name": "reversed", "input": [3, 2, 1], "expected": [1, 2, 3]},
    ]
    for item in fixtures:
        arr = list(item["input"])
        ret = mod.pigeonhole_sort(arr)
        item["actual"] = arr
        item["return"] = ret
        if ret is not None or arr != item["expected"]:
            raise AssertionError(f"Fixture {item['name']} failed: {item}")

    empty = []
    failure_case = {"name": "empty_failure", "input": [], "expected_exception": "ValueError"}
    try:
        mod.pigeonhole_sort(empty)
    except ValueError as exc:
        failure_case["actual_exception"] = type(exc).__name__
        failure_case["message"] = str(exc)
        failure_case["caller_state_after"] = list(empty)
    else:
        raise AssertionError("Expected ValueError for empty list []")

    follow_up = [3, 1, 2]
    mod.pigeonhole_sort(follow_up)
    failure_case["follow_up_input"] = [3, 1, 2]
    failure_case["follow_up_actual"] = follow_up
    if follow_up != [1, 2, 3]:
        raise AssertionError(f"Follow-up valid call failed: {follow_up}")

    return {"valid_fixtures": fixtures, "failure_case": failure_case}


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "pigeonhole_test"]
    proc = subprocess.run(cmd, cwd=ITEM_DIR, capture_output=True, text=True)

    with open(os.path.join(WORK_DIR, f"unittest-{stage}.txt"), "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    observations = collect_fixture_observations()
    evidence = {
        "task": "R35-T048",
        "stage": stage,
        "command": "python3 -m unittest -v pigeonhole_test",
        "cwd": "PigeonHole",
        "test_count": 5,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "observations": observations,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(f"[{stage}] 5 tests passed; evidence written to work/R35-T048/evidence-{stage}.json")


if __name__ == "__main__":
    main()

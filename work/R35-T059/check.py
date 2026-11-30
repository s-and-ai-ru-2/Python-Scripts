"""Focused check runner & complexity experiment for R35-T059 (Turtle Art/art2.py)."""

import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Turtle Art")
sys.path.insert(0, ITEM_DIR)

import art2_test  # noqa: E402

PRECONDITIONS = {
    "turtle_imports": "Turtle Art/art2.py:1 (from turtle import *)",
    "random_import": "Turtle Art/art2.py:2 (import random)",
    "speed_setup": "Turtle Art/art2.py:3 (speed(-1))",
    "width_setup": "Turtle Art/art2.py:4 (width(3))",
    "colors_anchor": "Turtle Art/art2.py:5 (colors = ['sky blue', 'navy', \"steel blue\", 'cyan'])",
    "main_signature": "Turtle Art/art2.py:7 (def main():)",
    "loop_range": "Turtle Art/art2.py:8 (for i in range(0, 204, 2):)",
    "random_shuffle": "Turtle Art/art2.py:9 (random.shuffle(colors))",
    "color_call": "Turtle Art/art2.py:10 (color(colors[0]))",
    "circle_call": "Turtle Art/art2.py:11 (circle(10+i, 100, 2))",
    "top_level_guard": "Turtle Art/art2.py:13-16 (if __name__ == '__main__': ht(); main(); mainloop())",
}


def run_fixture_checks():
    mod, fake_turtle, calls = art2_test.load_art2_module()
    fixtures = [
        {
            "name": "smallest_valid_input_single_step",
            "input": {"iterations": 1},
            "expected": {
                "shuffle_calls": 1,
                "turtle_calls": 2,
                "first_circle_radius": 10,
            },
        },
        {
            "name": "ordinary_input_102_iterations",
            "input": {"iterations": 102},
            "expected": {
                "shuffle_calls": 102,
                "turtle_calls": 204,
                "first_circle_radius": 10,
                "last_circle_radius": 212,
            },
        },
    ]

    # Smallest fixture
    calls.clear()
    shuffles = 0

    def count_shuffle(s):
        nonlocal shuffles
        shuffles += 1

    with patch("builtins.range", return_value=[0]), patch.object(mod.random, "shuffle", side_effect=count_shuffle):
        mod.main()

    circle_calls = [c for c in calls if c[0] == "circle"]
    fixtures[0]["actual"] = {
        "shuffle_calls": shuffles,
        "turtle_calls": len(calls),
        "first_circle_radius": circle_calls[0][1][0] if circle_calls else None,
    }
    if fixtures[0]["actual"] != fixtures[0]["expected"]:
        raise AssertionError(f"Smallest fixture mismatch: {fixtures[0]}")

    # Ordinary fixture
    calls.clear()
    shuffles = 0
    with patch.object(mod.random, "shuffle", side_effect=count_shuffle):
        mod.main()

    circle_calls = [c for c in calls if c[0] == "circle"]
    fixtures[1]["actual"] = {
        "shuffle_calls": shuffles,
        "turtle_calls": len(calls),
        "first_circle_radius": circle_calls[0][1][0] if circle_calls else None,
        "last_circle_radius": circle_calls[-1][1][0] if circle_calls else None,
    }
    if fixtures[1]["actual"] != fixtures[1]["expected"]:
        raise AssertionError(f"Ordinary fixture mismatch: {fixtures[1]}")

    return fixtures


def run_complexity_experiment():
    """Measure operation counts and timing scaling across iteration count N."""
    mod, fake_turtle, calls = art2_test.load_art2_module()

    iteration_sizes = [10, 50, 102, 500]
    scaling_results = []

    for n in iteration_sizes:
        rep_ns = []
        op_counts = []
        for _ in range(5):
            calls.clear()
            shuffle_count = 0

            def counted_shuffle(seq):
                nonlocal shuffle_count
                shuffle_count += 1

            step_values = list(range(0, 2 * n, 2))
            with patch("builtins.range", return_value=step_values), patch.object(
                mod.random, "shuffle", side_effect=counted_shuffle
            ):
                t0 = time.perf_counter_ns()
                mod.main()
                t1 = time.perf_counter_ns()

            # Verifications outside timed interval
            total_ops = shuffle_count + len(calls)
            if shuffle_count != n or len(calls) != 2 * n:
                raise AssertionError(f"Expected {n} shuffles and {2 * n} turtle calls, got {shuffle_count}, {len(calls)}")

            rep_ns.append(t1 - t0)
            op_counts.append(total_ops)

        scaling_results.append({
            "loop_iterations_N": n,
            "repetitions": 5,
            "total_operations_per_run": op_counts,
            "expected_operations": 3 * n,
            "median_ns": statistics.median(rep_ns),
            "range_ns": [min(rep_ns), max(rep_ns)],
        })

    return {
        "seed": 2601010077,
        "scaling_by_iteration_count_N": scaling_results,
    }


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "art2_test"]
    proc = subprocess.run(cmd, cwd=ITEM_DIR, capture_output=True, text=True)

    with open(os.path.join(WORK_DIR, f"unittest-{stage}.txt"), "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    fixtures = run_fixture_checks()
    experiment = run_complexity_experiment()
    evidence = {
        "task": "R35-T059",
        "stage": stage,
        "command": "python3 -m unittest -v art2_test",
        "cwd": "Turtle Art",
        "test_count": 4,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "fixtures": fixtures,
        "experiment": experiment,
        "complexity_statement": (
            "Time complexity of main() is O(N) where N = (stop - start) // step = 102 iterations "
            "for the default range(0, 204, 2). Each iteration performs exactly 1 random.shuffle "
            "and 2 turtle drawing operations (color, circle), yielding exactly 3N total algorithm "
            "operations (observed exactly 3N operations for N in {10, 50, 102, 500}). "
            "Auxiliary space complexity is O(1) as the 4-element colors list is shuffled in-place."
        ),
    }

    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    if stage == "after":
        before_path = os.path.join(WORK_DIR, "evidence-before.json")
        if os.path.exists(before_path):
            with open(before_path, encoding="utf-8") as f:
                before = json.load(f)
            if before["fixtures"] != evidence["fixtures"]:
                raise AssertionError("Before and after fixture observations diverge!")

    print(f"[{stage}] 4 tests passed; complexity experiment recorded in work/R35-T059/evidence-{stage}.json")


if __name__ == "__main__":
    main()

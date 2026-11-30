#!/usr/bin/env python3
"""R35-T039 check runner: focused tests + a complexity experiment for get_user_choice.

Run from anywhere:  python3 work/R35-T039/check.py

Input size: k = number of INVALID entries typed before the first valid one.
The domain (`choices`, 5 entries) is fixed, so pass/fail rests on exact OPERATION
COUNTS (k+1 input() calls, k+1 membership tests) and on correct results. Timings
are recorded (median + range of 5 repetitions per size) but never thresholded.
Timed region = one get_user_choice() call only; module import, input generation
and result checking happen outside it. Mocked input() is in-process, so there is
no process startup, terminal I/O or compilation in the numbers.
"""
import importlib.util
import json
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True  # never leave stale .pyc files behind

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ITEM = REPO / "Rock Paper Scissor 2"
TEST_FILE = "test_get_user_choice.py"
SIZES = [10, 100, 1000]  # k values
REPS = 5
INVALID_POOL = ["", "banana", "Rocks", " rock", "rock ", "lasers", "SPOCKS", "12"]
VALID = ["rock", "paper", "scissors", "lizard", "spock"]


def load_tests():
    spec = importlib.util.spec_from_file_location("t", ITEM / TEST_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_inputs(k, seed):
    """Fresh, seeded input: k invalid strings, then one valid choice in random case."""
    rng = random.Random(seed)
    typed = [rng.choice(INVALID_POOL) for _ in range(k)]
    base = rng.choice(VALID)
    typed.append("".join(c.upper() if rng.random() < 0.5 else c for c in base))
    return typed, base


def experiment(t):
    rows, failures = [], 0
    for k in SIZES:
        times, ok_all = [], True
        for rep in range(REPS):
            typed, expected = make_inputs(k, seed=39000 + k * 10 + rep)
            mod = t.load_module()                      # untimed
            it = iter(typed)
            with mock.patch("builtins.input", lambda prompt="": next(it)):
                t0 = time.perf_counter_ns()
                result = mod.get_user_choice()         # the only timed call
                times.append(time.perf_counter_ns() - t0)
            ok_all &= (result == expected)             # checked outside the timed interval
        # deterministic operation counts on a separate, counting run
        typed, expected = make_inputs(k, seed=39000 + k * 10)
        mod = t.load_module()
        mod.choices = t.CountingList(mod.choices)
        result, fake = t.run(typed, mod)
        counts_ok = fake.call_count == k + 1 and mod.choices.contains_calls == k + 1
        ok = ok_all and counts_ok and result == expected
        failures += not ok
        rows.append({
            "k_invalid_entries": k, "repetitions": REPS, "seed_base": 39000 + k * 10,
            "input_calls": fake.call_count, "expected_input_calls": k + 1,
            "membership_tests": mod.choices.contains_calls, "expected_membership_tests": k + 1,
            "time_ns_median": int(statistics.median(times)),
            "time_ns_min": min(times), "time_ns_max": max(times),
            "all_results_correct": ok_all, "pass": ok,
        })
    return rows, failures


def main():
    command = [sys.executable, "-B", "-I", "-m", "unittest", "discover", "-v",
               "-s", str(ITEM), "-p", TEST_FILE]
    proc = subprocess.run(command, capture_output=True, text=True)
    output = proc.stdout + proc.stderr
    (HERE / "test_output.txt").write_text(output, encoding="utf-8")
    print(output)
    m = re.search(r"Ran (\d+) tests?", output)
    count = int(m.group(1)) if m else 0

    t = load_tests()
    rows, failures = experiment(t)
    lines = {
        "choices list (valid-input domain)": t.source_line("choices = [", "module"),
        "first prompt + .lower()": t.source_line('input("Enter your choice'),
        "loop test `not in choices`": t.source_line("while user_choice not in choices"),
        "re-prompt + .lower()": t.source_line('input("Invalid choice'),
        "return": t.source_line("return user_choice"),
    }
    evidence = {
        "command": " ".join(command),
        "exit_code": proc.returncode,
        "tests_run": count,
        "input_size_variable": "k = number of invalid entries before the first valid one",
        "claim_worst_case": "O(k): k+1 input() calls and k+1 membership tests (<=5 comparisons each)",
        "observation": "counts equal k+1 exactly for each measured k; timings are informational only",
        "tool_versions": {"python": platform.python_version(), "platform": platform.platform()},
        "precondition_source_lines": {k_: f"rps.py:{v}" for k_, v in lines.items()},
        "experiment": rows,
    }
    (HERE / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"command: {evidence['command']}")
    print(f"tests run: {count}; experiment failures: {failures}")
    for r in rows:
        print(f"  k={r['k_invalid_entries']:>5}: input calls {r['input_calls']}, membership tests "
              f"{r['membership_tests']}, median {r['time_ns_median']} ns "
              f"(range {r['time_ns_min']}-{r['time_ns_max']} ns, informational)")
    for k_, v in evidence["precondition_source_lines"].items():
        print(f"  {v}  <- {k_}")

    if proc.returncode != 0 or count == 0 or failures:
        print("CHECK FAILED")
        return 1
    print("CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

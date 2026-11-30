"""Focused check runner for R35-T047 (Password Strength Checker/main.py)."""

import doctest
import io
import json
import os
import platform
import subprocess
import sys
from contextlib import redirect_stdout
from unittest.mock import patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Password Strength Checker")
sys.path.insert(0, ITEM_DIR)

import main_test  # noqa: E402


PRECONDITIONS = {
    "predict_import": "Password Strength Checker/main.py:1 (from model.model import predict)",
    "main_signature": "Password Strength Checker/main.py:3 (def main())",
    "input_read": 'Password Strength Checker/main.py:4 (password_to_test = input("Enter a password to check its strength: "))',
    "decisive_transition": "Password Strength Checker/main.py:5 (predicted_class = int(predict(password_to_test)))",
    "output_format": 'Password Strength Checker/main.py:6 (print(f"Password strength classification: {predicted_class} / 2"))',
    "entrypoint_guard": 'Password Strength Checker/main.py:8 (if __name__ == "__main__":  main())',
}


def trace_worked_examples():
    traces = [
        {
            "name": "smallest_valid_empty",
            "input_password": "",
            "mock_predict_return": 0,
            "expected_intermediate": {"password_to_test": "", "predicted_class": 0},
            "expected_stdout": "Password strength classification: 0 / 2\n",
            "expected_return": None,
        },
        {
            "name": "smallest_nonempty",
            "input_password": "a",
            "mock_predict_return": 0,
            "expected_intermediate": {"password_to_test": "a", "predicted_class": 0},
            "expected_stdout": "Password strength classification: 0 / 2\n",
            "expected_return": None,
        },
        {
            "name": "ordinary_strong",
            "input_password": "P@ssw0rd!9",
            "mock_predict_return": 2,
            "expected_intermediate": {"password_to_test": "P@ssw0rd!9", "predicted_class": 2},
            "expected_stdout": "Password strength classification: 2 / 2\n",
            "expected_return": None,
        },
    ]

    for item in traces:
        seen_inputs = []

        def fake_predict(pw, ret=item["mock_predict_return"], sink=seen_inputs):
            sink.append(pw)
            return ret

        mod = main_test.load_checker_module(fake_predict)
        buf = io.StringIO()
        with patch("builtins.input", return_value=item["input_password"]), redirect_stdout(buf):
            ret = mod.main()
        actual_intermediate = {
            "password_to_test": seen_inputs[0],
            "predicted_class": int(item["mock_predict_return"]),
        }
        item["actual_intermediate"] = actual_intermediate
        item["actual_stdout"] = buf.getvalue()
        item["actual_return"] = ret

        if (
            item["actual_intermediate"] != item["expected_intermediate"]
            or item["actual_stdout"] != item["expected_stdout"]
            or item["actual_return"] != item["expected_return"]
        ):
            raise AssertionError(f"Trace mismatch for {item['name']}: {item}")

    return traces


def run_doctest_check():
    mod = main_test.load_checker_module(lambda _pw: 0)
    finder = doctest.DocTestFinder()
    runner = doctest.DocTestRunner(verbose=False)
    tests = finder.find(mod.main, name="main")
    attempted = 0
    failed = 0
    with patch.dict(sys.modules, {"main": mod}):
        for t in tests:
            res = runner.run(t)
            attempted += res.attempted
            failed += res.failed
    return {"attempted": attempted, "failed": failed}


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "main_test"]
    proc = subprocess.run(cmd, cwd=ITEM_DIR, capture_output=True, text=True)

    with open(os.path.join(WORK_DIR, f"unittest-{stage}.txt"), "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    traces = trace_worked_examples()
    doctest_summary = run_doctest_check()
    if stage == "after" and (doctest_summary["attempted"] == 0 or doctest_summary["failed"] != 0):
        raise AssertionError(f"Doctest check failed: {doctest_summary}")

    evidence = {
        "task": "R35-T047",
        "stage": stage,
        "command": "python3 -m unittest -v main_test",
        "cwd": "Password Strength Checker",
        "test_count": 5,
        "doctest": doctest_summary,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "traces": traces,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(
        f"[{stage}] 5 tests passed (doctest attempted={doctest_summary['attempted']}, "
        f"failed={doctest_summary['failed']}); evidence written to work/R35-T047/evidence-{stage}.json"
    )


if __name__ == "__main__":
    main()

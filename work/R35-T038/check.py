#!/usr/bin/env python3
"""R35-T038 check runner: executes the focused starPattern tests and records evidence.

Run from anywhere:  python3 work/R35-T038/check.py
Exits non-zero if any test fails, no tests run, or an expected/actual row differs.
Evidence is written next to this file (evidence.json, test_output.txt).
"""
import importlib.util
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # never leave stale .pyc files behind

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ITEM = REPO / "Star Pattern"
TEST_FILE = "test_starPattern.py"

# (label, n passed to starPattern, hand-calculated expected stdout)
CASES = [
    ("empty branch: n=0", 0, ""),
    ("empty branch: n=-3", -3, ""),
    ("smallest non-empty: n=1", 1, "* \n"),
    ("ordinary: n=3", 3, "* \n* * \n* * * \n"),
    ("valid call after empty case: n=2", 2, "* \n* * \n"),
]


def load_tests():
    spec = importlib.util.spec_from_file_location("t", ITEM / TEST_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    rows, mismatches = [], 0
    # One module instance, called in sequence: the empty case comes first and
    # later calls must still succeed.
    mod, _, _ = t.load_module("0")
    import contextlib
    import io
    for label, n, expected in CASES:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = mod.starPattern(n)
        ok = result is None and buf.getvalue() == expected
        mismatches += not ok
        rows.append({"case": label, "input_n": n, "expected_stdout": expected,
                     "actual_stdout": buf.getvalue(), "returned": result, "match": ok})

    lines = {
        "empty branch: range(1, n+1) is empty for n<1": t.source_line("for i in range(1, n+1)"),
        "stars printed per row": t.source_line('print("* ", end="")'),
        "newline after each row": t.source_line("print()"),
        "input read at import (mocked)": t.source_line("n = int(input("),
        "module-level call starPattern(n)": t.source_line("starPattern(n)"),
    }
    evidence = {
        "command": " ".join(command),
        "exit_code": proc.returncode,
        "tests_run": count,
        "tool_versions": {"python": platform.python_version(), "platform": platform.platform()},
        "precondition_source_lines": {k: f"starPattern.py:{v}" for k, v in lines.items()},
        "expected_vs_actual": rows,
    }
    (HERE / "evidence.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n",
                                        encoding="utf-8")

    print(f"command: {evidence['command']}")
    print(f"tests run: {count}; expected/actual mismatches: {mismatches}")
    for k, v in evidence["precondition_source_lines"].items():
        print(f"  {v}  <- {k}")

    if proc.returncode != 0 or count == 0 or mismatches:
        print("CHECK FAILED")
        return 1
    print("CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

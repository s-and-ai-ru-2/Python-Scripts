#!/usr/bin/env python3
"""R35-T037 check runner: executes the focused from_cel tests and records evidence.

Run from anywhere:  python3 work/R35-T037/check.py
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
ITEM = REPO / "Convert Temperature"
TEST_FILE = "test_from_cel.py"

# (label, typed temperature, typed choice, hand-calculated expected number, expected unit)
CASES = [
    ("smallest valid input -> Fahrenheit", "-273.15", "a", -459.67, "°F"),
    ("smallest valid input -> Kelvin", "-273.15", "b", 0.0, "K"),
    ("ordinary input -> Fahrenheit", "25", "a", 77.0, "°F"),
    ("ordinary input -> Kelvin", "25", "b", 298.15, "K"),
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
    for label, temp, choice, expected, unit in CASES:
        _, out = t.run_from_cel(temp, choice)
        m2 = t.LINE.match(out.strip())
        actual = float(m2.group(1)) if m2 else None
        ok = bool(m2) and m2.group(2) == unit and abs(actual - expected) < 1e-9
        mismatches += not ok
        rows.append({"case": label, "typed_inputs": [temp, choice], "expected": expected,
                     "expected_unit": unit, "actual_printed": out.strip(), "match": ok})

    preconditions = {
        "temperature is parsed as float (precondition for every case)": t.source_line('float(input("Enter Temperature'),
        "choice is read as raw text": t.source_line('y = input("You want'),
        "branch: only 'a' selects Fahrenheit": t.source_line("if y == 'a'"),
        "Fahrenheit formula": t.source_line("final = (x*(9/5)) + 32"),
        "Kelvin formula": t.source_line("final = x + 273.15"),
    }

    evidence = {
        "command": " ".join(command),
        "exit_code": proc.returncode,
        "tests_run": count,
        "tool_versions": {"python": platform.python_version(), "platform": platform.platform()},
        "precondition_source_lines": {k: f"Convert Temperature.py:{v}" for k, v in preconditions.items()},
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

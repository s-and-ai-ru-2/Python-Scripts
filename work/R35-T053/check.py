"""Focused check runner for R35-T053 (Expense Tracker/expense.py)."""

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Expense Tracker")
SOURCE_PATH = os.path.join(ITEM_DIR, "expense.py")

sys.path.insert(0, ITEM_DIR)
import expense_test  # noqa: E402


PRECONDITIONS = {
    "list_all_expenses_def": "Expense Tracker/expense.py:9 (def list_all_expenses():)",
    "table_clear": "Expense Tracker/expense.py:12 (table.delete(*table.get_children()))",
    "select_all_query": "Expense Tracker/expense.py:14-15 (connector.execute('SELECT * FROM ExpenseTracker').fetchall())",
    "table_insert": "Expense Tracker/expense.py:17-18 (for values in data: table.insert('', END, values=values))",
    "sqlite_connect": "Expense Tracker/expense.py:146 (connector = sqlite3.connect('Expense Tracker.db'))",
    "table_schema": "Expense Tracker/expense.py:150 (CREATE TABLE IF NOT EXISTS ExpenseTracker ...)",
    "lbl_font_anchor": "Expense Tracker/expense.py:159 (lbl_font = ('Georgia', 13))",
    "btn_font_anchor": "Expense Tracker/expense.py:161 (btn_font = ('Gill Sans MT', 13))",
}


def parse_test_count(output_text):
    match = re.search(r"Ran (\d+) tests? in", output_text)
    return int(match.group(1)) if match else 0


def run_unittest(module_path=None):
    env = dict(os.environ)
    if module_path is not None:
        env["EXPENSE_TRACKER_MODULE_PATH"] = module_path
    else:
        env.pop("EXPENSE_TRACKER_MODULE_PATH", None)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "expense_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def collect_observations():
    mod, real_connect = expense_test.load_expense_module(SOURCE_PATH)
    scenario_results = []
    for name, ops, initial_table in expense_test.SMALL_VALID_SCENARIOS:
        expected = [list(r) for r in expense_test.reference_list_all_expenses(ops)]
        conn = real_connect(":memory:")
        try:
            expense_test.apply_ops_to_sqlite(conn, ops)
            mod.connector = conn
            mod.table = expense_test.FakeTreeview(initial_table)
            ret = mod.list_all_expenses()
            actual = [list(r) for r in mod.table.rows()]
        finally:
            conn.close()
        if ret is not None or actual != expected:
            raise AssertionError(f"{name} mismatch: expected {expected}, got {actual}")
        scenario_results.append(
            {
                "name": name,
                "ops": [list(o) for o in ops],
                "initial_table": [list(r) for r in initial_table],
                "expected": expected,
                "actual": actual,
                "matched": True,
            }
        )
    return scenario_results


def verify_failure_propagation():
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    broken = src.replace(
        "all_data = connector.execute('SELECT * FROM ExpenseTracker')",
        "all_data = connector.execute('SELECT * FROM ExpenseTracker ORDER BY ID DESC')",
        1,
    )
    if broken == src:
        raise AssertionError("Failed to synthesize broken expense.py copy")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(broken)
        tmp_path = tmp.name
    try:
        proc = run_unittest(tmp_path)
        if proc.returncode == 0:
            raise AssertionError("Expected non-zero exit when ordering is reversed")
        return {"broken_exit_code": proc.returncode, "detected": True}
    finally:
        os.unlink(tmp_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["before", "after"], default="after")
    args = parser.parse_args()

    proc = run_unittest()
    combined_output = proc.stdout + (proc.stderr or "")
    test_count = parse_test_count(combined_output)
    if test_count <= 0:
        raise AssertionError(f"Expected nonzero test count, got {test_count}")

    with open(os.path.join(WORK_DIR, f"unittest-{args.stage}.txt"), "w", encoding="utf-8") as f:
        f.write(combined_output)

    if proc.returncode != 0:
        print(combined_output, file=sys.stderr)
        sys.exit(proc.returncode)

    scenarios = collect_observations()
    failure_check = verify_failure_propagation() if args.stage == "after" else None

    evidence = {
        "task": "R35-T053",
        "stage": args.stage,
        "command": "python3 -m unittest -v expense_test",
        "cwd": "Expense Tracker",
        "test_count": test_count,
        "scenario_count": len(scenarios),
        "exit_code": proc.returncode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "scenarios": scenarios,
        "failure_propagation": failure_check,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{args.stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(combined_output)


if __name__ == "__main__":
    main()

"""Focused check runner & complexity experiment for R35-T049 (Mouse Mover/MouseMover.py)."""

import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Mouse Mover")
sys.path.insert(0, ITEM_DIR)

import mouse_mover_test  # noqa: E402


PRECONDITIONS = {
    "win32_imports": "Mouse Mover/MouseMover.py:1 (import win32api, win32con, time, random)",
    "click_signature": "Mouse Mover/MouseMover.py:2 (def click(x,y))",
    "set_cursor_pos": "Mouse Mover/MouseMover.py:3 (win32api.SetCursorPos((x,y)))",
    "mouse_left_down": "Mouse Mover/MouseMover.py:4 (win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,x,y,0,0))",
    "mouse_left_up": "Mouse Mover/MouseMover.py:5 (win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,x,y,0,0))",
    "top_level_loop": "Mouse Mover/MouseMover.py:7-9 (while True: click(...); time.sleep(15))",
}


def run_fixture_checks():
    mod, calls = mouse_mover_test.load_mouse_mover()
    fixtures = [
        {
            "name": "smallest_valid_origin",
            "input": {"x": 0, "y": 0},
            "expected": {
                "return": None,
                "calls": [
                    ["SetCursorPos", [0, 0]],
                    ["mouse_event", mouse_mover_test.LEFTDOWN, 0, 0, 0, 0],
                    ["mouse_event", mouse_mover_test.LEFTUP, 0, 0, 0, 0],
                ],
            },
        },
        {
            "name": "ordinary_coordinates",
            "input": {"x": 320, "y": 480},
            "expected": {
                "return": None,
                "calls": [
                    ["SetCursorPos", [320, 480]],
                    ["mouse_event", mouse_mover_test.LEFTDOWN, 320, 480, 0, 0],
                    ["mouse_event", mouse_mover_test.LEFTUP, 320, 480, 0, 0],
                ],
            },
        },
    ]
    for fx in fixtures:
        calls.clear()
        ret = mod.click(fx["input"]["x"], fx["input"]["y"])
        serial_calls = [
            [c[0], list(c[1])] if c[0] == "SetCursorPos" else list(c)
            for c in calls
        ]
        fx["actual"] = {"return": ret, "calls": serial_calls}
        if fx["actual"] != fx["expected"]:
            raise AssertionError(f"Fixture mismatch for {fx['name']}: {fx}")
    return fixtures


def run_complexity_experiment():
    """Measure per-call O(1) vs coordinate magnitude M and O(n) over n sequential calls."""
    mod, calls = mouse_mover_test.load_mouse_mover()
    rng = random.Random(2601010262)

    # Experiment A: Single click(x, y) across 3 increasing coordinate magnitudes M, 5 reps each.
    coord_sizes = [10, 1000, 100000]
    coord_results = []
    for bound in coord_sizes:
        rep_ns = []
        op_counts = []
        for _ in range(5):
            x = rng.randint(0, bound)
            y = rng.randint(0, bound)
            calls.clear()
            t0 = time.perf_counter_ns()
            ret = mod.click(x, y)
            t1 = time.perf_counter_ns()
            # Correctness verified outside the timed interval.
            if ret is not None or len(calls) != 3:
                raise AssertionError(f"Correctness check failed for ({x}, {y})")
            if calls[0] != ("SetCursorPos", (x, y)):
                raise AssertionError(f"Unexpected SetCursorPos args: {calls[0]}")
            rep_ns.append(t1 - t0)
            op_counts.append(len(calls))
        coord_results.append({
            "coordinate_bound_M": bound,
            "repetitions": 5,
            "win32_calls_per_run": op_counts,
            "median_ns": statistics.median(rep_ns),
            "range_ns": [min(rep_ns), max(rep_ns)],
        })

    # Experiment B: Batch of n sequential click(x, y) calls, n in [10, 100, 1000], 5 reps each.
    batch_sizes = [10, 100, 1000]
    batch_results = []
    for n in batch_sizes:
        rep_ns = []
        op_counts = []
        for _ in range(5):
            coords = [(rng.randint(0, 1920), rng.randint(0, 1080)) for _ in range(n)]
            calls.clear()
            t0 = time.perf_counter_ns()
            for x, y in coords:
                mod.click(x, y)
            t1 = time.perf_counter_ns()
            # Correctness verified outside the timed interval.
            if len(calls) != 3 * n:
                raise AssertionError(f"Expected {3 * n} Win32 calls, got {len(calls)}")
            if calls[0][1] != coords[0] or calls[-3][1] != coords[-1]:
                raise AssertionError("Endpoint coordinate mismatch in batch")
            rep_ns.append(t1 - t0)
            op_counts.append(len(calls))
        batch_results.append({
            "num_clicks_n": n,
            "repetitions": 5,
            "win32_calls_per_run": op_counts,
            "expected_win32_calls": 3 * n,
            "median_ns": statistics.median(rep_ns),
            "range_ns": [min(rep_ns), max(rep_ns)],
        })

    return {
        "seed": 2601010262,
        "single_click_by_coordinate_bound_M": coord_results,
        "batch_by_call_count_n": batch_results,
    }


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "mouse_mover_test"]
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
        "task": "R35-T049",
        "stage": stage,
        "command": "python3 -m unittest -v mouse_mover_test",
        "cwd": "Mouse Mover",
        "test_count": 4,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "fixtures": fixtures,
        "experiment": experiment,
        "complexity_statement": (
            "Worst-case work per click(x, y) call is O(1) in coordinate magnitude M "
            "(always 3 mocked Win32 API calls: 1 SetCursorPos + 2 mouse_event), "
            "and O(n) across n sequential click invocations (observed exactly 3*n calls "
            "for n in {10, 100, 1000})."
        ),
    }

    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(f"[{stage}] 4 tests passed; complexity experiment recorded in work/R35-T049/evidence-{stage}.json")


if __name__ == "__main__":
    main()

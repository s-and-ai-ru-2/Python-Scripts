"""Focused check runner for R35-T057 (Road-Lane-Detection/dik2_1.py)."""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_ROOT, "Road-Lane-Detection"))

import dik2_1_test  # noqa: E402

PRECONDITIONS = {
    "import_cv2": "Road-Lane-Detection/dik2_1.py:1 (import cv2)",
    "import_numpy": "Road-Lane-Detection/dik2_1.py:2 (import numpy as np)",
    "canny_function_signature": "Road-Lane-Detection/dik2_1.py:4 (def canny_edge_detection(frame):)",
    "cvtColor_grayscale": "Road-Lane-Detection/dik2_1.py:5 (gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))",
    "gaussian_blur": "Road-Lane-Detection/dik2_1.py:6 (blur = cv2.GaussianBlur(gray, (5, 5), 0))",
    "canny_thresholds": "Road-Lane-Detection/dik2_1.py:7 (edges = cv2.Canny(blur, 50, 150))",
    "return_edges": "Road-Lane-Detection/dik2_1.py:8 (return edges)",
    "vds_anchor": "Road-Lane-Detection/dik2_1.py:54 (vds = ['lane5.mp4'])",
}


def collect_fixture_observations():
    mod, cv2_mock, np_mock = dik2_1_test.load_dik2_module()
    cases = [
        {
            "name": "smallest_valid_input_zero_frame",
            "input": {"shape": [5, 5, 3], "fill": 0},
            "expected": {
                "output_shape": [5, 5],
                "edge_sum": 0,
                "has_edges": False,
                "calls": [
                    ["cvtColor", [5, 5, 3], 6],
                    ["GaussianBlur", [5, 5], [5, 5], 0],
                    ["Canny", [5, 5], 50, 150],
                ],
            },
        },
        {
            "name": "ordinary_input_with_edge",
            "input": {"shape": [20, 20, 3], "fill": 255},
            "expected": {
                "output_shape": [20, 20],
                "edge_sum": 255,
                "has_edges": True,
                "calls": [
                    ["cvtColor", [20, 20, 3], 6],
                    ["GaussianBlur", [20, 20], [5, 5], 0],
                    ["Canny", [20, 20], 50, 150],
                ],
            },
        },
    ]

    for case in cases:
        cv2_mock.call_log.clear()
        inp = case["input"]
        frame = dik2_1_test.MockArray(tuple(inp["shape"]), fill=inp["fill"])
        edges = mod.canny_edge_detection(frame)
        case["actual"] = {
            "output_shape": list(edges.shape),
            "edge_sum": edges.sum(),
            "has_edges": bool(edges.any()),
            "calls": [
                [c[0], list(c[1]) if isinstance(c[1], tuple) else c[1], list(c[2]) if isinstance(c[2], tuple) else c[2]] + ([c[3]] if len(c) > 3 else [])
                for c in cv2_mock.call_log
            ],
        }
        if case["actual"] != case["expected"]:
            raise AssertionError(f"{case['name']} mismatch: expected {case['expected']}, got {case['actual']}")
    return cases


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "dik2_1_test"]
    proc = subprocess.run(
        cmd,
        cwd=os.path.join(REPO_ROOT, "Road-Lane-Detection"),
        capture_output=True,
        text=True,
    )

    unittest_log = os.path.join(WORK_DIR, f"unittest-{stage}.txt")
    with open(unittest_log, "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    cases = collect_fixture_observations()
    evidence = {
        "task": "R35-T057",
        "stage": stage,
        "command": "python3 -m unittest -v dik2_1_test",
        "cwd": "Road-Lane-Detection",
        "test_count": 5,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "cases": cases,
    }

    evidence_path = os.path.join(WORK_DIR, f"evidence-{stage}.json")
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    if stage == "after":
        before_path = os.path.join(WORK_DIR, "evidence-before.json")
        if os.path.exists(before_path):
            with open(before_path, encoding="utf-8") as f:
                before = json.load(f)
            if before["cases"] != evidence["cases"]:
                raise AssertionError("Before and after fixture observations diverge!")

    print(f"[{stage}] 5 tests passed; evidence written to work/R35-T057/evidence-{stage}.json")


if __name__ == "__main__":
    main()

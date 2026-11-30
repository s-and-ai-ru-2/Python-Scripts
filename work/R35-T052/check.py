"""Focused check runner for R35-T052 (Hand Volume/main.py)."""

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
ITEM_DIR = os.path.join(REPO_ROOT, "Hand Volume")
SOURCE_PATH = os.path.join(ITEM_DIR, "main.py")

sys.path.insert(0, ITEM_DIR)
import main_test  # noqa: E402


PRECONDITIONS = {
    "camera_anchor": "Hand Volume/main.py:1 (wCam, hCam = 640, 480)",
    "frame_reduction": "Hand Volume/main.py:2 (frameR = 100)",
    "smoothening": "Hand Volume/main.py:3 (smoothening = 7)",
    "prev_loc_anchor": "Hand Volume/main.py:6 (plocX, plocY = 0, 0)",
    "initial_percent": "Hand Volume/main.py:40 (Percent = 0)",
    "thumb_strict_gt": "Hand Volume/main.py:56 (if(lmList[tipId[0]][1]>lmList[tipId[0]-1][1]):)",
    "finger_strict_lt": "Hand Volume/main.py:63 (if(lmList[tipId[id]][2]<lmList[tipId[id]-2][2]):)",
    "gesture_gate": "Hand Volume/main.py:80 (if fingers[1] == 1 and fingers[0] == 1:)",
    "distance_lower_clamp": "Hand Volume/main.py:106-107 (if distance<50: distance = 50)",
    "distance_upper_clamp": "Hand Volume/main.py:108-109 (elif distance>250: distance=250)",
    "percent_formula": "Hand Volume/main.py:110 (Percent = round((distance-50.0)/2))",
    "volume_formula": "Hand Volume/main.py:115,117 (Changevolume = round(math.log((Percent/10)+1)*50*0.54); volume.SetMasterVolumeLevel(-65.25+Changevolume, None))",
    "height_formula": "Hand Volume/main.py:121 (height = int(340 - (Percent*2.0)))",
}


def parse_test_count(output_text):
    match = re.search(r"Ran (\d+) tests? in", output_text)
    return int(match.group(1)) if match else 0


def run_unittest(module_path=None):
    env = dict(os.environ)
    if module_path is not None:
        env["HAND_VOLUME_MODULE_PATH"] = module_path
    else:
        env.pop("HAND_VOLUME_MODULE_PATH", None)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "main_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def collect_observations():
    fixtures = [
        {
            "name": "smallest_empty_landmarks",
            "input": {"lmList": []},
            "expected": {"percent_text": "0%", "volume": -65.25, "height": 340},
        },
        {
            "name": "below_lower_bound_distance_49",
            "input": {"thumb_tip": [100, 100], "index_tip": [149, 100]},
            "expected": {"percent_text": "0%", "volume": -65.25, "height": 340},
        },
        {
            "name": "exact_lower_bound_distance_50",
            "input": {"thumb_tip": [100, 100], "index_tip": [150, 100]},
            "expected": {"percent_text": "0%", "volume": -65.25, "height": 340},
        },
        {
            "name": "above_lower_bound_distance_52",
            "input": {"thumb_tip": [100, 100], "index_tip": [152, 100]},
            "expected": {"percent_text": "1%", "volume": -62.25, "height": 338},
        },
        {
            "name": "ordinary_interior_distance_150",
            "input": {"thumb_tip": [100, 100], "index_tip": [250, 100]},
            "expected": {"percent_text": "50%", "volume": -17.25, "height": 240},
        },
        {
            "name": "below_upper_bound_distance_248",
            "input": {"thumb_tip": [100, 100], "index_tip": [348, 100]},
            "expected": {"percent_text": "99%", "volume": -1.25, "height": 142},
        },
        {
            "name": "exact_upper_bound_distance_250",
            "input": {"thumb_tip": [100, 100], "index_tip": [350, 100]},
            "expected": {"percent_text": "100%", "volume": -0.25, "height": 140},
        },
        {
            "name": "above_upper_bound_distance_251",
            "input": {"thumb_tip": [100, 100], "index_tip": [351, 100]},
            "expected": {"percent_text": "100%", "volume": -0.25, "height": 140},
        },
    ]

    results = []
    for fx in fixtures:
        if "lmList" in fx["input"]:
            lms = fx["input"]["lmList"]
        else:
            lms = main_test.make_landmarks(
                thumb_tip=tuple(fx["input"]["thumb_tip"]),
                thumb_ip=(50, 100),
                index_tip=tuple(fx["input"]["index_tip"]),
                index_pip=(150, 200),
            )
        _, rec, _ = main_test.run_hand_volume_frame(lms, SOURCE_PATH)
        actual = {
            "percent_text": rec["texts"][0],
            "volume": rec["volumes"][0],
            "height": rec["rectangles"][0][0][1],
        }
        if actual != fx["expected"]:
            raise AssertionError(f"{fx['name']} mismatch: expected {fx['expected']}, got {actual}")
        entry = dict(fx)
        entry["actual"] = actual
        entry["matched"] = True
        results.append(entry)
    return results


def verify_failure_propagation():
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    broken = src.replace("if distance<50:", "if distance<40:", 1)
    if broken == src:
        raise AssertionError("Failed to synthesize broken Hand Volume copy")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(broken)
        tmp_path = tmp.name
    try:
        proc = run_unittest(tmp_path)
        if proc.returncode == 0:
            raise AssertionError("Expected non-zero exit when distance<50 clamp boundary is broken")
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

    cases = collect_observations()
    failure_check = verify_failure_propagation() if args.stage == "after" else None

    evidence = {
        "task": "R35-T052",
        "stage": args.stage,
        "command": "python3 -m unittest -v main_test",
        "cwd": "Hand Volume",
        "test_count": test_count,
        "exit_code": proc.returncode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "cases": cases,
        "failure_propagation": failure_check,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{args.stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(combined_output)


if __name__ == "__main__":
    main()

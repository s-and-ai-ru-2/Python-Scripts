"""Focused check & mutation-proof runner for R35-T050 (Virtual Painter/virtual_paint_app.py)."""

import json
import os
import platform
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Virtual Painter")
SOURCE_PATH = os.path.join(ITEM_DIR, "virtual_paint_app.py")
sys.path.insert(0, ITEM_DIR)

import virtual_paint_app_test  # noqa: E402


PRECONDITIONS = {
    "ml_offset": "Virtual Painter/virtual_paint_app.py:7 (ml = 150)",
    "toolbar_bounds": "Virtual Painter/virtual_paint_app.py:8 (max_x, max_y = 250+ml, 50)",
    "prev_coords": "Virtual Painter/virtual_paint_app.py:14 (prevx, prevy = 0,0)",
    "getTool_signature": "Virtual Painter/virtual_paint_app.py:17 (def getTool(x))",
    "line_threshold": "Virtual Painter/virtual_paint_app.py:18 (if x < 50 + ml:)",
    "rectangle_threshold": "Virtual Painter/virtual_paint_app.py:21 (elif x<100 + ml:)",
    "draw_threshold": "Virtual Painter/virtual_paint_app.py:24 (elif x < 150 + ml:)",
    "circle_threshold": "Virtual Painter/virtual_paint_app.py:27 (elif x<200 + ml:)",
    "erase_fallback": "Virtual Painter/virtual_paint_app.py:30-31 (else: return 'erase')",
}

MUTANTS = [
    {
        "name": "line_boundary_le",
        "description": "Change strict '<' to '<=' on line threshold (50 + ml = 200)",
        "old": "if x < 50 + ml:",
        "new": "if x <= 50 + ml:",
        "minimal_distinguishing_input": 200,
        "expected_original": "rectangle",
        "expected_mutant": "line",
    },
    {
        "name": "rectangle_boundary_le",
        "description": "Change strict '<' to '<=' on rectangle threshold (100 + ml = 250)",
        "old": "elif x<100 + ml:",
        "new": "elif x<=100 + ml:",
        "minimal_distinguishing_input": 250,
        "expected_original": "draw",
        "expected_mutant": "rectangle",
    },
    {
        "name": "draw_boundary_le",
        "description": "Change strict '<' to '<=' on draw threshold (150 + ml = 300)",
        "old": "elif x < 150 + ml:",
        "new": "elif x <= 150 + ml:",
        "minimal_distinguishing_input": 300,
        "expected_original": "circle",
        "expected_mutant": "draw",
    },
    {
        "name": "circle_boundary_le",
        "description": "Change strict '<' to '<=' on circle threshold (200 + ml = 350)",
        "old": "elif x<200 + ml:",
        "new": "elif x<=200 + ml:",
        "minimal_distinguishing_input": 350,
        "expected_original": "erase",
        "expected_mutant": "circle",
    },
]


def run_unittest_against(module_path):
    env = dict(os.environ)
    env["VIRTUAL_PAINTER_MODULE_PATH"] = module_path
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "virtual_paint_app_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def verify_fixtures_and_mutants():
    mod = virtual_paint_app_test.load_virtual_painter(SOURCE_PATH)
    fixtures = [
        {"name": "smallest_nonnegative", "input": 0, "expected": "line"},
        {"name": "smallest_toolbar", "input": 151, "expected": "line"},
        {"name": "ordinary_draw", "input": 275, "expected": "draw"},
        {"name": "boundary_200", "input": 200, "expected": "rectangle"},
        {"name": "boundary_250", "input": 250, "expected": "draw"},
        {"name": "boundary_300", "input": 300, "expected": "circle"},
        {"name": "boundary_350", "input": 350, "expected": "erase"},
    ]
    for fx in fixtures:
        fx["actual"] = mod.getTool(fx["input"])
        if fx["actual"] != fx["expected"]:
            raise AssertionError(f"Fixture {fx['name']} failed: {fx}")

    with open(SOURCE_PATH, encoding="utf-8") as f:
        original_src = f.read()

    mutant_reports = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for mut in MUTANTS:
            if mut["old"] not in original_src:
                raise AssertionError(f"Mutant anchor not found: {mut['old']}")
            mutated_src = original_src.replace(mut["old"], mut["new"], 1)
            mut_path = os.path.join(tmpdir, f"virtual_paint_app_{mut['name']}.py")
            with open(mut_path, "w", encoding="utf-8") as f:
                f.write(mutated_src)

            mut_mod = virtual_paint_app_test.load_virtual_painter(mut_path)
            mut_val = mut_mod.getTool(mut["minimal_distinguishing_input"])
            if mut_val != mut["expected_mutant"]:
                raise AssertionError(
                    f"Mutant {mut['name']} yielded {mut_val!r}, expected {mut['expected_mutant']!r}"
                )

            proc = run_unittest_against(mut_path)
            if proc.returncode == 0:
                raise AssertionError(f"Mutant {mut['name']} survived the regression test suite!")

            mutant_reports.append({
                "name": mut["name"],
                "description": mut["description"],
                "minimal_distinguishing_input": mut["minimal_distinguishing_input"],
                "expected_original": mut["expected_original"],
                "actual_mutant": mut_val,
                "unittest_returncode": proc.returncode,
                "detected": True,
                "failure_excerpt": (proc.stderr or proc.stdout).splitlines()[-1]
                if (proc.stderr or proc.stdout).splitlines()
                else "",
            })

    return fixtures, mutant_reports


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    proc = run_unittest_against(SOURCE_PATH)
    with open(os.path.join(WORK_DIR, f"unittest-{stage}.txt"), "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    fixtures, mutant_reports = verify_fixtures_and_mutants()
    evidence = {
        "task": "R35-T050",
        "stage": stage,
        "command": "python3 -m unittest -v virtual_paint_app_test",
        "cwd": "Virtual Painter",
        "test_count": 4,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "fixtures": fixtures,
        "mutants": mutant_reports,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(
        f"[{stage}] 4 tests passed; {len(mutant_reports)}/{len(mutant_reports)} mutants killed; "
        f"evidence written to work/R35-T050/evidence-{stage}.json"
    )


if __name__ == "__main__":
    main()

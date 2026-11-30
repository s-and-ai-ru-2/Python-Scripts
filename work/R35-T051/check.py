"""Focused check runner for R35-T051 (Font Art/FontArt.py)."""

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
ITEM_DIR = os.path.join(REPO_ROOT, "Font Art")
SOURCE_PATH = os.path.join(ITEM_DIR, "FontArt.py")

sys.path.insert(0, ITEM_DIR)
import FontArt_test  # noqa: E402


PRECONDITIONS = {
    "import_os": "Font Art/FontArt.py:1 (import os)",
    "import_figlet": "Font Art/FontArt.py:2 (from pyfiglet import Figlet)",
    "figlet_init": "Font Art/FontArt.py:3 (text = Figlet(font=\"slant\"))",
    "clear_screen": "Font Art/FontArt.py:4 (os.system(\"cls\"))",
    "console_size": "Font Art/FontArt.py:5 (os.system(\"mode con: cols=75 lines=30\"))",
    "render_and_print": "Font Art/FontArt.py:6 (print(text.renderText(\"Dhanush N\")))",
}


def parse_test_count(output_text):
    match = re.search(r"Ran (\d+) tests? in", output_text)
    return int(match.group(1)) if match else 0


def run_unittest(module_path=None):
    env = dict(os.environ)
    if module_path is not None:
        env["FONT_ART_MODULE_PATH"] = module_path
    else:
        env.pop("FONT_ART_MODULE_PATH", None)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "FontArt_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def collect_observations():
    cases = []
    mod, _, _, _, _ = FontArt_test.load_font_art_module(SOURCE_PATH)
    has_helper = hasattr(mod, "render_font_art")

    fixtures = [
        {
            "name": "smallest_empty_input",
            "input": {"label": "", "font": "slant"},
            "expected": {
                "returned": "",
                "printed": [""],
                "system_calls": ["cls", "mode con: cols=75 lines=30"],
            },
        },
        {
            "name": "smallest_nonempty_input",
            "input": {"label": "A", "font": "slant"},
            "expected": {
                "returned": "<slant:A>",
                "printed": ["<slant:A>"],
                "system_calls": ["cls", "mode con: cols=75 lines=30"],
            },
        },
        {
            "name": "ordinary_default_input",
            "input": {"label": "Dhanush N", "font": "slant"},
            "expected": {
                "returned": "<slant:Dhanush N>",
                "printed": ["<slant:Dhanush N>"],
                "system_calls": ["cls", "mode con: cols=75 lines=30"],
            },
        },
        {
            "name": "repeated_value_boundary",
            "input": {"label": "AAA", "font": "slant"},
            "expected": {
                "returned": "<slant:AAA>",
                "printed": ["<slant:AAA>"],
                "system_calls": ["cls", "mode con: cols=75 lines=30"],
            },
        },
    ]

    for fx in fixtures:
        entry = dict(fx)
        if has_helper:
            sys_calls = []
            printed = []
            fake_cls = FontArt_test.make_fake_figlet_class([])
            returned = mod.render_font_art(
                fx["input"]["label"],
                font=fx["input"]["font"],
                figlet_factory=fake_cls,
                system_fn=lambda cmd, s=sys_calls: s.append(cmd) or 0,
                output_fn=lambda text, p=printed: p.append(text),
            )
            entry["actual"] = {
                "returned": returned,
                "printed": printed,
                "system_calls": sys_calls,
            }
            entry["matched"] = entry["actual"] == entry["expected"]
        else:
            entry["actual"] = {
                "error": "Baseline FontArt.py executes top-level script for 'Dhanush N' only and has no render_font_art() callable"
            }
            entry["matched"] = False
        cases.append(entry)
    return cases


def verify_failure_propagation():
    """Confirm that a broken temporary copy causes unittest to exit non-zero."""
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    broken = src.replace('    system_fn("cls")', '    system_fn("clear")', 1)
    if broken == src:
        raise AssertionError("Failed to synthesize broken FontArt copy")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(broken)
        tmp_path = tmp.name
    try:
        proc = run_unittest(tmp_path)
        if proc.returncode == 0:
            raise AssertionError("Expected non-zero exit when cls command contract is broken")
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

    unittest_log = os.path.join(WORK_DIR, f"unittest-{args.stage}.txt")
    with open(unittest_log, "w", encoding="utf-8") as f:
        f.write(combined_output)

    cases = collect_observations()
    failure_check = None
    if args.stage == "after":
        if proc.returncode != 0:
            print(combined_output, file=sys.stderr)
            sys.exit(proc.returncode)
        for c in cases:
            if not c["matched"]:
                raise AssertionError(f"Fixture {c['name']} mismatch: {c}")
        failure_check = verify_failure_propagation()

    evidence = {
        "task": "R35-T051",
        "stage": args.stage,
        "command": "python3 -m unittest -v FontArt_test",
        "cwd": "Font Art",
        "test_count": test_count,
        "exit_code": proc.returncode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "cases": cases,
        "failure_propagation": failure_check,
    }
    evidence_path = os.path.join(WORK_DIR, f"evidence-{args.stage}.json")
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(combined_output)
    if args.stage == "after" and proc.returncode != 0:
        sys.exit(proc.returncode)


if __name__ == "__main__":
    main()

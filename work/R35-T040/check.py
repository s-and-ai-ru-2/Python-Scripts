#!/usr/bin/env python3
"""R35-T040 check runner: focused tests + proof that they detect one-line mutants.

Run from anywhere:  python3 work/R35-T040/check.py

1. Runs the focused tests on the real, unmodified source (must pass, nonzero count).
2. For each deliberate mutant, copies "HTML to Images/" to a temporary directory,
   changes exactly one source line THERE (the repository is never modified), and
   requires that the original passes and the mutant fails the SAME named test.
3. Verifies the real source contains none of the mutated lines.
Evidence is written next to this file (evidence.json, test_output.txt).
Exits non-zero on any failure.
"""
import difflib
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # never leave stale .pyc files behind

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ITEM = REPO / "HTML to Images"
SOURCE = "html-to-images.py"
TEST_FILE = "test_html_to_images.py"
GUARD = "if len(background)>0:"

# (name, original line text, mutated line text, test that must fail)
MUTANTS = [
    ("boundary >0 -> >=0 (empty background wrongly adds css)",
     GUARD, "if len(background)>=0:",
     "test_smallest_input_empty_background_omits_css"),
    ("boundary >0 -> >1 (one-char background wrongly dropped)",
     GUARD, "if len(background)>1:",
     "test_one_char_background_still_applies_css"),
]


def run_unittest(directory, pattern=TEST_FILE):
    cmd = [sys.executable, "-B", "-I", "-m", "unittest", "discover", "-v",
           "-s", str(directory), "-p", pattern]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    results = dict(re.findall(r"^(test_\w+) \(.*?\) \.\.\. (ok|FAIL|ERROR)$", out, re.M))
    m = re.search(r"Ran (\d+) tests?", out)
    return proc.returncode, int(m.group(1)) if m else 0, results, out, " ".join(cmd)


def line_numbers(path, text):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [i + 1 for i, l in enumerate(lines) if l.strip() == text]


def make_mutant(src_dir, old, new):
    """Replace exactly one line (keeping indentation) in the copied source; return diff size."""
    p = src_dir / SOURCE
    original = p.read_text(encoding="utf-8")
    lines = original.splitlines(keepends=True)
    idx = [i for i, l in enumerate(lines) if l.strip() == old]
    assert len(idx) == 1, f"expected exactly one line {old!r}, found {len(idx)}"
    indent = lines[idx[0]][: len(lines[idx[0]]) - len(lines[idx[0]].lstrip())]
    ending = "\r\n" if lines[idx[0]].endswith("\r\n") else "\n"
    lines[idx[0]] = indent + new + ending
    p.write_text("".join(lines), encoding="utf-8")
    changed = [d for d in difflib.unified_diff(original.splitlines(), p.read_text().splitlines(), lineterm="", n=0)
               if d[:1] in "+-" and d[:3] not in ("+++", "---")]
    return idx[0] + 1, len(changed)


def main():
    failures = []
    code, count, results, out, command = run_unittest(ITEM)
    (HERE / "test_output.txt").write_text(out, encoding="utf-8")
    print(out)
    if code != 0 or count == 0:
        failures.append("original source: focused tests failed or none ran")

    src_lines = {
        "three input() reads (path, image name, background)": [i for i in line_numbers_contains("input(")],
        "protected condition": line_numbers(ITEM / SOURCE, GUARD),
        "css string built only when background non-empty": line_numbers_contains("css = ('body {background: %s;}' % (background))"),
        "screenshot with css_str": line_numbers_contains("css_str=css, save_as=img"),
        "screenshot without css_str (else branch)": line_numbers_contains("hti.screenshot(f.read(), save_as=img)"),
        "open(file, errors='ignore') (both branches)": line_numbers_contains("with open(file, errors='ignore') as f:"),
    }

    mutant_rows = []
    for name, old, new, named_test in MUTANTS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "HTML to Images"
            shutil.copytree(ITEM, copy, ignore=shutil.ignore_patterns("__pycache__"))
            line_no, changed = make_mutant(copy, old, new)
            m_code, m_count, m_results, m_out, _ = run_unittest(copy)
        orig_ok = results.get(named_test) == "ok"
        mut_fail = m_results.get(named_test) in ("FAIL", "ERROR")
        one_line = changed == 2  # one removed + one added line
        # The failure must be a behavioural assertion mismatch, not a source-text lookup.
        block = re.search(rf"^(?:FAIL|ERROR): {named_test} .*?(?=^={{10,}}|\Z)", m_out, re.M | re.S)
        text = block.group(0) if block else ""
        semantic = ("AssertionError" in text and "source_lines" not in text
                    and "not found" not in text)
        row = {
            "mutant": name, "source_line": f"{SOURCE}:{line_no}", "original_line": old,
            "mutated_line": new, "named_test": named_test,
            "original_result": results.get(named_test), "mutant_result": m_results.get(named_test),
            "mutant_failing_tests": sorted(t for t, r in m_results.items() if r != "ok"),
            "changed_diff_lines": changed, "failure_is_semantic": semantic,
            "mutant_failure_excerpt": text.strip().splitlines()[-6:],
            "pass": orig_ok and mut_fail and one_line and semantic,
        }
        mutant_rows.append(row)
        if not row["pass"]:
            failures.append(f"mutant not detected cleanly: {name}")

    # The shipped source must not contain any mutated line.
    clean = all(not line_numbers(ITEM / SOURCE, new) for _, _, new, _ in MUTANTS)
    if not clean:
        failures.append("real source contains a mutated line")

    evidence = {
        "command": command, "tests_run": count, "exit_code": code,
        "tool_versions": {"python": platform.python_version(), "platform": platform.platform(),
                          "html2image": "not used (module is faked in tests)"},
        "precondition_source_lines": {k: [f"{SOURCE}:{n}" for n in v] for k, v in src_lines.items()},
        "original_test_results": results,
        "mutants": mutant_rows,
        "real_source_contains_no_mutation": clean,
    }
    (HERE / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(f"command: {command}")
    print(f"tests run on original: {count}")
    for k, v in evidence["precondition_source_lines"].items():
        print(f"  {', '.join(v)}  <- {k}")
    for r in mutant_rows:
        print(f"mutant [{r['mutant']}] at {r['source_line']}: "
              f"{r['named_test']}: original {r['original_result']}, mutant {r['mutant_result']}")
    if failures:
        print("CHECK FAILED: " + "; ".join(failures))
        return 1
    print("CHECK PASSED")
    return 0


def line_numbers_contains(fragment):
    lines = (ITEM / SOURCE).read_text(encoding="utf-8").splitlines()
    return [i + 1 for i, l in enumerate(lines) if fragment in l]


if __name__ == "__main__":
    sys.exit(main())

"""Focused check runner for R35-T046 (FileRenamer/File_Renamer.py)."""

import json
import os
import platform
import subprocess
import sys
from unittest.mock import patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_ROOT, "FileRenamer"))

import file_renamer_test  # noqa: E402


PRECONDITIONS = {
    "public_signature": "FileRenamer/File_Renamer.py:15 (def rename_files(directory, pattern, new_name))",
    "listdir_dependency": "FileRenamer/File_Renamer.py:17 (files = os.listdir(directory))",
    "counter_initial_value": "FileRenamer/File_Renamer.py:18 (counter = 0)",
    "regex_match_anchor": "FileRenamer/File_Renamer.py:23 (if re.match(pattern, file):)",
    "extension_split": "FileRenamer/File_Renamer.py:25 (filetype = file.split('.')[-1])",
    "rename_target_format": "FileRenamer/File_Renamer.py:27 (os.rename(directory + '/' + file, directory + '/' + new_name + str(counter) + '.' + filetype))",
    "counter_increment": "FileRenamer/File_Renamer.py:28 (counter += 1)",
    "top_level_cli": "FileRenamer/File_Renamer.py:5,12,13,31 (input prompts and top-level call)",
}


def collect_fixture_observations():
    mod, _, _ = file_renamer_test.load_file_renamer()
    cases = [
        {
            "name": "smallest_empty_directory",
            "input": {"directory": "d", "pattern": "a", "new_name": "b", "listdir": []},
            "expected": {"return": None, "rename_calls": []},
        },
        {
            "name": "smallest_single_matching_file",
            "input": {"directory": "d", "pattern": "a", "new_name": "b", "listdir": ["a.t"]},
            "expected": {"return": None, "rename_calls": [["d/a.t", "d/b0.t"]]},
        },
        {
            "name": "ordinary_mixed_directory",
            "input": {
                "directory": "/tmp/photos",
                "pattern": "IMG.*",
                "new_name": "holiday_",
                "listdir": ["IMG_01.jpg", "notes.txt", "IMG_02.png", "backup.IMG.jpg"],
            },
            "expected": {
                "return": None,
                "rename_calls": [
                    ["/tmp/photos/IMG_01.jpg", "/tmp/photos/holiday_0.jpg"],
                    ["/tmp/photos/IMG_02.png", "/tmp/photos/holiday_1.png"],
                ],
            },
        },
        {
            "name": "multi_dot_and_dotless",
            "input": {
                "directory": "d",
                "pattern": ".*",
                "new_name": "b",
                "listdir": ["a.tar.gz", "noext"],
            },
            "expected": {
                "return": None,
                "rename_calls": [
                    ["d/a.tar.gz", "d/b0.gz"],
                    ["d/noext", "d/b1.noext"],
                ],
            },
        },
    ]

    for case in cases:
        calls = []
        inp = case["input"]
        with (
            patch("os.listdir", return_value=list(inp["listdir"])),
            patch("os.rename", side_effect=lambda s, d: calls.append([s, d])),
        ):
            ret = mod.rename_files(inp["directory"], inp["pattern"], inp["new_name"])
        case["actual"] = {"return": ret, "rename_calls": calls}
        if case["actual"] != case["expected"]:
            raise AssertionError(f"{case['name']} mismatch: expected {case['expected']}, got {case['actual']}")
    return cases


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "file_renamer_test"]
    proc = subprocess.run(
        cmd,
        cwd=os.path.join(REPO_ROOT, "FileRenamer"),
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
        "task": "R35-T046",
        "stage": stage,
        "command": "python3 -m unittest -v file_renamer_test",
        "cwd": "FileRenamer",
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

    print(f"[{stage}] 5 tests passed; evidence written to work/R35-T046/evidence-{stage}.json")


if __name__ == "__main__":
    main()

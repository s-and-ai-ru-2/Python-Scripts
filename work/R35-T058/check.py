"""Focused check runner for R35-T058 (PDF to Audio/audio_book.py)."""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_ROOT, "PDF to Audio"))

import audio_book_test  # noqa: E402

PRECONDITIONS = {
    "import_pyttsx3": "PDF to Audio/audio_book.py:1 (import pyttsx3)",
    "import_PyPDF2": "PDF to Audio/audio_book.py:2 (import PyPDF2)",
    "open_book": "PDF to Audio/audio_book.py:3 (book = open('python_basics.pdf','rb'))",
    "input_page": "PDF to Audio/audio_book.py:4 (val = input(\"Enter the page no from where you want to start: \"))",
    "failure_branch_int_cast": "PDF to Audio/audio_book.py:5 (val_converted = int(val) raises ValueError)",
    "start_page_offset": "PDF to Audio/audio_book.py:6 (start_page = val_converted-1)",
    "pdf_reader": "PDF to Audio/audio_book.py:7 (pdfReader = PyPDF2.PdfFileReader(book))",
    "num_pages": "PDF to Audio/audio_book.py:8 (page = pdfReader.numPages)",
    "absent_result_loop": "PDF to Audio/audio_book.py:11 (for num in range(start_page,page): empty when start_page >= page)",
}


def collect_fixture_observations():
    cases = [
        {
            "name": "smallest_valid_input_one_page",
            "input": {"page_input": "1", "num_pages": 1},
            "expected": {
                "spoken_count": 1,
                "spoken_history": ["Page 1"],
                "exception": None,
            },
        },
        {
            "name": "ordinary_input_multi_page",
            "input": {"page_input": "2", "num_pages": 3},
            "expected": {
                "spoken_count": 2,
                "spoken_history": ["Page 2", "Page 2"],
                "exception": None,
            },
        },
        {
            "name": "failure_branch_value_error",
            "input": {"page_input": "invalid_number", "num_pages": 3},
            "expected": {
                "spoken_count": 0,
                "spoken_history": [],
                "exception": "ValueError",
            },
        },
        {
            "name": "absent_result_empty_page_range",
            "input": {"page_input": "5", "num_pages": 3},
            "expected": {
                "spoken_count": 0,
                "spoken_history": [],
                "exception": None,
            },
        },
    ]

    for case in cases:
        inp = case["input"]
        sink = []
        exc_name = None
        try:
            _, history, _ = audio_book_test.run_audio_book_flow(
                page_input=inp["page_input"],
                num_pages=inp["num_pages"],
                speaker_sink=sink,
            )
        except Exception as e:
            exc_name = type(e).__name__
            history = sink

        case["actual"] = {
            "spoken_count": len(history),
            "spoken_history": history,
            "exception": exc_name,
        }
        if case["actual"] != case["expected"]:
            raise AssertionError(f"{case['name']} mismatch: expected {case['expected']}, got {case['actual']}")
    return cases


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "audio_book_test"]
    proc = subprocess.run(
        cmd,
        cwd=os.path.join(REPO_ROOT, "PDF to Audio"),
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
        "task": "R35-T058",
        "stage": stage,
        "command": "python3 -m unittest -v audio_book_test",
        "cwd": "PDF to Audio",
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

    print(f"[{stage}] 5 tests passed; evidence written to work/R35-T058/evidence-{stage}.json")


if __name__ == "__main__":
    main()

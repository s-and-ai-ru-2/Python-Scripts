from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('Wikipedia Data Extractor') / 'wikipedia_extractor.py'
TEST_FILE = 'test_wikipedia_invariant.py'
PRECONDITIONS = (
    ('search=input("Enter the topic you want: ")',
     'The program takes one topic string from stdin.'),
    ('print(wikipedia.summary(search))',
     'The first summary uses the exact topic and prints its text.'),
    ('language = "jp"',
     'The script’s configured language is the literal jp.'),
    ('wikipedia.set_lang(language)',
     'The language is selected after the first summary.'),
    ('print(f"Summary of Open source in {language}:", wikipedia.page("Open Source").summary)',
     'The fixed Open Source lookup supplies the second line.'),
)


def main():
    lines = (ROOT / SOURCE).read_text(encoding="utf-8").splitlines()
    missing = []
    for anchor, reason in PRECONDITIONS:
        numbers = [index for index, line in enumerate(lines, 1) if line.strip() == anchor]
        if len(numbers) != 1:
            missing.append(anchor)
            continue
        print(f"{SOURCE}:{numbers[0]} — {reason}")

    command = [
        sys.executable, "-m", "unittest", "discover",
        "-s", str(SOURCE.parent / "tests"), "-p", TEST_FILE, "-v",
    ]
    print("Command", shlex.join(["python3", *command[1:]]))
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    print(result.stdout, end="")
    print(result.stderr, file=sys.stderr, end="")
    if result.returncode:
        return result.returncode
    if missing:
        print(f"Source anchors missing or ambiguous: {missing}", file=sys.stderr)
        return 1
    if not re.search(r"(?m)^Ran [1-9][0-9]* tests?", result.stderr):
        print("No focused tests ran.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

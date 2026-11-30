from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('freelance-help-program') / 'calc.py'
TEST_FILE = 'test_calculate_app_repeatability.py'
PRECONDITIONS = (
    ('def calculate_payment(self, file_path, pay_per_hour):',
     'The method accepts a workbook path and numeric hourly rate.'),
    ('sheet = wb.active',
     'It uses the active sheet.'),
    ('for row in range(2, sheet.max_row + 1):',
     'Row 1 holds the headings. A header-only workbook has no payable rows.'),
    ('start_time = datetime.combine(datetime.now().date(), cellStart.value)',
     'Column 1 supplies a time for the current calendar day.'),
    ('finish_time = datetime.combine(datetime.now().date(), cellFinish.value)',
     'Column 2 supplies a time on the same day.'),
    ('price = pay_per_hour * (total_time.total_seconds() / 3600)',
     'Payment is hours multiplied by the passed rate.'),
    ('modified_file_path = f"modified_{file_path}"',
     'The calculated result is saved separately from the original input.'),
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

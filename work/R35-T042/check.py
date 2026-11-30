from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('Fake Profile') / 'FakeProfile.py'
TEST_FILE = 'test_fake_profile_boundaries.py'
PRECONDITIONS = (
    ('def generate_fake_profiles(num_profiles: int) -> List[dict]:',
     'The annotated direct-call input is an integer profile count.'),
    ('profiles = []',
     'Each direct call starts with a new empty list.'),
    ('for _ in range(num_profiles):',
     'Zero and negative integers make no provider calls; positive integers request that many records.'),
    ('if num_profiles < 1:',
     'The interactive entry point separately requires at least one profile.'),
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

from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('Random Color Generator') / 'RandColorGen.py'
TEST_FILE = 'test_rand_color_gen.py'
PRECONDITIONS = (
    ('def GenerateRandomColorValue():',
     'The function has no parameters. Its inputs are the three controlled random draws.'),
    ('r = random.randint(0, 255)',
     'Red uses the inclusive range 0 through 255.'),
    ('g = random.randint(0, 255)',
     'Green uses the same inclusive range.'),
    ('b = random.randint(0, 255)',
     'Blue uses the same inclusive range.'),
    ('return (r, g, b)',
     'The result is an RGB tuple in draw order.'),
    ('RGBTextRect.center = (width // 2, height // 2 - 20)',
     'The RGB rectangle belongs to the display setup.'),
    ('hexTextRect.center = (width // 2, height // 2 + 20)',
     'The hex rectangle belongs to the display setup.'),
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

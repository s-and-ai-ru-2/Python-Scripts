from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('Image to GIF') / 'imageTogif.py'
TEST_FILE = 'test_make_gif.py'
PRECONDITIONS = (
    ('def make_gif(frame_folder):',
     'The argument is the folder passed to the JPG lookup.'),
    ('frames = [Image.open(image) for image in glob.glob(f"{frame_folder}/*.JPG")]',
     'The input is at least one matching JPG; the lookup supplies frame order.'),
    ('frame_one = frames[0]',
     'The first matching frame is the GIF’s base image.'),
    ('save_all=True, duration=100, loop=0)',
     'The save requests 100 ms per frame and continuous looping.'),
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

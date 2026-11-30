"""Focused check runner for R35-T055 (Video Downloader/VideoDownloader.py)."""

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
ITEM_DIR = os.path.join(REPO_ROOT, "Video Downloader")
SOURCE_PATH = os.path.join(ITEM_DIR, "VideoDownloader.py")

sys.path.insert(0, ITEM_DIR)
import VideoDownloader_test  # noqa: E402


PRECONDITIONS = {
    "pytube_import": "Video Downloader/VideoDownloader.py:1 (from pytube import YouTube)",
    "link_input": "Video Downloader/VideoDownloader.py:2 (link = input('Enter the link: '))",
    "youtube_init": "Video Downloader/VideoDownloader.py:3 (video = YouTube(link))",
    "highest_stream": "Video Downloader/VideoDownloader.py:4 (stream = video.streams.get_highest_resolution())",
    "stream_download": "Video Downloader/VideoDownloader.py:5 (stream.download())",
}

OBSERVABLE_DEPENDENCIES = [
    "pytube.YouTube (external HTTP/network YouTube client)",
    "builtins.input (interactive stdin prompt 'Enter the link: ')",
    "stream.download() (network download and local file output)",
]


def parse_test_count(output_text):
    match = re.search(r"Ran (\d+) tests? in", output_text)
    return int(match.group(1)) if match else 0


def run_unittest(module_path=None):
    env = dict(os.environ)
    if module_path is not None:
        env["VIDEO_DOWNLOADER_MODULE_PATH"] = module_path
    else:
        env.pop("VIDEO_DOWNLOADER_MODULE_PATH", None)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "VideoDownloader_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def collect_observations():
    fixtures = [
        {
            "name": "smallest_valid_input",
            "input": {"link": "https://youtu.be/a"},
            "expected": {
                "prompts": ["Enter the link: "],
                "calls": [
                    ["init", "https://youtu.be/a"],
                    ["get_highest_resolution", "https://youtu.be/a"],
                    ["download", "https://youtu.be/a", "720p"],
                ],
                "downloaded": True,
            },
        },
        {
            "name": "ordinary_valid_input",
            "input": {"link": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
            "expected": {
                "prompts": ["Enter the link: "],
                "calls": [
                    ["init", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"],
                    ["get_highest_resolution", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"],
                    ["download", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "720p"],
                ],
                "downloaded": True,
            },
        },
    ]

    results = []
    for fx in fixtures:
        out = VideoDownloader_test.execute_video_downloader(fx["input"]["link"], SOURCE_PATH)
        actual = {
            "prompts": out["prompts"],
            "calls": [list(c) for c in out["calls"]],
            "downloaded": out["downloaded"],
        }
        if actual != fx["expected"]:
            raise AssertionError(f"{fx['name']} mismatch: expected {fx['expected']}, got {actual}")
        entry = dict(fx)
        entry["actual"] = actual
        entry["matched"] = True
        results.append(entry)

    # Repeatability and isolation summary
    r1 = VideoDownloader_test.execute_video_downloader("https://youtu.be/first", SOURCE_PATH)
    r2 = VideoDownloader_test.execute_video_downloader("https://youtu.be/first", SOURCE_PATH)
    rb = VideoDownloader_test.execute_video_downloader("https://www.youtube.com/watch?v=second", SOURCE_PATH)
    r3 = VideoDownloader_test.execute_video_downloader("https://youtu.be/first", SOURCE_PATH)
    if not (r1 == r2 == r3) or rb["url"] != "https://www.youtube.com/watch?v=second":
        raise AssertionError("Repeatability / input isolation check failed")

    return results, {"repeat_match": True, "isolated_after_other_input": True}


def verify_failure_propagation():
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        src = f.read()
    broken = src.replace("    stream.download()", "    # stream.download()", 1)
    if broken == src:
        raise AssertionError("Failed to synthesize broken VideoDownloader copy")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(broken)
        tmp_path = tmp.name
    try:
        proc = run_unittest(tmp_path)
        if proc.returncode == 0:
            raise AssertionError("Expected non-zero exit when stream.download() is omitted")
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

    with open(os.path.join(WORK_DIR, f"unittest-{args.stage}.txt"), "w", encoding="utf-8") as f:
        f.write(combined_output)

    if args.stage == "after" and proc.returncode != 0:
        print(combined_output, file=sys.stderr)
        sys.exit(proc.returncode)

    cases, isolation_summary = collect_observations()
    failure_check = verify_failure_propagation() if args.stage == "after" else None

    evidence = {
        "task": "R35-T055",
        "stage": args.stage,
        "command": "python3 -m unittest -v VideoDownloader_test",
        "cwd": "Video Downloader",
        "test_count": test_count,
        "exit_code": proc.returncode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "observable_dependencies": OBSERVABLE_DEPENDENCIES,
        "cases": cases,
        "isolation_summary": isolation_summary,
        "failure_propagation": failure_check,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{args.stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(combined_output)


if __name__ == "__main__":
    main()

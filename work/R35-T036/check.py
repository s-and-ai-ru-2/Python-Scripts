#!/usr/bin/env python3
"""Focused check for R35-T036 (connection in InstaDownloader/insta_down.py).

Usage: python3 work/R35-T036/check.py [label]     (label defaults to "after")

Runs InstaDownloader/insta_down_test.py, saves inputs, expected vs actual
results and tool versions next to this file, and exits non-zero if any
assertion fails or if no test ran.
"""
import hashlib
import io
import json
import platform
import sys
import unittest
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEST_DIR = ROOT / "InstaDownloader"
NATIVE_COMMAND = 'python3 -m unittest discover -s InstaDownloader -p "*_test.py" -v'


def main(label):
    sys.path.insert(0, str(TEST_DIR))
    import insta_down_test  # the checks live next to the code they cover

    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromModule(insta_down_test)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    passed = result.wasSuccessful() and result.testsRun > 0

    evidence = {
        "label": label,
        "command": "python3 work/R35-T036/check.py " + label,
        "native_command": NATIVE_COMMAND,
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "passed": passed,
        "python": platform.python_version(),
        "requests": requests.__version__,
        "unittest": "stdlib",
        "insta_down_sha256": hashlib.sha256((TEST_DIR / "insta_down.py").read_bytes()).hexdigest(),
        "records": insta_down_test.RECORDS,
    }
    (HERE / ("evidence-%s.json" % label)).write_text(json.dumps(evidence, indent=2) + "\n")
    (HERE / ("unittest-%s.txt" % label)).write_text(stream.getvalue())

    sys.stdout.write(stream.getvalue())
    print("%s: %d tests run, %d failures, %d errors -> %s" % (
        label, result.testsRun, len(result.failures), len(result.errors), "PASS" if passed else "FAIL"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "after"))

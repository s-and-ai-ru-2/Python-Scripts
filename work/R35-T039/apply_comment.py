#!/usr/bin/env python3
"""Insert the complexity comment above `def get_user_choice` in rps.py.

Usage:  python3 work/R35-T039/apply_comment.py "Rock Paper Scissor 2/rps.py"
Only adds comment lines; no code line is touched. Safe to run twice.
"""
import sys
from pathlib import Path

COMMENT = [
    "# Complexity: let k be the number of INVALID entries typed before the first valid one.",
    "# get_user_choice makes k+1 input() calls and k+1 membership tests against the fixed",
    "# 5-entry list `choices` (at most 5 comparisons each), so it does O(k) work in the",
    "# worst case; k is unbounded because the user may retry forever. Observed with mocked",
    "# input: exactly k+1 calls and k+1 tests for k = 10, 100 and 1000. Wall-clock time is",
    "# dominated by input()/I-O and is not part of the contract.",
]


def main(path):
    p = Path(path)
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    if any(l.startswith("# Complexity:") for l in lines):
        print("comment already present; nothing to do")
        return 0
    idx = next(i for i, l in enumerate(lines) if l.startswith("def get_user_choice"))
    lines[idx:idx] = COMMENT
    p.write_bytes(nl.join(lines).encode("utf-8"))
    print(f"inserted {len(COMMENT)} comment lines above line {idx + 1}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

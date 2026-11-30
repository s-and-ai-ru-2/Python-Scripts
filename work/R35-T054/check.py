"""Focused check runner for R35-T054 (OTP  Verify/Otpverification.py)."""

import argparse
import json
import os
import platform
import random
import re
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "OTP  Verify")
SOURCE_PATH = os.path.join(ITEM_DIR, "Otpverification.py")

sys.path.insert(0, ITEM_DIR)
import Otpverification_test  # noqa: E402


PRECONDITIONS = {
    "imports": "OTP  Verify/Otpverification.py:2-4 (import math, random, smtplib)",
    "digits_alphabet": "OTP  Verify/Otpverification.py:6 (digits='0123456789')",
    "otp_loop": "OTP  Verify/Otpverification.py:7-9 (OTP=''; for i in range(6): OTP+=digits[math.floor(random.random()*10)])",
    "message_format": "OTP  Verify/Otpverification.py:10-11 (otp = OTP + ' is your OTP'; msg = otp)",
    "smtp_lifecycle": "OTP  Verify/Otpverification.py:12-16 (SMTP('smtp.gmail.com', 587), starttls, login, sendmail)",
    "verify_branch": "OTP  Verify/Otpverification.py:17-21 (if a == OTP: print('Verified') else: print('Please Check your OTP again'))",
}


def parse_test_count(output_text):
    match = re.search(r"Ran (\d+) tests? in", output_text)
    return int(match.group(1)) if match else 0


def run_unittest(module_path=None):
    env = dict(os.environ)
    if module_path is not None:
        env["OTP_VERIFY_MODULE_PATH"] = module_path
    else:
        env.pop("OTP_VERIFY_MODULE_PATH", None)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "Otpverification_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def collect_observations():
    fixtures = [
        {
            "name": "smallest_valid_zeros",
            "input": {"rand_values": [0.0] * 6, "email": "a@b.c", "candidate": "000000"},
            "expected": {"otp": "000000", "msg": "000000 is your OTP", "stdout": "Verified\n"},
        },
        {
            "name": "smallest_failing_example",
            "input": {"rand_values": [0.0] * 6, "email": "a@b.c", "candidate": ""},
            "expected": {
                "otp": "000000",
                "msg": "000000 is your OTP",
                "stdout": "Please Check your OTP again\n",
            },
        },
        {
            "name": "ordinary_seeded_match",
            "input": {
                "rand_values": [0.12, 0.34, 0.56, 0.78, 0.90, 0.25],
                "email": "garvit@example.com",
                "candidate": "135792",
            },
            "expected": {"otp": "135792", "msg": "135792 is your OTP", "stdout": "Verified\n"},
        },
        {
            "name": "upper_domain_nines",
            "input": {"rand_values": [0.999999] * 6, "email": "edge@example.com", "candidate": "999999"},
            "expected": {"otp": "999999", "msg": "999999 is your OTP", "stdout": "Verified\n"},
        },
    ]

    results = []
    for fx in fixtures:
        inp = fx["input"]
        out = Otpverification_test.execute_otp_flow(
            inp["rand_values"], inp["email"], inp["candidate"], module_path=SOURCE_PATH
        )
        actual = {"otp": out["otp"], "msg": out["msg"], "stdout": out["stdout"]}
        if actual != fx["expected"]:
            raise AssertionError(f"{fx['name']} mismatch: expected {fx['expected']}, got {actual}")
        entry = dict(fx)
        entry["actual"] = actual
        entry["matched"] = True
        results.append(entry)

    # Also summarize the 120-case seeded sweep
    rng = random.Random(2601010134)
    sample_otps = []
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        compiled = compile(f.read(), SOURCE_PATH, "exec")
    for idx in range(120):
        seq = [rng.random() for _ in range(6)]
        res = Otpverification_test.execute_otp_flow(
            seq, f"student{idx}@ru.edu", "", module_path=SOURCE_PATH, compiled=compiled
        )
        if len(res["otp"]) != 6 or not res["otp"].isdigit():
            raise AssertionError(f"Seeded trial {idx} violated 6-digit invariant: {res['otp']}")
        if idx < 5:
            sample_otps.append(res["otp"])

    return results, {"seed": 2601010134, "trial_count": 120, "first_5_otps": sample_otps}


def verify_broken_invariant_copies():
    """Confirm checks fail non-zero when invariants are deliberately broken in temporary copies."""
    with open(SOURCE_PATH, "r", encoding="utf-8") as f:
        src = f.read()

    mutations = [
        ("length_5_instead_of_6", "for i in range(6):", "for i in range(5):"),
        ("non_digit_alphabet", 'digits="0123456789"', 'digits="012345678a"'),
        ("inverted_verify_branch", "if a == OTP:", "if a != OTP:"),
    ]
    report = []
    for name, old, new in mutations:
        broken = src.replace(old, new, 1)
        if broken == src:
            raise AssertionError(f"Failed to synthesize mutation {name}")
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
            tmp.write(broken)
            tmp_path = tmp.name
        try:
            proc = run_unittest(tmp_path)
            if proc.returncode == 0:
                raise AssertionError(f"Broken invariant copy '{name}' unexpectedly passed")
            report.append({"mutation": name, "exit_code": proc.returncode, "detected": True})
        finally:
            os.unlink(tmp_path)
    return report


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

    if proc.returncode != 0:
        print(combined_output, file=sys.stderr)
        sys.exit(proc.returncode)

    cases, sweep_summary = collect_observations()
    broken_checks = verify_broken_invariant_copies() if args.stage == "after" else None

    evidence = {
        "task": "R35-T054",
        "stage": args.stage,
        "command": "python3 -m unittest -v Otpverification_test",
        "cwd": "OTP  Verify",
        "test_count": test_count,
        "exit_code": proc.returncode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "cases": cases,
        "property_sweep": sweep_summary,
        "broken_invariant_checks": broken_checks,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{args.stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    print(combined_output)


if __name__ == "__main__":
    main()

"""Invariant and property-based tests for OTP  Verify/Otpverification.py (Task R35-T054)."""

import io
import os
import random
import runpy
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "Otpverification.py"
)

# Preconditions established by OTP  Verify/Otpverification.py source lines:
# - OTP  Verify/Otpverification.py:2-4   -> import math, random, smtplib
# - OTP  Verify/Otpverification.py:6     -> digits="0123456789"
# - OTP  Verify/Otpverification.py:7-9   -> OTP=""; for i in range(6): OTP+=digits[math.floor(random.random()*10)]
# - OTP  Verify/Otpverification.py:10-11 -> otp = OTP + " is your OTP"; msg = otp
# - OTP  Verify/Otpverification.py:12-14 -> smtplib.SMTP('smtp.gmail.com', 587), starttls(), login(...)
# - OTP  Verify/Otpverification.py:15-16 -> emailid = input("Enter your email: "); s.sendmail('&&&&&&&&&&&', emailid, msg)
# - OTP  Verify/Otpverification.py:17-21 -> a = input("Enter Your OTP >>: "); if a == OTP: print("Verified") else: print("Please Check your OTP again")


def get_module_path():
    return os.environ.get("OTP_VERIFY_MODULE_PATH", DEFAULT_MODULE_PATH)


def make_fake_smtplib(smtp_log):
    """Build a deterministic smtplib stand-in recording all SMTP lifecycle calls."""
    fake_smtplib = types.ModuleType("smtplib")

    class FakeSMTP:
        def __init__(self, host, port):
            smtp_log.append(("init", host, port))

        def starttls(self):
            smtp_log.append(("starttls",))

        def login(self, user, password):
            smtp_log.append(("login", user, password))

        def sendmail(self, sender, recipient, message):
            smtp_log.append(("sendmail", sender, recipient, message))

    fake_smtplib.SMTP = FakeSMTP
    return fake_smtplib


def execute_otp_flow(rand_values, email_input, otp_candidate, module_path=None, compiled=None):
    """Execute Otpverification.py in fresh isolated state with mocked random, SMTP, and input."""
    target = module_path or get_module_path()
    rand_iter = iter(rand_values)
    prompts = []
    answers = iter([email_input, otp_candidate])
    smtp_log = []

    def fake_random():
        return next(rand_iter)

    def fake_input(prompt_text=""):
        prompts.append(prompt_text)
        return next(answers)

    fake_smtplib = make_fake_smtplib(smtp_log)
    stdout_buf = io.StringIO()

    with (
        patch.dict(sys.modules, {"smtplib": fake_smtplib}),
        patch("random.random", side_effect=fake_random),
        patch("builtins.input", side_effect=fake_input),
        redirect_stdout(stdout_buf),
    ):
        if compiled is not None:
            ns = {"__name__": "__main__", "__file__": target}
            exec(compiled, ns)
        else:
            ns = runpy.run_path(target, run_name="__main__")

    return {
        "otp": ns["OTP"],
        "msg": ns["msg"],
        "digits": ns["digits"],
        "prompts": prompts,
        "smtp_log": smtp_log,
        "stdout": stdout_buf.getvalue(),
    }


class TestOtpVerificationInvariants(unittest.TestCase):
    """Verify OTP format, message shape, SMTP contract, and verification soundness."""

    def test_smallest_valid_input_all_zeros_and_smallest_failing_example(self):
        """Smallest valid input (r=0.0*6, email='a@b.c') -> OTP='000000'; '' fails verification."""
        res_ok = execute_otp_flow([0.0] * 6, "a@b.c", "000000")
        self.assertEqual(res_ok["otp"], "000000")
        self.assertEqual(res_ok["msg"], "000000 is your OTP")
        self.assertEqual(res_ok["digits"], "0123456789")
        self.assertEqual(res_ok["stdout"], "Verified\n")
        self.assertEqual(
            res_ok["smtp_log"],
            [
                ("init", "smtp.gmail.com", 587),
                ("starttls",),
                ("login", "Your Gmail Account", "You app password"),
                ("sendmail", "&&&&&&&&&&&", "a@b.c", "000000 is your OTP"),
            ],
        )

        # Smallest failing candidate example: empty string "" != "000000"
        res_fail = execute_otp_flow([0.0] * 6, "a@b.c", "")
        self.assertEqual(res_fail["otp"], "000000")
        self.assertEqual(res_fail["stdout"], "Please Check your OTP again\n")

    def test_ordinary_seeded_input_and_mismatch(self):
        """Ordinary input [0.12, 0.34, 0.56, 0.78, 0.90, 0.25] -> '135792'."""
        seq = [0.12, 0.34, 0.56, 0.78, 0.90, 0.25]
        res_ok = execute_otp_flow(seq, "garvit@example.com", "135792")
        self.assertEqual(res_ok["otp"], "135792")
        self.assertEqual(res_ok["msg"], "135792 is your OTP")
        self.assertEqual(res_ok["stdout"], "Verified\n")
        self.assertEqual(
            res_ok["prompts"],
            ["Enter your email: ", "Enter Your OTP >>: "],
        )

        res_bad = execute_otp_flow(seq, "garvit@example.com", "135793")
        self.assertEqual(res_bad["stdout"], "Please Check your OTP again\n")

    def test_upper_domain_boundary_nines(self):
        """Upper valid float domain just below 1.0 (0.999999) produces '999999'."""
        res = execute_otp_flow([0.999999] * 6, "edge@example.com", "999999")
        self.assertEqual(res["otp"], "999999")
        self.assertEqual(res["msg"], "999999 is your OTP")
        self.assertEqual(res["stdout"], "Verified\n")

    def test_property_120_seeded_cases_invariant(self):
        """Across 120 deterministic seeded cases in [0.0, 1.0), OTP & verification invariants hold."""
        target = get_module_path()
        with open(target, "r", encoding="utf-8") as f:
            compiled = compile(f.read(), target, "exec")

        rng = random.Random(2601010134)
        trial_count = 120
        for idx in range(trial_count):
            seq = [rng.random() for _ in range(6)]
            email = f"student{idx}@ru.edu"

            # Matching trial
            res_match = execute_otp_flow(seq, email, "", module_path=target, compiled=compiled)
            otp = res_match["otp"]

            # Format & domain invariants
            self.assertEqual(len(otp), 6)
            self.assertTrue(all(ch in "0123456789" for ch in otp))
            self.assertEqual(res_match["msg"], otp + " is your OTP")
            self.assertEqual(len(res_match["msg"]), 18)
            self.assertEqual(res_match["digits"], "0123456789")
            self.assertEqual(res_match["stdout"], "Please Check your OTP again\n")
            self.assertEqual(
                res_match["smtp_log"][-1],
                ("sendmail", "&&&&&&&&&&&", email, otp + " is your OTP"),
            )

            # Exact-match verification soundness
            res_verified = execute_otp_flow(seq, email, otp, module_path=target, compiled=compiled)
            self.assertEqual(res_verified["otp"], otp)
            self.assertEqual(res_verified["stdout"], "Verified\n")

            # Mutated single-digit candidate must fail verification
            flipped_first = "1" if otp[0] != "1" else "2"
            wrong_otp = flipped_first + otp[1:]
            res_wrong = execute_otp_flow(seq, email, wrong_otp, module_path=target, compiled=compiled)
            self.assertEqual(res_wrong["stdout"], "Please Check your OTP again\n")

    def test_fresh_equivalent_inputs_determinism(self):
        """Running identical seeded inputs in two fresh executions gives identical results."""
        seq = [0.05, 0.15, 0.25, 0.35, 0.45, 0.55]
        r1 = execute_otp_flow(seq, "same@example.com", "012345")
        r2 = execute_otp_flow(seq, "same@example.com", "012345")
        self.assertEqual(r1, r2)
        self.assertEqual(r1["otp"], "012345")
        self.assertEqual(r1["stdout"], "Verified\n")


if __name__ == "__main__":
    unittest.main()

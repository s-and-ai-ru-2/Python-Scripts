"""Focused check & mutation-proof runner for R35-T060 (Auto WiFi Check/wifi_checker.py)."""

import json
import os
import platform
import subprocess
import sys
import tempfile
from unittest.mock import patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
ITEM_DIR = os.path.join(REPO_ROOT, "Auto WiFi Check")
SOURCE_PATH = os.path.join(ITEM_DIR, "wifi_checker.py")
sys.path.insert(0, ITEM_DIR)

import wifi_checker_test  # noqa: E402

PRECONDITIONS = {
    "log_file_def": "Auto WiFi Check/wifi_checker.py:9 (LOG_FILE = 'wifi_status_log.txt')",
    "ping_host_def": "Auto WiFi Check/wifi_checker.py:10 (PING_HOST = 'www.google.com')",
    "enable_signature": "Auto WiFi Check/wifi_checker.py:25 (def enable():)",
    "netsh_enable_call": "Auto WiFi Check/wifi_checker.py:27 (subprocess.call('netsh interface set interface Wi-Fi enabled', shell=True))",
    "enable_print": "Auto WiFi Check/wifi_checker.py:28 (print('Turning On the laptop WiFi'))",
    "enable_logging": "Auto WiFi Check/wifi_checker.py:29 (logging.info('WiFi enabled'))",
    "enable_error_handling": "Auto WiFi Check/wifi_checker.py:30-32 (except Exception as e: print/log error)",
}

MUTANTS = [
    {
        "name": "disable_mutation",
        "description": "Mutate 'Wi-Fi enabled' to 'Wi-Fi disabled' in netsh call",
        "old": 'subprocess.call("netsh interface set interface Wi-Fi enabled", shell=True)',
        "new": 'subprocess.call("netsh interface set interface Wi-Fi disabled", shell=True)',
        "expected_original": "netsh interface set interface Wi-Fi enabled",
        "expected_mutant": "netsh interface set interface Wi-Fi disabled",
    },
    {
        "name": "shell_false_mutation",
        "description": "Mutate shell=True to shell=False in netsh call",
        "old": 'subprocess.call("netsh interface set interface Wi-Fi enabled", shell=True)',
        "new": 'subprocess.call("netsh interface set interface Wi-Fi enabled", shell=False)',
        "expected_original": True,
        "expected_mutant": False,
    },
    {
        "name": "wrong_log_mutation",
        "description": "Mutate 'WiFi enabled' to 'WiFi disabled' in logging.info",
        "old": 'logging.info("WiFi enabled")',
        "new": 'logging.info("WiFi disabled")',
        "expected_original": "WiFi enabled",
        "expected_mutant": "WiFi disabled",
    },
]


def run_unittest_against(module_path):
    env = dict(os.environ)
    env["WIFI_CHECKER_MODULE_PATH"] = module_path
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "wifi_checker_test"],
        cwd=ITEM_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def verify_fixtures_and_mutants():
    mod = wifi_checker_test.load_wifi_checker(SOURCE_PATH)

    # Fixture verification: normal execution
    sub_calls = []
    log_calls = []
    with (
        patch.object(mod.subprocess, "call", side_effect=lambda c, **kw: sub_calls.append((c, kw)) or 0),
        patch.object(mod.logging, "info", side_effect=lambda m: log_calls.append(m)),
    ):
        mod.enable()

    fixtures = [
        {
            "name": "smallest_valid_enable_invocation",
            "input": {},
            "expected": {
                "command": "netsh interface set interface Wi-Fi enabled",
                "shell": True,
                "log": "WiFi enabled",
            },
            "actual": {
                "command": sub_calls[0][0] if sub_calls else None,
                "shell": sub_calls[0][1].get("shell") if sub_calls else None,
                "log": log_calls[0] if log_calls else None,
            },
        }
    ]
    if fixtures[0]["actual"] != fixtures[0]["expected"]:
        raise AssertionError(f"Fixture failed: {fixtures[0]}")

    with open(SOURCE_PATH, encoding="utf-8") as f:
        original_src = f.read()

    mutant_reports = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for mut in MUTANTS:
            if mut["old"] not in original_src:
                raise AssertionError(f"Mutant anchor not found in source: {mut['old']}")
            mutated_src = original_src.replace(mut["old"], mut["new"], 1)
            mut_path = os.path.join(tmpdir, f"wifi_checker_{mut['name']}.py")
            with open(mut_path, "w", encoding="utf-8") as f:
                f.write(mutated_src)

            proc = run_unittest_against(mut_path)
            if proc.returncode == 0:
                raise AssertionError(f"Mutant {mut['name']} survived the regression tests!")

            mutant_reports.append({
                "name": mut["name"],
                "description": mut["description"],
                "expected_original": mut["expected_original"],
                "expected_mutant": mut["expected_mutant"],
                "unittest_returncode": proc.returncode,
                "detected": True,
                "failure_excerpt": (proc.stderr or proc.stdout).splitlines()[-1]
                if (proc.stderr or proc.stdout).splitlines()
                else "",
            })

    return fixtures, mutant_reports


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    proc = run_unittest_against(SOURCE_PATH)
    with open(os.path.join(WORK_DIR, f"unittest-{stage}.txt"), "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    fixtures, mutant_reports = verify_fixtures_and_mutants()
    evidence = {
        "task": "R35-T060",
        "stage": stage,
        "command": "python3 -m unittest -v wifi_checker_test",
        "cwd": "Auto WiFi Check",
        "test_count": 4,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "fixtures": fixtures,
        "mutants": mutant_reports,
    }
    with open(os.path.join(WORK_DIR, f"evidence-{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    if stage == "after":
        before_path = os.path.join(WORK_DIR, "evidence-before.json")
        if os.path.exists(before_path):
            with open(before_path, encoding="utf-8") as f:
                before = json.load(f)
            if before["fixtures"] != evidence["fixtures"]:
                raise AssertionError("Before and after fixture observations diverge!")

    print(
        f"[{stage}] 4 tests passed; {len(mutant_reports)}/{len(mutant_reports)} mutants killed; "
        f"evidence written to work/R35-T060/evidence-{stage}.json"
    )


if __name__ == "__main__":
    main()

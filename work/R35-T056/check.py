"""Focused check runner for R35-T056 (Twitter Selenium Bot/post_tweet.py)."""

import json
import os
import platform
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_ROOT, "Twitter Selenium Bot"))

import post_tweet_test  # noqa: E402

PRECONDITIONS = {
    "import_os": "Twitter Selenium Bot/post_tweet.py:1 (import os)",
    "import_twitter_bot": "Twitter Selenium Bot/post_tweet.py:2 (from twitter_bot_class import TwitterBot)",
    "entry_point": "Twitter Selenium Bot/post_tweet.py:4 (if __name__ == '__main__':)",
    "bot_instantiation": "Twitter Selenium Bot/post_tweet.py:6 (pj = TwitterBot(os.environ['EMAIL'], os.environ['PASSWORD']))",
    "login_call": "Twitter Selenium Bot/post_tweet.py:7 (pj.login())",
    "post_tweets_call": "Twitter Selenium Bot/post_tweet.py:8 (pj.post_tweets(\"My bot's first tweet!\"))",
    "logout_call": "Twitter Selenium Bot/post_tweet.py:9 (pj.logout())",
    "exception_handling": "Twitter Selenium Bot/post_tweet.py:10-12 (except Exception as e: pj.logout(); print(e))",
}


def collect_fixture_observations():
    cases = [
        {
            "name": "smallest_valid_input",
            "input": {"email": "", "password": "", "text": ""},
            "expected": {
                "calls": [["init", "", ""], ["login"], ["post_tweets", ""], ["logout"]],
            },
        },
        {
            "name": "ordinary_input",
            "input": {
                "email": "user@test.org",
                "password": "mypassword123",
                "text": "My bot's first tweet!",
            },
            "expected": {
                "calls": [
                    ["init", "user@test.org", "mypassword123"],
                    ["login"],
                    ["post_tweets", "My bot's first tweet!"],
                    ["logout"],
                ],
            },
        },
    ]

    for case in cases:
        post_tweet_test.MockBot.instances.clear()
        inp = case["input"]
        post_tweet_test.execute_post_tweet(
            email=inp["email"],
            password=inp["password"],
            text=inp["text"],
        )
        bot = post_tweet_test.MockBot.instances[0]
        # convert tuples to lists for json comparability
        case["actual"] = {
            "calls": [list(c) for c in bot.calls],
        }
        if case["actual"] != case["expected"]:
            raise AssertionError(
                f"{case['name']} mismatch: expected {case['expected']}, got {case['actual']}"
            )
    return cases


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "after"
    if stage not in ("before", "after"):
        print(f"Usage: {sys.argv[0]} [before|after]", file=sys.stderr)
        sys.exit(2)

    cmd = [sys.executable, "-m", "unittest", "-v", "post_tweet_test"]
    proc = subprocess.run(
        cmd,
        cwd=os.path.join(REPO_ROOT, "Twitter Selenium Bot"),
        capture_output=True,
        text=True,
    )

    unittest_log = os.path.join(WORK_DIR, f"unittest-{stage}.txt")
    with open(unittest_log, "w", encoding="utf-8") as f:
        f.write(proc.stdout)
        if proc.stderr:
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(proc.returncode)

    cases = collect_fixture_observations()
    evidence = {
        "task": "R35-T056",
        "stage": stage,
        "command": "python3 -m unittest -v post_tweet_test",
        "cwd": "Twitter Selenium Bot",
        "test_count": 5,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "preconditions": PRECONDITIONS,
        "cases": cases,
    }

    evidence_path = os.path.join(WORK_DIR, f"evidence-{stage}.json")
    with open(evidence_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")

    if stage == "after":
        before_path = os.path.join(WORK_DIR, "evidence-before.json")
        if os.path.exists(before_path):
            with open(before_path, encoding="utf-8") as f:
                before = json.load(f)
            if before["cases"] != evidence["cases"]:
                raise AssertionError("Before and after fixture observations diverge!")

    print(f"[{stage}] 5 tests passed; evidence written to work/R35-T056/evidence-{stage}.json")


if __name__ == "__main__":
    main()

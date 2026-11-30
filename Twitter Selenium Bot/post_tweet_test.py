"""Regression tests for Twitter Selenium Bot/post_tweet.py (task R35-T056)."""

import io
import os
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

MODULE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "post_tweet.py")


class MockBot:
    """Mock TwitterBot recording lifecycle calls."""

    instances = []

    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.calls = [("init", email, password)]
        self.should_fail_post = False
        MockBot.instances.append(self)

    def login(self):
        self.calls.append(("login",))

    def post_tweets(self, text):
        if self.should_fail_post:
            raise RuntimeError("Network error posting tweet")
        self.calls.append(("post_tweets", text))

    def logout(self):
        self.calls.append(("logout",))


def execute_post_tweet(email=None, password=None, text="My bot's first tweet!", bot_cls=MockBot):
    """Execute post_tweet if present, or run the module script under __main__."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("post_tweet_mod", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"twitter_bot_class": MagicMock(TwitterBot=bot_cls)}):
        spec.loader.exec_module(mod)

    if hasattr(mod, "post_tweet"):
        return mod.post_tweet(email=email, password=password, tweet_text=text, bot_class=bot_cls)
    else:
        # Before refactoring: execute top-level script with mocked environment
        env = {}
        if email is not None:
            env["EMAIL"] = email
        if password is not None:
            env["PASSWORD"] = password
        with patch.dict(os.environ, env), patch.dict(sys.modules, {"twitter_bot_class": MagicMock(TwitterBot=bot_cls)}):
            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                runpy.run_path(MODULE_PATH, run_name="__main__")
        return True


class TestTwitterBotPostTweet(unittest.TestCase):
    """Lock down post_tweet behavior before and after refactoring."""

    def setUp(self):
        MockBot.instances.clear()

    def test_smallest_valid_input(self):
        """Smallest valid input (empty strings) executes full login->post->logout lifecycle."""
        MockBot.instances.clear()
        stdout_buf = io.StringIO()
        with redirect_stdout(stdout_buf):
            result = execute_post_tweet(email="", password="", text="")
        self.assertTrue(result)
        self.assertEqual(len(MockBot.instances), 1)
        bot = MockBot.instances[0]
        self.assertEqual(
            bot.calls,
            [("init", "", ""), ("login",), ("post_tweets", ""), ("logout",)],
        )

    def test_ordinary_valid_input(self):
        """Ordinary input posts the specified tweet text and logs out."""
        MockBot.instances.clear()
        stdout_buf = io.StringIO()
        with redirect_stdout(stdout_buf):
            result = execute_post_tweet(
                email="user@test.org",
                password="mypassword123",
                text="My bot's first tweet!",
            )
        self.assertTrue(result)
        self.assertEqual(len(MockBot.instances), 1)
        bot = MockBot.instances[0]
        self.assertEqual(
            bot.calls,
            [
                ("init", "user@test.org", "mypassword123"),
                ("login",),
                ("post_tweets", "My bot's first tweet!"),
                ("logout",),
            ],
        )

    def test_default_env_variables_fallback(self):
        """When credentials are None, reads EMAIL and PASSWORD from os.environ."""
        MockBot.instances.clear()
        with patch.dict(os.environ, {"EMAIL": "env_user@test.com", "PASSWORD": "env_password"}):
            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                result = execute_post_tweet()
        self.assertTrue(result)
        bot = MockBot.instances[0]
        self.assertEqual(bot.email, "env_user@test.com")
        self.assertEqual(bot.password, "env_password")
        self.assertEqual(bot.calls[2], ("post_tweets", "My bot's first tweet!"))

    def test_exception_handling_cleans_up_via_logout(self):
        """When an exception occurs during posting, logout is guaranteed and error is printed."""
        MockBot.instances.clear()

        class FailingBot(MockBot):
            def post_tweets(self, text):
                raise RuntimeError("Posting failed")

        stdout_buf = io.StringIO()
        with redirect_stdout(stdout_buf):
            result = execute_post_tweet(
                email="test@fail.org",
                password="pass",
                text="Fail tweet",
                bot_cls=FailingBot,
            )
        # Should catch error, log out, and return False (or complete exception handler)
        bot = FailingBot.instances[0]
        self.assertIn(("logout",), bot.calls)
        self.assertIn("Posting failed", stdout_buf.getvalue())

    def test_module_main_execution(self):
        """Executing module directly as __main__ runs the posting workflow."""
        MockBot.instances.clear()
        with (
            patch.dict(os.environ, {"EMAIL": "cli_user@test.com", "PASSWORD": "cli_pass"}),
            patch.dict(sys.modules, {"twitter_bot_class": MagicMock(TwitterBot=MockBot)}),
        ):
            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                runpy.run_path(MODULE_PATH, run_name="__main__")
        self.assertEqual(len(MockBot.instances), 1)
        bot = MockBot.instances[0]
        self.assertEqual(bot.calls, [
            ("init", "cli_user@test.com", "cli_pass"),
            ("login",),
            ("post_tweets", "My bot's first tweet!"),
            ("logout",),
        ])


if __name__ == "__main__":
    unittest.main()

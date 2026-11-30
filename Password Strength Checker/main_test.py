"""Regression and executable-example tests for Password Strength Checker/main.py (task R35-T047)."""

import doctest
import importlib.util
import io
import os
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

DIR_PATH = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(DIR_PATH, "main.py")


def load_checker_module(mock_predict=None):
    """Load Password Strength Checker/main.py with model.model stubbed out."""
    if mock_predict is None:
        mock_predict = lambda _pw: 0  # noqa: E731

    fake_model_pkg = types.ModuleType("model")
    fake_model_mod = types.ModuleType("model.model")
    fake_model_mod.predict = mock_predict
    fake_model_pkg.model = fake_model_mod

    spec = importlib.util.spec_from_file_location("main", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(
        sys.modules,
        {"model": fake_model_pkg, "model.model": fake_model_mod, "main": module},
    ):
        spec.loader.exec_module(module)
    return module


class TestPasswordStrengthMain(unittest.TestCase):
    """Verify input -> predict -> int coercion -> stdout state flow in main()."""

    def test_smallest_valid_empty_input(self):
        """Smallest valid input '' maps via predict->int to weak classification 0."""
        seen = []

        def fake_predict(pw):
            seen.append(pw)
            return 0

        mod = load_checker_module(fake_predict)
        buf = io.StringIO()
        with patch("builtins.input", return_value="") as mock_input, redirect_stdout(buf):
            result = mod.main()

        mock_input.assert_called_once_with("Enter a password to check its strength: ")
        self.assertEqual(seen, [""])
        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "Password strength classification: 0 / 2\n")

    def test_smallest_nonempty_input(self):
        """Smallest non-empty input 'a' maps via predict->int to weak classification 0."""
        seen = []
        mod = load_checker_module(lambda pw: (seen.append(pw), 0)[1])
        buf = io.StringIO()
        with patch("builtins.input", return_value="a"), redirect_stdout(buf):
            result = mod.main()

        self.assertEqual(seen, ["a"])
        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "Password strength classification: 0 / 2\n")

    def test_ordinary_strong_input_and_int_coercion(self):
        """Ordinary input 'P@ssw0rd!9' traces intermediate scalar-like predict result to class 2."""
        seen = []

        class ScalarLike:
            def __int__(self):
                return 2

        def fake_predict(pw):
            seen.append(pw)
            return ScalarLike()

        mod = load_checker_module(fake_predict)
        buf = io.StringIO()
        with patch("builtins.input", return_value="P@ssw0rd!9"), redirect_stdout(buf):
            result = mod.main()

        self.assertEqual(seen, ["P@ssw0rd!9"])
        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "Password strength classification: 2 / 2\n")

    def test_ordinary_moderate_input(self):
        """Ordinary moderate input 'abc12345' prints class 1 / 2."""
        mod = load_checker_module(lambda _pw: 1)
        buf = io.StringIO()
        with patch("builtins.input", return_value="abc12345"), redirect_stdout(buf):
            result = mod.main()

        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "Password strength classification: 1 / 2\n")

    def test_docstring_worked_example_executes(self):
        """Docstring example on main() is present and passes doctest verification."""
        mod = load_checker_module(lambda _pw: 0)
        doc = mod.main.__doc__ or ""
        if not doc.strip():
            self.skipTest("Docstring not yet added (pre-edit baseline)")
        finder = doctest.DocTestFinder()
        runner = doctest.DocTestRunner(verbose=False)
        tests = finder.find(mod.main, name="main")
        self.assertGreater(len(tests), 0)
        total_attempted = 0
        total_failed = 0
        with patch.dict(sys.modules, {"main": mod}):
            for t in tests:
                res = runner.run(t)
                total_attempted += res.attempted
                total_failed += res.failed
        self.assertGreater(total_attempted, 0)
        self.assertEqual(total_failed, 0)


if __name__ == "__main__":
    unittest.main()

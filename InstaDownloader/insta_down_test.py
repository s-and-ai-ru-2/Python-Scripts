"""Regression tests for ``connection`` in insta_down.py (task R35-T036).

insta_down.py runs the whole script at import time (banner, a live
connectivity probe, then an input loop), so importing it would do real network
I/O. These tests compile only its top-level ``def`` blocks and call
``connection`` with ``requests.get`` mocked; no network, files or input.

Run:  python3 -m unittest discover -s InstaDownloader -p "*_test.py" -v
"""
import ast
import contextlib
import inspect
import io
import unittest
from pathlib import Path
from unittest import mock

import requests

SOURCE = Path(__file__).with_name("insta_down.py")

# Rows (input, expected, actual, source line) that work/R35-T036/check.py saves as evidence.
RECORDS = []


def load_functions():
    """Compile only the top-level function definitions of insta_down.py."""
    tree = ast.parse(SOURCE.read_text(), filename=str(SOURCE))
    defs = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    module = ast.Module(body=defs, type_ignores=[])
    namespace = {"requests": requests}
    exec(compile(module, str(SOURCE), "exec"), namespace)
    return namespace


def line_of(snippet):
    """Return the 1-based line of the one source line containing ``snippet``."""
    hits = [n for n, text in enumerate(SOURCE.read_text().splitlines(), 1) if snippet in text]
    assert len(hits) == 1, "expected exactly one line containing %r, found %r" % (snippet, hits)
    return hits[0]


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.connection = load_functions()["connection"]

    # -- helpers ---------------------------------------------------------
    def expect(self, what, expected, actual):
        RECORDS.append({"test": self.id(), "what": what, "expected": expected, "actual": actual})
        self.assertEqual(expected, actual, what)

    def precondition(self, snippet, why):
        RECORDS.append({
            "test": self.id(),
            "precondition": "InstaDownloader/insta_down.py:%d" % line_of(snippet),
            "source": snippet.strip(),
            "why": why,
        })

    def call(self, *args, get=None, **kwargs):
        """Run connection(*args, **kwargs) with requests.get mocked; return (result, stdout, get_mock)."""
        out = io.StringIO()
        with mock.patch.object(requests, "get", **(get or {})) as get_mock, contextlib.redirect_stdout(out):
            result = self.connection(*args, **kwargs)
        return result, out.getvalue(), get_mock

    @staticmethod
    def ok_response():
        response = mock.Mock()
        response.raise_for_status.return_value = None
        return response

    # -- smallest valid input: connection() with no arguments --------------
    def test_smallest_input_defaults_and_success(self):
        self.precondition("def connection(", "public signature: url and timeout both have defaults")
        self.precondition("requests.get(url, timeout=timeout)", "the only network call; receives url and timeout")
        self.expect(
            "default arguments",
            [("url", "http://www.google.com/"), ("timeout", 5)],
            [(p.name, p.default) for p in inspect.signature(self.connection).parameters.values()],
        )
        response = self.ok_response()
        result, stdout, get_mock = self.call(get={"return_value": response})
        self.expect("return value", True, result)
        self.expect("stdout", "You're connected to internet\n\n", stdout)
        self.expect("requests.get calls", [mock.call("http://www.google.com/", timeout=5)], get_mock.call_args_list)
        self.expect("raise_for_status calls", 1, response.raise_for_status.call_count)

    # -- one ordinary input: explicit url and timeout ----------------------
    def test_ordinary_input_success(self):
        self.precondition("requests.get(url, timeout=timeout)", "explicit url/timeout are passed straight through")
        self.precondition("raise_for_status()", "success path: status check raises nothing")
        response = self.ok_response()
        result, stdout, get_mock = self.call("https://example.com/", timeout=2, get={"return_value": response})
        self.expect("return value", True, result)
        self.expect("stdout", "You're connected to internet\n\n", stdout)
        self.expect("requests.get calls", [mock.call("https://example.com/", timeout=2)], get_mock.call_args_list)

    def test_ordinary_input_http_error_reports_status_code(self):
        self.precondition("except requests.HTTPError", "raise_for_status HTTPError is caught and reported")
        error_response = mock.Mock(status_code=503)
        response = mock.Mock()
        response.raise_for_status.side_effect = requests.HTTPError(response=error_response)
        result, stdout, _ = self.call("https://example.com/", timeout=2, get={"return_value": response})
        self.expect("return value", False, result)
        self.expect("stdout", "Checking internet connection failed, status code 503.\n", stdout)

    def test_ordinary_input_connection_error(self):
        self.precondition("except requests.ConnectionError", "ConnectionError from requests.get is caught and reported")
        result, stdout, get_mock = self.call(
            "https://example.com/", timeout=2, get={"side_effect": requests.ConnectionError("boom")}
        )
        self.expect("return value", False, result)
        self.expect("stdout", "No internet connection available.\n", stdout)
        self.expect("requests.get calls", [mock.call("https://example.com/", timeout=2)], get_mock.call_args_list)

    # -- contract: only those two errors are handled ------------------------
    def test_other_request_errors_still_propagate(self):
        self.precondition("except requests.ConnectionError", "no other except clause exists, so ReadTimeout is not handled")
        out = io.StringIO()
        with mock.patch.object(requests, "get", side_effect=requests.ReadTimeout("slow")):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(requests.ReadTimeout):
                    self.connection("https://example.com/", timeout=2)
        self.expect("stdout", "", out.getvalue())


if __name__ == "__main__":
    unittest.main()

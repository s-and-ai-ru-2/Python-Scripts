"""Regression and mutation-detection tests for Auto WiFi Check/wifi_checker.py (task R35-T060)."""

import importlib.util
import io
import os
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

DIR_PATH = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODULE_PATH = os.path.join(DIR_PATH, "wifi_checker.py")


def load_wifi_checker(module_path=None):
    """Load wifi_checker.py with platform-dependent Windows APIs stubbed."""
    if module_path is None:
        module_path = os.environ.get("WIFI_CHECKER_MODULE_PATH", DEFAULT_MODULE_PATH)

    fake_ctypes = types.ModuleType("ctypes")
    mock_windll = MagicMock()
    mock_windll.shell32.IsUserAnAdmin.return_value = False
    mock_windll.shell32.ShellExecuteW.return_value = 0
    fake_ctypes.windll = mock_windll

    fake_sc = types.ModuleType("schedule")
    fake_sc.every = MagicMock()
    fake_sc.run_pending = MagicMock()

    spec = importlib.util.spec_from_file_location("wifi_checker_under_test", module_path)
    mod = importlib.util.module_from_spec(spec)
    with (
        patch.dict(sys.modules, {"ctypes": fake_ctypes, "schedule": fake_sc}),
        patch("builtins.open", MagicMock()),
        patch("time.sleep", side_effect=InterruptedError),
        redirect_stdout(io.StringIO()),
    ):
        try:
            spec.loader.exec_module(mod)
        except InterruptedError:
            pass
    return mod


class TestWifiCheckerEnable(unittest.TestCase):
    """Verify enable() behavior and protect against mutations in command, shell, and logging."""

    def test_netsh_command_enables_wifi(self):
        """Line 27 must invoke netsh with 'Wi-Fi enabled' and shell=True."""
        mod = load_wifi_checker()
        sub_calls = []

        def fake_call(cmd, **kwargs):
            sub_calls.append((cmd, kwargs))
            return 0

        with patch.object(mod.subprocess, "call", side_effect=fake_call):
            mod.enable()

        self.assertEqual(len(sub_calls), 1)
        cmd, kwargs = sub_calls[0]
        self.assertEqual(cmd, "netsh interface set interface Wi-Fi enabled")
        self.assertTrue(kwargs.get("shell"), "subprocess.call must specify shell=True")

    def test_enable_logging_message(self):
        """Line 29 must log 'WiFi enabled' at INFO level upon success."""
        mod = load_wifi_checker()
        log_messages = []

        with (
            patch.object(mod.subprocess, "call", return_value=0),
            patch.object(mod.logging, "info", side_effect=lambda msg: log_messages.append(msg)),
        ):
            mod.enable()

        self.assertEqual(log_messages, ["WiFi enabled"])

    def test_enable_stdout_message(self):
        """Line 28 must output 'Turning On the laptop WiFi' to stdout."""
        mod = load_wifi_checker()
        stdout_buf = io.StringIO()

        with patch.object(mod.subprocess, "call", return_value=0), redirect_stdout(stdout_buf):
            mod.enable()

        self.assertIn("Turning On the laptop WiFi", stdout_buf.getvalue())

    def test_enable_exception_handling(self):
        """Lines 30-32 catch and log any exception raised during subprocess invocation."""
        mod = load_wifi_checker()
        err_logs = []
        stdout_buf = io.StringIO()

        with (
            patch.object(mod.subprocess, "call", side_effect=RuntimeError("Subprocess failed")),
            patch.object(mod.logging, "error", side_effect=lambda msg: err_logs.append(msg)),
            redirect_stdout(stdout_buf),
        ):
            mod.enable()

        self.assertIn("Failed to enable WiFi: Subprocess failed", stdout_buf.getvalue())
        self.assertEqual(err_logs, ["Failed to enable WiFi: Subprocess failed"])


if __name__ == "__main__":
    unittest.main()

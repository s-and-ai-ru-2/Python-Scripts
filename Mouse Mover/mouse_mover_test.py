"""Regression tests for Mouse Mover/MouseMover.py (task R35-T049)."""

import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import patch

MODULE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MouseMover.py")

LEFTDOWN = 0x0002
LEFTUP = 0x0004


class _StopLoop(BaseException):
    """Sentinel raised from mocked time.sleep to exit the top-level while True loop."""


def load_mouse_mover():
    """Load MouseMover.py with win32api, win32con, and time.sleep mocked."""
    calls = []

    fake_win32api = types.ModuleType("win32api")
    fake_win32api.SetCursorPos = lambda pos: calls.append(("SetCursorPos", pos))
    fake_win32api.mouse_event = lambda flags, dx, dy, data, extra: calls.append(
        ("mouse_event", flags, dx, dy, data, extra)
    )

    fake_win32con = types.ModuleType("win32con")
    fake_win32con.MOUSEEVENTF_LEFTDOWN = LEFTDOWN
    fake_win32con.MOUSEEVENTF_LEFTUP = LEFTUP

    spec = importlib.util.spec_from_file_location("mouse_mover_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)

    with (
        patch.dict(sys.modules, {"win32api": fake_win32api, "win32con": fake_win32con}),
        patch("time.sleep", side_effect=_StopLoop),
        patch("random.randint", side_effect=[12, 34]),
    ):
        try:
            spec.loader.exec_module(module)
        except _StopLoop:
            pass

    return module, calls


class TestMouseMoverClick(unittest.TestCase):
    """Verify click(x, y) Win32 call sequence, order, and O(1) operation count."""

    @classmethod
    def setUpClass(cls):
        cls.mod, cls.import_calls = load_mouse_mover()

    def test_top_level_loop_executes_click_before_sleep(self):
        """Module top-level loop calls click(12, 34) with 3 Win32 calls before sleep(15)."""
        _, calls = load_mouse_mover()
        self.assertEqual(
            calls,
            [
                ("SetCursorPos", (12, 34)),
                ("mouse_event", LEFTDOWN, 12, 34, 0, 0),
                ("mouse_event", LEFTUP, 12, 34, 0, 0),
            ],
        )

    def test_smallest_valid_input_origin(self):
        """Smallest valid input (0, 0) emits cursor move, left-down, left-up and returns None."""
        self.import_calls.clear()
        result = self.mod.click(0, 0)
        self.assertIsNone(result)
        self.assertEqual(
            self.import_calls,
            [
                ("SetCursorPos", (0, 0)),
                ("mouse_event", LEFTDOWN, 0, 0, 0, 0),
                ("mouse_event", LEFTUP, 0, 0, 0, 0),
            ],
        )

    def test_ordinary_input_coordinates(self):
        """Ordinary input (320, 480) emits 3 ordered Win32 calls with exact coordinates."""
        self.import_calls.clear()
        result = self.mod.click(320, 480)
        self.assertIsNone(result)
        self.assertEqual(
            self.import_calls,
            [
                ("SetCursorPos", (320, 480)),
                ("mouse_event", LEFTDOWN, 320, 480, 0, 0),
                ("mouse_event", LEFTUP, 320, 480, 0, 0),
            ],
        )

    def test_operation_count_invariant_across_coordinate_scales(self):
        """click(x, y) performs exactly 3 Win32 calls regardless of coordinate magnitude."""
        for x, y in [(0, 0), (500, 500), (100000, 100000)]:
            self.import_calls.clear()
            self.mod.click(x, y)
            self.assertEqual(len(self.import_calls), 3)


if __name__ == "__main__":
    unittest.main()

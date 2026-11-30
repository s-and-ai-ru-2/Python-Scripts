"""Regression and scaling tests for Turtle Art/art2.py (task R35-T059)."""

import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

DIR_PATH = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(DIR_PATH, "art2.py")


def create_fake_turtle():
    mod = types.ModuleType("turtle")
    turtle_calls = []
    mod.turtle_calls = turtle_calls

    mod.speed = lambda *args: turtle_calls.append(("speed", args))
    mod.width = lambda *args: turtle_calls.append(("width", args))
    mod.color = lambda *args: turtle_calls.append(("color", args))
    mod.circle = lambda *args: turtle_calls.append(("circle", args))
    mod.ht = lambda *args: turtle_calls.append(("ht", args))
    mod.mainloop = lambda *args: turtle_calls.append(("mainloop", args))
    return mod, turtle_calls


def load_art2_module():
    fake_turtle, turtle_calls = create_fake_turtle()
    spec = importlib.util.spec_from_file_location("art2_under_test", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"turtle": fake_turtle}):
        spec.loader.exec_module(mod)
    return mod, fake_turtle, turtle_calls


class TestTurtleArtMain(unittest.TestCase):
    """Test operation counts, source fixture anchors, and scaling of main()."""

    def test_colors_source_fixture_anchor(self):
        """Precondition line 5 defines exact color list ['sky blue', 'navy', 'steel blue', 'cyan']."""
        mod, _, _ = load_art2_module()
        self.assertEqual(
            mod.colors,
            ["sky blue", "navy", "steel blue", "cyan"],
        )

    def test_smallest_valid_input_single_step(self):
        """Smallest valid loop step performs exactly 1 shuffle, 1 color, and 1 circle call."""
        mod, fake_turtle, calls = load_art2_module()
        calls.clear()

        # Execute 1 iteration with mock range
        with (
            patch.object(mod, "colors", ["navy", "cyan"]),
            patch("builtins.range", return_value=[0]),
            patch.object(mod.random, "shuffle") as mock_shuffle,
        ):
            mod.main()

        mock_shuffle.assert_called_once()
        self.assertEqual(len(calls), 2)  # color and circle
        self.assertEqual(calls[0][0], "color")
        self.assertEqual(calls[1], ("circle", (10, 100, 2)))

    def test_ordinary_input_102_iterations(self):
        """Ordinary main() execution performs exactly 102 loop iterations with 204 turtle calls."""
        mod, fake_turtle, calls = load_art2_module()
        calls.clear()

        shuffle_count = 0

        def counting_shuffle(seq):
            nonlocal shuffle_count
            shuffle_count += 1

        with patch.object(mod.random, "shuffle", side_effect=counting_shuffle):
            mod.main()

        self.assertEqual(shuffle_count, 102)
        color_calls = [c for c in calls if c[0] == "color"]
        circle_calls = [c for c in calls if c[0] == "circle"]
        self.assertEqual(len(color_calls), 102)
        self.assertEqual(len(circle_calls), 102)
        self.assertEqual(len(calls), 204)

    def test_circle_radii_monotonically_increasing(self):
        """Circle call radius parameter starts at 10 and increases strictly by 2 up to 212."""
        mod, fake_turtle, calls = load_art2_module()
        calls.clear()
        mod.main()

        circle_calls = [c for c in calls if c[0] == "circle"]
        radii = [c[1][0] for c in circle_calls]
        expected_radii = [10 + i for i in range(0, 204, 2)]
        self.assertEqual(radii, expected_radii)
        self.assertEqual(radii[0], 10)
        self.assertEqual(radii[-1], 212)


if __name__ == "__main__":
    unittest.main()

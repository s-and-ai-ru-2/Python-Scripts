from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, call, patch


SOURCE = Path(__file__).resolve().parents[1] / "RandColorGen.py"


class ColorContractTests(unittest.TestCase):
    def setUp(self):
        self.pygame = MagicMock()
        self.pygame.event.get.return_value = [
            SimpleNamespace(type=self.pygame.QUIT)
        ]
        with patch.dict(sys.modules, {"pygame": self.pygame}):
            self.script = runpy.run_path(str(SOURCE))

    def test_returns_ordered_rgb_for_smallest_ordinary_and_repeated_draws(self):
        for draws, expected in [
            ([0, 0, 0], (0, 0, 0)),
            ([17, 120, 203], (17, 120, 203)),
            ([255, 255, 255], (255, 255, 255)),
        ]:
            with self.subTest(draws=draws):
                with patch.object(self.script["random"], "randint", side_effect=draws):
                    actual = self.script["GenerateRandomColorValue"]()
                self.assertIs(type(actual), tuple)
                self.assertEqual(actual, expected)
                print(f"draws {draws}: expected {expected}, actual {actual}")

    def test_consumes_three_draws_without_mutating_the_display(self):
        draws = [17, 120, 203]
        canvas = self.pygame.display.set_mode.return_value
        canvas.reset_mock()
        self.pygame.display.flip.reset_mock()
        with patch.object(self.script["random"], "randint", side_effect=draws) as draw:
            self.script["GenerateRandomColorValue"]()
        self.assertEqual(draw.call_args_list, [call(0, 255), call(0, 255), call(0, 255)])
        self.assertEqual(draws, [17, 120, 203])
        self.assertEqual(canvas.mock_calls, [])
        self.pygame.display.flip.assert_not_called()
        print(f"expected three calls at (0, 255), actual {draw.call_args_list}")

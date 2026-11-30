"""Regression tests for Virtual Painter/virtual_paint_app.py (task R35-T050)."""

import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "virtual_paint_app.py"
)


class _DummyArray:
    """Minimal array stub supporting the slice/cast ops run at import time."""

    def __mul__(self, _other):
        return self

    def astype(self, _dtype):
        return self

    def __getitem__(self, _key):
        return self

    def __setitem__(self, _key, _val):
        pass


def load_virtual_painter(module_path=None):
    """Load virtual_paint_app.py with mediapipe, cv2, and numpy mocked."""
    target = module_path or os.environ.get("VIRTUAL_PAINTER_MODULE_PATH") or DEFAULT_MODULE_PATH

    fake_hands_instance = types.SimpleNamespace(
        process=lambda _rgb: types.SimpleNamespace(multi_hand_landmarks=None)
    )
    fake_hands_mod = types.SimpleNamespace(
        Hands=lambda **_kw: fake_hands_instance,
        HAND_CONNECTIONS=(),
    )
    fake_mp = types.ModuleType("mediapipe")
    fake_mp.solutions = types.SimpleNamespace(
        hands=fake_hands_mod,
        drawing_utils=types.SimpleNamespace(draw_landmarks=lambda *_a, **_kw: None),
    )

    fake_cap = types.SimpleNamespace(
        read=lambda: (True, _DummyArray()),
        release=lambda: None,
    )
    fake_cv2 = types.ModuleType("cv2")
    fake_cv2.COLOR_BGR2RGB = 4
    fake_cv2.FONT_HERSHEY_SIMPLEX = 0
    fake_cv2.WINDOW_NORMAL = 0
    fake_cv2.imread = lambda _p: _DummyArray()
    fake_cv2.VideoCapture = lambda _idx: fake_cap
    fake_cv2.flip = lambda frm, _code: frm
    fake_cv2.cvtColor = lambda frm, _code: frm
    fake_cv2.bitwise_and = lambda src1, _src2, mask=None: src1
    fake_cv2.addWeighted = lambda *_a, **_kw: _DummyArray()
    fake_cv2.putText = lambda *_a, **_kw: None
    fake_cv2.namedWindow = lambda *_a, **_kw: None
    fake_cv2.resizeWindow = lambda *_a, **_kw: None
    fake_cv2.imshow = lambda *_a, **_kw: None
    fake_cv2.waitKey = lambda _delay: 27
    fake_cv2.destroyAllWindows = lambda: None

    fake_np = types.ModuleType("numpy")
    fake_np.ones = lambda _shape: _DummyArray()

    spec = importlib.util.spec_from_file_location("virtual_paint_app_under_test", target)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"mediapipe": fake_mp, "cv2": fake_cv2, "numpy": fake_np}):
        spec.loader.exec_module(module)
    return module


class TestGetTool(unittest.TestCase):
    """Regression and boundary tests for getTool(x) with ml=150."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_virtual_painter()

    def test_module_anchors_preserved(self):
        """Module anchors ml, max_x, max_y, prevx, prevy match expected constants."""
        self.assertEqual(self.mod.ml, 150)
        self.assertEqual((self.mod.max_x, self.mod.max_y), (400, 50))
        self.assertEqual((self.mod.prevx, self.mod.prevy), (0, 0))

    def test_smallest_valid_inputs(self):
        """Smallest non-negative input (0) and smallest toolbar input (151) select 'line'."""
        self.assertEqual(self.mod.getTool(0), "line")
        self.assertEqual(self.mod.getTool(151), "line")
        self.assertIs(type(self.mod.getTool(151)), str)

    def test_ordinary_input_and_fresh_repeatability(self):
        """Ordinary coordinate x=275 returns 'draw' identically across fresh repeated calls."""
        first = self.mod.getTool(275)
        second = self.mod.getTool(275)
        self.assertEqual(first, "draw")
        self.assertEqual(first, second)

    def test_strict_less_than_boundaries(self):
        """Protected strict '<' thresholds transition at 200, 250, 300, and 350."""
        self.assertEqual(self.mod.getTool(199), "line")
        self.assertEqual(self.mod.getTool(200), "rectangle")
        self.assertEqual(self.mod.getTool(249), "rectangle")
        self.assertEqual(self.mod.getTool(250), "draw")
        self.assertEqual(self.mod.getTool(299), "draw")
        self.assertEqual(self.mod.getTool(300), "circle")
        self.assertEqual(self.mod.getTool(349), "circle")
        self.assertEqual(self.mod.getTool(350), "erase")


if __name__ == "__main__":
    unittest.main()

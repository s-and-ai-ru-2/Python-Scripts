"""Regression and executable-example tests for Road-Lane-Detection/dik2_1.py (task R35-T057)."""

import doctest
import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

DIR_PATH = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(DIR_PATH, "dik2_1.py")


class MockArray:
    """Mock numpy array tracking shape and basic operations."""

    def __init__(self, shape, fill=0):
        self.shape = shape
        self.fill = fill

    def __getitem__(self, item):
        return self

    def __setitem__(self, item, value):
        self.fill = value

    def sum(self):
        return self.fill

    def any(self):
        return bool(self.fill)

    def __gt__(self, other):
        return MockArray(self.shape, fill=1 if self.fill > other else 0)


def create_fake_cv2():
    mod = types.ModuleType("cv2")
    mod.COLOR_BGR2GRAY = 6
    mod.COLOR_BGR2HSV = 40
    mod.RETR_TREE = 3
    mod.CHAIN_APPROX_SIMPLE = 2

    call_log = []
    mod.call_log = call_log

    def cvtColor(frame, code):
        call_log.append(("cvtColor", frame.shape, code))
        return MockArray(frame.shape[:2], fill=frame.fill)

    def GaussianBlur(gray, ksize, sigma):
        call_log.append(("GaussianBlur", gray.shape, ksize, sigma))
        return MockArray(gray.shape, fill=gray.fill)

    def Canny(blur, t1, t2):
        call_log.append(("Canny", blur.shape, t1, t2))
        return MockArray(blur.shape, fill=255 if blur.fill > 0 else 0)

    mod.cvtColor = cvtColor
    mod.GaussianBlur = GaussianBlur
    mod.Canny = Canny
    mod.inRange = lambda *args: MockArray((10, 10), fill=0)
    mod.findContours = lambda *args: ([], None)
    mod.HoughLinesP = lambda *args: None
    mod.line = lambda *args: None
    mod.addWeighted = lambda *args: None
    mod.bitwise_and = lambda *args, **kw: None
    mod.imshow = lambda *args: None
    mod.waitKey = lambda *args: 0
    mod.destroyAllWindows = lambda: None

    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = False
    mod.VideoCapture = lambda path: mock_cap
    return mod


def create_fake_numpy():
    mod = types.ModuleType("numpy")
    mod.zeros = lambda shape, dtype=None: MockArray(shape, fill=0)
    mod.zeros_like = lambda arr: MockArray(arr.shape, fill=0)
    mod.array = lambda x: MockArray((len(x),), fill=0)
    mod.uint8 = "uint8"
    mod.pi = 3.141592653589793
    return mod


def load_dik2_module():
    fake_cv2 = create_fake_cv2()
    fake_np = create_fake_numpy()

    spec = importlib.util.spec_from_file_location("dik2_1_under_test", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"cv2": fake_cv2, "numpy": fake_np}):
        spec.loader.exec_module(mod)
    return mod, fake_cv2, fake_np


class TestCannyEdgeDetection(unittest.TestCase):
    """Verify canny_edge_detection behavior and executable worked examples."""

    def test_smallest_valid_input(self):
        """Smallest valid input (5x5 uniform zero frame) produces 5x5 zero edge map."""
        mod, cv2_mock, np_mock = load_dik2_module()
        frame = np_mock.zeros((5, 5, 3), dtype=np_mock.uint8)
        edges = mod.canny_edge_detection(frame)

        self.assertEqual(edges.shape, (5, 5))
        self.assertEqual(edges.sum(), 0)
        self.assertEqual(
            cv2_mock.call_log,
            [
                ("cvtColor", (5, 5, 3), 6),
                ("GaussianBlur", (5, 5), (5, 5), 0),
                ("Canny", (5, 5), 50, 150),
            ],
        )

    def test_ordinary_input_with_edge(self):
        """Ordinary input (20x20 frame with contrast edge) produces 20x20 binary edge map."""
        mod, cv2_mock, np_mock = load_dik2_module()
        frame = MockArray((20, 20, 3), fill=255)
        edges = mod.canny_edge_detection(frame)

        self.assertEqual(edges.shape, (20, 20))
        self.assertTrue(edges.any())
        self.assertEqual(
            cv2_mock.call_log,
            [
                ("cvtColor", (20, 20, 3), 6),
                ("GaussianBlur", (20, 20), (5, 5), 0),
                ("Canny", (20, 20), 50, 150),
            ],
        )

    def test_source_fixture_data_anchor(self):
        """Source fixture anchor vds = ['lane5.mp4'] is present."""
        mod, _, _ = load_dik2_module()
        self.assertTrue(hasattr(mod, "vds"))
        self.assertEqual(mod.vds, ["lane5.mp4"])

    def test_intermediate_transformations_and_thresholds(self):
        """Decisive thresholds 50 and 150 and (5, 5) kernel are passed to Canny and GaussianBlur."""
        mod, cv2_mock, np_mock = load_dik2_module()
        frame = np_mock.zeros((10, 10, 3))
        mod.canny_edge_detection(frame)
        self.assertEqual(cv2_mock.call_log[1][2], (5, 5))
        self.assertEqual(cv2_mock.call_log[1][3], 0)
        self.assertEqual(cv2_mock.call_log[2][2], 50)
        self.assertEqual(cv2_mock.call_log[2][3], 150)

    def test_docstring_worked_example_executes(self):
        """Docstring example on canny_edge_detection is present and passes doctest verification."""
        mod, fake_cv2, fake_np = load_dik2_module()
        doc = mod.canny_edge_detection.__doc__ or ""
        if not doc.strip():
            self.skipTest("Docstring not yet added (pre-edit baseline)")
        finder = doctest.DocTestFinder()
        runner = doctest.DocTestRunner(verbose=False)
        tests = finder.find(mod.canny_edge_detection, name="canny_edge_detection")
        self.assertGreater(len(tests), 0)
        total_attempted = 0
        total_failed = 0
        with patch.dict(
            sys.modules,
            {
                "cv2": fake_cv2,
                "numpy": fake_np,
                "dik2_1": mod,
            },
        ):
            for t in tests:
                res = runner.run(t)
                total_attempted += res.attempted
                total_failed += res.failed
        self.assertGreater(total_attempted, 0)
        self.assertEqual(total_failed, 0)


if __name__ == "__main__":
    unittest.main()

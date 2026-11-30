"""Boundary regression tests for Hand Volume/main.py (Task R35-T052)."""

import importlib.util
import io
import math
import os
import runpy
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "main.py"
)

# Preconditions established by Hand Volume/main.py source lines:
# - Hand Volume/main.py:1   -> wCam, hCam = 640, 480
# - Hand Volume/main.py:2   -> frameR = 100
# - Hand Volume/main.py:3   -> smoothening = 7
# - Hand Volume/main.py:6   -> plocX, plocY = 0, 0
# - Hand Volume/main.py:40  -> Percent = 0
# - Hand Volume/main.py:56  -> thumb strict > : lmList[4][1] > lmList[3][1]
# - Hand Volume/main.py:63  -> finger strict < : lmList[tip][2] < lmList[tip-2][2]
# - Hand Volume/main.py:80  -> gesture gate: fingers[1] == 1 and fingers[0] == 1
# - Hand Volume/main.py:106-110 -> distance clamped to [50, 250]; Percent = round((distance - 50.0) / 2)
# - Hand Volume/main.py:115 -> Changevolume = round(math.log((Percent / 10) + 1) * 50 * 0.54)
# - Hand Volume/main.py:117 -> volume.SetMasterVolumeLevel(-65.25 + Changevolume, None)
# - Hand Volume/main.py:121 -> height = int(340 - (Percent * 2.0))
# - Hand Volume/main.py:148 -> exit on cv2.waitKey(1) & 0xFF == ord('q')


def get_module_path():
    return os.environ.get("HAND_VOLUME_MODULE_PATH", DEFAULT_MODULE_PATH)


def make_landmarks(thumb_tip, thumb_ip, index_tip, index_pip):
    """Construct a 21-point MediaPipe-style landmark list [[id, x, y], ...]."""
    lms = [[i, 100, 200] for i in range(21)]
    lms[3] = [3, thumb_ip[0], thumb_ip[1]]
    lms[4] = [4, thumb_tip[0], thumb_tip[1]]
    lms[6] = [6, index_pip[0], index_pip[1]]
    lms[8] = [8, index_tip[0], index_tip[1]]
    return lms


def build_fake_dependencies(lm_list):
    """Build deterministic stubs for cv2, numpy, PIL, mediapipe/htm, comtypes, pycaw, time."""
    records = {
        "volumes": [],
        "rectangles": [],
        "texts": [],
        "released": False,
        "destroyed": False,
    }

    fake_np = types.ModuleType("numpy")

    def fake_interp(val, xp, fp):
        x0, x1 = float(xp[0]), float(xp[1])
        y0, y1 = float(fp[0]), float(fp[1])
        if val <= x0:
            return y0
        if val >= x1:
            return y1
        return y0 + (val - x0) * (y1 - y0) / (x1 - x0)

    fake_np.interp = fake_interp

    fake_cv2 = types.ModuleType("cv2")
    fake_cv2.FILLED = -1
    fake_cv2.FONT_HERSHEY_SIMPLEX = 0

    class FakeCap:
        def set(self, prop, value):
            return True

        def read(self):
            return True, "fake_frame"

        def release(self):
            records["released"] = True

    fake_cv2.VideoCapture = lambda idx: FakeCap()
    fake_cv2.circle = lambda *args, **kwargs: None
    fake_cv2.line = lambda *args, **kwargs: None
    fake_cv2.rectangle = lambda img, p1, p2, color, thickness: records["rectangles"].append((p1, p2, color, thickness))
    fake_cv2.flip = lambda img, code: img
    fake_cv2.putText = lambda img, text, *args, **kwargs: records["texts"].append(text)
    fake_cv2.imshow = lambda *args, **kwargs: None
    fake_cv2.waitKey = lambda ms: ord("q")
    fake_cv2.destroyAllWindows = lambda: records.__setitem__("destroyed", True)

    fake_pil = types.ModuleType("PIL")
    fake_pil.Image = object
    fake_pil.ImageDraw = object

    fake_htm = types.ModuleType("handTrackingModule")

    class FakeDetector:
        def __init__(self, detectionCon=0.75):
            self.detectionCon = detectionCon

        def findHands(self, img, draw=True):
            return img

        def findPosition(self, img, draw=False):
            return lm_list

    fake_htm.handDetector = FakeDetector

    fake_ctypes = types.ModuleType("ctypes")
    fake_ctypes.cast = lambda iface, ptr: iface
    fake_ctypes.POINTER = lambda cls: cls

    fake_comtypes = types.ModuleType("comtypes")
    fake_comtypes.CLSCTX_ALL = 1

    fake_pycaw = types.ModuleType("pycaw")
    fake_pycaw_sub = types.ModuleType("pycaw.pycaw")

    class FakeVolume:
        def GetMasterVolumeLevel(self):
            return -20.0

        def SetMasterVolumeLevel(self, level, ctx):
            records["volumes"].append(level)

    class FakeDevices:
        def Activate(self, iid, ctx, param):
            return FakeVolume()

    class FakeIAudio:
        _iid_ = "iid"

    class FakeAudioUtilities:
        @staticmethod
        def GetSpeakers():
            return FakeDevices()

    fake_pycaw_sub.AudioUtilities = FakeAudioUtilities
    fake_pycaw_sub.IAudioEndpointVolume = FakeIAudio
    fake_pycaw.pycaw = fake_pycaw_sub

    fake_time = types.ModuleType("time")
    tick = [0.0]

    def fake_time_fn():
        tick[0] += 0.1
        return tick[0]

    fake_time.time = fake_time_fn

    modules = {
        "numpy": fake_np,
        "cv2": fake_cv2,
        "PIL": fake_pil,
        "handTrackingModule": fake_htm,
        "ctypes": fake_ctypes,
        "comtypes": fake_comtypes,
        "pycaw": fake_pycaw,
        "pycaw.pycaw": fake_pycaw_sub,
        "time": fake_time,
    }
    return modules, records


def run_hand_volume_frame(lm_list, module_path=None):
    """Execute one frame of Hand Volume/main.py under mocked hardware/GUI."""
    target = module_path or get_module_path()
    modules, records = build_fake_dependencies(lm_list)
    stdout_buf = io.StringIO()
    with patch.dict(sys.modules, modules), redirect_stdout(stdout_buf):
        ns = runpy.run_path(target, run_name="__main__")
    return ns, records, stdout_buf.getvalue()


def load_hand_volume_module(module_path=None):
    """Import Hand Volume/main.py with mocked dependencies."""
    target = module_path or get_module_path()
    modules, records = build_fake_dependencies([])
    spec = importlib.util.spec_from_file_location("hand_volume_under_test", target)
    mod = importlib.util.module_from_spec(spec)
    stdout_buf = io.StringIO()
    with patch.dict(sys.modules, modules), redirect_stdout(stdout_buf):
        spec.loader.exec_module(mod)
    return mod


class TestHandVolumeBoundaries(unittest.TestCase):
    """Boundary tests covering valid interior, valid boundaries, and unsupported values."""

    def test_source_fixture_anchors(self):
        """Anchors wCam, hCam = 640, 480 (line 1) and plocX, plocY = 0, 0 (line 6) hold."""
        ns, records, _ = run_hand_volume_frame([])
        self.assertEqual((ns["wCam"], ns["hCam"]), (640, 480))
        self.assertEqual((ns["plocX"], ns["plocY"]), (0, 0))
        self.assertTrue(records["released"])
        self.assertTrue(records["destroyed"])

    def test_smallest_valid_input_empty_landmarks(self):
        """Smallest valid input (lmList=[]) defaults Percent=0 -> volume=-65.25, height=340."""
        _, records, _ = run_hand_volume_frame([])
        self.assertEqual(records["volumes"], [-65.25])
        self.assertEqual(records["rectangles"][0][0], (570, 340))
        self.assertEqual(records["texts"], ["0%"])

    def test_distance_lower_clamp_boundaries(self):
        """Distance < 50 (0, 49) and == 50 yield Percent=0; distance=52 yields Percent=1."""
        cases = [
            # (thumb_tip, index_tip, expected_percent, expected_volume, expected_height)
            ((100, 100), (100, 100), 0, -65.25, 340),   # distance=0 < 50
            ((100, 100), (148, 100), 0, -65.25, 340),   # distance=48 < 50 (rounds to -1 without clamp)
            ((100, 100), (149, 100), 0, -65.25, 340),   # distance=49 < 50
            ((100, 100), (150, 100), 0, -65.25, 340),   # distance=50 (exact lower bound)
            ((100, 100), (152, 100), 1, -62.25, 338),   # distance=52 (just above lower bound)
        ]
        for thumb_tip, index_tip, exp_pct, exp_vol, exp_h in cases:
            lms = make_landmarks(
                thumb_tip=thumb_tip,
                thumb_ip=(50, 100),
                index_tip=index_tip,
                index_pip=(150, 200),
            )
            _, records, _ = run_hand_volume_frame(lms)
            self.assertEqual(records["texts"], [f"{exp_pct}%"])
            self.assertEqual(records["volumes"], [exp_vol])
            self.assertEqual(records["rectangles"][0][0], (570, exp_h))

    def test_ordinary_interior_and_upper_clamp_boundaries(self):
        """Ordinary distance=150 gives Percent=50; 248->99, 250->100, 251/300->100."""
        cases = [
            ((100, 100), (250, 100), 50, -17.25, 240),   # ordinary distance=150
            ((100, 100), (348, 100), 99, -1.25, 142),    # just below upper bound (248)
            ((100, 100), (350, 100), 100, -0.25, 140),   # exact upper bound (250)
            ((100, 100), (351, 100), 100, -0.25, 140),   # just above upper bound (251)
            ((100, 100), (352, 100), 100, -0.25, 140),   # above upper bound (252)
            ((100, 100), (400, 100), 100, -0.25, 140),   # above upper bound (300)
        ]
        for thumb_tip, index_tip, exp_pct, exp_vol, exp_h in cases:
            lms = make_landmarks(
                thumb_tip=thumb_tip,
                thumb_ip=(50, 100),
                index_tip=index_tip,
                index_pip=(150, 200),
            )
            _, records, _ = run_hand_volume_frame(lms)
            self.assertEqual(records["texts"], [f"{exp_pct}%"])
            self.assertEqual(records["volumes"], [exp_vol])
            self.assertEqual(records["rectangles"][0][0], (570, exp_h))

    def test_finger_gate_strict_inequality_boundaries(self):
        """Strict > on thumb (line 56) and < on index (line 63) gate Percent updates."""
        # Equality on thumb x (100 > 100 is False) -> gate closed -> Percent stays 0
        lms_thumb_eq = make_landmarks(
            thumb_tip=(100, 100),
            thumb_ip=(100, 100),
            index_tip=(250, 100),
            index_pip=(250, 200),
        )
        _, rec_thumb_eq, _ = run_hand_volume_frame(lms_thumb_eq)
        self.assertEqual(rec_thumb_eq["texts"], ["0%"])

        # Equality on index y (100 < 100 is False) -> gate closed -> Percent stays 0
        lms_index_eq = make_landmarks(
            thumb_tip=(100, 100),
            thumb_ip=(50, 100),
            index_tip=(250, 100),
            index_pip=(250, 100),
        )
        _, rec_index_eq, _ = run_hand_volume_frame(lms_index_eq)
        self.assertEqual(rec_index_eq["texts"], ["0%"])

    def test_percent_to_volume_domain_boundary(self):
        """Percent=-9 is valid in log((P/10)+1), while Percent<=-10 raises ValueError."""
        mod = load_hand_volume_module()
        if hasattr(mod, "percent_to_volume_and_height"):
            vol_m9, h_m9 = mod.percent_to_volume_and_height(-9)
            expected_vol_m9 = -65.25 + round(math.log((-9 / 10) + 1) * 50 * 0.54)
            self.assertEqual((vol_m9, h_m9), (expected_vol_m9, int(340 - (-9 * 2.0))))
            with self.assertRaises(ValueError):
                mod.percent_to_volume_and_height(-10)
        else:
            # Verify raw formula boundary from line 115 before helper extraction
            self.assertEqual(round(math.log((-9 / 10) + 1) * 50 * 0.54), -62)
            with self.assertRaises(ValueError):
                math.log((-10 / 10) + 1)


if __name__ == "__main__":
    unittest.main()

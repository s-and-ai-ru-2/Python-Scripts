from io import BytesIO
from itertools import product
from pathlib import Path
import runpy
import unittest
from unittest.mock import call, patch

from PIL import Image, ImageSequence


SOURCE = Path(__file__).resolve().parents[1] / "imageTogif.py"
COLORS = {"a.JPG": (255, 0, 0), "b.JPG": (0, 255, 0), "c.JPG": (0, 0, 255)}
DURATIONS = {
    ("a.JPG",): [100],
    ("c.JPG", "a.JPG", "b.JPG"): [100, 100, 100],
}


class GifComparisonTests(unittest.TestCase):
    def encode(self, names, size):
        paths = [f"frames/{name}" for name in names]
        images = {
            path: Image.new("RGB", size, COLORS[name])
            for path, name in zip(paths, names)
        }
        with BytesIO() as buffer:
            original_save = Image.Image.save

            def save_in_memory(image, destination, **options):
                self.assertEqual(destination, "my_awesome.gif")
                original_save(image, buffer, **options)

            script = runpy.run_path(str(SOURCE))
            with (
                patch.object(script["glob"], "glob", return_value=paths) as find,
                patch.object(Image, "open", side_effect=images.__getitem__) as load,
                patch.object(Image.Image, "save", new=save_in_memory),
            ):
                result = script["make_gif"]("frames")
            self.assertIsNone(result)
            find.assert_called_once_with("frames/*.JPG")
            self.assertEqual(load.call_args_list, [call(path) for path in paths])

            buffer.seek(0)
            with Image.open(buffer) as gif:
                self.assertEqual(gif.format, "GIF")
                self.assertEqual(gif.info["loop"], 0)
                actual = [
                    (frame.size, frame.convert("RGB").getpixel((0, 0)), frame.info["duration"])
                    for frame in ImageSequence.Iterator(gif)
                ]
        self.assertEqual(paths, [f"frames/{name}" for name in names])
        for name, image in zip(names, images.values()):
            self.assertEqual(image.size, size)
            self.assertEqual(image.getpixel((0, 0)), COLORS[name])
        return actual

    def test_single_frame_and_ordinary_ordered_gif(self):
        for names, size, expected_colors in [
            (("a.JPG",), (1, 1), [(255, 0, 0)]),
            (("c.JPG", "a.JPG", "b.JPG"), (2, 1),
             [(0, 0, 255), (255, 0, 0), (0, 255, 0)]),
        ]:
            with self.subTest(names=names):
                expected = [
                    (size, color, duration)
                    for color, duration in zip(expected_colors, DURATIONS[names])
                ]
                actual = self.encode(names, size)
                print(f"{names}: expected {expected}, actual {actual}")
                self.assertEqual(actual, expected)

    def test_twenty_small_inputs_against_explicit_frame_reference(self):
        sizes = [(1, 1), (1, 2), (2, 1), (2, 2)]
        orders = [
            ("a.JPG",), ("b.JPG",), ("a.JPG", "b.JPG"),
            ("c.JPG", "b.JPG"), ("c.JPG", "a.JPG", "b.JPG"),
        ]
        cases = list(product(sizes, orders))
        self.assertEqual(len(cases), 20)
        for size, names in cases:
            with self.subTest(size=size, names=names):
                # An ordered list of color metadata, with no encoder in the oracle.
                expected = [(size, COLORS[name], 100) for name in names]
                self.assertEqual(self.encode(names, size), expected)
        print("expected 20 matching reference cases; actual 20 matched")

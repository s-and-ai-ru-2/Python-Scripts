# Cross-check GIF frames and preserve their timing

Tools used were Python 3.13.14, standard-library unittest, Pillow 13.0.0.

## Fixtures and expected results

One red JPG should encode one red 1×1 frame with a 100 ms duration. The ordinary fixture has distinct blue, red, and green frames and must preserve that order, dimensions, and 100 ms per-frame timing. Twenty additional small inputs combine four sizes and five fixed, nonrepeating frame sequences. Pillow does the actual GIF encoding and decoding entirely in memory.

## Baseline before changing the source

Before the edit, a single red 1×1 JPG produced one frame with a 200 ms duration. The smallest expected GIF is one 100 ms frame. The save call provided the first image both as the base and in the appended images. Pillow combined the duplicate. The fix appends only subsequent images. The example still writes a GIF in lookup order and keeps the same public interface.

```text
Command python3 -m unittest discover -s 'Image to GIF/tests' -p test_make_gif.py -v
```

## Actual results and source anchors

Run `python3 work/R35-T043/check.py` from the repository root. Exit status 0.

```text
Image to GIF/imageTogif.py:3 — The argument is the folder passed to the JPG lookup.
Image to GIF/imageTogif.py:9 — The input is at least one matching JPG; the lookup supplies frame order.
Image to GIF/imageTogif.py:10 — The first matching frame is the GIF’s base image.
Image to GIF/imageTogif.py:12 — The save requests 100 ms per frame and continuous looping.
Command python3 -m unittest discover -s 'Image to GIF/tests' -p test_make_gif.py -v
('a.JPG',): expected [((1, 1), (255, 0, 0), 100)], actual [((1, 1), (255, 0, 0), 100)]
('c.JPG', 'a.JPG', 'b.JPG'): expected [((2, 1), (0, 0, 255), 100), ((2, 1), (255, 0, 0), 100), ((2, 1), (0, 255, 0), 100)], actual [((2, 1), (0, 0, 255), 100), ((2, 1), (255, 0, 0), 100), ((2, 1), (0, 255, 0), 100)]
expected 20 matching reference cases; actual 20 matched
test_single_frame_and_ordinary_ordered_gif (test_make_gif.GifComparisonTests.test_single_frame_and_ordinary_ordered_gif) ... ok
test_twenty_small_inputs_against_explicit_frame_reference (test_make_gif.GifComparisonTests.test_twenty_small_inputs_against_explicit_frame_reference) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.048s

OK
```

## Deliberately wrong result

Changed `append_images=frames[1:],` to `append_images=frames,` in a temporary copy. The same check exited 1.

```text
Command python3 -m unittest discover -s 'Image to GIF/tests' -p test_make_gif.py -v
('a.JPG',): expected [((1, 1), (255, 0, 0), 100)], actual [((1, 1), (255, 0, 0), 200)]
FAIL: test_single_frame_and_ordinary_ordered_gif (test_make_gif.GifComparisonTests.test_single_frame_and_ordinary_ordered_gif) (names=('a.JPG',))
AssertionError: Lists differ: [((1, 1), (255, 0, 0), 200)] != [((1, 1), (255, 0, 0), 100)]
FAIL: test_single_frame_and_ordinary_ordered_gif (test_make_gif.GifComparisonTests.test_single_frame_and_ordinary_ordered_gif) (names=('c.JPG', 'a.JPG', 'b.JPG'))
AssertionError: Lists differ: [((2,[13 chars]55), 200), ((2, 1), (255, 0, 0), 100), ((2, 1)[15 chars]100)] != [((2,[13 chars]55), 100), ((2, 1), (255, 0, 0), 100), ((2, 1)[15 chars]100)]
FAIL: test_twenty_small_inputs_against_explicit_frame_reference (test_make_gif.GifComparisonTests.test_twenty_small_inputs_against_explicit_frame_reference) (size=(1, 1), names=('a.JPG',))
AssertionError: Lists differ: [((1, 1), (255, 0, 0), 200)] != [((1, 1), (255, 0, 0), 100)]
FAIL: test_twenty_small_inputs_against_explicit_frame_reference (test_make_gif.GifComparisonTests.test_twenty_small_inputs_against_explicit_frame_reference) (size=(1, 1), names=('b.JPG',))
AssertionError: Lists differ: [((1, 1), (0, 255, 0), 200)] != [((1, 1), (0, 255, 0), 100)]
FAIL: test_twenty_small_inputs_against_explicit_frame_reference (test_make_gif.GifComparisonTests.test_twenty_small_inputs_against_explicit_frame_reference) (size=(1, 1), names=('a.JPG', 'b.JPG'))
AssertionError: Lists differ: [((1, 1), (255, 0, 0), 200), ((1, 1), (0, 255, 0), 100)] != [((1, 1), (255, 0, 0), 100), ((1, 1), (0, 255, 0), 100)]
FAIL: test_twenty_small_inputs_against_explicit_frame_reference (test_make_gif.GifComparisonTests.test_twenty_small_inputs_against_explicit_frame_reference) (size=(1, 1), names=('c.JPG', 'b.JPG'))
AssertionError: Lists differ: [((1, 1), (0, 0, 255), 200), ((1, 1), (0, 255, 0), 100)] != [((1, 1), (0, 0, 255), 100), ((1, 1), (0, 255, 0),
```

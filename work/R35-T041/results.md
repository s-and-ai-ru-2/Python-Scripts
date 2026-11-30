# Cover the random RGB generator contract

Tools used were Python 3.13.14, standard-library unittest.

## Fixtures and expected results

The function takes no arguments. Lower-bound draws [0, 0, 0] produce (0, 0, 0), ordinary draws [17, 120, 203] produce (17, 120, 203), and repeated upper-bound draws [255, 255, 255] produce (255, 255, 255). The isolated side-effect check expects three calls with (0, 255), unchanged fixture draws, and no canvas updates.

## Baseline before changing the source

The tests passed on the unchanged source before its contract was documented.

## Actual results and source anchors

Run `python3 work/R35-T041/check.py` from the repository root. Exit status 0.

```text
Random Color Generator/RandColorGen.py:6 — The function has no parameters. Its inputs are the three controlled random draws.
Random Color Generator/RandColorGen.py:12 — Red uses the inclusive range 0 through 255.
Random Color Generator/RandColorGen.py:13 — Green uses the same inclusive range.
Random Color Generator/RandColorGen.py:14 — Blue uses the same inclusive range.
Random Color Generator/RandColorGen.py:16 — The result is an RGB tuple in draw order.
Random Color Generator/RandColorGen.py:65 — The RGB rectangle belongs to the display setup.
Random Color Generator/RandColorGen.py:70 — The hex rectangle belongs to the display setup.
Command python3 -m unittest discover -s 'Random Color Generator/tests' -p test_rand_color_gen.py -v
expected three calls at (0, 255), actual [call(0, 255), call(0, 255), call(0, 255)]
draws [0, 0, 0]: expected (0, 0, 0), actual (0, 0, 0)
draws [17, 120, 203]: expected (17, 120, 203), actual (17, 120, 203)
draws [255, 255, 255]: expected (255, 255, 255), actual (255, 255, 255)
test_consumes_three_draws_without_mutating_the_display (test_rand_color_gen.ColorContractTests.test_consumes_three_draws_without_mutating_the_display) ... ok
test_returns_ordered_rgb_for_smallest_ordinary_and_repeated_draws (test_rand_color_gen.ColorContractTests.test_returns_ordered_rgb_for_smallest_ordinary_and_repeated_draws) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.007s

OK
```

## Deliberately wrong result

Changed `return (r, g, b)` to `return (b, g, r)` in a temporary copy. The same check exited 1.

```text
Command python3 -m unittest discover -s 'Random Color Generator/tests' -p test_rand_color_gen.py -v
FAIL: test_returns_ordered_rgb_for_smallest_ordinary_and_repeated_draws (test_rand_color_gen.ColorContractTests.test_returns_ordered_rgb_for_smallest_ordinary_and_repeated_draws) (draws=[17, 120, 203])
AssertionError: Tuples differ: (203, 120, 17) != (17, 120, 203)
FAILED (failures=1)
```

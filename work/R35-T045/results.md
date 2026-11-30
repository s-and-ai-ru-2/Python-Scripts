# Make payment-calculation verification repeatable

Tools used were Python 3.13.14, standard-library unittest, openpyxl 3.1.5.

## Fixtures and expected results

A header-only workbook yields 0.00. One 30-minute row at 20 per hour yields 10.00. Two rows from 09:00 to 10:30 and 13:00 to 15:00 at 20 per hour yield 30.00 and 40.00, totaling 70.00. The ordinary fixture runs twice in fresh state and again after the boundary cases. Fixtures use real in-memory workbook data, a fixed date, and mocked GUI and file boundaries.

## Baseline before changing the source

The tests passed on the unchanged source before its contract was documented.

## Actual results and source anchors

Run `python3 work/R35-T045/check.py` from the repository root. Exit status 0.

```text
freelance-help-program/calc.py:56 — The method accepts a workbook path and numeric hourly rate.
freelance-help-program/calc.py:65 — It uses the active sheet.
freelance-help-program/calc.py:67 — Row 1 holds the headings. A header-only workbook has no payable rows.
freelance-help-program/calc.py:70 — Column 1 supplies a time for the current calendar day.
freelance-help-program/calc.py:71 — Column 2 supplies a time on the same day.
freelance-help-program/calc.py:75 — Payment is hours multiplied by the passed rate.
freelance-help-program/calc.py:85 — The calculated result is saved separately from the original input.
Command python3 -m unittest discover -s freelance-help-program/tests -p test_calculate_app_repeatability.py -v
rate 20, 2 rows: expected ((1.5, 30, '0.00'), (2, 40, '0.00')), 70; actual ((1.5, 30, '0.00'), (2, 40, '0.00')), 70
rate 20, 2 rows: expected ((1.5, 30, '0.00'), (2, 40, '0.00')), 70; actual ((1.5, 30, '0.00'), (2, 40, '0.00')), 70
rate 5, 0 rows: expected (), 0; actual (), 0
rate 20, 1 rows: expected ((0.5, 10, '0.00'),), 10; actual ((0.5, 10, '0.00'),), 10
rate 20, 2 rows: expected ((1.5, 30, '0.00'), (2, 40, '0.00')), 70; actual ((1.5, 30, '0.00'), (2, 40, '0.00')), 70
test_ordinary_fixture_repeats_in_isolation_and_after_other_inputs (test_calculate_app_repeatability.CalculateRepeatabilityTests.test_ordinary_fixture_repeats_in_isolation_and_after_other_inputs) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.053s

OK
```

## Deliberately wrong result

Changed `total_price += price` to `total_price = price` in a temporary copy. The same check exited 1.

```text
Command python3 -m unittest discover -s freelance-help-program/tests -p test_calculate_app_repeatability.py -v
FAIL: test_ordinary_fixture_repeats_in_isolation_and_after_other_inputs (test_calculate_app_repeatability.CalculateRepeatabilityTests.test_ordinary_fixture_repeats_in_isolation_and_after_other_inputs)
AssertionError: expected call not found.
FAILED (failures=1)
```

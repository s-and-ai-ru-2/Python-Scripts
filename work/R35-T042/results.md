# Document and test fake-profile count boundaries

Tools used were Python 3.13.14, standard-library unittest.

## Fixtures and expected results

| Direct-call input | Expected behavior |
| --- | --- |
| -1 | [] and no provider calls |
| 0 | [] and no provider calls |
| 1 | A list containing the first literal test record |
| 2 | A list containing both literal test records in order |

The CLI separately rejects counts below one. The test provider uses clearly marked fixture values and reserved example domains.

## Baseline before changing the source

The tests passed on the unchanged source before its contract was documented.

## Actual results and source anchors

Run `python3 work/R35-T042/check.py` from the repository root. Exit status 0.

```text
Fake Profile/FakeProfile.py:9 — The annotated direct-call input is an integer profile count.
Fake Profile/FakeProfile.py:21 — Each direct call starts with a new empty list.
Fake Profile/FakeProfile.py:22 — Zero and negative integers make no provider calls; positive integers request that many records.
Fake Profile/FakeProfile.py:79 — The interactive entry point separately requires at least one profile.
Command python3 -m unittest discover -s 'Fake Profile/tests' -p test_fake_profile_boundaries.py -v
count 2: expected [{'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture A', 'Email': 'a@example.invalid', 'SSN': 'FIXTURE-ONLY-A', 'Address': 'Fixture address A', 'Latitude': Decimal('1.25'), 'Longitude': Decimal('2.5'), 'URL': 'https://a.example.invalid'}, {'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture B', 'Email': 'b@example.invalid', 'SSN': 'FIXTURE-ONLY-B', 'Address': 'Fixture address B', 'Latitude': Decimal('3.75'), 'Longitude': Decimal('5'), 'URL': 'https://b.example.invalid'}], actual [{'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture A', 'Email': 'a@example.invalid', 'SSN': 'FIXTURE-ONLY-A', 'Address': 'Fixture address A', 'Latitude': Decimal('1.25'), 'Longitude': Decimal('2.5'), 'URL': 'https://a.example.invalid'}, {'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture B', 'Email': 'b@example.invalid', 'SSN': 'FIXTURE-ONLY-B', 'Address': 'Fixture address B', 'Latitude': Decimal('3.75'), 'Longitude': Decimal('5'), 'URL': 'https://b.example.invalid'}]
count 1: expected [{'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture A', 'Email': 'a@example.invalid', 'SSN': 'FIXTURE-ONLY-A', 'Address': 'Fixture address A', 'Latitude': Decimal('1.25'), 'Longitude': Decimal('2.5'), 'URL': 'https://a.example.invalid'}], actual [{'Locale': ['it_IT', 'en_US', 'ja_JP'], 'Name': 'Fixture A', 'Email': 'a@example.invalid', 'SSN': 'FIXTURE-ONLY-A', 'Address': 'Fixture address A', 'Latitude': Decimal('1.25'), 'Longitude': Decimal('2.5'), 'URL': 'https://a.example.invalid'}]
count -1: expected [], actual []
count 0: expected [], actual []
test_ordinary_count_preserves_record_order_and_shape (test_fake_profile_boundaries.ProfileBoundaryTests.test_ordinary_count_preserves_record_order_and_shape) ... ok
test_smallest_positive_count_returns_one_exact_record (test_fake_profile_boundaries.ProfileBoundaryTests.test_smallest_positive_count_returns_one_exact_record) ... ok
test_zero_and_negative_counts_return_fresh_empty_lists (test_fake_profile_boundaries.ProfileBoundaryTests.test_zero_and_negative_counts_return_fresh_empty_lists) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

OK
```

## Deliberately wrong result

Changed `for _ in range(num_profiles):` to `for _ in range(num_profiles - 1):` in a temporary copy. The same check exited 1.

```text
Command python3 -m unittest discover -s 'Fake Profile/tests' -p test_fake_profile_boundaries.py -v
FAIL: test_ordinary_count_preserves_record_order_and_shape (test_fake_profile_boundaries.ProfileBoundaryTests.test_ordinary_count_preserves_record_order_and_shape)
AssertionError: Lists differ: [{'Lo[232 chars]lid'}] != [{'Lo[232 chars]lid'}, {'Locale': ['it_IT', 'en_US', 'ja_JP'],[196 chars]id'}]
FAIL: test_smallest_positive_count_returns_one_exact_record (test_fake_profile_boundaries.ProfileBoundaryTests.test_smallest_positive_count_returns_one_exact_record)
AssertionError: Lists differ: [] != [{'Locale': ['it_IT', 'en_US', 'ja_JP'], '[196 chars]id'}]
FAILED (failures=2)
```

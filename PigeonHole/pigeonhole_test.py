"""Regression and failure-path tests for PigeonHole/pigeonhole.py (task R35-T048)."""

import importlib.util
import io
import os
import unittest
from contextlib import redirect_stdout

MODULE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pigeonhole.py")


def load_pigeonhole_module():
    """Load PigeonHole/pigeonhole.py while capturing top-level example stdout."""
    spec = importlib.util.spec_from_file_location("pigeonhole_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    with redirect_stdout(io.StringIO()):
        spec.loader.exec_module(module)
    return module


class TestPigeonholeSort(unittest.TestCase):
    """Cover ascending sort fixtures and the empty-input ValueError branch."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_pigeonhole_module()

    def test_smallest_supported_collection(self):
        """Smallest supported collection ([1]) remains [1] and returns None."""
        arr = [1]
        result = self.mod.pigeonhole_sort(arr)
        self.assertIsNone(result)
        self.assertEqual(arr, [1])

    def test_unsorted_distinct_fixture(self):
        """Unsorted [3, 1, 2] is sorted in place to [1, 2, 3]."""
        arr = [3, 1, 2]
        result = self.mod.pigeonhole_sort(arr)
        self.assertIsNone(result)
        self.assertEqual(arr, [1, 2, 3])

    def test_unsorted_duplicates_fixture(self):
        """Duplicate fixture [2, 2, 1] is sorted in place to [1, 2, 2]."""
        arr = [2, 2, 1]
        result = self.mod.pigeonhole_sort(arr)
        self.assertIsNone(result)
        self.assertEqual(arr, [1, 2, 2])

    def test_already_ordered_and_reversed_fixtures(self):
        """Already ordered [1, 2, 3] and reversed [3, 2, 1] both yield [1, 2, 3]."""
        ordered = [1, 2, 3]
        reversed_arr = [3, 2, 1]
        self.assertIsNone(self.mod.pigeonhole_sort(ordered))
        self.assertIsNone(self.mod.pigeonhole_sort(reversed_arr))
        self.assertEqual(ordered, [1, 2, 3])
        self.assertEqual(reversed_arr, [1, 2, 3])

    def test_empty_input_raises_value_error_and_recovers(self):
        """Empty list [] reaches line 3 min(arr) ValueError without corrupting state."""
        empty = []
        caller_other = [9, 4]
        with self.assertRaises(ValueError):
            self.mod.pigeonhole_sort(empty)

        self.assertEqual(empty, [])
        self.assertEqual(caller_other, [9, 4])

        # Ordinary valid call still succeeds after the failure case.
        follow_up = [3, 1, 2]
        result = self.mod.pigeonhole_sort(follow_up)
        self.assertIsNone(result)
        self.assertEqual(follow_up, [1, 2, 3])


if __name__ == "__main__":
    unittest.main()

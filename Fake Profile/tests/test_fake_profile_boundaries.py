from decimal import Decimal
from pathlib import Path
import runpy
import sys
from types import ModuleType
import unittest
from unittest.mock import Mock, patch


SOURCE = Path(__file__).resolve().parents[1] / "FakeProfile.py"
RECORD_A = {
    "Locale": ["it_IT", "en_US", "ja_JP"],
    "Name": "Fixture A",
    "Email": "a@example.invalid",
    "SSN": "FIXTURE-ONLY-A",
    "Address": "Fixture address A",
    "Latitude": Decimal("1.25"),
    "Longitude": Decimal("2.5"),
    "URL": "https://a.example.invalid",
}
RECORD_B = {
    "Locale": ["it_IT", "en_US", "ja_JP"],
    "Name": "Fixture B",
    "Email": "b@example.invalid",
    "SSN": "FIXTURE-ONLY-B",
    "Address": "Fixture address B",
    "Latitude": Decimal("3.75"),
    "Longitude": Decimal("5"),
    "URL": "https://b.example.invalid",
}


class ProfileBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.provider = Mock(locales=["it_IT", "en_US", "ja_JP"])
        self.provider.name.side_effect = ["Fixture A", "Fixture B"]
        self.provider.email.side_effect = ["a@example.invalid", "b@example.invalid"]
        self.provider.ssn.side_effect = ["FIXTURE-ONLY-A", "FIXTURE-ONLY-B"]
        self.provider.address.side_effect = ["Fixture address A", "Fixture address B"]
        self.provider.latitude.side_effect = [Decimal("1.25"), Decimal("3.75")]
        self.provider.longitude.side_effect = [Decimal("2.5"), Decimal("5")]
        self.provider.url.side_effect = ["https://a.example.invalid", "https://b.example.invalid"]
        fake_package = ModuleType("faker")
        fake_package.Faker = Mock(return_value=self.provider)
        with patch.dict(sys.modules, {"faker": fake_package}):
            self.script = runpy.run_path(str(SOURCE))

    def test_zero_and_negative_counts_return_fresh_empty_lists(self):
        generate = self.script["generate_fake_profiles"]
        negative, zero = generate(-1), generate(0)
        for count, actual in [(-1, negative), (0, zero)]:
            with self.subTest(count=count):
                self.assertEqual(actual, [])
                print(f"count {count}: expected [], actual {actual}")
        self.assertIsNot(negative, zero)
        self.assertEqual(self.provider.mock_calls, [])

    def test_smallest_positive_count_returns_one_exact_record(self):
        actual = self.script["generate_fake_profiles"](1)
        self.assertEqual(actual, [RECORD_A])
        print(f"count 1: expected {[RECORD_A]!r}, actual {actual!r}")

    def test_ordinary_count_preserves_record_order_and_shape(self):
        actual = self.script["generate_fake_profiles"](2)
        self.assertEqual(actual, [RECORD_A, RECORD_B])
        self.assertIsNot(actual[0], actual[1])
        self.assertEqual(self.provider.name.call_count, 2)
        print(f"count 2: expected {[RECORD_A, RECORD_B]!r}, actual {actual!r}")

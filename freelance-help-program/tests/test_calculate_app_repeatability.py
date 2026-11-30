from datetime import datetime, time
from io import BytesIO
from pathlib import Path
import runpy
import sys
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

import openpyxl


SOURCE = Path(__file__).resolve().parents[1] / "calc.py"
HEADERS = ("Start", "Finish", "Hours", "Payment")
ORDINARY_ROWS = [(time(9), time(10, 30)), (time(13), time(15))]
ORDINARY_EXPECTED = ((1.5, 30, "0.00"), (2, 40, "0.00"))
FIXED_NOW = datetime(2026, 1, 15, 12)


class CalculateRepeatabilityTests(unittest.TestCase):
    def setUp(self):
        tk = ModuleType("tkinter")
        tk.filedialog = Mock()
        tk.messagebox = self.messages = Mock()
        with patch.dict(sys.modules, {"tkinter": tk}):
            self.script = runpy.run_path(str(SOURCE))

    def check_payment(self, rows, rate, expected_rows, expected_total):
        original = BytesIO()
        fixture = openpyxl.Workbook()
        fixture.active.append(HEADERS)
        for row in rows:
            fixture.active.append(row)
        fixture.save(original)
        original_bytes = original.getvalue()

        # Each call sees fresh values loaded from the same immutable input bytes.
        loaded = openpyxl.load_workbook(BytesIO(original_bytes))
        save = loaded.save
        produced = BytesIO()
        self.messages.reset_mock()
        clock = Mock(wraps=datetime)
        clock.now.return_value = FIXED_NOW
        app_type = self.script["CalculateApp"]
        app = app_type.__new__(app_type)
        payment_globals = app_type.calculate_payment.__globals__
        with (
            patch.dict(payment_globals, {"datetime": clock}),
            patch.object(openpyxl, "load_workbook", return_value=loaded) as load,
            patch.object(loaded, "save", side_effect=lambda _: save(produced)) as write,
        ):
            result = app.calculate_payment("fixture.xlsx", rate)
        self.assertIsNone(result)
        load.assert_called_once_with("fixture.xlsx")
        write.assert_called_once_with("modified_fixture.xlsx")
        self.assertEqual(clock.now.call_count, len(rows) * 2)
        self.messages.showerror.assert_not_called()
        self.messages.showinfo.assert_called_once_with(
            "Calculation Complete", f"Total Payment: {expected_total:.2f} Shekels"
        )

        modified = openpyxl.load_workbook(produced).active
        self.assertEqual(tuple(cell.value for cell in modified[1]), HEADERS)
        self.assertEqual(
            [(modified.cell(i, 1).value, modified.cell(i, 2).value)
             for i in range(2, len(rows) + 2)], rows
        )
        actual_rows = tuple(
            (modified.cell(i, 3).value, modified.cell(i, 4).value,
             modified.cell(i, 4).number_format)
            for i in range(2, len(rows) + 2)
        )
        total = modified.cell(len(rows) + 2, 4)
        self.assertEqual(actual_rows, expected_rows)
        self.assertEqual(total.value, expected_total)
        self.assertEqual(total.number_format, "0.00")
        self.assertEqual(modified.max_row, len(rows) + 2)
        self.assertEqual(original.getvalue(), original_bytes)
        print(f"rate {rate}, {len(rows)} rows: expected {expected_rows}, {expected_total}; "
              f"actual {actual_rows}, {total.value}")

    def test_ordinary_fixture_repeats_in_isolation_and_after_other_inputs(self):
        self.check_payment(ORDINARY_ROWS, 20, ORDINARY_EXPECTED, 70)
        self.check_payment(ORDINARY_ROWS, 20, ORDINARY_EXPECTED, 70)
        self.check_payment([], 5, (), 0)
        self.check_payment([(time(9), time(9, 30))], 20, ((0.5, 10, "0.00"),), 10)
        self.check_payment(ORDINARY_ROWS, 20, ORDINARY_EXPECTED, 70)

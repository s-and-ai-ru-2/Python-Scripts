"""Independent reference-comparison tests for Expense Tracker/expense.py (Task R35-T053)."""

import importlib.util
import os
import sqlite3
import sys
import types
import unittest
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "expense.py"
)

# Preconditions established by Expense Tracker/expense.py source lines:
# - Expense Tracker/expense.py:9-18   -> def list_all_expenses(): global connector, table;
#                                        table.delete(*table.get_children());
#                                        SELECT * FROM ExpenseTracker -> table.insert('', END, values=values)
# - Expense Tracker/expense.py:146     -> connector = sqlite3.connect("Expense Tracker.db")
# - Expense Tracker/expense.py:150     -> CREATE TABLE IF NOT EXISTS ExpenseTracker
#                                        (ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
#                                         Date DATETIME, Payee TEXT, Description TEXT,
#                                         Amount FLOAT, ModeOfPayment TEXT)
# - Expense Tracker/expense.py:159     -> lbl_font = ('Georgia', 13)
# - Expense Tracker/expense.py:161     -> btn_font = ('Gill Sans MT', 13)


def get_module_path():
    return os.environ.get("EXPENSE_TRACKER_MODULE_PATH", DEFAULT_MODULE_PATH)


class FakeTreeview:
    """Minimal in-memory stand-in for ttk.Treeview used by list_all_expenses."""

    def __init__(self, initial_rows=None):
        self._items = {}
        self._order = []
        self._next_iid = 1
        for row in initial_rows or []:
            self.insert("", "end", values=row)

    def get_children(self):
        return tuple(self._order)

    def delete(self, *item_ids):
        for iid in item_ids:
            self._items.pop(iid, None)
            if iid in self._order:
                self._order.remove(iid)

    def insert(self, parent, index, values=()):
        iid = f"I{self._next_iid:04d}"
        self._next_iid += 1
        self._items[iid] = tuple(values)
        if index == "end":
            self._order.append(iid)
        else:
            self._order.insert(int(index), iid)
        return iid

    def rows(self):
        return [self._items[iid] for iid in self._order]

    def selection(self):
        return ()

    def selection_remove(self, *items):
        return None

    def config(self, **kwargs):
        return None

    def heading(self, *args, **kwargs):
        return None

    def column(self, *args, **kwargs):
        return None

    def place(self, **kwargs):
        return None

    def xview(self, *args):
        return None

    def yview(self, *args):
        return None


def build_fake_tk_modules():
    """Build deterministic GUI stubs so expense.py loads headlessly."""
    fake_tk = types.ModuleType("tkinter")
    fake_tk.TOP = "top"
    fake_tk.X = "x"
    fake_tk.Y = "y"
    fake_tk.BOTTOM = "bottom"
    fake_tk.RIGHT = "right"
    fake_tk.HORIZONTAL = "horizontal"
    fake_tk.VERTICAL = "vertical"
    fake_tk.BROWSE = "browse"
    fake_tk.CENTER = "center"
    fake_tk.END = "end"
    fake_tk.NO = False

    class DummyWidget:
        def __init__(self, *args, **kwargs):
            self._val = kwargs.get("value", "")

        def pack(self, *args, **kwargs):
            return None

        def place(self, *args, **kwargs):
            return None

        def configure(self, *args, **kwargs):
            return None

        def config(self, *args, **kwargs):
            return None

        def title(self, *args, **kwargs):
            return None

        def geometry(self, *args, **kwargs):
            return None

        def resizable(self, *args, **kwargs):
            return None

        def update(self):
            return None

        def mainloop(self):
            return None

        def get(self):
            return self._val

        def set(self, val):
            self._val = val

        def get_date(self):
            return "2026-01-01"

        def set_date(self, d):
            self._val = d

    fake_tk.Tk = DummyWidget
    fake_tk.Frame = DummyWidget
    fake_tk.Label = DummyWidget
    fake_tk.Entry = DummyWidget
    fake_tk.Button = DummyWidget
    fake_tk.OptionMenu = DummyWidget
    fake_tk.Scrollbar = DummyWidget
    fake_tk.StringVar = DummyWidget
    fake_tk.DoubleVar = DummyWidget

    fake_mb = types.ModuleType("tkinter.messagebox")
    fake_mb.showerror = lambda *a, **kw: None
    fake_mb.showinfo = lambda *a, **kw: None
    fake_mb.askyesno = lambda *a, **kw: False

    fake_ttk = types.ModuleType("tkinter.ttk")
    fake_ttk.Treeview = lambda *a, **kw: FakeTreeview()

    fake_fd = types.ModuleType("tkinter.filedialog")
    fake_fd.asksaveasfilename = lambda *a, **kw: ""

    fake_tk.messagebox = fake_mb
    fake_tk.ttk = fake_ttk
    fake_tk.filedialog = fake_fd

    fake_tkcal = types.ModuleType("tkcalendar")
    fake_tkcal.DateEntry = DummyWidget

    return {
        "tkinter": fake_tk,
        "tkinter.messagebox": fake_mb,
        "tkinter.ttk": fake_ttk,
        "tkinter.filedialog": fake_fd,
        "tkcalendar": fake_tkcal,
    }


def load_expense_module(module_path=None):
    """Load Expense Tracker/expense.py with GUI mocked and an in-memory SQLite DB."""
    target = module_path or get_module_path()
    real_connect = sqlite3.connect
    boot_conn = real_connect(":memory:")
    fake_mods = build_fake_tk_modules()

    spec = importlib.util.spec_from_file_location("expense_under_test", target)
    mod = importlib.util.module_from_spec(spec)
    with (
        patch.dict(sys.modules, fake_mods),
        patch("sqlite3.connect", side_effect=lambda *a, **kw: boot_conn),
    ):
        spec.loader.exec_module(mod)
    return mod, real_connect


def reference_list_all_expenses(operations):
    """Independent pure-Python ledger oracle (does NOT call list_all_expenses or SQL).

    Replays ledger mutations starting from an empty ledger with an explicit
    auto-incrementing ID counter and returns the expected 6-tuples in insertion order.
    """
    records = []
    next_id = 1
    for op in operations:
        kind = op[0]
        if kind == "insert":
            _, date_val, payee, desc, amount, mop = op
            records.append((next_id, date_val, payee, desc, float(amount), mop))
            next_id += 1
        elif kind == "delete_id":
            target_id = op[1]
            records = [r for r in records if r[0] != target_id]
        elif kind == "delete_all":
            records = []
        else:
            raise ValueError(f"Unsupported oracle op: {kind}")
    return records


def apply_ops_to_sqlite(conn, operations):
    """Populate fresh ExpenseTracker SQLite schema with the same operations."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ExpenseTracker "
        "(ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, "
        "Date DATETIME, Payee TEXT, Description TEXT, "
        "Amount FLOAT, ModeOfPayment TEXT)"
    )
    for op in operations:
        kind = op[0]
        if kind == "insert":
            _, date_val, payee, desc, amount, mop = op
            conn.execute(
                "INSERT INTO ExpenseTracker (Date, Payee, Description, Amount, ModeOfPayment) "
                "VALUES (?, ?, ?, ?, ?)",
                (date_val, payee, desc, amount, mop),
            )
        elif kind == "delete_id":
            conn.execute("DELETE FROM ExpenseTracker WHERE ID = ?", (op[1],))
        elif kind == "delete_all":
            conn.execute("DELETE FROM ExpenseTracker")
    conn.commit()


# >= 20 enumerated small valid scenarios covering empty, single, multi-row,
# stale table replacement, non-contiguous IDs, delete_all, and edge values.
SMALL_VALID_SCENARIOS = [
    ("01_smallest_empty_clean_table", [], []),
    ("02_empty_clears_one_stale_row", [], [(99, "2025-12-31", "Stale", "Old", 1.0, "Cash")]),
    (
        "03_empty_clears_multiple_stale_rows",
        [],
        [
            (10, "2025-01-01", "S1", "D1", 2.0, "Cash"),
            (11, "2025-01-02", "S2", "D2", 3.0, "Paytm"),
        ],
    ),
    (
        "04_smallest_single_row_zero_amount",
        [("insert", "2026-01-01", "A", "X", 0.0, "Cash")],
        [],
    ),
    (
        "05_ordinary_single_row",
        [("insert", "2026-01-15", "Alice", "Coffee", 4.5, "Cash")],
        [],
    ),
    (
        "06_ordinary_replaces_stale_table",
        [("insert", "2026-01-15", "Alice", "Coffee", 4.5, "Cash")],
        [(50, "2025-01-01", "Old", "Stale", 9.9, "Cheque")],
    ),
    (
        "07_two_rows_ordering_preserved",
        [
            ("insert", "2026-01-10", "Bob", "Lunch", 12.25, "Credit Card"),
            ("insert", "2026-01-05", "Cara", "Book", 15.0, "Debit Card"),
        ],
        [],
    ),
    (
        "08_three_rows_mixed_modes",
        [
            ("insert", "2026-02-01", "Shop", "Milk", 2.75, "Cash"),
            ("insert", "2026-02-02", "Metro", "Ticket", 1.5, "Google Pay"),
            ("insert", "2026-02-03", "Cafe", "Tea", 3.0, "Razorpay"),
        ],
        [],
    ),
    (
        "09_delete_middle_non_contiguous_ids",
        [
            ("insert", "2026-02-01", "P1", "D1", 10.0, "Cash"),
            ("insert", "2026-02-02", "P2", "D2", 20.0, "Paytm"),
            ("insert", "2026-02-03", "P3", "D3", 30.0, "Cheque"),
            ("delete_id", 2),
        ],
        [],
    ),
    (
        "10_delete_first_id",
        [
            ("insert", "2026-03-01", "P1", "D1", 5.0, "Cash"),
            ("insert", "2026-03-02", "P2", "D2", 6.0, "Cash"),
            ("delete_id", 1),
        ],
        [],
    ),
    (
        "11_delete_last_id",
        [
            ("insert", "2026-03-01", "P1", "D1", 5.0, "Cash"),
            ("insert", "2026-03-02", "P2", "D2", 6.0, "Cash"),
            ("delete_id", 2),
        ],
        [],
    ),
    (
        "12_delete_all_then_insert_keeps_autoincrement",
        [
            ("insert", "2026-03-01", "P1", "D1", 5.0, "Cash"),
            ("insert", "2026-03-02", "P2", "D2", 6.0, "Cash"),
            ("delete_all",),
            ("insert", "2026-03-03", "P3", "D3", 7.5, "Google Pay"),
        ],
        [],
    ),
    (
        "13_duplicate_payload_distinct_ids",
        [
            ("insert", "2026-04-01", "Cafe", "Espresso", 3.25, "Cash"),
            ("insert", "2026-04-01", "Cafe", "Espresso", 3.25, "Cash"),
        ],
        [],
    ),
    (
        "14_fractional_cent_amount",
        [("insert", "2026-04-02", "Store", "Pin", 0.01, "Debit Card")],
        [],
    ),
    (
        "15_large_amount",
        [("insert", "2026-04-03", "Landlord", "Rent", 12345.67, "Cheque")],
        [],
    ),
    (
        "16_punctuation_and_spaces",
        [("insert", "2026-04-04", "O'Neil & Co.", "Snack, coffee + tip", 8.4, "Credit Card")],
        [],
    ),
    (
        "17_unicode_description",
        [("insert", "2026-04-05", "Bakery", "Croissant €5", 5.0, "Cash")],
        [],
    ),
    (
        "18_four_rows_reverse_dates",
        [
            ("insert", "2026-05-04", "D", "Four", 4.0, "Cash"),
            ("insert", "2026-05-03", "C", "Three", 3.0, "Paytm"),
            ("insert", "2026-05-02", "B", "Two", 2.0, "Google Pay"),
            ("insert", "2026-05-01", "A", "One", 1.0, "Razorpay"),
        ],
        [],
    ),
    (
        "19_delete_nonexistent_id_noop",
        [
            ("insert", "2026-05-10", "Ana", "Pen", 1.25, "Cash"),
            ("delete_id", 999),
        ],
        [],
    ),
    (
        "20_five_rows_with_two_deletions",
        [
            ("insert", "2026-06-01", "U1", "Item1", 1.0, "Cash"),
            ("insert", "2026-06-02", "U2", "Item2", 2.0, "Cheque"),
            ("insert", "2026-06-03", "U3", "Item3", 3.0, "Credit Card"),
            ("insert", "2026-06-04", "U4", "Item4", 4.0, "Debit Card"),
            ("insert", "2026-06-05", "U5", "Item5", 5.0, "Paytm"),
            ("delete_id", 2),
            ("delete_id", 4),
        ],
        [(1, "2020-01-01", "Old", "Stale", 99.0, "Cash")],
    ),
    (
        "21_all_deleted_individually",
        [
            ("insert", "2026-07-01", "U1", "Item1", 10.0, "Cash"),
            ("delete_id", 1),
        ],
        [(1, "2026-07-01", "U1", "Item1", 10.0, "Cash")],
    ),
    (
        "22_integer_amount_stored_as_float",
        [("insert", "2026-07-02", "Bus", "Pass", 40, "Cash")],
        [],
    ),
    (
        "23_single_char_fields",
        [("insert", "2026-07-03", "Z", "Y", 1.0, "X")],
        [],
    ),
    (
        "24_delete_all_empty_db",
        [("delete_all",)],
        [(7, "2026-01-01", "Stale", "Row", 2.5, "Cash")],
    ),
]


class TestExpenseListAllReference(unittest.TestCase):
    """Cross-check list_all_expenses against an independent pure-Python oracle."""

    def test_source_fixture_anchors(self):
        """Source anchors lbl_font=('Georgia', 13) (line 159) and btn_font=('Gill Sans MT', 13) (line 161)."""
        mod, _ = load_expense_module()
        self.assertEqual(mod.lbl_font, ("Georgia", 13))
        self.assertEqual(mod.btn_font, ("Gill Sans MT", 13))

    def test_smallest_and_ordinary_literal_fixtures(self):
        """Verify smallest empty input and ordinary literal input against precomputed expected output."""
        mod, real_connect = load_expense_module()

        # Smallest valid input: empty ExpenseTracker table with stale UI row
        conn_small = real_connect(":memory:")
        apply_ops_to_sqlite(conn_small, [])
        mod.connector = conn_small
        mod.table = FakeTreeview([(99, "2025-12-31", "Stale", "Old", 1.0, "Cash")])
        ret_small = mod.list_all_expenses()
        self.assertIsNone(ret_small)
        self.assertEqual(mod.table.rows(), [])
        conn_small.close()

        # Ordinary input: literal single row
        conn_ord = real_connect(":memory:")
        apply_ops_to_sqlite(
            conn_ord,
            [("insert", "2026-01-15", "Alice", "Coffee", 4.5, "Cash")],
        )
        mod.connector = conn_ord
        mod.table = FakeTreeview()
        ret_ord = mod.list_all_expenses()
        self.assertIsNone(ret_ord)
        self.assertEqual(
            mod.table.rows(),
            [(1, "2026-01-15", "Alice", "Coffee", 4.5, "Cash")],
        )
        conn_ord.close()

    def test_twenty_four_small_valid_inputs_against_oracle(self):
        """Compare all 24 enumerated small valid scenarios against independent oracle."""
        mod, real_connect = load_expense_module()
        self.assertGreaterEqual(len(SMALL_VALID_SCENARIOS), 20)

        for name, ops, initial_table in SMALL_VALID_SCENARIOS:
            with self.subTest(scenario=name):
                expected = reference_list_all_expenses(ops)
                conn = real_connect(":memory:")
                try:
                    apply_ops_to_sqlite(conn, ops)
                    before_db = conn.execute("SELECT * FROM ExpenseTracker").fetchall()
                    mod.connector = conn
                    mod.table = FakeTreeview(initial_table)

                    ret = mod.list_all_expenses()
                    actual = mod.table.rows()
                    after_db = conn.execute("SELECT * FROM ExpenseTracker").fetchall()

                    self.assertIsNone(ret)
                    self.assertEqual(actual, expected)
                    # Database contents remain unmutated by list_all_expenses
                    self.assertEqual(after_db, before_db)
                finally:
                    conn.close()

    def test_idempotence_and_fresh_equivalent_state_isolation(self):
        """Calling list_all_expenses twice and across fresh equivalent DBs yields identical rows."""
        mod, real_connect = load_expense_module()
        ops = [
            ("insert", "2026-01-15", "Alice", "Coffee", 4.5, "Cash"),
            ("insert", "2026-01-16", "Bob", "Lunch", 12.0, "Paytm"),
        ]
        expected = reference_list_all_expenses(ops)

        conn1 = real_connect(":memory:")
        conn2 = real_connect(":memory:")
        try:
            apply_ops_to_sqlite(conn1, ops)
            apply_ops_to_sqlite(conn2, ops)

            mod.connector = conn1
            mod.table = FakeTreeview([(99, "stale", "x", "y", 1.0, "Cash")])
            mod.list_all_expenses()
            first_run = list(mod.table.rows())
            mod.list_all_expenses()
            second_run = list(mod.table.rows())

            mod.connector = conn2
            mod.table = FakeTreeview()
            mod.list_all_expenses()
            fresh_run = list(mod.table.rows())

            self.assertEqual(first_run, expected)
            self.assertEqual(second_run, expected)
            self.assertEqual(fresh_run, expected)
        finally:
            conn1.close()
            conn2.close()


if __name__ == "__main__":
    unittest.main()

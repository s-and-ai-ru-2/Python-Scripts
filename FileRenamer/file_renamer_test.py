"""Regression tests for FileRenamer/File_Renamer.py (task R35-T046)."""

import importlib.util
import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

MODULE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "File_Renamer.py")


def load_file_renamer(cli_inputs=("init_dir", "init_pat", "init_new"), initial_files=()):
    """Load File_Renamer.py with external I/O mocked for the top-level CLI call."""
    rename_calls = []
    listdir_calls = []

    def fake_listdir(path):
        listdir_calls.append(path)
        return list(initial_files)

    def fake_rename(src, dst):
        rename_calls.append((src, dst))

    spec = importlib.util.spec_from_file_location("file_renamer_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    with (
        patch("builtins.input", side_effect=list(cli_inputs)),
        patch("os.listdir", side_effect=fake_listdir),
        patch("os.rename", side_effect=fake_rename),
        redirect_stdout(io.StringIO()),
    ):
        spec.loader.exec_module(module)
    return module, listdir_calls, rename_calls


class TestRenameFiles(unittest.TestCase):
    """Lock down rename_files behavior before and after refactoring."""

    @classmethod
    def setUpClass(cls):
        cls.mod, _, _ = load_file_renamer()

    def test_smallest_empty_directory(self):
        """Smallest valid input (empty directory) performs no renames and returns None."""
        rename_calls = []
        with (
            patch("os.listdir", return_value=[]) as mock_listdir,
            patch("os.rename", side_effect=lambda s, d: rename_calls.append((s, d))),
        ):
            result = self.mod.rename_files("d", "a", "b")

        mock_listdir.assert_called_once_with("d")
        self.assertIsNone(result)
        self.assertEqual(rename_calls, [])

    def test_smallest_single_matching_file(self):
        """Smallest non-empty valid input renames a single matching file with counter 0."""
        rename_calls = []
        with (
            patch("os.listdir", return_value=["a.t"]) as mock_listdir,
            patch("os.rename", side_effect=lambda s, d: rename_calls.append((s, d))),
        ):
            result = self.mod.rename_files("d", "a", "b")

        mock_listdir.assert_called_once_with("d")
        self.assertIsNone(result)
        self.assertEqual(rename_calls, [("d/a.t", "d/b0.t")])

    def test_ordinary_mixed_directory(self):
        """Ordinary input renames only start-anchored regex matches in listdir order."""
        entries = ["IMG_01.jpg", "notes.txt", "IMG_02.png", "backup.IMG.jpg"]
        rename_calls = []
        with (
            patch("os.listdir", return_value=entries) as mock_listdir,
            patch("os.rename", side_effect=lambda s, d: rename_calls.append((s, d))),
        ):
            result = self.mod.rename_files("/tmp/photos", "IMG.*", "holiday_")

        mock_listdir.assert_called_once_with("/tmp/photos")
        self.assertIsNone(result)
        self.assertEqual(
            rename_calls,
            [
                ("/tmp/photos/IMG_01.jpg", "/tmp/photos/holiday_0.jpg"),
                ("/tmp/photos/IMG_02.png", "/tmp/photos/holiday_1.png"),
            ],
        )

    def test_extension_extraction_multi_dot_and_no_dot(self):
        """Extension uses file.split('.')[-1] semantics for multi-dot and dotless names."""
        entries = ["a.tar.gz", "noext"]
        rename_calls = []
        with (
            patch("os.listdir", return_value=entries),
            patch("os.rename", side_effect=lambda s, d: rename_calls.append((s, d))),
        ):
            result = self.mod.rename_files("d", ".*", "b")

        self.assertIsNone(result)
        self.assertEqual(
            rename_calls,
            [
                ("d/a.tar.gz", "d/b0.gz"),
                ("d/noext", "d/b1.noext"),
            ],
        )

    def test_module_top_level_cli_invocation(self):
        """Top-level prompts forward directory, pattern, and new_name to rename_files."""
        _, listdir_calls, rename_calls = load_file_renamer(
            cli_inputs=("/tmp/cli", "doc.*", "item_"),
            initial_files=["doc1.pdf", "readme.md"],
        )
        self.assertEqual(listdir_calls, ["/tmp/cli"])
        self.assertEqual(rename_calls, [("/tmp/cli/doc1.pdf", "/tmp/cli/item_0.pdf")])


if __name__ == "__main__":
    unittest.main()

"""Regression and failure-path tests for PDF to Audio/audio_book.py (task R35-T058)."""

import importlib.util
import io
import os
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

DIR_PATH = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(DIR_PATH, "audio_book.py")


def create_fake_pdf_reader(num_pages=3, page_text_prefix="Page"):
    mock_reader = MagicMock()
    mock_reader.numPages = num_pages

    def fake_get_page(idx):
        mock_p = MagicMock()
        mock_p.extractText.return_value = f"{page_text_prefix} {idx + 1}"
        return mock_p

    mock_reader.getPage = fake_get_page
    return mock_reader


def run_audio_book_flow(page_input, num_pages=3, speaker_sink=None):
    """Run audio_book flow, supporting both function and script modes."""
    fake_pyttsx3 = types.ModuleType("pyttsx3")
    mock_speaker = MagicMock()
    spoken_history = []

    def fake_say(text):
        spoken_history.append(text)
        if speaker_sink is not None:
            speaker_sink.append(text)

    mock_speaker.say = fake_say
    fake_pyttsx3.init = lambda: mock_speaker

    mock_reader = create_fake_pdf_reader(num_pages=num_pages)
    fake_pypdf2 = types.ModuleType("PyPDF2")
    fake_pypdf2.PdfFileReader = lambda *args, **kw: mock_reader

    spec = importlib.util.spec_from_file_location("audio_book_under_test", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)

    stdout_buf = io.StringIO()
    with (
        patch.dict(sys.modules, {"pyttsx3": fake_pyttsx3, "PyPDF2": fake_pypdf2}),
        patch("builtins.open", MagicMock()),
        patch("builtins.input", return_value=str(page_input)),
        redirect_stdout(stdout_buf),
    ):
        spec.loader.exec_module(mod)
        if hasattr(mod, "convert_pdf_to_audio"):
            # When refactored into a function, execute it
            spoken = mod.convert_pdf_to_audio(
                page_input=page_input, speaker=mock_speaker, reader=mock_reader
            )
            return spoken, spoken_history, stdout_buf.getvalue()
        else:
            # Baseline script already executed during exec_module
            return spoken_history, spoken_history, stdout_buf.getvalue()


class TestAudioBookFailureBehavior(unittest.TestCase):
    """Cover valid inputs, failure branch, and absent-result branch in audio_book.py."""

    def test_smallest_valid_input(self):
        """Smallest valid input (page '1' on 1-page PDF) reads and speaks exactly 1 page."""
        spoken, history, stdout = run_audio_book_flow(page_input="1", num_pages=1)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0], "Page 1")
        self.assertIn("1", stdout)

    def test_ordinary_valid_input(self):
        """Ordinary input (page '2' on 3-page PDF) reads and speaks remaining 2 pages."""
        spoken, history, stdout = run_audio_book_flow(page_input="2", num_pages=3)
        self.assertEqual(len(history), 2)
        self.assertEqual(history, ["Page 2", "Page 2"])

    def test_failure_behavior_invalid_page_raises_value_error(self):
        """Non-numeric input 'not_a_number' triggers ValueError at line 5 without speaking audio."""
        sink = []
        with self.assertRaises(ValueError):
            run_audio_book_flow(page_input="not_a_number", num_pages=3, speaker_sink=sink)
        self.assertEqual(sink, [])

    def test_absent_result_empty_page_range(self):
        """Requesting page '5' on 3-page PDF produces an empty range with zero pages spoken."""
        sink = []
        spoken, history, stdout = run_audio_book_flow(
            page_input="5", num_pages=3, speaker_sink=sink
        )
        self.assertEqual(history, [])
        self.assertEqual(sink, [])

    def test_module_execution_with_numeric_string(self):
        """Module execution produces expected stdout page count."""
        spoken, history, stdout = run_audio_book_flow(page_input="1", num_pages=2)
        self.assertEqual(len(history), 2)
        self.assertIn("2", stdout)


if __name__ == "__main__":
    unittest.main()

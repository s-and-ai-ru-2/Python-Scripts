from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import random
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch


SOURCE = Path(__file__).resolve().parents[1] / "wikipedia_extractor.py"
TOPICS = ("A", "Ada Lovelace", "Python (programming language)", "Mathematics", "Earth")


class WikipediaInvariantTests(unittest.TestCase):
    def run_fixture(self, topic, topic_summary, open_source_summary):
        service = Mock()
        service.summary.return_value = topic_summary
        service.page.return_value = SimpleNamespace(summary=open_source_summary)
        output = StringIO()
        with (
            patch.dict(sys.modules, {"wikipedia": service}),
            patch("builtins.input", return_value=topic) as prompt,
            redirect_stdout(output),
        ):
            runpy.run_path(str(SOURCE))
        prompt.assert_called_once_with("Enter the topic you want: ")
        self.assertEqual(
            service.mock_calls,
            [call.summary(topic), call.set_lang("jp"), call.page("Open Source")],
        )
        return output.getvalue()

    def test_smallest_and_ordinary_fixtures_have_literal_results(self):
        cases = [
            ("A", "Letter fixture.", "Open source fixture.",
             "Letter fixture.\nSummary of Open source in jp: Open source fixture.\n"),
            ("Ada Lovelace", "Computing history fixture.", "Public code fixture.",
             "Computing history fixture.\nSummary of Open source in jp: Public code fixture.\n"),
        ]
        for topic, summary, fixed, expected in cases:
            with self.subTest(topic=topic):
                actual = self.run_fixture(topic, summary, fixed)
                self.assertIs(type(actual), str)
                self.assertEqual(actual, expected)
                print(f"{topic!r}: expected {expected!r}, actual {actual!r}")

    def test_seeded_valid_topics_and_summary_text_preserve_order(self):
        generator = random.Random(35044)
        for case_number in range(100):
            topic = generator.choice(TOPICS)
            topic_summary = f"Topic fixture {case_number}: {generator.randrange(1000)}."
            fixed_summary = f"Fixed article fixture: {generator.randrange(1000)}."
            expected = f"{topic_summary}\nSummary of Open source in jp: {fixed_summary}\n"
            with self.subTest(case=case_number, topic=topic):
                for _ in range(2):
                    self.assertEqual(
                        self.run_fixture(topic, topic_summary, fixed_summary), expected
                    )
        print("expected 100 equivalent fixture pairs; actual 100 matched")

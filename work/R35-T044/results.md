# Check the Wikipedia extraction invariant without a network

Tools used were Python 3.13.14, standard-library unittest.

## Fixtures and expected results

The one-character topic A and the ordinary topic Ada Lovelace each have two literal service responses. The offline script must print the topic summary first, set the configured language, and then print the fixed Open Source summary with its label. Seed 35044 generates 100 bounded fixtures using reviewed article titles and nonempty stub summary strings.

## Baseline before changing the source

The tests passed on the unchanged source before its contract was documented.

## Actual results and source anchors

Run `python3 work/R35-T044/check.py` from the repository root. Exit status 0.

```text
Wikipedia Data Extractor/wikipedia_extractor.py:5 — The program takes one topic string from stdin.
Wikipedia Data Extractor/wikipedia_extractor.py:6 — The first summary uses the exact topic and prints its text.
Wikipedia Data Extractor/wikipedia_extractor.py:8 — The script’s configured language is the literal jp.
Wikipedia Data Extractor/wikipedia_extractor.py:9 — The language is selected after the first summary.
Wikipedia Data Extractor/wikipedia_extractor.py:11 — The fixed Open Source lookup supplies the second line.
Command python3 -m unittest discover -s 'Wikipedia Data Extractor/tests' -p test_wikipedia_invariant.py -v
expected 100 equivalent fixture pairs; actual 100 matched
'A': expected 'Letter fixture.\nSummary of Open source in jp: Open source fixture.\n', actual 'Letter fixture.\nSummary of Open source in jp: Open source fixture.\n'
'Ada Lovelace': expected 'Computing history fixture.\nSummary of Open source in jp: Public code fixture.\n', actual 'Computing history fixture.\nSummary of Open source in jp: Public code fixture.\n'
test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) ... ok
test_smallest_and_ordinary_fixtures_have_literal_results (test_wikipedia_invariant.WikipediaInvariantTests.test_smallest_and_ordinary_fixtures_have_literal_results) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.063s

OK
```

## Deliberately wrong result

Changed `wikipedia.summary(search)` to `wikipedia.summary("Open Source")` in a temporary copy. The same check exited 1.

```text
Command python3 -m unittest discover -s 'Wikipedia Data Extractor/tests' -p test_wikipedia_invariant.py -v
FAIL: test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) (case=0, topic='Python (programming language)')
AssertionError: [call.summary('Open Source'), call.set_lang('jp'), call.[15 chars]ce')] != [call.summary('Python (programming language)'), call.set[33 chars]ce')]
FAIL: test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) (case=1, topic='Mathematics')
AssertionError: [call.summary('Open Source'), call.set_lang('jp'), call.page('Open Source')] != [call.summary('Mathematics'), call.set_lang('jp'), call.page('Open Source')]
FAIL: test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) (case=2, topic='Earth')
AssertionError: [call.summary('Open Source'), call.set_lang('jp'), call.page('Open Source')] != [call.summary('Earth'), call.set_lang('jp'), call.page('Open Source')]
FAIL: test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) (case=3, topic='Mathematics')
AssertionError: [call.summary('Open Source'), call.set_lang('jp'), call.page('Open Source')] != [call.summary('Mathematics'), call.set_lang('jp'), call.page('Open Source')]
FAIL: test_seeded_valid_topics_and_summary_text_preserve_order (test_wikipedia_invariant.WikipediaInvariantTests.test_seeded_valid_topics_and_summary_text_preserve_order) (case=4, topic='A')
AssertionError: [call.summary('Open Source'), call.set_lang('jp'), call.page('Open Source')] != [call.summary('A'), call.set_lang('jp'), call.page('Open Source')]
FAIL: test_seeded_valid_topics_and_summary_text
```

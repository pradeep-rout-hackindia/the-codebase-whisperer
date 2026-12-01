import unittest

from answer import Claim, Evidence, check, locate
from search import tokenize

CHUNK = {"path": "a.py", "start": 10, "end": 12, "base": "https://example.test/a.py",
         "text": "def total(items):\n    return sum(\n        items)"}


class AnswerTests(unittest.TestCase):
    def test_quote_gives_real_line_numbers(self):
        self.assertEqual(locate("return sum( items)", CHUNK), (11, 12))

    def test_missing_or_tiny_quote_is_rejected(self):
        self.assertIsNone(locate("def something_else():", CHUNK))
        self.assertIsNone(locate("items", CHUNK))

    def test_claim_labels(self):
        good = Claim(text="t", evidence=[Evidence(source=1, quote="def total(items):")])
        bad = Claim(text="t", evidence=[Evidence(source=9, quote="def total(items):")])
        self.assertTrue(check(good, [CHUNK])["verified"])
        self.assertEqual(check(good, [CHUNK])["citations"][0]["label"], "a.py:10-10")
        self.assertFalse(check(bad, [CHUNK])["verified"])
        self.assertFalse(check(Claim(text="t", evidence=[]), [CHUNK])["verified"])

    def test_claim_with_quote_absent_from_source_is_not_verified(self):
        unsupported = Claim(
            text="The function always returns zero.",
            evidence=[Evidence(source=1, quote="return zero even when items are nonempty")])
        self.assertFalse(check(unsupported, [CHUNK])["verified"])

    def test_tokens_split_code_names(self):
        self.assertEqual(tokenize("parsed"), tokenize("parse"))
        self.assertIn("pars", tokenize("parseArgs"))

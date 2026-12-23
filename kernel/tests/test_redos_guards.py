import unittest
from pathlib import Path

import kazoeru
import kikai
import koyomi
import kyoudou
import make_page
import main


class RegexInputLimitTests(unittest.TestCase):
    def test_long_math_text_skips_regex(self):
        self.assertIsNone(main._math_expression_match("9" * 100_000))
        self.assertEqual(main._math_expression_match("2 + 2 を計算").group(1), "2 + 2")

    def test_long_calendar_text_is_rejected(self):
        self.assertIsNone(koyomi.kotae("9" * 100_000))
        self.assertIsNotNone(koyomi.kotae("3日後は何曜日"))

    def test_long_time_question_skips_numeric_regex(self):
        self.assertIsNone(kazoeru.erabu("9" * 100_000, tsukau=("jikan",)))

    def test_long_message_body_skips_address_regex(self):
        self.assertEqual(kikai._atesaki("「x」" * 2_000 + " " * 2_000), (None, None))
        self.assertEqual(kikai._atesaki("太郎に「こんにちは」とメールして"), ("太郎", "こんにちは"))

    def test_path_parser_accepts_slash_separated_paths(self):
        self.assertEqual(
            kyoudou._requested_path("この中を見て /Users/alice/docs/report.txt"),
            Path("/Users/alice/docs/report.txt"),
        )
        self.assertIsNotNone(kyoudou._requested_path(" /" + "a/" * 5_000))

    def test_title_parser_scans_unclosed_titles_linearly(self):
        self.assertEqual(make_page._title_of("fallback", "<title>" * 5_000), "fallback")
        self.assertEqual(make_page._title_of("fallback", "<TITLE>page</title>"), "page")


if __name__ == "__main__":
    unittest.main()

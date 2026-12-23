"""Security regressions for user-controlled CSV request parsing."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

import jiyuu


class CsvRequestSecurityTests(unittest.TestCase):
    def test_comma_separated_column_names_parse(self):
        self.assertEqual(
            jiyuu._csv_problems(
                "name,value\nAlice,1",
                "列は name,value の順",
                [],
                [],
            ),
            [],
        )

    def test_long_ambiguous_column_request_is_bounded(self):
        source_dir = str(Path(__file__).resolve().parent)
        script = (
            "import sys; sys.path.insert(0, sys.argv[1]); "
            "import jiyuu; "
            "jiyuu._csv_problems('name,value\\nAlice,1', "
            "'列は ' + 'a,' * 5000 + '!', [], [])"
        )
        subprocess.run(
            [sys.executable, "-c", script, source_dir],
            check=True,
            timeout=3,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()

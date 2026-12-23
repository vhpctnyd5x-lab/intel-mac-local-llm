"""Security regressions for external teacher command construction."""

from __future__ import annotations

import unittest
from unittest.mock import patch

import teachers


class TeacherCommandSecurityTests(unittest.TestCase):
    def test_rejects_option_and_shell_syntax_in_model_ids(self):
        for model in ("--help", "model;touch", "model name", "x" * 129):
            with self.subTest(model=model):
                with self.assertRaises(ValueError):
                    teachers._build_cmd(f"groq:{model}", "prompt", "")

    def test_valid_provider_model_remains_a_single_argv_value(self):
        with patch.object(teachers.os.path, "exists", return_value=True):
            argv, _ = teachers._build_cmd(
                "groq:openai/gpt-oss-120b", "prompt;not-a-shell-command", ""
            )

        self.assertEqual(argv[0], "bash")
        self.assertEqual(argv[3], "openai/gpt-oss-120b")
        self.assertEqual(argv[-1], "prompt;not-a-shell-command")


if __name__ == "__main__":
    unittest.main()

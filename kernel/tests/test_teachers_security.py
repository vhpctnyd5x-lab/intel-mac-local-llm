"""Security regressions for external teacher command construction."""

from __future__ import annotations

import unittest
from types import SimpleNamespace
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

    def test_external_teacher_executes_argv_without_a_shell(self):
        argv = ["bash", "/trusted/helper.sh", "-m", "model", "prompt;data"]
        result = SimpleNamespace(returncode=0, stdout="ok", stderr="")
        with patch.object(teachers, "_build_cmd", return_value=(argv, {})):
            with patch.object(teachers.subprocess, "run", return_value=result) as run:
                response = teachers._ask_once("groq:model", "prompt;data")

        self.assertIsNone(response["error"])
        self.assertEqual(run.call_args.args[0], argv)
        self.assertIs(run.call_args.kwargs["shell"], False)


if __name__ == "__main__":
    unittest.main()

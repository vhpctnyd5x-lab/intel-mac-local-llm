"""Security regressions for local file access checks."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class AllowedPathSecurityTests(unittest.TestCase):
    def test_rejects_path_with_invalid_null_byte(self):
        self.assertFalse(server._allowed("/tmp/invalid\x00path"))

    def test_rejects_symlink_from_allowed_directory_to_external_file(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp, "home")
            outside = Path(temp, "outside")
            desktop = home / "Desktop"
            desktop.mkdir(parents=True)
            outside.mkdir()
            secret = outside / "secret.txt"
            secret.write_text("private")
            link = desktop / "shortcut.txt"
            link.symlink_to(secret)

            with patch.dict(os.environ, {"HOME": str(home)}):
                self.assertFalse(server._allowed(str(link)))
                self.assertFalse(server._allowed(str(secret)))

    def test_allows_existing_file_inside_an_allowed_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            desktop = home / "Desktop"
            desktop.mkdir()
            file = desktop / "notes.txt"
            file.write_text("hello")

            with patch.dict(os.environ, {"HOME": str(home)}):
                self.assertTrue(server._allowed(str(file)))


if __name__ == "__main__":
    unittest.main()

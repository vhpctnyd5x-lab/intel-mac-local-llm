"""Security regressions for the local file access guard."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kernel"))
_SERVER_SPEC = importlib.util.spec_from_file_location(
    "dougu_server_security_test", Path(__file__).with_name("server.py")
)
assert _SERVER_SPEC is not None and _SERVER_SPEC.loader is not None
server = importlib.util.module_from_spec(_SERVER_SPEC)
_SERVER_SPEC.loader.exec_module(server)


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

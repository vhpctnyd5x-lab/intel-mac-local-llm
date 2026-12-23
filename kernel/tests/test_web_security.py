"""Security regression tests for the production web-reading module."""

from __future__ import annotations

import socket
import unittest
from urllib.parse import quote
from unittest.mock import MagicMock, patch

import web


def dns_answer(address: str, port: int = 80):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    sockaddr = (address, port, 0, 0) if family == socket.AF_INET6 else (address, port)
    return [(family, socket.SOCK_STREAM, 6, "", sockaddr)]


class WebSecurityTests(unittest.TestCase):
    def test_question_cleanup_handles_long_untrusted_text_and_preserves_simple_queries(self):
        self.assertEqual(web._toi_seiri("富士山の標高は何メートルですか？"), "富士山の標高")
        self.assertEqual(web._toi_seiri("日本の首都"), "日本の首都")
        long_query = "何" * 100_000
        self.assertEqual(len(web._toi_seiri(long_query)), len(long_query))

    def test_duckduckgo_redirect_unwrap_requires_the_real_host(self):
        target = "https://example.test/article"
        genuine = "https://links.duckduckgo.com/l/?uddg=" + quote(target, safe="")
        fake = "https://evilduckduckgo.com/l/?uddg=" + quote(target, safe="")

        self.assertEqual(web._ddg_no_saki(genuine), target)
        self.assertEqual(web._ddg_no_saki(fake), fake)
        self.assertTrue(web._host_matches_domain("https://ja.wikipedia.org/wiki/X", "wikipedia.org"))
        self.assertFalse(web._host_matches_domain("https://wikipedia.org.attacker.test/", "wikipedia.org"))
        self.assertFalse(web._host_matches_domain("http://[invalid/", "wikipedia.org"))

    def test_rejects_private_address_returned_during_connection_resolution(self):
        with patch.object(
            web.socket,
            "getaddrinfo",
            side_effect=[dns_answer("8.8.8.8"), dns_answer("127.0.0.1")],
        ):
            with patch.object(web.socket, "create_connection") as connect:
                result = web.yomu("http://example.test/")

        self.assertIsNotNone(result["error"])
        self.assertIn("内側", result["error"])
        connect.assert_not_called()

    def test_fetch_handler_pins_the_resolved_ip(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.code = 200
        response.msg = "OK"
        response.url = "http://example.test/"
        response.headers.get.return_value = "text/plain"
        response.read.return_value = b"public page"
        with patch.object(
            web.socket, "getaddrinfo", return_value=dns_answer("8.8.8.8")
        ):
            with patch.object(
                web._PinnedHTTPHandler, "do_open", return_value=response
            ) as do_open:
                result = web.yomu("http://example.test/")

        self.assertIsNone(result["error"])
        connection_class, _ = do_open.call_args.args
        self.assertIs(connection_class, web._PinnedHTTPConnection)
        self.assertEqual(do_open.call_args.kwargs["addresses"], ["8.8.8.8"])
        with patch.object(web.socket, "create_connection", return_value=MagicMock()) as connect:
            connection_class("example.test", addresses=["8.8.8.8"], timeout=3).connect()
        connect.assert_called_once_with(("8.8.8.8", 80), 3, None)

    def test_https_connection_requires_tls_12_or_newer(self):
        connection = web._PinnedHTTPSConnection(
            "example.test", addresses=["8.8.8.8"], timeout=3
        )
        raw_socket = MagicMock()
        context = MagicMock()
        with patch.object(web.socket, "create_connection", return_value=raw_socket):
            with patch.object(web.ssl, "create_default_context", return_value=context):
                connection.connect()

        self.assertEqual(context.minimum_version, web.ssl.TLSVersion.TLSv1_2)
        context.wrap_socket.assert_called_once_with(
            raw_socket, server_hostname="example.test"
        )


if __name__ == "__main__":
    unittest.main()

"""Security regression tests for the production web-reading module."""

from __future__ import annotations

import socket
import unittest
from unittest.mock import MagicMock, patch

import web


def dns_answer(address: str, port: int = 80):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    sockaddr = (address, port, 0, 0) if family == socket.AF_INET6 else (address, port)
    return [(family, socket.SOCK_STREAM, 6, "", sockaddr)]


class WebSecurityTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()

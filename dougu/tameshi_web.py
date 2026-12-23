#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Web 読み取りの DNS rebinding / SSRF 防止試験。"""
import socket
import unittest
from unittest.mock import patch, MagicMock

import web


class URLSafetyTests(unittest.TestCase):
    def test_rejects_private_dns_answers(self):
        private_answer = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80))]
        with patch.object(web.socket, "getaddrinfo", return_value=private_answer):
            self.assertIsNotNone(web._anzen_na_url("http://example.test/"))

    def test_rejects_a_mixed_public_and_private_dns_answer(self):
        mixed_answers = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", 80)),
        ]
        with patch.object(web.socket, "getaddrinfo", return_value=mixed_answers):
            self.assertIsNotNone(web._anzen_na_url("http://example.test/"))

    def test_connects_to_the_ip_that_was_validated(self):
        public_answer = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80))]
        with patch.object(web.socket, "getaddrinfo", return_value=public_answer) as resolve:
            error, host, port, addresses = web._resolve_public_url("http://example.test/")
            self.assertIsNone(error)
            self.assertEqual((host, port, addresses), ("example.test", 80, ["8.8.8.8"]))
            with patch.object(web.socket, "create_connection", return_value=MagicMock()) as connect:
                web._PinnedHTTPConnection(host, addresses=addresses, timeout=3).connect()
            connect.assert_called_once_with(("8.8.8.8", 80), 3, None)
            resolve.assert_called_once()

    def test_https_uses_the_original_hostname_for_tls_after_ip_pinning(self):
        raw_socket = MagicMock()
        tls_socket = MagicMock()
        with patch.object(web.socket, "create_connection", return_value=raw_socket) as connect:
            with patch.object(web.ssl, "create_default_context") as context:
                context.return_value.wrap_socket.return_value = tls_socket
                web._PinnedHTTPSConnection(
                    "example.test:443", addresses=["8.8.8.8"], timeout=3
                ).connect()
        connect.assert_called_once_with(("8.8.8.8", 443), 3, None)
        context.return_value.wrap_socket.assert_called_once_with(
            raw_socket, server_hostname="example.test"
        )
        self.assertEqual(
            context.return_value.minimum_version, web.ssl.TLSVersion.TLSv1_2
        )

    def test_tries_only_validated_addresses_until_one_connects(self):
        private_answer = (OSError("unreachable"), MagicMock())
        with patch.object(
            web.socket, "create_connection", side_effect=private_answer
        ) as connect:
            web._PinnedHTTPConnection(
                "example.test", addresses=["8.8.8.8", "1.1.1.1"], timeout=3
            ).connect()
        self.assertEqual(connect.call_count, 2)
        self.assertEqual(connect.call_args_list[0].args[0], ("8.8.8.8", 80))
        self.assertEqual(connect.call_args_list[1].args[0], ("1.1.1.1", 80))

    def test_rejects_urls_with_embedded_credentials(self):
        self.assertIsNotNone(web._anzen_na_url("http://user:pass@example.com/"))


if __name__ == "__main__":
    unittest.main()

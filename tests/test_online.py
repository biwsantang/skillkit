"""Online link checking: no public network is used by these tests."""

import socket
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import httpcore
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skillkit.online import PublicBackend, check_one


class OnlineTests(unittest.TestCase):
    def test_statuses_and_redirect_to_private_are_not_broken(self):
        seen = []

        def respond(request):
            seen.append(str(request.url))
            if request.url.path == "/missing":
                return httpx.Response(404)
            if request.url.path == "/rate":
                return httpx.Response(429)
            if request.url.path == "/redirect":
                return httpx.Response(302, headers={"location": "http://127.0.0.1/private"})
            return httpx.Response(200)

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            self.assertEqual(check_one(client, "https://example.com/missing")[0], "broken")
            self.assertEqual(check_one(client, "https://example.com/rate")[0], "unavailable")
            self.assertEqual(check_one(client, "https://example.com/redirect")[0], "unavailable")
            self.assertFalse(any("127.0.0.1" in value for value in seen))

    def test_dns_rebinding_is_avoided_by_connecting_to_resolved_public_ip(self):
        backend = PublicBackend()
        records = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443))]
        with (
            patch("socket.getaddrinfo", return_value=records),
            patch.object(backend.backend, "connect_tcp", return_value="stream") as connect,
        ):
            self.assertEqual(backend.connect_tcp("example.com", 443), "stream")
            self.assertEqual(connect.call_args.args[0], "8.8.8.8")
        records.append((socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443)))
        with (
            patch("socket.getaddrinfo", return_value=records),
            self.assertRaises(httpcore.ConnectError),
        ):
            backend.connect_tcp("example.com", 443)

    def test_authentication_and_timeout_are_unavailable(self):
        def fail(request):
            if request.url.path == "/auth":
                return httpx.Response(401)
            raise httpx.ReadTimeout("timed out")

        with httpx.Client(transport=httpx.MockTransport(fail)) as client:
            self.assertEqual(check_one(client, "https://example.com/auth")[0], "unavailable")
            self.assertEqual(check_one(client, "https://example.com/timeout")[0], "unavailable")

    def test_dns_timeout_does_not_hold_up_request(self):
        def slow(*args, **kwargs):
            time.sleep(0.2)
            return []

        started = time.monotonic()
        with (
            patch("socket.getaddrinfo", side_effect=slow),
            self.assertRaises(httpcore.ConnectError),
        ):
            PublicBackend().connect_tcp("example.com", 443, timeout=0.01)
        self.assertLess(time.monotonic() - started, 0.15)


if __name__ == "__main__":
    unittest.main()

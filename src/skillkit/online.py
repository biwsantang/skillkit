"""Explicit online link checks with DNS-pinned public-only connections."""

from __future__ import annotations

import ipaddress
import queue
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpcore
import httpx

_DNS_SLOTS = threading.BoundedSemaphore(8)


def _resolve(host: str, port: int, timeout: float | None) -> Any:
    """Bound DNS waits and the number of resolver threads left behind by a timeout."""
    if not _DNS_SLOTS.acquire(blocking=False):
        raise OSError("DNS resolver capacity exhausted")
    result: queue.Queue[Any] = queue.Queue(maxsize=1)

    def resolve() -> None:
        try:
            result.put((True, socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
        except OSError as exc:
            result.put((False, exc))
        finally:
            _DNS_SLOTS.release()

    threading.Thread(target=resolve, daemon=True).start()
    try:
        success, value = result.get(timeout=min(timeout if timeout is not None else 5.0, 5.0))
    except queue.Empty as exc:
        raise OSError("DNS resolution timed out") from exc
    if not success:
        raise value
    return value


class PublicBackend(httpcore.NetworkBackend):
    """Resolve and pin public addresses before opening a TCP connection."""

    def __init__(self) -> None:
        self.backend = httpcore.SyncBackend()

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> httpcore.NetworkStream:
        try:
            records = _resolve(host, port, timeout)
            addresses = sorted({row[4][0] for row in records})
            if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
                raise httpcore.ConnectError("blocked non-public or mixed DNS addresses")
        except (OSError, ValueError) as exc:
            raise httpcore.ConnectError(f"DNS resolution failed: {exc}") from exc
        return self.backend.connect_tcp(addresses[0], port, timeout, local_address, socket_options)

    def connect_unix_socket(
        self, path: str, timeout: float | None = None, socket_options: Any = None
    ) -> httpcore.NetworkStream:
        raise httpcore.ConnectError("Unix sockets are not supported")

    def sleep(self, seconds: float) -> None:
        self.backend.sleep(seconds)


class PublicTransport(httpx.HTTPTransport):
    """HTTPX transport using httpcore's pinned-address network backend.

    HTTPX 0.29.0 does not expose its network backend as a public constructor
    argument, so this adapter replaces its pool with the public httpcore pool.
    Both versions are pinned and guarded by compatibility tests.
    """

    def __init__(self) -> None:
        self._pool = httpcore.ConnectionPool(
            ssl_context=httpx.create_ssl_context(trust_env=False),
            max_connections=8,
            max_keepalive_connections=4,
            network_backend=PublicBackend(),
        )


def _url_error(url: str) -> str | None:
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            return "unsupported URL or credentials"
        _ = parsed.port
        try:
            address = ipaddress.ip_address(parsed.hostname)
        except ValueError:
            return None
        return None if address.is_global else "blocked non-public address"
    except ValueError:
        return "invalid URL"


def check_one(client: httpx.Client, url: str, max_redirects: int = 5) -> tuple[str, str]:
    """Return ok, broken, or unavailable; never call transient errors broken."""
    current = url
    for redirects in range(max_redirects + 1):
        problem = _url_error(current)
        if problem:
            return "unavailable", problem
        try:
            method = "HEAD"
            for _ in range(2):
                with client.stream(method, current) as response:
                    status = response.status_code
                    location = response.headers.get("location")
                if status in (405, 501) and method == "HEAD":
                    method = "GET"
                    continue
                break
            if status in (301, 302, 303, 307, 308):
                if not location or redirects == max_redirects:
                    return "unavailable", "invalid or excessive redirects"
                current = urljoin(current, location)
                continue
            if 200 <= status < 300:
                return "ok", f"HTTP {status}"
            if status in (404, 410):
                return "broken", f"HTTP {status}"
            return "unavailable", f"HTTP {status}"
        except (httpx.HTTPError, OSError, ValueError) as exc:
            return "unavailable", str(exc) or type(exc).__name__
    return "unavailable", "redirect limit exceeded"


def check(urls: list[str], workers: int = 8) -> dict[str, tuple[str, str]]:
    """Check each unique URL with bounded connection concurrency; online only."""
    with (
        httpx.Client(
            transport=PublicTransport(), trust_env=False, follow_redirects=False, timeout=10.0
        ) as client,
        ThreadPoolExecutor(max_workers=max(1, min(workers, 8))) as pool,
    ):
        return dict(zip(urls, pool.map(lambda url: check_one(client, url), urls), strict=True))

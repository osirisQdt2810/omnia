"""``WebSocket``: the client side of RFC 6455 over one TCP (or TLS) connection, stdlib only.

What a live transcription needs and no more: the opening handshake (``Authorization`` and the
mode header ride on it like on any request), text and binary frames sent masked, frames read
whole (a fragmented message joined), a ``ping`` answered with its ``pong``, and the closing
handshake. A handshake the server refuses with an HTTP answer raises
:class:`~omnia_infer.client.errors.InferError` from its error body, as any request would.

Sends may come from one thread while another reads (a microphone's thread feeding audio, a
reader thread taking events): sends are serialised by a lock; one reader at a time.

Holds ``SocketMessage``, ``WebSocket``.
"""

from __future__ import annotations

import base64
import contextlib
import dataclasses
import hashlib
import json
import os
import socket
import ssl
import struct
import threading
import urllib.parse
from typing import Mapping, Optional

from omnia_infer.client.errors import ErrorBody, ErrorCode, InferError

#: The opcodes (RFC 6455 §5.2).
CONTINUATION, TEXT, BINARY, CLOSE, PING, PONG = 0x0, 0x1, 0x2, 0x8, 0x9, 0xA
#: Appended to the client's key before the server's accept is hashed (§1.3).
_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
#: The most a server's handshake answer may hold before its body.
_MAX_HEAD = 64 * 1024
#: The largest message read (a transcript is a few kB): a server sending more is refused.
_MAX_MESSAGE = 8 * 1024 * 1024


@dataclasses.dataclass(frozen=True)
class SocketMessage:
    """One whole message read: ``opcode`` ``TEXT``, ``BINARY`` or ``CLOSE`` (its ``code``)."""

    opcode: int
    data: bytes = b""
    code: int = 0

    @property
    def text(self) -> str:
        return self.data.decode("utf-8")


class WebSocket:
    """One open WebSocket (see the module docstring); :meth:`connect` opens it."""

    def __init__(self, sock: socket.socket, buffered: bytes = b"") -> None:
        self._sock = sock
        self._buffer = bytearray(buffered)
        self._send_lock = threading.Lock()
        self.closed = False

    @classmethod
    def connect(cls, url: str, headers: Mapping[str, str], timeout: float = 30.0,
                context: Optional[ssl.SSLContext] = None) -> WebSocket:
        """Open ``url`` (``http(s)://`` or ``ws(s)://``) with ``headers`` on the handshake.

        ``timeout`` bounds the connection and the handshake; reads after it block (a reader
        thread waits for the server as long as the stream lasts).

        Raises:
            InferError: the server answered the handshake with an HTTP error (its error body),
                or with something that is not a WebSocket.
            OSError: the server could not be reached.
        """
        parts = urllib.parse.urlsplit(url)
        secure = parts.scheme in ("https", "wss")
        host = parts.hostname or "localhost"
        port = parts.port or (443 if secure else 80)
        sock = socket.create_connection((host, port), timeout=timeout)
        try:
            if secure:
                sock = (context or ssl.create_default_context()).wrap_socket(
                    sock, server_hostname=host)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            authority = host if parts.port is None else f"{host}:{port}"
            lines = [f"GET {target} HTTP/1.1", f"Host: {authority}", "Upgrade: websocket",
                     "Connection: Upgrade", f"Sec-WebSocket-Key: {key}",
                     "Sec-WebSocket-Version: 13"]
            lines += [f"{name}: {value}" for name, value in headers.items()
                      if name.lower() not in ("host", "upgrade", "connection", "content-type")]
            sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
            head, rest = cls._read_head(sock)
            status, answered = cls._parse_head(head)
            if status != 101:
                raise cls._refusal(sock, status, answered, rest)
            expected = base64.b64encode(
                hashlib.sha1((key + _GUID).encode("ascii")).digest()).decode("ascii")
            if answered.get("sec-websocket-accept") != expected:
                raise InferError(502, ErrorCode.ENGINE_ERROR,
                                 "the server's WebSocket handshake does not match")
            sock.settimeout(None)
            return cls(sock, rest)
        except BaseException:
            sock.close()
            raise

    # --- sending ---------------------------------------------------------------------------
    def send_text(self, text: str) -> None:
        self._send(TEXT, text.encode("utf-8"))

    def send_binary(self, data: bytes) -> None:
        self._send(BINARY, data)

    def close(self, code: int = 1000) -> None:
        """Send a close frame (once) and shut the connection; safe to call again."""
        if self.closed:
            return
        with contextlib.suppress(OSError):
            self._send(CLOSE, struct.pack("!H", code))
        self.closed = True
        with contextlib.suppress(OSError):
            self._sock.close()

    def _send(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        if length < 126:
            head = struct.pack("!BB", 0x80 | opcode, 0x80 | length)
        elif length < 1 << 16:
            head = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, length)
        else:
            head = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, length)
        masked = self._mask(payload, mask)
        with self._send_lock:
            if self.closed:
                raise OSError("the WebSocket is closed")
            self._sock.sendall(head + mask + masked)

    @staticmethod
    def _mask(payload: bytes, mask: bytes) -> bytes:
        """``payload`` XOR the repeating ``mask``, as one big-integer XOR (fast in pure
        Python for audio frames)."""
        length = len(payload)
        repeated = (mask * (length // 4 + 1))[:length]
        value = int.from_bytes(payload, "big") ^ int.from_bytes(repeated, "big")
        return value.to_bytes(length, "big")

    # --- reading ---------------------------------------------------------------------------
    def receive(self) -> SocketMessage:
        """The next whole message; a ``ping`` is answered on the way. A ``CLOSE`` message (or
        the connection ending) closes this side too.

        Raises:
            OSError: the connection failed while reading.
        """
        parts: list[bytes] = []
        first = 0
        while True:
            try:
                fin, opcode, payload = self._frame()
            except EOFError:
                self.closed = True
                return SocketMessage(CLOSE, b"", 1006)
            if opcode == PING:
                with contextlib.suppress(OSError):
                    self._send(PONG, payload)
                continue
            if opcode == PONG:
                continue
            if opcode == CLOSE:
                code = struct.unpack("!H", payload[:2])[0] if len(payload) >= 2 else 1005
                self.close(code if code in (1000, 1001) else 1000)
                return SocketMessage(CLOSE, payload[2:], code)
            if opcode != CONTINUATION:
                first = opcode
            parts.append(payload)
            if sum(len(part) for part in parts) > _MAX_MESSAGE:
                self.close(1009)
                raise OSError("the server sent a message too large to read")
            if fin:
                return SocketMessage(first, b"".join(parts))

    def _frame(self) -> tuple[bool, int, bytes]:
        head = self._exactly(2)
        fin, opcode = bool(head[0] & 0x80), head[0] & 0x0F
        masked, length = bool(head[1] & 0x80), head[1] & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._exactly(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._exactly(8))[0]
        if length > _MAX_MESSAGE:
            self.close(1009)
            raise OSError("the server sent a frame too large to read")
        mask = self._exactly(4) if masked else b""
        payload = self._exactly(length)
        if masked:
            payload = self._mask(payload, mask)
        return fin, opcode, payload

    def _exactly(self, size: int) -> bytes:
        while len(self._buffer) < size:
            chunk = self._sock.recv(max(65536, size - len(self._buffer)))
            if not chunk:
                raise EOFError
            self._buffer += chunk
        data = bytes(self._buffer[:size])
        del self._buffer[:size]
        return data

    # --- the handshake ---------------------------------------------------------------------
    @staticmethod
    def _read_head(sock: socket.socket) -> tuple[bytes, bytes]:
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(4096)
            if not chunk:
                raise InferError(502, ErrorCode.ENGINE_ERROR,
                                 "the server closed the connection during the handshake")
            data += chunk
            if len(data) > _MAX_HEAD:
                raise InferError(502, ErrorCode.ENGINE_ERROR,
                                 "the server's handshake answer is too long")
        head, _, rest = data.partition(b"\r\n\r\n")
        return head, rest

    @staticmethod
    def _parse_head(head: bytes) -> tuple[int, dict[str, str]]:
        lines = head.decode("latin-1").split("\r\n")
        try:
            status = int(lines[0].split()[1])
        except (IndexError, ValueError):
            raise InferError(502, ErrorCode.ENGINE_ERROR,
                             "the server did not answer the handshake with HTTP") from None
        headers = {}
        for line in lines[1:]:
            name, _, value = line.partition(":")
            headers[name.strip().lower()] = value.strip()
        return status, headers

    @staticmethod
    def _refusal(sock: socket.socket, status: int, headers: Mapping[str, str],
                 rest: bytes) -> InferError:
        """The error a refused handshake raises: its error body when it sent one."""
        body = rest
        length = int(headers.get("content-length", "0") or 0)
        try:
            while len(body) < min(length, _MAX_HEAD):
                chunk = sock.recv(4096)
                if not chunk:
                    break
                body += chunk
        except OSError:
            pass
        try:
            data = json.loads(body or b"{}")
        except ValueError:
            data = {}
        if isinstance(data, dict) and "error" in data:
            error = ErrorBody.from_dict(data).error
            return InferError(status, error.code, error.message, **error.extra)
        if status in (401, 403):
            return InferError(status, ErrorCode.UNAUTHORIZED if status == 401
                              else ErrorCode.FORBIDDEN, "the server refused this token")
        if status == 404:
            return InferError(status, ErrorCode.NOT_FOUND,
                              "this server has no live transcription (omnia-infer 1.5 or later)")
        return InferError(status, ErrorCode.ENGINE_ERROR,
                          f"the server refused the WebSocket (HTTP {status})")

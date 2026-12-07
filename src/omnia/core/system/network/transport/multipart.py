"""A ``multipart/form-data`` request body: the file parts and their encoding."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MultipartFile:
    """One file part of a ``multipart/form-data`` body (e.g. the audio of a transcription)."""

    filename: str
    data: bytes
    content_type: str = "application/octet-stream"


def encode_multipart(
    fields: dict[str, str],
    files: dict[str, MultipartFile],
    *,
    boundary: Optional[str] = None,
) -> tuple[bytes, str]:
    """Encode ``fields`` + ``files`` as a ``multipart/form-data`` body (RFC 7578).

    Stdlib has no encoder (``email`` writes MIME for mail, with line folding a server would
    choke on), so the body is built by hand: one part per field, then one per file, each
    framed by the boundary, CRLF line endings throughout.

    Args:
        fields: Plain text parts, in order.
        files: File parts keyed by their form field name, in order.
        boundary: The separator; a random one when omitted. Injectable so a test can pin the
            exact bytes.

    Returns:
        ``(body, content_type)`` — the header value carries the boundary.
    """
    marker = boundary or f"omnia-{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(
            f'--{marker}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
        )
        chunks.append(str(value).encode("utf-8") + b"\r\n")
    for name, part in files.items():
        chunks.append(
            (
                f"--{marker}\r\n"
                f'Content-Disposition: form-data; name="{name}"; '
                f'filename="{part.filename}"\r\n'
                f"Content-Type: {part.content_type}\r\n\r\n"
            ).encode()
        )
        chunks.append(part.data + b"\r\n")
    chunks.append(f"--{marker}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={marker}"

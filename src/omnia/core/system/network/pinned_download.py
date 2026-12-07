"""Pinned, verified, atomic download of one file (ADR-015, ADR-051).

A pinned download is a single URL whose exact byte count AND SHA-256 are known before the first
byte arrives. :class:`PinnedDownloader` writes it into a temp file inside the destination
directory, refuses to write past the pinned byte count, verifies that count and the digest,
``fsync``s, and only then ``os.replace``s it into place — so a killed, truncated, over-long or
corrupted transfer can never be mistaken for a complete file.

Every failure — a dead network, a chunked body that stops mid-stream, a full disk, a wrong
digest — leaves nothing behind and surfaces as ONE :class:`DownloadFailedError` carrying a legible
reason; the user clicking Cancel surfaces as :class:`DownloadCancelledError`. Both are
:class:`~omnia.core.intelligence.providers.errors.ProviderError` subclasses, so a caller that has nothing to
add lets them through, and a caller that knows what the file IS (a piper voice, a Python
interpreter) catches them and names it.

Extracted from the piper voice store once a second caller appeared: the standalone Python
bootstrap (ADR-051) fetches an interpreter archive with the same guarantees. Pure and
headless-importable — no ``aqt``/``anki`` — and every byte of network I/O goes through the
injectable :class:`ByteStreamer` seam, so the whole path unit-tests with no network.
"""

from __future__ import annotations

import hashlib
import http.client
import os
import tempfile
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Protocol, runtime_checkable

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, text_of

_logger = get_logger("pinned_download")

# Streaming read size. 256 KiB gives a 60 MB file ~250 progress ticks — enough for a moving
# percentage — without a syscall every few kilobytes.
_CHUNK_BYTES = 256 * 1024

# Per-read socket timeout. Generous: the transfer is large and a user's link may be slow, but a
# genuinely dead connection still gives up rather than hanging the background op forever.
_DOWNLOAD_TIMEOUT = 60


@dataclass(frozen=True)
class RemoteAsset:
    """One downloadable file, with the exact bytes the catalog expects it to have."""

    filename: str
    url: str
    size: int
    sha256: str


class DownloadFeedback:
    """The progress dialog a download talks to — both directions of one conversation.

    Reporting a status line and asking whether the user gave up belong to the SAME dialog, so
    they travel as one object rather than as two parallel callbacks threaded through every
    method. This base is deliberately inert: a download nobody is watching (a test, a headless
    resolve, the silent review-time pre-generation path) reports nowhere and is never
    cancelled.
    """

    def report(self, message: str) -> None:
        """Show one short human-readable status line. Best-effort: must never raise."""

    def cancelled(self) -> bool:
        """Whether the user asked to stop, polled between chunks of a multi-minute fetch."""
        return False


@runtime_checkable
class ByteStreamer(Protocol):
    """Injected transport that yields a URL's body in chunks, so a fetch can report progress."""

    def stream(self, url: str) -> Iterator[bytes]:
        """Yield the response body of ``url`` in chunks.

        Raises:
            ProviderError: On any transport failure (no network, 404, timeout, a truncated
                chunked transfer).
        """
        ...


class UrllibByteStreamer:
    """Stdlib streaming GET — nothing to vendor, identical on macOS and Windows.

    Deliberately NOT :class:`~omnia.core.system.network.transport.HttpClient`: that seam hands back whole
    bodies, so a 60 MB file would be buffered in RAM and could report no progress at all. It is
    also deliberately retry-free — a failed fetch leaves nothing behind and is retried by the
    user's next attempt, so a retry loop here would only make a dead network take three times
    as long to say so.
    """

    def __init__(self, timeout: int = _DOWNLOAD_TIMEOUT) -> None:
        self._timeout = timeout

    def stream(self, url: str) -> Iterator[bytes]:
        """Yield ``url``'s body in :data:`_CHUNK_BYTES` chunks; raise ProviderError on failure."""
        try:
            with urllib.request.urlopen(url, timeout=self._timeout) as response:
                while True:
                    chunk = response.read(_CHUNK_BYTES)
                    if not chunk:
                        return
                    yield chunk
        except urllib.error.HTTPError as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"HTTP {exc.code} from {url}"
            ) from exc
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            # http.client.HTTPException is NOT an OSError: a chunked transfer that dies
            # mid-body raises IncompleteRead, which would otherwise walk straight past every
            # handler here and reach the user as a raw traceback naming no file.
            http.client.HTTPException,
        ) as exc:
            raise ProviderError(
                Text(
                    "network error reaching {url}: {reason}",
                    "lỗi mạng khi kết nối tới {url}: {reason}",
                ).format(url=url, reason=_reason(exc))
            ) from exc


class DownloadFailedError(ProviderError):
    """A pinned download did not land; nothing partial was kept.

    ``reason`` is the short cause (a pair when the error carried one), so a caller that knows
    what the file is can compose its own sentence around it.
    """

    def __init__(self, asset: RemoteAsset, reason: str) -> None:
        super().__init__(
            Text(
                "Could not download {file}: {reason}. Nothing partial was kept — check your "
                "internet connection and try again.",
                "Không tải được {file}: {reason}. Không giữ lại phần nào tải dở — hãy kiểm "
                "tra kết nối mạng rồi thử lại.",
            ).format(file=asset.filename, reason=reason)
        )
        self.asset = asset
        self.reason = reason


class DownloadCancelledError(ProviderError):
    """The user clicked Cancel mid-transfer; nothing partial was kept.

    Distinct from :class:`DownloadFailedError` so the user who chose to stop gets a message about
    cancelling, not the "check your internet connection" advice a real failure earns.
    """

    def __init__(self, asset: RemoteAsset) -> None:
        super().__init__(
            Text(
                "Downloading {file} was cancelled — nothing partial was kept.",
                "Đã hủy tải {file} — không giữ lại phần nào tải dở.",
            ).format(file=asset.filename)
        )
        self.asset = asset


class PinnedDownloader:
    """Fetch a :class:`RemoteAsset` into a directory: temp file → verify → atomic replace.

    Stateless apart from its transport, so one instance serves any number of callers; callers
    that must not fetch the same file twice at once (two threads resolving one voice) hold
    their own lock around :meth:`fetch`.
    """

    def __init__(self, streamer: Optional[ByteStreamer] = None) -> None:
        """Initialise the downloader.

        Args:
            streamer: Transport seam; defaults to a real :class:`UrllibByteStreamer`.
        """
        self._streamer: ByteStreamer = (
            streamer if streamer is not None else UrllibByteStreamer()
        )

    @staticmethod
    def holds(directory: Path, asset: RemoteAsset) -> bool:
        """Whether ``directory`` already holds ``asset`` at its pinned byte count.

        A ``stat``, not a re-hash: the SHA-256 is verified once, when the bytes arrive, and the
        final name only ever receives verified bytes (see :meth:`fetch`).
        """
        path = directory / asset.filename
        return path.is_file() and path.stat().st_size == asset.size

    def fetch(
        self,
        asset: RemoteAsset,
        directory: Path,
        feedback: Optional[DownloadFeedback] = None,
    ) -> Path:
        """Download ``asset`` into ``directory`` and return its final path.

        A file already there at the pinned size is kept as it is (a previous attempt that
        failed on a later asset). The temp file is created INSIDE ``directory`` so the final
        ``os.replace`` is a same-filesystem rename, which is atomic on both macOS and Windows:
        a concurrent reader sees either no file or the whole verified one. Anything that goes
        wrong takes the temp file with it — including an exception class nobody anticipated and
        an interpreter-level ``BaseException``, which is why the cleanup is a ``finally``.

        Args:
            asset: The file to fetch, with its pinned size and digest.
            directory: Where it lands (created if missing).
            feedback: Progress sink, polled for Cancel between chunks; inert when omitted.

        Raises:
            DownloadCancelledError: If ``feedback`` reported a cancel mid-transfer.
            DownloadFailedError: On ANY other failure — transport, truncation, over-long body,
                local write, size/digest mismatch.
        """
        sink = feedback if feedback is not None else DownloadFeedback()
        dest = directory / asset.filename
        # mkdir, stat() and mkstemp() are inside the funnel too: on a read-only or
        # antivirus-locked directory they raise PermissionError, and escaping here would surface
        # a random .part filename the user has never seen instead of a legible failure.
        try:
            directory.mkdir(parents=True, exist_ok=True)
            self._sweep_stale_parts(asset, directory)
            if self.holds(directory, asset):
                return dest
            handle, tmp_name = tempfile.mkstemp(
                dir=directory, prefix=f".{asset.filename}.", suffix=".part"
            )
        except OSError as exc:
            raise DownloadFailedError(asset, _reason(exc)) from exc
        tmp = Path(tmp_name)
        landed = False
        try:
            digest, written = self._stream_into(handle, asset, sink)
            mismatch = _mismatch(asset, written, digest)
            if mismatch:
                raise DownloadFailedError(asset, mismatch)
            os.replace(tmp, dest)
            landed = True
        except DownloadCancelledError:
            raise
        except DownloadFailedError:
            _logger.warning("fetching %s was rejected", asset.filename, exc_info=True)
            raise
        except Exception as exc:
            # ONE funnel for every failure class, because the ones that hurt are the ones we
            # did not think of: a transport ProviderError, an http.client.IncompleteRead
            # (neither OSError nor ProviderError), a local-write OSError. Whatever arrives, the
            # caller gets one DownloadFailedError — and the log keeps the real traceback, so a BUG
            # that lands here is still diagnosable rather than permanently disguised as "check
            # your internet connection".
            _logger.warning("fetching %s failed", asset.filename, exc_info=True)
            raise DownloadFailedError(asset, _reason(exc)) from exc
        finally:
            # A `finally`, not another except arm: a KeyboardInterrupt or a SystemExit mid
            # transfer must not leave tens of MB of ".part" behind either.
            if not landed:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    # An antivirus holding the .part (Windows) must not replace the real
                    # error with a PermissionError; the next attempt's sweep removes it.
                    _logger.debug("could not remove %s", tmp, exc_info=True)
        return dest

    @staticmethod
    def _sweep_stale_parts(asset: RemoteAsset, directory: Path) -> None:
        """Delete ``.part`` leftovers a previous run was killed before it could clean up.

        :func:`tempfile.mkstemp` picks a fresh random name per attempt, so a machine that lost
        power at 80% three times keeps three orphans forever in a directory Anki never clears
        unless something sweeps. The caller's lock means no fetch of THIS asset is in flight in
        this process. A file another process still holds open (Windows locks those) simply
        refuses to unlink; that is logged and skipped rather than failing the download.
        """
        for stale in directory.glob(f".{asset.filename}.*.part"):
            try:
                stale.unlink()
            except OSError:
                _logger.debug("could not remove stale part %s", stale, exc_info=True)

    def _stream_into(
        self, handle: int, asset: RemoteAsset, feedback: DownloadFeedback
    ) -> tuple[str, int]:
        """Write ``asset``'s body to the open descriptor, hashing and reporting as it goes.

        Args:
            handle: Open file descriptor for the temp file (taken over and closed here).
            asset: The file being fetched, with the exact size the catalog pins.
            feedback: Progress sink, polled for Cancel between chunks.

        Returns:
            ``(hex_digest, bytes_written)`` of what was actually written.

        Raises:
            DownloadCancelledError: If the user clicked Cancel.
            DownloadFailedError: If the body runs past the pinned size.
            ProviderError: If the transport fails.
            OSError: If the local write fails (a full disk).
        """
        digest = hashlib.sha256()
        written = 0
        last_percent = -1
        with os.fdopen(handle, "wb") as out:
            for chunk in self._streamer.stream(asset.url):
                if feedback.cancelled():
                    raise DownloadCancelledError(asset)
                if written + len(chunk) > asset.size:
                    # Reject the FIRST over-long chunk rather than discovering the mismatch
                    # after the body is on disk. On the one path whose whole job is to bound a
                    # large write, a broken proxy or a hostile server must not be able to fill
                    # the user's disk with bytes we already know we are going to throw away.
                    raise DownloadFailedError(
                        asset,
                        Text(
                            "the download is larger than the expected {size} MB",
                            "bản tải lớn hơn mức {size} MB dự kiến",
                        ).format(size=f"{asset.size / 1_000_000:.1f}"),
                    )
                out.write(chunk)
                digest.update(chunk)
                written += len(chunk)
                percent = min(100, written * 100 // asset.size) if asset.size else 100
                if percent != last_percent:
                    last_percent = percent
                    feedback.report(_progress_line(asset, written, percent))
            # fsync before the caller's os.replace: the rename is journaled, the DATA is not.
            # A host crash could otherwise leave a file at the FINAL name whose blocks were
            # never written — right-sized but zero-filled, which a size-only check such as
            # :meth:`holds` would then accept forever.
            out.flush()
            os.fsync(out.fileno())
        return digest.hexdigest(), written


def _reason(exc: BaseException) -> str:  # a pair when the error carries one
    """Describe ``exc`` for a user-facing failure line (logs stay English).

    Falls back to the class name because several stdlib transport errors stringify to ``""``
    (a bare ``http.client.IncompleteRead`` subclass, some ``socket`` errors), and "Could not
    download 'x': ." tells nobody anything.
    """
    return text_of(exc) or type(exc).__name__


def _progress_line(asset: RemoteAsset, written: int, percent: int) -> str:
    """Render one download progress line (``"name: 7.6/63.2 MB (12%)"``)."""
    return (
        f"{asset.filename}: {written / 1_000_000:.1f}/"
        f"{asset.size / 1_000_000:.1f} MB ({percent}%)"
    )


def _mismatch(asset: RemoteAsset, written: int, digest: str) -> str:
    """Return why the downloaded bytes are not ``asset``, or ``""`` when they are.

    Size is checked first because it is the failure that actually happens — a connection cut
    mid-transfer — and its message ("got 41.0 of 63.2 MB") tells the user what went wrong. The
    digest then catches the rarer silent corruption a correct byte count would hide.
    """
    if written != asset.size:
        return Text(
            "the download stopped early (got {got} of {size} MB)",
            "bản tải dừng giữa chừng (mới được {got} trên {size} MB)",
        ).format(got=f"{written / 1_000_000:.1f}", size=f"{asset.size / 1_000_000:.1f}")
    if digest != asset.sha256:
        return Text(
            "the downloaded file is corrupted (checksum mismatch)",
            "tệp tải về bị hỏng (checksum không khớp)",
        )
    return ""

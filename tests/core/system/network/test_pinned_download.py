"""Tests for the pinned, verified, atomic downloader.

Its whole job is that a truncated, over-long, corrupted or cancelled transfer can never land at
the final name and never leaves a ``.part`` behind, so every one of those cases is pinned here
with the network replaced by a scripted streamer. These cases were the piper voice store's
until the downloader was extracted from it; nothing in this file touches a real URL.
"""

from __future__ import annotations

import hashlib
import http.client
from pathlib import Path
from unittest import mock

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.network.pinned_download import (
    DownloadCancelledError,
    DownloadFailedError,
    DownloadFeedback,
    PinnedDownloader,
    RemoteAsset,
    UrllibByteStreamer,
)

_BODY = b"PINNED-ASSET-BYTES" * 64
_ASSET = RemoteAsset(
    filename="asset.bin",
    url="https://example.invalid/asset.bin",
    size=len(_BODY),
    sha256=hashlib.sha256(_BODY).hexdigest(),
)


class _FakeStreamer:
    """Serves scripted bytes, chunked; records every URL it was asked for."""

    def __init__(self, body: bytes = _BODY) -> None:
        self._body = body
        self.urls: list[str] = []
        self.served = 0

    def stream(self, url):
        self.urls.append(url)
        # Chunked on purpose: the downloader hashes and counts incrementally, so a
        # single-chunk fake would not exercise the loop a real 60 MB transfer runs.
        for start in range(0, len(self._body), 16):
            chunk = self._body[start : start + 16]
            self.served += len(chunk)
            yield chunk


class _ExplodingStreamer:
    """A transport that fails the way a dead network does."""

    def __init__(self, message: str = "getaddrinfo failed") -> None:
        self._message = message
        self.calls = 0

    def stream(self, url):
        self.calls += 1
        raise ProviderError(f"network error reaching {url}: {self._message}")
        yield b""  # pragma: no cover - makes this a generator function


class _RawFailureStreamer:
    """Yields some bytes, then fails with an exception that is neither ProviderError nor OSError."""

    def __init__(self, error: BaseException) -> None:
        self._error = error

    def stream(self, url):
        yield b"partial-bytes"
        raise self._error


class _Recorder(DownloadFeedback):
    """Collects the status lines a download reports; optionally cancels after N of them."""

    def __init__(self, cancel_after: int | None = None) -> None:
        self.lines: list[str] = []
        self._cancel_after = cancel_after

    def report(self, message: str) -> None:
        self.lines.append(message)

    def cancelled(self) -> bool:
        return self._cancel_after is not None and len(self.lines) >= self._cancel_after


def _parts(directory: Path) -> list[Path]:
    return list(directory.glob("*.part")) if directory.exists() else []


class TestSuccessfulFetch:
    def test_the_asset_lands_at_its_final_name_with_progress(self, tmp_path):
        streamer = _FakeStreamer()
        progress = _Recorder()

        path = PinnedDownloader(streamer).fetch(_ASSET, tmp_path / "dir", progress)

        assert path == tmp_path / "dir" / "asset.bin"
        assert path.read_bytes() == _BODY
        assert streamer.urls == [_ASSET.url]
        assert any("%" in line for line in progress.lines)
        assert not _parts(tmp_path / "dir")

    def test_an_asset_already_present_at_its_size_is_not_fetched_again(self, tmp_path):
        (tmp_path / "asset.bin").write_bytes(_BODY)
        streamer = _ExplodingStreamer()

        PinnedDownloader(streamer).fetch(_ASSET, tmp_path)

        assert streamer.calls == 0

    def test_holds_checks_the_pinned_size(self, tmp_path):
        assert not PinnedDownloader.holds(tmp_path, _ASSET)
        (tmp_path / "asset.bin").write_bytes(_BODY[:10])
        assert not PinnedDownloader.holds(tmp_path, _ASSET)
        (tmp_path / "asset.bin").write_bytes(_BODY)
        assert PinnedDownloader.holds(tmp_path, _ASSET)


class TestPartialAndCorruptDownloads:
    """A partial file must never be mistaken for a complete one."""

    def test_a_short_download_is_rejected_and_nothing_is_left_behind(self, tmp_path):
        downloader = PinnedDownloader(_FakeStreamer(_BODY[:100]))

        with pytest.raises(DownloadFailedError, match="stopped early") as excinfo:
            downloader.fetch(_ASSET, tmp_path)

        assert "stopped early" in excinfo.value.reason
        assert not (tmp_path / "asset.bin").exists()
        assert not _parts(tmp_path)

    def test_a_corrupted_download_of_the_right_length_is_rejected(self, tmp_path):
        downloader = PinnedDownloader(_FakeStreamer(b"X" * len(_BODY)))

        with pytest.raises(DownloadFailedError, match="corrupted"):
            downloader.fetch(_ASSET, tmp_path)

        assert not (tmp_path / "asset.bin").exists()
        assert not _parts(tmp_path)

    def test_a_rejected_download_is_retried_rather_than_reused(self, tmp_path):
        with pytest.raises(DownloadFailedError):
            PinnedDownloader(_FakeStreamer(_BODY[:100])).fetch(_ASSET, tmp_path)

        path = PinnedDownloader(_FakeStreamer()).fetch(_ASSET, tmp_path)

        assert path.read_bytes() == _BODY

    def test_a_failure_is_a_provider_error_that_says_nothing_partial_was_kept(
        self, tmp_path
    ):
        with pytest.raises(ProviderError) as excinfo:
            PinnedDownloader(_ExplodingStreamer("Name or service not known")).fetch(
                _ASSET, tmp_path
            )

        message = str(excinfo.value)
        assert "asset.bin" in message
        assert "Name or service not known" in message
        assert "Nothing partial was kept" in message


class TestOversizedDownload:
    """A body longer than the pinned size is refused while it streams, not after it lands."""

    def test_an_over_long_body_is_rejected(self, tmp_path):
        downloader = PinnedDownloader(_FakeStreamer(_BODY * 10))

        with pytest.raises(DownloadFailedError, match="larger than the expected"):
            downloader.fetch(_ASSET, tmp_path)

        assert not (tmp_path / "asset.bin").exists()
        assert not _parts(tmp_path)

    def test_the_transfer_stops_at_the_first_over_long_chunk(self, tmp_path):
        """Pins the BOUND, not merely the rejection — measured on the streamer."""
        streamer = _FakeStreamer(_BODY * 10)

        with pytest.raises(DownloadFailedError):
            PinnedDownloader(streamer).fetch(_ASSET, tmp_path)

        # At most the pinned size plus the one chunk whose arrival triggered the refusal.
        assert streamer.served <= len(_BODY) + 16


class TestUnanticipatedTransportFailures:
    def test_an_incomplete_chunked_read_becomes_a_download_failure(self, tmp_path):
        """``IncompleteRead`` is neither OSError nor ProviderError; it still lands as one."""
        streamer = _RawFailureStreamer(http.client.IncompleteRead(b"partial", 5000))

        with pytest.raises(DownloadFailedError) as excinfo:
            PinnedDownloader(streamer).fetch(_ASSET, tmp_path)

        assert "IncompleteRead" in excinfo.value.reason
        assert not _parts(tmp_path)

    def test_an_exception_class_nobody_listed_is_funnelled(self, tmp_path):
        streamer = _RawFailureStreamer(RuntimeError("proxy exploded"))

        with pytest.raises(DownloadFailedError, match="proxy exploded"):
            PinnedDownloader(streamer).fetch(_ASSET, tmp_path)

        assert not _parts(tmp_path)

    def test_an_interrupt_is_not_swallowed_but_still_takes_the_temp_file(
        self, tmp_path
    ):
        streamer = _RawFailureStreamer(KeyboardInterrupt())

        with pytest.raises(KeyboardInterrupt):
            PinnedDownloader(streamer).fetch(_ASSET, tmp_path)

        assert not _parts(tmp_path)

    def test_the_urllib_streamer_converts_an_http_exception(self):
        def _urlopen(url, timeout=None):
            raise http.client.IncompleteRead(b"", 5000)

        with mock.patch("urllib.request.urlopen", _urlopen):
            with pytest.raises(ProviderError, match="network error"):
                list(UrllibByteStreamer().stream("https://example.invalid/a.bin"))

    def test_a_part_file_that_cannot_be_removed_keeps_the_real_error(self, tmp_path):
        """An antivirus holding the ``.part`` must not turn the failure into a raw OSError."""
        downloader = PinnedDownloader(_FakeStreamer(_BODY[:100]))

        with mock.patch.object(Path, "unlink", side_effect=PermissionError("locked")):
            with pytest.raises(DownloadFailedError, match="stopped early"):
                downloader.fetch(_ASSET, tmp_path)

    def test_an_unwritable_directory_is_a_download_failure(self, tmp_path, monkeypatch):
        def _denied(*args, **kwargs):
            raise PermissionError(13, "Permission denied")

        monkeypatch.setattr(
            "omnia.core.system.network.pinned_download.tempfile.mkstemp", _denied
        )

        with pytest.raises(DownloadFailedError, match="Permission denied") as excinfo:
            PinnedDownloader(_ExplodingStreamer()).fetch(_ASSET, tmp_path)

        assert ".part" not in str(excinfo.value)


class TestCancellation:
    def test_cancelling_stops_the_download_and_keeps_nothing(self, tmp_path):
        with pytest.raises(DownloadCancelledError):
            PinnedDownloader(_FakeStreamer()).fetch(
                _ASSET, tmp_path, _Recorder(cancel_after=1)
            )

        assert not (tmp_path / "asset.bin").exists()
        assert not _parts(tmp_path)

    def test_a_cancel_does_not_blame_the_network(self, tmp_path):
        with pytest.raises(DownloadCancelledError) as excinfo:
            PinnedDownloader(_FakeStreamer()).fetch(
                _ASSET, tmp_path, _Recorder(cancel_after=1)
            )

        assert "internet connection" not in str(excinfo.value)

    def test_a_cancelled_download_is_retried_cleanly_afterwards(self, tmp_path):
        downloader = PinnedDownloader(_FakeStreamer())
        with pytest.raises(DownloadCancelledError):
            downloader.fetch(_ASSET, tmp_path, _Recorder(cancel_after=1))

        assert downloader.fetch(_ASSET, tmp_path).read_bytes() == _BODY


class TestStaleTempFiles:
    """A directory Anki never clears keeps an orphan forever unless something sweeps it."""

    def test_a_previous_runs_part_file_is_swept_before_downloading(self, tmp_path):
        orphan = tmp_path / ".asset.bin.abc123.part"
        orphan.write_bytes(b"X" * 4096)
        other = tmp_path / "unrelated.txt"
        other.write_bytes(b"keep me")

        PinnedDownloader(_FakeStreamer()).fetch(_ASSET, tmp_path)

        assert not orphan.exists()
        assert other.exists()  # the sweep is scoped to this asset's own temp files
        assert not _parts(tmp_path)

    def test_an_unremovable_part_file_does_not_fail_the_download(self, tmp_path):
        """Windows refuses to unlink a file another process holds open."""
        (tmp_path / ".asset.bin.abc123.part").write_bytes(b"X" * 16)

        with mock.patch.object(Path, "unlink", side_effect=PermissionError("locked")):
            path = PinnedDownloader(_FakeStreamer()).fetch(_ASSET, tmp_path)

        assert path.read_bytes() == _BODY

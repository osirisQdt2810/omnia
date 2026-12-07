"""Tests for the Tailscale installer: which file, its published pin, and a verified download.

The HTTP layer is a fake that answers the three things the real server publishes — the stable
channel's index, the ``.sha256`` beside each file, and its size — shaped as
``pkgs.tailscale.com`` answered them when this was written. Nothing here reaches the network.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.sync.tailscale import (
    INDEX_URL,
    STABLE_CHANNEL,
    InstallerError,
    TailscaleInstaller,
)
from omnia.core.system.network.pinned_download import (
    DownloadCancelledError,
    DownloadFailedError,
    DownloadFeedback,
    PinnedDownloader,
)

_VERSION = "1.106.4"
_EXE = f"tailscale-setup-{_VERSION}.exe"
_PKG = f"Tailscale-{_VERSION}-macos.pkg"
_BODY = b"official installer bytes" * 100

#: The parts of the real index this reads, plus a neighbour it must NOT pick.
_INDEX: dict[str, Any] = {
    "Exes": [_EXE, f"tailscale-setup-full-{_VERSION}.exe"],
    "ExesVersion": _VERSION,
    "MSIs": {"amd64": f"tailscale-setup-{_VERSION}-amd64.msi"},
    "MacZips": {
        "universal": f"Tailscale-{_VERSION}-macos.zip",
        "universal-package": _PKG,
    },
    "MacZipsVersion": _VERSION,
    "Version": _VERSION,
}


def _sha(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


class _Http:
    """The two GETs: the index, and ``<file>.sha256`` as the server writes it."""

    def __init__(
        self,
        index: Optional[dict[str, Any]] = None,
        digests: Optional[dict[str, bytes]] = None,
        fail: Optional[Exception] = None,
    ) -> None:
        self.index = _INDEX if index is None else index
        self.digests = (
            digests
            if digests is not None
            else {
                _EXE: (_sha(_BODY) + "\n").encode(),
                _PKG: (_sha(_BODY) + "\n").encode(),
            }
        )
        self.fail = fail
        self.asked: list[str] = []

    def get_json(self, url: str, **_kw: Any) -> dict[str, Any]:
        self.asked.append(url)
        if self.fail is not None:
            raise self.fail
        return self.index

    def get_bytes(self, url: str, **_kw: Any) -> bytes:
        self.asked.append(url)
        name = url.removeprefix(STABLE_CHANNEL).removesuffix(".sha256")
        return self.digests[name]


class _Streamer:
    def __init__(self, body: bytes = _BODY) -> None:
        self.body = body
        self.fetched: list[str] = []

    def stream(self, url: str) -> Iterator[bytes]:
        self.fetched.append(url)
        yield self.body[: len(self.body) // 2]
        yield self.body[len(self.body) // 2 :]


def _installer(
    platform: str,
    tmp_path: Path,
    *,
    http: Optional[_Http] = None,
    size: int = len(_BODY),
    streamer: Optional[_Streamer] = None,
) -> TailscaleInstaller:
    return TailscaleInstaller(
        platform,
        http=http or _Http(),
        content_length=lambda _url: size,
        downloader=PinnedDownloader(streamer or _Streamer()),
        directory=tmp_path,
    )


class TestWhichFile:
    def test_windows_gets_the_setup_exe_not_the_full_bundle(self, tmp_path):
        asset = _installer("win32", tmp_path).resolve()

        assert asset.filename == _EXE
        assert asset.url == STABLE_CHANNEL + _EXE

    def test_macos_gets_the_standalone_package(self, tmp_path):
        asset = _installer("darwin", tmp_path).resolve()

        assert asset.filename == _PKG
        assert asset.url == "https://pkgs.tailscale.com/stable/" + _PKG

    def test_it_reads_the_stable_channel_index(self, tmp_path):
        http = _Http()

        _installer("darwin", tmp_path, http=http).resolve()

        assert (
            http.asked[0] == INDEX_URL == "https://pkgs.tailscale.com/stable/?mode=json"
        )

    def test_linux_has_no_installer_to_download(self, tmp_path):
        installer = _installer("linux", tmp_path)

        assert not installer.downloadable
        with pytest.raises(InstallerError, match="no installer to download for Linux"):
            installer.resolve()

    def test_an_index_that_names_no_windows_installer_is_refused(self, tmp_path):
        http = _Http(index={"Exes": [], "ExesVersion": _VERSION})

        with pytest.raises(InstallerError, match="lists no installer"):
            _installer("win32", tmp_path, http=http).resolve()

    @pytest.mark.parametrize("name", ["../../evil.pkg", "..", ".", ".hidden.pkg"])
    def test_a_file_name_that_is_not_a_bare_name_is_refused(self, tmp_path, name):
        http = _Http(index={"MacZips": {"universal-package": name}})

        with pytest.raises(InstallerError, match="lists no installer"):
            _installer("darwin", tmp_path, http=http).resolve()

    def test_an_unreachable_server_says_what_to_do(self, tmp_path):
        http = _Http(fail=ProviderError("Network error calling the index"))

        with pytest.raises(InstallerError, match="Check your internet connection"):
            _installer("win32", tmp_path, http=http).resolve()


class TestThePublishedPin:
    def test_the_digest_and_size_are_the_ones_the_server_publishes(self, tmp_path):
        asset = _installer("win32", tmp_path, size=1234).resolve()

        assert asset.sha256 == _sha(_BODY)
        assert asset.size == 1234

    def test_a_sha256_file_in_coreutils_format_is_read(self, tmp_path):
        http = _Http(digests={_PKG: f"{_sha(_BODY).upper()}  {_PKG}\n".encode()})

        asset = _installer("darwin", tmp_path, http=http).resolve()

        assert asset.sha256 == _sha(_BODY)

    @pytest.mark.parametrize("body", [b"", b"not a digest", b"abc123\n"])
    def test_a_missing_or_malformed_digest_is_refused(self, tmp_path, body):
        http = _Http(digests={_EXE: body})

        with pytest.raises(InstallerError, match="no usable checksum"):
            _installer("win32", tmp_path, http=http).resolve()

    @pytest.mark.parametrize("size", [0, 2_000_000_000])
    def test_an_unknown_or_absurd_size_is_refused(self, tmp_path, size):
        with pytest.raises(InstallerError, match="did not say how large"):
            _installer("win32", tmp_path, size=size).resolve()


class TestTheDownload:
    def test_a_verified_installer_lands_whole(self, tmp_path):
        path = _installer("darwin", tmp_path).download()

        assert path == tmp_path / _PKG
        assert path.read_bytes() == _BODY

    def test_an_installer_already_there_is_not_fetched_again(self, tmp_path):
        streamer = _Streamer()
        installer = _installer("win32", tmp_path, streamer=streamer)

        installer.download()
        installer.download()

        assert len(streamer.fetched) == 1

    def test_a_tampered_copy_of_the_right_size_is_replaced_not_opened(self, tmp_path):
        # The downloader keeps a file at the pinned SIZE without re-hashing; an installer is
        # handed to the OS to run, so a same-size stranger in the folder must not survive.
        (tmp_path / _EXE).write_bytes(b"y" * len(_BODY))
        streamer = _Streamer()

        path = _installer("win32", tmp_path, streamer=streamer).download()

        assert path.read_bytes() == _BODY
        assert len(streamer.fetched) == 1

    def test_a_tampered_copy_that_cannot_be_deleted_stops_it(
        self, tmp_path, monkeypatch
    ):
        (tmp_path / _EXE).write_bytes(b"y" * len(_BODY))

        def unlink(self, missing_ok=False):
            raise PermissionError("in use")

        monkeypatch.setattr(Path, "unlink", unlink)

        with pytest.raises(InstallerError, match="Could not replace an old copy"):
            _installer("win32", tmp_path).download()

    def test_altered_bytes_are_deleted_never_returned(self, tmp_path):
        altered = _Streamer(b"x" * len(_BODY))

        with pytest.raises(DownloadFailedError, match="checksum mismatch"):
            _installer("win32", tmp_path, streamer=altered).download()

        assert list(tmp_path.iterdir()) == []

    def test_a_truncated_download_is_deleted(self, tmp_path):
        with pytest.raises(DownloadFailedError, match="stopped early"):
            _installer("darwin", tmp_path, size=len(_BODY) + 10).download()

        assert list(tmp_path.iterdir()) == []

    def test_cancel_stops_it_and_keeps_nothing(self, tmp_path):
        class _Cancel(DownloadFeedback):
            def cancelled(self) -> bool:
                return True

        with pytest.raises(DownloadCancelledError):
            _installer("win32", tmp_path).download(_Cancel())

        assert list(tmp_path.iterdir()) == []


class TestTheSize:
    def test_it_is_the_content_length_of_a_head_request(self, monkeypatch):
        from omnia.core.sync.tailscale import installer

        seen: list[str] = []

        class _Response:
            headers = {"Content-Length": "22564419"}

            def __enter__(self):
                return self

            def __exit__(self, *_exc):
                return False

        def urlopen(request, timeout):
            seen.append(request.get_method())
            return _Response()

        monkeypatch.setattr(installer.urllib.request, "urlopen", urlopen)

        assert installer.head_content_length(STABLE_CHANNEL + _PKG) == 22564419
        assert seen == ["HEAD"]

    def test_a_failed_head_says_what_to_do(self, monkeypatch):
        from omnia.core.sync.tailscale import installer

        def urlopen(request, timeout):
            raise installer.urllib.error.URLError("no route")

        monkeypatch.setattr(installer.urllib.request, "urlopen", urlopen)

        with pytest.raises(InstallerError, match="Check your internet connection"):
            installer.head_content_length(STABLE_CHANNEL + _PKG)

"""The official Tailscale installer for this computer: found, downloaded and verified.

Tailscale publishes every release at ``pkgs.tailscale.com``, and the stable channel answers
``?mode=json`` with the current file names per platform. Beside every file sits a ``.sha256``
holding its digest, and the server answers a ``HEAD`` with the file's exact size. Those three
answers become one :class:`~omnia.core.system.network.pinned_download.RemoteAsset`, and the bytes go
through :class:`~omnia.core.system.network.pinned_download.PinnedDownloader` — temp file, size bound,
digest check, atomic rename — so a truncated or altered installer is deleted, never opened.

Which file:

* **Windows** — ``tailscale-setup-<version>.exe``, the installer tailscale.com's own Download
  button serves (not the ``-full-`` bundle, which is a few hundred MB for the same result);
* **macOS** — ``Tailscale-<version>-macos.pkg``, the standalone package;
* **Linux** — none. Tailscale is installed there from the distribution's package manager, as
  root, from a terminal; there is no file a desktop could open. :data:`LINUX_INSTALL_PAGE` is
  where the official instructions are.

This module downloads; it never runs anything. Opening the file is the caller's (the OS then
asks the user to approve it — UAC on Windows, the installer and the system-extension and VPN
prompts on macOS), so nothing is installed without the user saying so.

A copy already in the folder is re-hashed before it is reused. ``PinnedDownloader`` keeps a file
at the pinned SIZE without hashing it again, which is right for data it wrote itself; this file is
handed to the OS to run, from a temporary folder other software can write to, so it is checked
against the digest every time and replaced when it does not match.

The pin is what Tailscale publishes for the version the index names, fetched over HTTPS from the
same origin as the file, rather than a digest kept in this checkout: an installer pinned here
would go stale with every Tailscale release, and the point of the check is that what is opened
is exactly the file the publisher lists — complete, unaltered by the connection or a proxy.

Pure: no ``aqt``. The network is injected (an :class:`~omnia.core.system.network.transport.HttpClient` for
the two small GETs, a callable for the size, and the downloader), so every path unit-tests with
no network.
"""

from __future__ import annotations

import hashlib
import re
import sys
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, text_of
from omnia.core.sync.tailscale.detector import MACOS, WINDOWS, platform_family

if TYPE_CHECKING:  # typing only — the network modules load the provider package
    from omnia.core.system.network.pinned_download import (
        DownloadFeedback,
        PinnedDownloader,
        RemoteAsset,
    )
    from omnia.core.system.network.transport import HttpClient

#: The stable channel. ``?mode=json`` lists the current file per platform and its version.
STABLE_CHANNEL = "https://pkgs.tailscale.com/stable/"
INDEX_URL = STABLE_CHANNEL + "?mode=json"

#: Where Linux users are sent: the official install instructions for their distribution.
LINUX_INSTALL_PAGE = "https://tailscale.com/download/linux"

#: Larger than this is not an installer (today's are about 1 MB and 23 MB).
_MAX_BYTES = 1_000_000_000
_HEAD_TIMEOUT = 30
#: A bare file name that starts with a letter or digit: no separator, and never ``.`` or ``..``.
_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class InstallerError(RuntimeError):
    """The installer could not be found or described; carries the sentence to show (a Text)."""


def _unavailable(reason: Any) -> InstallerError:
    return InstallerError(
        Text(
            "Could not find Tailscale's installer: {reason}. Check your internet connection "
            "and try again, or install it from tailscale.com.",
            "Không tìm được bộ cài Tailscale: {reason}. Hãy kiểm tra kết nối mạng rồi thử "
            "lại, hoặc cài từ tailscale.com.",
        ).format(reason=reason)
    )


def head_content_length(url: str) -> int:
    """The exact byte count the server reports for ``url``, from a ``HEAD`` request.

    Stdlib, no retry: one small request whose failure the user retries with the same click.
    """
    request = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=_HEAD_TIMEOUT) as response:
            return int(response.headers.get("Content-Length") or 0)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise _unavailable(text_of(exc) or type(exc).__name__) from exc


class TailscaleInstaller:
    """Resolves and downloads the official installer for one platform.

    Args:
        platform: ``sys.platform``.
        http: Fetches the channel's index and the ``.sha256`` beside the file.
        content_length: The file's size, from the server (:func:`head_content_length`).
        downloader: Writes and verifies the file.
        directory: Where the installer lands. The system's temporary folder by default: the
            file is needed only until the OS installer has read it, and the OS clears it later.
    """

    def __init__(
        self,
        platform: str = sys.platform,
        *,
        http: Optional[HttpClient] = None,
        content_length: Callable[[str], int] = head_content_length,
        downloader: Optional[PinnedDownloader] = None,
        directory: Optional[Path] = None,
    ) -> None:
        self._platform = platform_family(platform)
        self._http = http
        self._content_length = content_length
        self._downloader = downloader
        self._directory = directory or Path(tempfile.gettempdir()) / "omnia-tailscale"

    @property
    def downloadable(self) -> bool:
        """Whether this platform has an installer file to download (Windows and macOS)."""
        return self._platform in (WINDOWS, MACOS)

    def resolve(self) -> RemoteAsset:
        """The current stable installer for this platform, with its published size and digest.

        Raises:
            InstallerError: On Linux, when the index cannot be read or does not name a file for
                this platform, or when the digest or size the server publishes is not usable.
        """
        from omnia.core.intelligence.providers.errors import ProviderError
        from omnia.core.system.network.pinned_download import RemoteAsset

        if not self.downloadable:
            raise InstallerError(
                Text(
                    "Tailscale has no installer to download for Linux — follow the steps on "
                    "its install page.",
                    "Tailscale không có bộ cài để tải cho Linux — hãy làm theo các bước trên "
                    "trang cài đặt của nó.",
                )
            )
        try:
            filename = self._filename(self._client().get_json(INDEX_URL))
            url = STABLE_CHANNEL + filename
            digest = self._digest(self._client().get_bytes(url + ".sha256"))
        except ProviderError as exc:
            raise _unavailable(text_of(exc)) from exc
        size = self._content_length(url)
        if not 0 < size <= _MAX_BYTES:
            raise _unavailable(
                Text(
                    "the server did not say how large it is",
                    "máy chủ không cho biết kích thước",
                )
            )
        return RemoteAsset(filename=filename, url=url, size=size, sha256=digest)

    def download(self, feedback: Optional[DownloadFeedback] = None) -> Path:
        """Fetch the installer (or keep the verified copy already there) and return its path.

        Raises:
            InstallerError: When it cannot be resolved (see :meth:`resolve`).
            DownloadFailedError: When the bytes did not arrive whole and verified; nothing
                partial is kept.
            DownloadCancelledError: When ``feedback`` reported Cancel.
        """
        asset = self.resolve()
        self._discard_unverified(asset)
        return self._fetcher().fetch(asset, self._directory, feedback)

    def _discard_unverified(self, asset: RemoteAsset) -> None:
        """Delete a copy already in the folder unless its bytes match the published digest.

        Raises:
            InstallerError: When a copy that does not match cannot be deleted — the downloader
                would otherwise keep it (it matches by size) and it would be opened.
        """
        path = self._directory / asset.filename
        try:
            if not path.is_file():
                return
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
            if digest.hexdigest() != asset.sha256:
                path.unlink()
        except OSError as exc:
            raise InstallerError(
                Text(
                    "Could not replace an old copy of {file}: {reason}",
                    "Không thay được bản cũ của {file}: {reason}",
                ).format(file=asset.filename, reason=text_of(exc) or type(exc).__name__)
            ) from exc

    def _filename(self, index: dict[str, Any]) -> str:
        """The installer the index names for this platform, checked to be a bare file name."""
        if self._platform == WINDOWS:
            version = str(index.get("ExesVersion") or "")
            wanted = f"tailscale-setup-{version}.exe"
            exes = index.get("Exes") or []
            name = wanted if version and wanted in exes else ""
        else:
            zips = index.get("MacZips") or {}
            name = (
                str(zips.get("universal-package") or "")
                if isinstance(zips, dict)
                else ""
            )
        if not name or not _FILENAME.match(name):
            raise _unavailable(
                Text(
                    "the download server lists no installer for this computer",
                    "máy chủ tải không có bộ cài cho máy tính này",
                )
            )
        return name

    @staticmethod
    def _digest(body: bytes) -> str:
        """The SHA-256 from a ``.sha256`` file: its first word, 64 hex digits."""
        words = body.decode("ascii", "replace").split()
        digest = words[0].lower() if words else ""
        if not _DIGEST.match(digest):
            raise _unavailable(
                Text(
                    "the server published no usable checksum",
                    "máy chủ không công bố checksum dùng được",
                )
            )
        return digest

    def _client(self) -> HttpClient:
        if self._http is None:
            from omnia.core.system.network.transport import UrllibHttpClient

            self._http = UrllibHttpClient()
        return self._http

    def _fetcher(self) -> PinnedDownloader:
        if self._downloader is None:
            from omnia.core.system.network.pinned_download import PinnedDownloader

            self._downloader = PinnedDownloader()
        return self._downloader

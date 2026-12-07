"""A pinned standalone CPython for native runtimes (ADR-051).

A venv runtime (ADR-005) needs a host interpreter to build its venv from, and Anki's own is
frozen — no reliable ``venv``/``ensurepip``. When
:meth:`~omnia.core.system.native_runtimes.venvs.NativeRuntimeManager.host_python` finds nothing
suitable (a Windows PC with no Python at all; a Mac whose only interpreter is the system 3.9),
:class:`StandalonePython` fetches a ``python-build-standalone`` "install_only" archive for this
platform and unpacks it under ``user_files/native_envs/_python/<version>/``.

Three guarantees, each one the reason a piece of this module exists:

* **Pinned.** One CPython release, one archive per platform, each pinned by exact byte count
  and SHA-256 and fetched through :class:`~omnia.core.system.network.pinned_download.PinnedDownloader`,
  so a truncated or substituted archive is refused before a single byte of it is unpacked.
* **Unpacked safely.** Every archive member is checked before anything is written: no absolute
  path, no ``..``, no device or FIFO, and no symlink or hard link whose target leaves the
  install directory. Where the interpreter has ``tarfile``'s ``data`` filter (3.12+ and the
  security backports) it is applied as well.
* **Atomic.** The archive is unpacked into a staging directory beside the final one and renamed
  into place only once complete, so the version directory exists only when the interpreter
  inside it is whole. A killed unpack leaves a staging directory the next attempt sweeps.

Only the learner's Install click reaches :meth:`StandalonePython.ensure` (through
``NativeRuntimeManager.ensure_installed``): a runtime is never acquired on a run path
(ADR-015). Pure and headless-importable — no ``aqt``/``anki``; the network goes through the
injected downloader, so the whole path unit-tests offline.
"""

from __future__ import annotations

import os
import platform
import posixpath
import shutil
import tarfile
import tempfile
import threading
from collections.abc import Mapping
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, text_of
from omnia.core.providers.errors import ProviderError
from omnia.core.system.network.pinned_download import (
    DownloadFailedError,
    DownloadFeedback,
    PinnedDownloader,
    RemoteAsset,
)

_logger = get_logger("standalone_python")

# The pinned release: CPython 3.12.16 from python-build-standalone release 20261201.
# Source: https://github.com/astral-sh/python-build-standalone/releases/tag/20261201 — byte
# counts from the GitHub release API, SHA-256 digests cross-checked against that release's own
# SHA256SUMS file. 3.12 rather than 3.13 because it is the one minor every registered runtime
# accepts (kokoro caps the interpreter below 3.13; viet-tts and omnia-infer need 3.10+), and the
# native wheels those runtimes pull (PyTorch, onnxruntime) all ship for it. Bumping the pin means
# replacing all three values below and every row of the table.
_RELEASE = "20261201"
_PYTHON_VERSION = "3.12.16"
_DOWNLOAD_BASE = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/" + _RELEASE
)

# ``{target triple: (byte count, SHA-256)}`` of each platform's "install_only" archive.
_PINNED_ARCHIVES: dict[str, tuple[int, str]] = {
    "aarch64-apple-darwin": (
        25406868,
        "0e261d16dc690890b864c7e4895dd353b2b90d53177822ad3c16c5949e1417c2",
    ),
    "x86_64-apple-darwin": (
        25125251,
        "5f511089f588c511ed3c26bbbc1de5047dcbead229d2a715160f4dd159c0180e",
    ),
    "x86_64-pc-windows-msvc": (
        47528372,
        "67d952ecde2c1e0b8d1ccc2912944e44399a7b6d67e5d23184d63c8ae6e8f4fa",
    ),
    "x86_64-unknown-linux-gnu": (
        68214832,
        "ed82eead6b80ced86c75b6c7ecaa204e2dc4cb5b780eea0475f68414595afe55",
    ),
    "aarch64-unknown-linux-gnu": (
        53297029,
        "e1ce94941e27f99e4cdbabdfe5e82d05a35b76afbae977b8531d4afcd35b2566",
    ),
}

# ``(platform.system(), platform.machine().lower())`` → the triple its archive is built for.
_TRIPLES: dict[tuple[str, str], str] = {
    ("Darwin", "arm64"): "aarch64-apple-darwin",
    ("Darwin", "aarch64"): "aarch64-apple-darwin",
    ("Darwin", "x86_64"): "x86_64-apple-darwin",
    ("Windows", "amd64"): "x86_64-pc-windows-msvc",
    ("Windows", "x86_64"): "x86_64-pc-windows-msvc",
    ("Linux", "x86_64"): "x86_64-unknown-linux-gnu",
    ("Linux", "amd64"): "x86_64-unknown-linux-gnu",
    ("Linux", "aarch64"): "aarch64-unknown-linux-gnu",
    ("Linux", "arm64"): "aarch64-unknown-linux-gnu",
}

# Every "install_only" archive holds exactly one top-level directory with this name.
_ARCHIVE_ROOT = "python"

# Prefix of the directory an unpack stages into; a leftover one is a killed unpack.
_STAGING_PREFIX = ".staging-"


def _pinned_asset(triple: str) -> RemoteAsset:
    """The :class:`RemoteAsset` of ``triple``'s pinned archive."""
    size, sha256 = _PINNED_ARCHIVES[triple]
    filename = f"cpython-{_PYTHON_VERSION}+{_RELEASE}-{triple}-install_only.tar.gz"
    return RemoteAsset(
        filename=filename,
        url=f"{_DOWNLOAD_BASE}/{filename.replace('+', '%2B')}",
        size=size,
        sha256=sha256,
    )


PINNED_BUILDS: dict[str, RemoteAsset] = {
    triple: _pinned_asset(triple) for triple in _PINNED_ARCHIVES
}


class StandalonePython:
    """Fetch and unpack the pinned standalone CPython for this platform, once.

    Every collaborator that touches the world is injected — the downloader, the platform
    triple, the build table — so the whole path runs offline in ``tmp_path`` on any host,
    including the Windows layout on a Mac.
    """

    VERSION: ClassVar[tuple[int, int]] = (3, 12)
    FULL_VERSION: ClassVar[str] = _PYTHON_VERSION

    def __init__(
        self,
        root: Path,
        downloader: PinnedDownloader,
        *,
        triple: Optional[str] = None,
        builds: Optional[Mapping[str, RemoteAsset]] = None,
    ) -> None:
        """Initialise the bootstrap.

        Args:
            root: ``user_files/native_envs/_python``; one subdirectory per version.
            downloader: Fetches the archive (size + SHA-256 checked).
            triple: The platform's target triple; detected from :mod:`platform` when omitted.
                ``None`` from detection means no pinned build exists for this machine.
            builds: ``{triple: archive}``; defaults to :data:`PINNED_BUILDS`.
        """
        self._root = root
        self._downloader = downloader
        self._triple = triple if triple is not None else self.host_triple()
        self._builds: Mapping[str, RemoteAsset] = (
            builds if builds is not None else PINNED_BUILDS
        )
        self._lock = threading.Lock()

    @staticmethod
    def host_triple() -> str | None:
        """The target triple of this machine's archive, or None when none is pinned for it."""
        return _TRIPLES.get((platform.system(), platform.machine().lower()))

    def available(self) -> bool:
        """Whether a pinned archive exists for this platform."""
        return self._triple is not None and self._triple in self._builds

    def install_dir(self) -> Path:
        """Where the interpreter lives once unpacked: ``<root>/<full version>``."""
        return self._root / self.FULL_VERSION

    def interpreter(self) -> Path:
        """The interpreter path inside :meth:`install_dir` (``python.exe`` on Windows)."""
        if self._triple is not None and "windows" in self._triple:
            return self.install_dir() / "python.exe"
        return self.install_dir() / "bin" / "python3"

    def installed(self) -> str | None:
        """The interpreter path when it is already unpacked, else None. Never downloads."""
        interpreter = self.interpreter()
        return str(interpreter) if interpreter.is_file() else None

    def ensure(self, feedback: DownloadFeedback) -> str:
        """Return the standalone interpreter, downloading and unpacking it first if needed.

        Args:
            feedback: The dialog to report progress into and to poll for Cancel.

        Returns:
            The interpreter path.

        Raises:
            ProviderError: No pinned build for this platform, the download failed or was
                cancelled (nothing partial is kept), or the archive could not be unpacked.
        """
        with self._lock:
            ready = self.installed()
            if ready is not None:
                return ready
            if not self.available():
                raise ProviderError(
                    Text(
                        "Omnia has no standalone Python for this computer ({platform}). "
                        "Install Python {version} from python.org, then try again.",
                        "Omnia không có bản Python độc lập cho máy tính này ({platform}). "
                        "Hãy cài Python {version} từ python.org rồi thử lại.",
                    ).format(
                        platform=f"{platform.system()} {platform.machine()}",
                        version=self.FULL_VERSION,
                    )
                )
            assert self._triple is not None  # available() checked it
            asset = self._builds[self._triple]
            self._root.mkdir(parents=True, exist_ok=True)
            self._sweep_staging()
            feedback.report(
                Text(
                    "Downloading Python {version} ({size} MB) — this happens once.",
                    "Đang tải Python {version} ({size} MB) — chỉ tải một lần.",
                ).format(
                    version=self.FULL_VERSION, size=f"{asset.size / 1_000_000:.1f}"
                )
            )
            _logger.info("downloading standalone Python %s", asset.filename)
            try:
                archive = self._downloader.fetch(asset, self._root, feedback)
            except DownloadFailedError as exc:
                raise ProviderError(
                    Text(
                        "Could not download Python {version}: {reason}. Nothing partial was "
                        "kept — check your internet connection and try again.",
                        "Không tải được Python {version}: {reason}. Không giữ lại phần nào "
                        "tải dở — hãy kiểm tra kết nối mạng rồi thử lại.",
                    ).format(version=self.FULL_VERSION, reason=exc.reason)
                ) from exc
            try:
                feedback.report(
                    Text(
                        "Unpacking Python {version}…", "Đang giải nén Python {version}…"
                    ).format(version=self.FULL_VERSION)
                )
                self._unpack(archive)
            finally:
                # The archive has done its job (or is useless); 25-70 MB is not kept around.
                archive.unlink(missing_ok=True)
            ready = self.installed()
            if ready is None:
                raise ProviderError(
                    Text(
                        "Python {version} was unpacked but its interpreter is missing.",
                        "Đã giải nén Python {version} nhưng thiếu trình thông dịch.",
                    ).format(version=self.FULL_VERSION)
                )
            _logger.info("standalone Python %s is ready", self.FULL_VERSION)
            return ready

    # -- unpacking ------------------------------------------------------------------------
    def _unpack(self, archive: Path) -> None:
        """Unpack ``archive`` into a staging directory, then rename it into place.

        Raises:
            ProviderError: An unsafe member, an unexpected layout, or any read/write error.
        """
        staging = Path(tempfile.mkdtemp(prefix=_STAGING_PREFIX, dir=self._root))
        try:
            with tarfile.open(archive, "r:gz") as tar:
                members = tar.getmembers()
                for member in members:
                    refusal = _refusal(member)
                    if refusal:
                        raise ProviderError(
                            Text(
                                "Refused to unpack Python {version}: {reason}.",
                                "Từ chối giải nén Python {version}: {reason}.",
                            ).format(version=self.FULL_VERSION, reason=refusal)
                        )
                _extract(tar, members, staging)
            unpacked = staging / _ARCHIVE_ROOT
            if not unpacked.is_dir():
                raise ProviderError(
                    Text(
                        "Refused to unpack Python {version}: the archive has no {root} folder.",
                        "Từ chối giải nén Python {version}: bản lưu trữ không có thư mục "
                        "{root}.",
                    ).format(version=self.FULL_VERSION, root=_ARCHIVE_ROOT)
                )
            self._move_into_place(unpacked)
        except (tarfile.TarError, OSError) as exc:
            _logger.warning("unpacking standalone Python failed", exc_info=True)
            raise ProviderError(
                Text(
                    "Could not unpack Python {version}: {reason}.",
                    "Không giải nén được Python {version}: {reason}.",
                ).format(
                    version=self.FULL_VERSION,
                    reason=text_of(exc) or type(exc).__name__,
                )
            ) from exc
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    def _move_into_place(self, unpacked: Path) -> None:
        """Rename the complete unpack to :meth:`install_dir` (same filesystem: atomic)."""
        target = self.install_dir()
        if target.exists():
            if self.installed() is not None:
                return  # another Anki finished the same unpack first; keep theirs
            # A directory without its interpreter is not an install; replace it.
            shutil.rmtree(target)
        os.replace(unpacked, target)

    def _sweep_staging(self) -> None:
        """Remove staging directories a killed unpack left behind (under the lock)."""
        for stale in self._root.glob(f"{_STAGING_PREFIX}*"):
            shutil.rmtree(stale, ignore_errors=True)


def _refusal(member: tarfile.TarInfo) -> str:
    """Why ``member`` must not be unpacked, or ``""`` when it is safe.

    Checked against BOTH path flavours: a backslash is an ordinary character in a POSIX tar
    name but a separator once the archive is unpacked on Windows, so ``..\\evil`` must be
    caught on a Mac too.
    """
    name = member.name
    if _escapes(name):
        return Text(
            "the member {name} would land outside the install folder",
            "mục {name} sẽ nằm ngoài thư mục cài đặt",
        ).format(name=repr(name))
    if member.isdev() or member.isfifo():
        return Text(
            "the member {name} is a device or FIFO",
            "mục {name} là thiết bị hoặc FIFO",
        ).format(name=repr(name))
    if member.issym():
        target = posixpath.join(posixpath.dirname(name), member.linkname)
        if _is_absolute(member.linkname) or _escapes(target):
            return Text(
                "the symlink {name} points outside the install folder",
                "symlink {name} trỏ ra ngoài thư mục cài đặt",
            ).format(name=repr(name))
    if member.islnk() and (_is_absolute(member.linkname) or _escapes(member.linkname)):
        return Text(
            "the hard link {name} points outside the install folder",
            "hard link {name} trỏ ra ngoài thư mục cài đặt",
        ).format(name=repr(name))
    return ""


def _is_absolute(name: str) -> bool:
    """Absolute in either flavour: ``/x``, ``\\x`` or ``C:...``."""
    windows = PureWindowsPath(name)
    return (
        PurePosixPath(name).is_absolute() or bool(windows.drive) or bool(windows.root)
    )


def _escapes(name: str) -> bool:
    """Whether ``name`` (relative to the unpack root) resolves outside it."""
    if _is_absolute(name):
        return True
    normalised = posixpath.normpath(name.replace("\\", "/"))
    return normalised == ".." or normalised.startswith("../")


def _extract(tar: tarfile.TarFile, members: list[tarfile.TarInfo], dest: Path) -> None:
    """Extract the vetted ``members``, with the stdlib ``data`` filter where it exists.

    The filter is belt and braces over :func:`_refusal`, and passing it also silences the
    3.12-3.13 deprecation warning about extracting without one. Older interpreters without the
    security backport fall back to the checks already made.
    """
    if hasattr(tarfile, "data_filter"):
        tar.extractall(dest, members=members, filter="data")
    else:  # pragma: no cover - only on a Python without the tarfile filter backport
        tar.extractall(dest, members=members)  # every member vetted by _refusal

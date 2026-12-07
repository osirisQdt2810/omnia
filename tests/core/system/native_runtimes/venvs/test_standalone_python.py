"""Tests for the pinned standalone CPython bootstrap (ADR-051).

The archive is built in memory and served by a scripted streamer, so nothing here reaches the
network. What is pinned: the build table is complete and well-formed, the interpreter is fetched
only when no host Python fits, an archive that tries to write outside its folder is refused
before a single file lands, and a failed or refused attempt leaves nothing behind.
"""

from __future__ import annotations

import hashlib
import io
import re
import tarfile
from pathlib import Path

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes import venvs as native_runtime
from omnia.core.system.native_runtimes.venvs import (
    NativeRuntimeManager,
    standalone_python,
)
from omnia.core.system.native_runtimes.venvs.standalone_python import (
    PINNED_BUILDS,
    StandalonePython,
)
from omnia.core.system.network.pinned_download import (
    DownloadCancelledError,
    DownloadFeedback,
    PinnedDownloader,
    RemoteAsset,
)
from tests.core.system.native_runtimes.venvs.test_manager import (
    _FakeProcessRunner,
    _server_spec,
)

_POSIX = "aarch64-apple-darwin"
_WINDOWS = "x86_64-pc-windows-msvc"


def _tar(*entries: tuple[str, str, bytes | str]) -> bytes:
    """A ``.tar.gz`` of ``(kind, name, payload)``: kind ``file`` / ``symlink`` / ``hardlink``
    / ``fifo`` / ``dir``; a link's payload is its target."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for kind, name, payload in entries:
            info = tarfile.TarInfo(name)
            if kind == "file":
                data = payload if isinstance(payload, bytes) else payload.encode()
                info.size = len(data)
                info.mode = 0o755
                tar.addfile(info, io.BytesIO(data))
                continue
            info.type = {
                "symlink": tarfile.SYMTYPE,
                "hardlink": tarfile.LNKTYPE,
                "fifo": tarfile.FIFOTYPE,
                "dir": tarfile.DIRTYPE,
            }[kind]
            if kind in ("symlink", "hardlink"):
                info.linkname = str(payload)
            tar.addfile(info)
    return buffer.getvalue()


_GOOD_POSIX = _tar(
    ("dir", "python", b""),
    ("file", "python/bin/python3.12", b"#!fake-interpreter"),
    ("symlink", "python/bin/python3", "python3.12"),
    ("file", "python/lib/python3.12/os.py", b"# stdlib"),
)
_GOOD_WINDOWS = _tar(
    ("file", "python/python.exe", b"MZ-fake"),
    ("file", "python/Lib/os.py", b"# stdlib"),
)


def _asset(body: bytes, name: str = "cpython-test.tar.gz") -> RemoteAsset:
    return RemoteAsset(
        filename=name,
        url=f"https://example.invalid/{name}",
        size=len(body),
        sha256=hashlib.sha256(body).hexdigest(),
    )


class _Streamer:
    """Serves one scripted body; counts how often it was asked."""

    def __init__(self, body: bytes) -> None:
        self._body = body
        self.calls = 0

    def stream(self, url):
        self.calls += 1
        for start in range(0, len(self._body), 4096):
            yield self._body[start : start + 4096]


class _Forbidden(BaseException):
    """Outside the downloader's ``Exception`` funnel, so a forbidden fetch fails the test."""


class _ForbiddenStreamer:
    def stream(self, url):
        raise _Forbidden(f"nothing may be downloaded here ({url})")
        yield b""  # pragma: no cover - makes this a generator function


class _Recorder(DownloadFeedback):
    def __init__(self, cancel_after: int | None = None) -> None:
        self.lines: list[str] = []
        self._cancel_after = cancel_after

    def report(self, message: str) -> None:
        self.lines.append(message)

    def cancelled(self) -> bool:
        return self._cancel_after is not None and len(self.lines) >= self._cancel_after


def _standalone(
    tmp_path: Path,
    body: bytes = _GOOD_POSIX,
    *,
    triple: str = _POSIX,
    streamer=None,
    served: bytes | None = None,
) -> StandalonePython:
    """A bootstrap whose only build is ``body``; the streamer serves ``served`` or ``body``."""
    return StandalonePython(
        tmp_path / "native_envs" / "_python",
        PinnedDownloader(streamer or _Streamer(served if served is not None else body)),
        triple=triple,
        builds={triple: _asset(body)},
    )


def _leftovers(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir()) if root.exists() else []


class TestPinnedBuilds:
    """The shipped table: one well-formed pin per supported platform."""

    def test_every_supported_platform_has_a_pin(self):
        assert set(PINNED_BUILDS) == {
            "aarch64-apple-darwin",
            "x86_64-apple-darwin",
            "x86_64-pc-windows-msvc",
            "x86_64-unknown-linux-gnu",
            "aarch64-unknown-linux-gnu",
        }

    def test_every_pin_is_an_install_only_archive_of_the_pinned_version(self):
        for triple, asset in PINNED_BUILDS.items():
            assert asset.filename == (
                f"cpython-{StandalonePython.FULL_VERSION}+20261201-{triple}"
                "-install_only.tar.gz"
            )
            assert asset.url.startswith(
                "https://github.com/astral-sh/python-build-standalone/releases/download/"
                "20261201/"
            )
            assert asset.url.endswith(asset.filename.replace("+", "%2B"))
            assert re.fullmatch(r"[0-9a-f]{64}", asset.sha256)
            assert 20_000_000 < asset.size < 100_000_000

    def test_the_version_tuple_matches_the_full_version(self):
        major, minor = StandalonePython.VERSION
        assert StandalonePython.FULL_VERSION.startswith(f"{major}.{minor}.")

    def test_every_registered_runtime_accepts_the_standalone_version(self):
        """A runtime whose bounds exclude the pin would never benefit from it."""
        import omnia.core.providers  # noqa: F401 - registers the shipped runtimes

        specs = native_runtime.available_native_runtimes()
        assert specs
        for spec in specs:
            assert native_runtime.interpreter._within(
                StandalonePython.VERSION, spec
            ), spec.name


class TestHostTriple:
    @pytest.mark.parametrize(
        ("system", "machine", "triple"),
        [
            ("Darwin", "arm64", "aarch64-apple-darwin"),
            ("Darwin", "x86_64", "x86_64-apple-darwin"),
            ("Windows", "AMD64", "x86_64-pc-windows-msvc"),
            ("Linux", "x86_64", "x86_64-unknown-linux-gnu"),
            ("Linux", "aarch64", "aarch64-unknown-linux-gnu"),
            ("Windows", "ARM64", None),
            ("FreeBSD", "amd64", None),
        ],
    )
    def test_the_platform_maps_to_its_archive(
        self, monkeypatch, system, machine, triple
    ):
        monkeypatch.setattr(standalone_python.platform, "system", lambda: system)
        monkeypatch.setattr(standalone_python.platform, "machine", lambda: machine)

        assert StandalonePython.host_triple() == triple

    def test_an_unpinned_platform_is_not_available(self, tmp_path):
        python = StandalonePython(
            tmp_path, PinnedDownloader(_ForbiddenStreamer()), triple="riscv64-linux"
        )

        assert not python.available()
        with pytest.raises(ProviderError, match="no standalone Python"):
            python.ensure(DownloadFeedback())


class TestEnsure:
    def test_downloads_unpacks_and_returns_the_interpreter(self, tmp_path):
        python = _standalone(tmp_path)
        progress = _Recorder()

        path = python.ensure(progress)

        root = tmp_path / "native_envs" / "_python"
        expected = root / StandalonePython.FULL_VERSION / "bin" / "python3"
        assert path == str(expected)
        assert expected.read_bytes() == b"#!fake-interpreter"  # through the symlink
        assert (expected.parent / "python3").is_symlink()
        # Only the version folder is left: no archive, no staging folder, no .part.
        assert _leftovers(root) == [StandalonePython.FULL_VERSION]
        assert any("Python" in line for line in progress.lines)

    def test_the_windows_layout_puts_python_exe_at_the_top(self, tmp_path):
        python = _standalone(tmp_path, _GOOD_WINDOWS, triple=_WINDOWS)

        path = Path(python.ensure(DownloadFeedback()))

        assert path.name == "python.exe"
        assert path.parent == python.install_dir()

    def test_a_second_ensure_downloads_nothing(self, tmp_path):
        streamer = _Streamer(_GOOD_POSIX)
        python = _standalone(tmp_path, streamer=streamer)
        first = python.ensure(DownloadFeedback())

        again = _standalone(tmp_path, streamer=_ForbiddenStreamer())

        assert again.installed() == first
        assert again.ensure(DownloadFeedback()) == first
        assert streamer.calls == 1

    def test_installed_never_downloads(self, tmp_path):
        assert _standalone(tmp_path, streamer=_ForbiddenStreamer()).installed() is None

    def test_a_staging_folder_from_a_killed_unpack_is_swept(self, tmp_path):
        root = tmp_path / "native_envs" / "_python"
        stale = root / ".staging-abc123" / "python"
        stale.mkdir(parents=True)

        _standalone(tmp_path).ensure(DownloadFeedback())

        assert not (root / ".staging-abc123").exists()

    def test_a_version_folder_without_its_interpreter_is_replaced(self, tmp_path):
        python = _standalone(tmp_path)
        broken = python.install_dir()
        broken.mkdir(parents=True)
        (broken / "leftover.txt").write_text("x")

        path = python.ensure(DownloadFeedback())

        assert Path(path).is_file()
        assert not (broken / "leftover.txt").exists()

    def test_an_unpack_another_anki_finished_first_is_kept(self, tmp_path):
        """Two Anki instances may install at once; the one that lands second keeps the first."""
        root = tmp_path / "native_envs" / "_python"
        theirs = root / StandalonePython.FULL_VERSION / "bin" / "python3"

        class _RacingStreamer(_Streamer):
            def stream(self, url):
                # While our archive is still arriving, the other instance completes its unpack.
                theirs.parent.mkdir(parents=True, exist_ok=True)
                theirs.write_bytes(b"#!their-interpreter")
                yield from super().stream(url)

        python = _standalone(tmp_path, streamer=_RacingStreamer(_GOOD_POSIX))

        assert python.ensure(DownloadFeedback()) == str(theirs)
        assert theirs.read_bytes() == b"#!their-interpreter"
        assert _leftovers(root) == [StandalonePython.FULL_VERSION]


class TestFailedDownloads:
    def test_a_corrupted_archive_is_refused_and_nothing_is_unpacked(self, tmp_path):
        tampered = bytearray(_GOOD_POSIX)
        tampered[-20] ^= 0xFF
        python = _standalone(tmp_path, served=bytes(tampered))

        with pytest.raises(ProviderError, match="Could not download Python") as excinfo:
            python.ensure(DownloadFeedback())

        assert "corrupted" in str(excinfo.value)
        assert _leftovers(tmp_path / "native_envs" / "_python") == []

    def test_a_cancel_keeps_nothing(self, tmp_path):
        python = _standalone(tmp_path)

        with pytest.raises(DownloadCancelledError):
            python.ensure(_Recorder(cancel_after=1))

        assert _leftovers(tmp_path / "native_envs" / "_python") == []


class TestSafeUnpacking:
    """Every member is vetted before anything is written; a refusal leaves nothing behind."""

    @pytest.mark.parametrize(
        "entries",
        [
            [("file", "python/../../evil.txt", b"x")],
            [("file", "/tmp/evil.txt", b"x")],
            [("file", "python/..\\..\\evil.txt", b"x")],
            [("file", "C:/evil.txt", b"x")],
            [("symlink", "python/bin/escape", "../../../outside")],
            [("symlink", "python/bin/absolute", "/etc/passwd")],
            [("hardlink", "python/bin/hard", "../outside")],
            [("fifo", "python/bin/pipe", b"")],
        ],
        ids=[
            "dotdot",
            "absolute",
            "backslash-dotdot",
            "drive",
            "symlink-escape",
            "symlink-absolute",
            "hardlink-escape",
            "fifo",
        ],
    )
    def test_an_unsafe_member_is_refused(self, tmp_path, entries):
        body = _tar(("file", "python/bin/python3", b"#!x"), *entries)
        python = _standalone(tmp_path, body)

        with pytest.raises(ProviderError, match="Refused to unpack"):
            python.ensure(DownloadFeedback())

        assert _leftovers(tmp_path / "native_envs" / "_python") == []
        assert not (tmp_path / "evil.txt").exists()
        assert not (tmp_path / "native_envs" / "evil.txt").exists()

    def test_a_symlink_that_stays_inside_is_allowed(self, tmp_path):
        body = _tar(
            ("file", "python/lib/libpython.so.1", b"lib"),
            ("symlink", "python/lib/libpython.so", "libpython.so.1"),
            ("file", "python/bin/python3", b"#!x"),
            ("symlink", "python/bin/lib", "../lib"),
        )

        assert Path(_standalone(tmp_path, body).ensure(DownloadFeedback())).is_file()

    def test_an_archive_without_the_python_folder_is_refused(self, tmp_path):
        python = _standalone(tmp_path, _tar(("file", "other/bin/python3", b"#!x")))

        with pytest.raises(ProviderError, match="no python folder"):
            python.ensure(DownloadFeedback())

        assert _leftovers(tmp_path / "native_envs" / "_python") == []

    def test_an_unreadable_archive_is_a_legible_failure(self, tmp_path):
        python = _standalone(tmp_path, b"this is not a gzip stream at all")

        with pytest.raises(ProviderError, match="Could not unpack Python"):
            python.ensure(DownloadFeedback())

        assert _leftovers(tmp_path / "native_envs" / "_python") == []


class TestManagerFallback:
    """``NativeRuntimeManager`` reaches for the standalone Python only when no host one fits."""

    @pytest.fixture(autouse=True)
    def _no_fs_globs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(native_runtime.interpreter, "_PYTHON_SEARCH_GLOBS", ())
        monkeypatch.setattr(
            native_runtime.interpreter, "_WINDOWS_PYTHON_SEARCH_GLOBS", ()
        )

    def test_a_host_python_wins_and_nothing_is_downloaded(self, tmp_path):
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
        )
        standalone = _standalone(tmp_path, streamer=_ForbiddenStreamer())
        manager = NativeRuntimeManager(tmp_path / "envs", runner, standalone=standalone)

        manager.ensure_installed(_server_spec())

        assert runner.run_calls[0][0] == "/usr/bin/python3"
        assert standalone.installed() is None

    def test_no_host_python_builds_the_venv_from_the_standalone_one(self, tmp_path):
        standalone = _standalone(tmp_path)
        interpreter = str(standalone.interpreter())
        runner = _FakeProcessRunner(python_versions={interpreter: (3, 12)})
        manager = NativeRuntimeManager(tmp_path / "envs", runner, standalone=standalone)
        progress: list[str] = []

        manager.ensure_installed(_server_spec(), on_progress=progress.append)

        assert runner.run_calls[0][:3] == [interpreter, "-m", "venv"]
        assert manager.is_installed(_server_spec())
        assert any("Downloading Python" in line for line in progress)

    def test_a_cancel_during_the_python_download_stops_the_install(self, tmp_path):
        standalone = _standalone(tmp_path)
        manager = NativeRuntimeManager(
            tmp_path / "envs", _FakeProcessRunner(), standalone=standalone
        )

        with pytest.raises(DownloadCancelledError):
            manager.ensure_installed(_server_spec(), cancelled=lambda: True)

        assert standalone.installed() is None
        assert not manager.is_installed(_server_spec())

    def test_only_too_old_host_python_falls_back_to_the_standalone_one(self, tmp_path):
        standalone = _standalone(tmp_path)
        interpreter = str(standalone.interpreter())
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 9), interpreter: (3, 12)},
        )
        manager = NativeRuntimeManager(tmp_path / "envs", runner, standalone=standalone)

        assert manager.bootstrap_python(_server_spec(min_python=(3, 10))) == interpreter

    def test_a_spec_whose_bounds_exclude_the_standalone_keeps_the_old_error(
        self, tmp_path
    ):
        standalone = _standalone(tmp_path, streamer=_ForbiddenStreamer())
        manager = NativeRuntimeManager(
            tmp_path / "envs", _FakeProcessRunner(), standalone=standalone
        )

        with pytest.raises(ProviderError, match=r"needs Python >= 3\.10 and < 3\.12"):
            manager.ensure_installed(
                _server_spec(min_python=(3, 10), max_python=(3, 12))
            )

    def test_an_unsupported_platform_keeps_the_old_error(self, tmp_path):
        standalone = StandalonePython(
            tmp_path, PinnedDownloader(_ForbiddenStreamer()), triple="riscv64-linux"
        )
        manager = NativeRuntimeManager(
            tmp_path / "envs", _FakeProcessRunner(), standalone=standalone
        )

        with pytest.raises(ProviderError, match="install Python"):
            manager.ensure_installed(_server_spec())

    def test_a_standalone_python_that_does_not_run_is_reported(self, tmp_path):
        manager = NativeRuntimeManager(
            tmp_path / "envs", _FakeProcessRunner(), standalone=_standalone(tmp_path)
        )

        with pytest.raises(ProviderError, match="does not run on this computer"):
            manager.ensure_installed(_server_spec())

        assert not manager.is_installed(_server_spec())

    def test_the_default_manager_falls_back_under_native_envs(
        self, tmp_path, monkeypatch
    ):
        import omnia

        monkeypatch.setattr(native_runtime.manager, "_default_manager", None)
        monkeypatch.setattr(omnia, "addon_user_files_dir", lambda: tmp_path)

        manager = native_runtime.default_manager()

        assert manager._interpreter._standalone is not None
        assert manager._interpreter._standalone.install_dir() == (
            tmp_path / "native_envs" / "_python" / StandalonePython.FULL_VERSION
        )

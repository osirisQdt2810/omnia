"""Deleting a runtime's folder: retried on Windows while ending processes hold its files.

A Windows lock is played by a stand-in ``rmtree`` that deletes everything but the "locked"
files, until the test says the process holding them has ended. The clock is fake, so no test
waits.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from omnia.core.system.native_runtimes import folder_remover
from omnia.core.system.native_runtimes.folder_remover import (
    WINDOWS_PATIENCE_SECONDS,
    FolderRemover,
)

_REAL_RMTREE = shutil.rmtree


class _Clock:
    """A clock that moves only when the remover sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class _LockingRmtree:
    """``rmtree`` on Windows: what a live process holds survives, the rest goes.

    ``locked_for`` attempts later, the holder has ended and the delete goes through.
    """

    def __init__(self, locked: list[Path], locked_for: int) -> None:
        self.locked = locked
        self.locked_for = locked_for
        self.calls = 0

    def __call__(self, path, ignore_errors=False, **kwargs) -> None:
        self.calls += 1
        if self.calls > self.locked_for:
            _REAL_RMTREE(path, ignore_errors=True)
            return
        for entry in sorted(Path(path).rglob("*"), reverse=True):
            if entry in self.locked or any(
                lock.is_relative_to(entry) for lock in self.locked
            ):
                continue
            if entry.is_dir():
                entry.rmdir()
            else:
                entry.unlink()


def _venv(tmp_path: Path) -> tuple[Path, Path]:
    """A venv with a llama-server build in its home; returns (venv, the server's exe)."""
    venv = tmp_path / "omnia_infer"
    build = venv / "home" / "bin" / "llama.cpp" / "b12977-cpu"
    build.mkdir(parents=True)
    exe = build / "llama-server.exe"
    exe.write_bytes(b"MZ")
    (build / "ggml.dll").write_bytes(b"MZ")
    (venv / ".omnia-installed").write_text("ok", encoding="utf-8")
    return venv, exe


def _remover(
    clock: _Clock, patience: float = WINDOWS_PATIENCE_SECONDS
) -> FolderRemover:
    return FolderRemover(patience=patience, clock=clock.time, sleep=clock.sleep)


class TestRemoving:
    def test_a_folder_nothing_holds_goes_at_once(self, tmp_path):
        venv, _ = _venv(tmp_path)
        clock = _Clock()

        assert _remover(clock).remove(venv) == []
        assert not venv.exists() and clock.sleeps == []

    def test_a_folder_already_gone_is_a_success(self, tmp_path):
        assert _remover(_Clock()).remove(tmp_path / "never-installed") == []


class TestWaitingForTheLocks:
    def test_it_retries_until_the_holder_has_ended(self, tmp_path, monkeypatch):
        """The G7 case: llama-server still ran for a moment after the stop returned."""
        venv, exe = _venv(tmp_path)
        rmtree = _LockingRmtree([exe], locked_for=3)
        monkeypatch.setattr(folder_remover.shutil, "rmtree", rmtree)
        clock = _Clock()

        assert _remover(clock).remove(venv) == []
        assert not venv.exists()
        assert rmtree.calls == 4
        assert clock.sleeps == [0.1, 0.2, 0.4]  # a short, growing backoff

    def test_what_is_still_held_at_the_deadline_is_returned(
        self, tmp_path, monkeypatch
    ):
        venv, exe = _venv(tmp_path)
        monkeypatch.setattr(
            folder_remover.shutil, "rmtree", _LockingRmtree([exe], locked_for=10**6)
        )
        clock = _Clock()

        left = _remover(clock).remove(venv)

        assert left == [exe]  # only the file, not the folders it keeps alive
        assert not (venv / ".omnia-installed").exists()  # the marker went first
        assert clock.now >= WINDOWS_PATIENCE_SECONDS
        assert max(clock.sleeps) <= 1.0  # capped backoff: it keeps looking

    def test_without_patience_one_attempt_is_all(self, tmp_path, monkeypatch):
        venv, exe = _venv(tmp_path)
        rmtree = _LockingRmtree([exe], locked_for=1)
        monkeypatch.setattr(folder_remover.shutil, "rmtree", rmtree)
        clock = _Clock()

        assert _remover(clock, patience=0.0).remove(venv) == [exe]
        assert rmtree.calls == 1 and clock.sleeps == []


class TestPatienceByPlatform:
    @pytest.mark.parametrize(
        ("windows", "patience"), [(True, WINDOWS_PATIENCE_SECONDS), (False, 0.0)]
    )
    def test_only_windows_waits_by_default(self, monkeypatch, windows, patience):
        """A POSIX process holds no lock on its open files; a failure there is not one that
        waiting fixes."""
        monkeypatch.setattr(folder_remover, "_IS_WINDOWS", windows)

        assert FolderRemover()._patience == patience


class TestTheNotice:
    """What the row says about what was left: files or folders, counted in words."""

    @pytest.mark.parametrize(
        ("names", "expected_en", "expected_vi"),
        [
            (["a.dll"], "1 file in", "1 tệp trong"),
            (["a.dll", "b.exe"], "2 files in", "2 tệp trong"),
        ],
    )
    def test_files_are_counted_as_files(
        self, tmp_path, names, expected_en, expected_vi
    ):
        left = [tmp_path / name for name in names]
        for path in left:
            path.write_bytes(b"x")

        notice = FolderRemover.notice(left, tmp_path)

        assert expected_en in notice and str(tmp_path) in notice
        assert expected_vi in notice.vi
        assert "file(s)" not in notice

    @pytest.mark.parametrize(
        ("count", "expected_en", "expected_vi"),
        [(1, "1 folder in", "1 thư mục trong"), (3, "3 folders in", "3 thư mục")],
    )
    def test_only_folders_left_are_counted_as_folders(
        self, tmp_path, count, expected_en, expected_vi
    ):
        left = [tmp_path / f"dir{index}" for index in range(count)]
        for path in left:
            path.mkdir()

        notice = FolderRemover.notice(left, tmp_path)

        assert expected_en in notice
        assert expected_vi in notice.vi
        assert "file" not in notice and "tệp" not in notice.vi

    def test_the_folder_itself_left_reads_as_one_folder(self, tmp_path):
        assert "1 folder in" in FolderRemover.notice([tmp_path], tmp_path)

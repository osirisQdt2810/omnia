"""Tests for ``scripts/packaging/folder_links.py``: how each item is placed and removed.

That is where the installer's own idempotence lives and no two platforms agree about it: POSIX
``rmdir`` refuses a symlink, Windows ``unlink`` refuses a directory symlink, ``shutil.rmtree``
refuses a reparse point, and ``is_dir()`` — the obvious thing to branch on — answers a question
about the TARGET. A wrong choice here leaves an install that works exactly once and fails on
every re-run, on whichever platform the author did not happen to be using.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from scripts.packaging import folder_links
from scripts.packaging.folder_links import FolderLinks


def _refuse_symlink(*_args, **_kwargs):
    """Stand in for Windows without Developer Mode, which is where the fallback matters."""
    raise OSError(1314, "A required privilege is not held by the client")


class TestPlacingAnItemWhenTheOsRefusesASymlink:
    """Windows needs Developer Mode or an elevated shell to make a symlink. Without one the
    install used to abort outright, so a stock Windows box could not follow the README.
    """

    def test_a_directory_becomes_a_junction(self, tmp_path, monkeypatch):
        monkeypatch.setattr(folder_links.sys, "platform", "win32")
        monkeypatch.setattr(Path, "symlink_to", _refuse_symlink)
        junctions = []
        monkeypatch.setattr(
            FolderLinks,
            "create_junction",
            staticmethod(lambda s, d: junctions.append((s, d))),
        )
        source = tmp_path / "core"
        source.mkdir()

        note = FolderLinks.place(source, tmp_path / "placed", copy=False)

        assert junctions == [(source, tmp_path / "placed")]
        assert "junction" in note

    def test_a_file_is_copied_because_a_junction_cannot_cover_one(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(folder_links.sys, "platform", "win32")
        monkeypatch.setattr(Path, "symlink_to", _refuse_symlink)
        source = tmp_path / "envs.py"
        source.write_text("KNOB = 1\n", encoding="utf-8")

        note = FolderLinks.place(source, tmp_path / "placed.py", copy=False)

        assert (tmp_path / "placed.py").read_text(encoding="utf-8") == "KNOB = 1\n"
        assert "copied" in note

    def test_a_symlink_that_works_reports_no_fallback(self, tmp_path):
        """The note is what the run prints; a normal install must have nothing to report."""
        source = tmp_path / "core"
        source.mkdir()
        placed = []
        # Substituting the call keeps this assertion about the RETURN CONTRACT rather than
        # about whether this particular machine can make a symlink.
        original = Path.symlink_to

        def _record(self, target, target_is_directory=False):
            placed.append((self, target))

        Path.symlink_to = _record
        try:
            note = FolderLinks.place(source, tmp_path / "placed", copy=False)
        finally:
            Path.symlink_to = original

        assert note is None
        assert placed == [(tmp_path / "placed", source)]

    def test_a_destination_that_already_exists_is_not_a_missing_privilege(
        self, tmp_path, monkeypatch
    ):
        """FileExistsError means the caller failed to clear a prior assembly. Treating it as
        "the OS refused a symlink" would hide that behind a junction attempt whose real error
        is a CalledProcessError from cmd."""
        monkeypatch.setattr(folder_links.sys, "platform", "win32")
        monkeypatch.setattr(
            FolderLinks,
            "create_junction",
            staticmethod(
                lambda s, d: pytest.fail(
                    "must not attempt a junction for an existing dest"
                )
            ),
        )
        source = tmp_path / "core"
        source.mkdir()
        (tmp_path / "placed").mkdir()

        def _exists(*_args, **_kwargs):
            raise FileExistsError(17, "File exists")

        monkeypatch.setattr(Path, "symlink_to", _exists)

        with pytest.raises(FileExistsError):
            FolderLinks.place(source, tmp_path / "placed", copy=False)

    def test_elsewhere_the_error_still_propagates(self, tmp_path, monkeypatch):
        """Only Windows lacks the privilege; anywhere else a refused symlink is a real fault
        and must not be papered over with a silent copy."""
        monkeypatch.setattr(folder_links.sys, "platform", "darwin")
        monkeypatch.setattr(Path, "symlink_to", _refuse_symlink)
        source = tmp_path / "core"
        source.mkdir()

        with pytest.raises(OSError):
            FolderLinks.place(source, tmp_path / "placed", copy=False)


class TestRemoveLinkTriesRatherThanPredicts:
    """No property of the path answers "is this a directory link?" reliably: ``is_dir()``
    FOLLOWS the link (so a POSIX symlink-to-a-directory looks like a directory, and ``rmdir``
    refuses it with ENOTDIR) and a DANGLING Windows directory symlink looks like a file (so
    ``unlink`` refuses it). Attempting ``rmdir`` and falling back is the only shape that covers
    all four. Monkeypatched, so the order is pinned on any machine — including one that cannot
    create a symlink at all.
    """

    def _spy(self, monkeypatch, *, rmdir_raises):
        calls = []

        def _rmdir(path):
            calls.append(("rmdir", path))
            if rmdir_raises is not None:
                raise rmdir_raises

        monkeypatch.setattr(folder_links.os, "rmdir", _rmdir)
        monkeypatch.setattr(
            Path, "unlink", lambda _self, **_kw: calls.append(("unlink", _self))
        )
        return calls

    def test_a_directory_link_is_removed_by_rmdir_alone(self, monkeypatch):
        """A Windows junction or a directory symlink, live or dangling."""
        calls = self._spy(monkeypatch, rmdir_raises=None)

        FolderLinks.remove(Path("addon/core"))

        assert calls == [("rmdir", Path("addon/core"))]

    def test_a_posix_symlink_falls_back_to_unlink(self, monkeypatch):
        """The regression this class exists for: POSIX rmdir refuses a symlink outright, and
        giving up there aborted every re-install on macOS and Linux."""
        calls = self._spy(
            monkeypatch, rmdir_raises=NotADirectoryError(20, "Not a directory")
        )

        FolderLinks.remove(Path("addon/core"))

        assert calls == [("rmdir", Path("addon/core")), ("unlink", Path("addon/core"))]

    def test_a_file_link_falls_back_to_unlink(self, monkeypatch):
        calls = self._spy(
            monkeypatch, rmdir_raises=OSError(267, "The directory name is invalid")
        )

        FolderLinks.remove(Path("addon/envs.py"))

        assert calls == [
            ("rmdir", Path("addon/envs.py")),
            ("unlink", Path("addon/envs.py")),
        ]

    def test_rmdir_is_always_attempted_first(self, monkeypatch):
        """Order matters: unlink-first would delete a Windows junction's ENTRY on some paths
        and refuse on others, and the fallback would never be reached for the dangling case.
        """
        calls = self._spy(monkeypatch, rmdir_raises=OSError(1, "nope"))

        FolderLinks.remove(Path("addon/anything"))

        assert calls[0][0] == "rmdir"


class TestAJunctionThatCannotBeMade:
    def test_mklinks_reason_reaches_the_user(self, monkeypatch, tmp_path):
        """``capture_output=True`` swallows the one line that says why — and junctions really
        are unsupported in places (a UNC path, a non-NTFS volume). Without this the install
        ends as a bare 'returned non-zero exit status 1'."""
        # ``sys.modules[name] = None`` makes ``import name`` raise ImportError, which is how
        # the shell fallback becomes the path under test on a machine that HAS _winapi.
        monkeypatch.setitem(sys.modules, "_winapi", None)

        def _fail(*_args, **_kwargs):
            raise folder_links.subprocess.CalledProcessError(
                1,
                "mklink",
                output="",
                stderr="Local volumes are required to complete the operation.\n",
            )

        monkeypatch.setattr(folder_links.subprocess, "run", _fail)

        with pytest.raises(SystemExit) as excinfo:
            FolderLinks.create_junction(tmp_path / "src", tmp_path / "dest")

        message = str(excinfo.value)
        assert "Local volumes are required" in message

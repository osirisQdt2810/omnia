"""Tests for ``IsolatedAnki``: the guards between the harness and the maintainer's data.

A run must never open the maintainer's own Anki base folder (a SIGTERM there once corrupted a
``prefs21.db``), and the scratch Anki must not inherit anything that points at it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.dev.guide_shots import isolated_anki
from scripts.dev.guide_shots.isolated_anki import IsolatedAnki
from scripts.dev.guide_shots.job import JOB_ENV
from scripts.dev.guide_shots.launcher import MARKER


class _Installer:
    """Stands in for ``AddonInstaller``: records where it was asked to assemble."""

    targets: list[Path] = []

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def install(self, copy: bool = False, target: Path | None = None) -> Path:
        assert target is not None
        target.mkdir(parents=True)
        _Installer.targets.append(target)
        return target


@pytest.fixture
def anki(tmp_path, monkeypatch):
    _Installer.targets = []
    monkeypatch.setattr(isolated_anki, "AddonInstaller", _Installer)
    return IsolatedAnki(tmp_path / "scratch", Path("/anki/python"), repo_root=tmp_path)


class TestTheRealBaseIsRefused:
    def test_the_macos_base_is_refused(self, tmp_path):
        real = Path.home() / "Library" / "Application Support" / "Anki2"

        with pytest.raises(ValueError, match="real Anki base"):
            IsolatedAnki.refuse_real_base(real, tmp_path)

    def test_a_folder_inside_a_real_base_is_refused(self, tmp_path):
        inside = Path.home() / ".local" / "share" / "Anki2" / "Guide shots"

        with pytest.raises(ValueError, match="real Anki base"):
            IsolatedAnki.refuse_real_base(inside, tmp_path)

    def test_anki_base_from_the_environment_is_a_real_base(self, tmp_path, monkeypatch):
        monkeypatch.setenv("ANKI_BASE", str(tmp_path / "theirs"))

        with pytest.raises(ValueError, match="real Anki base"):
            IsolatedAnki.refuse_real_base(tmp_path / "theirs" / "x", tmp_path)

    def test_a_folder_outside_the_scratch_is_refused(self, tmp_path):
        with pytest.raises(ValueError, match="outside the scratch"):
            IsolatedAnki.refuse_real_base(tmp_path / "elsewhere", tmp_path / "scratch")

    def test_a_folder_inside_the_scratch_is_fine(self, tmp_path):
        IsolatedAnki.refuse_real_base(tmp_path / "anki-base", tmp_path)


class TestPrepare:
    def test_omnia_and_the_driver_go_into_the_scratch_base(self, anki, tmp_path):
        anki.prepare()
        addons = anki.base / "addons21"

        assert _Installer.targets == [addons / "omnia"]
        stub = (addons / "omnia_guide_shots" / "__init__.py").read_text(
            encoding="utf-8"
        )
        assert f"os.environ.get({JOB_ENV!r})" in stub
        assert repr(str(tmp_path)) in stub
        assert (anki.base / MARKER).is_file()

    def test_the_offscreen_screen_is_large_at_the_platforms_density(
        self, anki, tmp_path
    ):
        anki.prepare()
        screen = json.loads(
            (tmp_path / "scratch" / "screen.json").read_text(encoding="utf-8")
        )

        (only,) = screen["screens"]
        assert (only["width"], only["height"]) == (1920, 1200)
        assert (only["logicalDpi"], only["dpr"]) == (96, 1)

    def test_the_driver_stub_is_valid_python(self, anki):
        anki.prepare()
        source = (
            anki.base / "addons21" / "omnia_guide_shots" / "__init__.py"
        ).read_text(encoding="utf-8")

        compile(source, "omnia_guide_shots/__init__.py", "exec")


class TestTheChildEnvironment:
    def test_it_runs_offscreen_without_a_gpu_in_us_english(self, anki, tmp_path):
        env = anki.environment(tmp_path / "job.json")

        assert env["QT_QPA_PLATFORM"] == "offscreen:configfile=screen.json"
        assert "--disable-gpu" in env["QTWEBENGINE_CHROMIUM_FLAGS"]
        assert "--lang=en-US" in env["QTWEBENGINE_CHROMIUM_FLAGS"]
        assert env["LC_ALL"] == "en_US.UTF-8"
        assert env[JOB_ENV] == str(tmp_path / "job.json")
        assert "QTWEBENGINE_REMOTE_DEBUGGING" not in env

    def test_a_real_base_in_the_environment_is_dropped(
        self, anki, tmp_path, monkeypatch
    ):
        monkeypatch.setenv("ANKI_BASE", "/somewhere/real")

        assert "ANKI_BASE" not in anki.environment(tmp_path / "job.json")

    def test_devtools_only_when_asked(self, tmp_path):
        env = IsolatedAnki(tmp_path, Path("p"), cdp_port=9333).environment(tmp_path)

        assert env["QTWEBENGINE_REMOTE_DEBUGGING"] == "9333"
        assert "--remote-allow-origins=*" in env["QTWEBENGINE_CHROMIUM_FLAGS"]


class TestAnkisInterpreter:
    def test_the_override_wins(self, monkeypatch):
        monkeypatch.setenv("OMNIA_ANKI_PYTHON", "/opt/anki/python")

        assert IsolatedAnki.default_python() == Path("/opt/anki/python")

    @pytest.mark.parametrize(
        ("platform", "tail"),
        [
            ("darwin", ("AnkiProgramFiles", ".venv", "bin", "python")),
            ("linux", ("AnkiProgramFiles", ".venv", "bin", "python")),
            ("win32", ("AnkiProgramFiles", ".venv", "Scripts", "python.exe")),
        ],
    )
    def test_the_launcher_builds_place(self, monkeypatch, platform, tail):
        monkeypatch.delenv("OMNIA_ANKI_PYTHON", raising=False)
        monkeypatch.setattr(isolated_anki.sys, "platform", platform)

        assert IsolatedAnki.default_python().parts[-len(tail) :] == tail

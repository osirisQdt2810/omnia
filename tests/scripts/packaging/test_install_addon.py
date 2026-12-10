"""Tests for ``scripts/packaging/install_addon.py``: the assembly a re-run clears and rebuilds.

Most of the installer places files into a real Anki install, which is not something the suite
should be performing. What is pinned: clearing a prior assembly drops the LINKS and keeps what
the user owns, and the data dirs land where the add-on's own lookups read them. Where it
installs and how one item is linked are pinned beside :class:`AnkiFolders` and
:class:`FolderLinks`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from scripts.packaging.folder_links import FolderLinks
from scripts.packaging.install_addon import AddonInstaller
from tests.conftest import REPO_ROOT


@pytest.fixture
def real_symlinks(tmp_path):
    """Skip where the OS will not make a symlink (Windows without Developer Mode).

    ``test_folder_links`` pins the branch everywhere, monkeypatched; these tests prove the real call
    against the real filesystem, on the platforms that can.
    """
    probe = tmp_path / "_probe_target"
    probe.mkdir()
    try:
        (tmp_path / "_probe_link").symlink_to(probe, target_is_directory=True)
    except OSError:
        pytest.skip(
            "this machine cannot create symlinks (Windows without Developer Mode)"
        )
    return True


@pytest.mark.usefixtures("real_symlinks")
class TestClearingAPriorSymlinkAssembly:
    """The re-run path against real symlinks: clearing must drop the LINK and leave the repo's
    own files where they are."""

    def test_a_symlinked_item_is_removed_and_its_target_survives(self, tmp_path):
        source = tmp_path / "repo" / "core"
        source.mkdir(parents=True)
        (source / "registry.py").write_text("KEEP ME\n", encoding="utf-8")
        target = tmp_path / "addon"
        target.mkdir()
        (target / "core").symlink_to(source, target_is_directory=True)

        AddonInstaller().clear_prior_assembly(target)

        assert not (target / "core").exists()
        assert (source / "registry.py").read_text(encoding="utf-8") == "KEEP ME\n"

    def test_a_symlinked_FILE_is_removed_and_its_target_survives(self, tmp_path):
        source = tmp_path / "repo" / "envs.py"
        source.parent.mkdir(parents=True)
        source.write_text("KNOB = 1\n", encoding="utf-8")
        target = tmp_path / "addon"
        target.mkdir()
        (target / "envs.py").symlink_to(source)

        AddonInstaller().clear_prior_assembly(target)

        assert not (target / "envs.py").exists()
        assert source.read_text(encoding="utf-8") == "KNOB = 1\n"

    def test_a_whole_folder_symlink_is_unlinked(self, tmp_path):
        """The old ``install_dev`` layout: the add-on folder ITSELF was one symlink. Same
        helper, same trap, and this is the upgrade path onto the per-item assembly."""
        source = tmp_path / "repo" / "omnia"
        source.mkdir(parents=True)
        (source / "__init__.py").write_text("x = 1\n", encoding="utf-8")
        target = tmp_path / "addons21" / "omnia"
        target.parent.mkdir(parents=True)
        target.symlink_to(source, target_is_directory=True)

        AddonInstaller().clear_prior_assembly(target)

        assert not target.exists()
        assert (source / "__init__.py").read_text(encoding="utf-8") == "x = 1\n"


class TestClearingKeepsWhatTheUserOwns:
    def test_the_runtime_dirs_are_left_alone(self, tmp_path):
        """``user_files`` holds the user's config, secrets and downloaded voices; a re-run
        clears only the source/sibling links."""
        target = tmp_path / "addon"
        (target / "user_files" / "config").mkdir(parents=True)
        (target / "user_files" / "config" / "providers.toml").write_text(
            "[llm]\n", encoding="utf-8"
        )

        AddonInstaller().clear_prior_assembly(target)

        assert (target / "user_files" / "config" / "providers.toml").read_text(
            encoding="utf-8"
        ) == "[llm]\n"

    def test_a_prior_copy_install_is_replaced(self, tmp_path):
        """A ``--copy`` run leaves REAL directories where links normally go; those must be
        cleared, or the next run's symlink hits FileExistsError."""
        target = tmp_path / "addon"
        (target / "core").mkdir(parents=True)
        (target / "core" / "registry.py").write_text("stale\n", encoding="utf-8")

        AddonInstaller().clear_prior_assembly(target)

        assert not (target / "core").exists()


@pytest.mark.skipif(
    not sys.platform.startswith("win"), reason="junctions exist only on Windows"
)
class TestAJunctionCountsAsALink:
    def test_is_link_recognises_one(self, tmp_path):
        source = tmp_path / "source"
        source.mkdir()
        link = tmp_path / "link"
        FolderLinks.create_junction(source, link)

        assert FolderLinks.is_link(link) is True
        assert FolderLinks.is_link(source) is False

    def test_clearing_a_prior_assembly_does_not_delete_through_it(self, tmp_path):
        """``_clear_prior_assembly`` must remove the LINK and leave the target alone. Read as
        a plain directory instead, a junction goes to ``shutil.rmtree``, which refuses it and
        aborts the whole re-run."""
        source = tmp_path / "repo" / "core"
        source.mkdir(parents=True)
        (source / "registry.py").write_text("KEEP ME\n", encoding="utf-8")
        target = tmp_path / "addon"
        target.mkdir()
        FolderLinks.create_junction(source, target / "core")

        AddonInstaller().clear_prior_assembly(target)

        assert not (target / "core").exists()
        assert (source / "registry.py").read_text(encoding="utf-8") == "KEEP ME\n"


@pytest.fixture
def assembled(tmp_path, monkeypatch, real_symlinks, capsys) -> Path:
    """A dev install assembled in ``tmp_path``, which :func:`omnia.addon_dir` now answers.

    The production lookups then run against it exactly as they do in Anki's ``addons21``.
    """
    import omnia

    installer = AddonInstaller()
    installer.data_dirs["models"] = (
        tmp_path / "repo-models"
    )  # never the real repo's models/
    target = installer.install(target=tmp_path / "addons21" / "omnia")
    monkeypatch.setattr(omnia, "_ADDON_DIR", target)
    return target


class TestTheSamplesShipBesideThePackage:
    """The Sample Library reads ``samples/`` as a sibling of the package items, in the add-on
    folder. An install that left it out — or put it anywhere else — would open the library to
    an empty list with nothing to say why."""

    def test_samples_is_assembled_as_a_sibling_data_dir(self):
        assert (
            AddonInstaller().sibling_links["samples"] == REPO_ROOT / "docs" / "samples"
        )

    def test_the_library_finds_it_where_the_install_puts_it(self, assembled):
        from omnia.plugins.samples.sample_library.catalog import SampleCatalog

        samples = SampleCatalog.default_root()

        assert samples == assembled / "samples"
        assert (samples / "ankivocabulary" / "sample.md").is_file()


class TestTheGuidesShipBesideThePackage:
    """The guides are read from ``guidance/``, a sibling of the package items in the add-on
    folder. Left out, every settings card would quietly lose its Details button."""

    def test_guidance_is_assembled_from_docs_guidance(self):
        assert (
            AddonInstaller().sibling_links["guidance"]
            == REPO_ROOT / "docs" / "guidance"
        )

    def test_the_catalog_finds_it_where_the_install_puts_it(self, assembled):
        from omnia.core.language.guides import GuideCatalog

        guidance = GuideCatalog.default_root()

        assert guidance == assembled / "guidance"
        assert (guidance / "README.md").is_file()
        assert (guidance / "answer-grading" / "README.md").is_file()


@pytest.mark.usefixtures("real_symlinks")
class TestTheWeightsLiveInTheRepo:
    """A dev install's ``user_files/models`` (omnia-infer's ``--models-dir``) links to the
    repo's git-ignored ``models/``: the checkpoints a dev machine downloads sit in the repo.
    """

    @staticmethod
    def _installer(tmp_path) -> AddonInstaller:
        installer = AddonInstaller()
        installer.data_dirs = {
            "models": tmp_path / "repo" / "models",
            "assistant": tmp_path / "repo" / "assistant",
        }
        return installer

    @staticmethod
    def _addon(tmp_path) -> Path:
        target = tmp_path / "addons21" / "omnia"
        (target / "user_files").mkdir(parents=True)
        return target

    def test_it_links_to_the_repos_models_made_if_missing(self, tmp_path):
        installer, target = self._installer(tmp_path), self._addon(tmp_path)

        installer.link_data(target, "models")

        link = target / "user_files" / "models"
        assert FolderLinks.is_link(link)
        assert link.resolve() == installer.data_dirs["models"].resolve()
        assert installer.data_dirs["models"].is_dir()

    def test_a_rerun_links_it_again(self, tmp_path):
        installer, target = self._installer(tmp_path), self._addon(tmp_path)
        installer.link_data(target, "models")
        (installer.data_dirs["models"] / "stt").mkdir()

        installer.link_data(target, "models")

        assert (target / "user_files" / "models" / "stt").is_dir()

    def test_a_real_folder_moves_its_weights_into_the_repo_first(self, tmp_path):
        installer, target = self._installer(tmp_path), self._addon(tmp_path)
        real = target / "user_files" / "models"
        (real / "stt" / "whisper-base").mkdir(parents=True)
        (real / "stt" / "whisper-base" / "model.bin").write_bytes(b"weights")

        installer.link_data(target, "models")

        moved = installer.data_dirs["models"] / "stt" / "whisper-base" / "model.bin"
        assert moved.read_bytes() == b"weights"
        assert FolderLinks.is_link(real)

    def test_what_the_repo_already_has_is_kept_aside_never_deleted(self, tmp_path):
        installer, target = self._installer(tmp_path), self._addon(tmp_path)
        (installer.data_dirs["models"] / "piper").mkdir(parents=True)
        real = target / "user_files" / "models"
        (real / "piper").mkdir(parents=True)
        (real / "piper" / "voice.onnx").write_bytes(b"mine")
        (real / "tts").mkdir()

        installer.link_data(target, "models")

        kept = target / "user_files" / "models.kept" / "piper" / "voice.onnx"
        assert kept.read_bytes() == b"mine"
        assert (installer.data_dirs["models"] / "tts").is_dir()
        assert FolderLinks.is_link(real)

    def test_the_assistants_conversations_link_to_the_repo_too(self, tmp_path):
        installer, target = self._installer(tmp_path), self._addon(tmp_path)
        real = target / "user_files" / "assistant" / "conversations"
        real.mkdir(parents=True)
        (real / "one.json").write_text("{}")

        installer.link_data(target, "assistant")

        link = target / "user_files" / "assistant"
        assert FolderLinks.is_link(link)
        moved = installer.data_dirs["assistant"] / "conversations" / "one.json"
        assert moved.read_text() == "{}"

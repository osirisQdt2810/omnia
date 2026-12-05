"""Moving omnia-llm 0.3's install to omnia-infer, on real folders in a temporary directory.

The manager, the installer and the command line are fakes (no venv, no process); the folders
are real, so what moves, what comes back after a failure, and what is deleted are what a
learner's ``native_envs`` would see.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.omnia_infer.report import ServerCapabilities
from omnia.core.runtime.omnia_infer.tools import legacy_migration
from omnia.core.runtime.omnia_infer.tools.cli import InitReport, InstallCancelledError
from omnia.core.runtime.omnia_infer.tools.legacy_migration import (
    LegacyOmniaLlmMigration,
)

_MODEL_FILE = Path(".model-cache") / "gguf" / "Qwen3-1.7B-Q4_K_M.gguf"
_BUILD_FILE = Path("bin") / "llama.cpp" / "b12977-cpu" / "llama-server"
_TOKENS = Path("state") / "tokens.json"


class _Manager:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.installed = False
        self.uninstalls = 0

    def venv_dir(self, spec) -> Path:
        return self.root / spec.name

    def home_dir(self, spec) -> Path:
        return self.venv_dir(spec) / "home"

    def is_installed(self, spec) -> bool:
        return self.installed

    def uninstall(self, spec) -> list:
        self.uninstalls += 1
        shutil.rmtree(self.venv_dir(spec), ignore_errors=True)
        self.installed = False
        return []


class _Installer:
    def __init__(self, manager: _Manager) -> None:
        self.manager = manager
        self.tokens: list[str] = []
        self.fail_token = False

    def setup(self, feedback, cancelled) -> None:
        if cancelled():
            raise InstallCancelledError()
        self.manager.installed = True
        (self.manager.root / "omnia_infer").mkdir(parents=True, exist_ok=True)

    def replace_token(self, token: str) -> None:
        store = self.manager.root / "omnia_infer" / "home" / _TOKENS
        if store.is_file():  # revoke, as the real one does, before the adopt
            store.write_text("revoked", encoding="utf-8")
        if self.fail_token:
            raise ProviderError("token adopt: refused")
        self.tokens.append(token)


class _Cli:
    def __init__(self, manager: _Manager) -> None:
        self.manager = manager
        self.inits: list[tuple] = []
        self.fail_init = False

    def capabilities(self) -> ServerCapabilities:
        home = self.manager.root / "omnia_infer" / "home"
        present = ["qwen3-1.7b-q4_k_m"] if (home / _MODEL_FILE).is_file() else []
        return ServerCapabilities.parse({"models_present": present})

    def init(self, *, port, mode=None, text=None, cancelled=None) -> InitReport:
        self.inits.append((mode, text, port))
        if self.fail_init:
            raise ProviderError("omnia-infer could not set up its home: bad")
        return InitReport(mode or "cpu", "cpu", port, text or "")


class _Remover:
    def __init__(self) -> None:
        self.left: list[Path] = []

    def remove(self, folder: Path) -> list[Path]:
        if not self.left:
            shutil.rmtree(folder)
        return list(self.left)


class _World:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.manager = _Manager(root)
        self.installer = _Installer(self.manager)
        self.cli = _Cli(self.manager)
        self.remover = _Remover()
        self.migration = LegacyOmniaLlmMigration(
            self.manager,  # type: ignore[arg-type]
            self.installer,  # type: ignore[arg-type]
            self.cli,  # type: ignore[arg-type]
            remover=self.remover,  # type: ignore[arg-type]
        )

    @property
    def old_home(self) -> Path:
        return self.root / "omnia_llm" / "home"

    @property
    def new_home(self) -> Path:
        return self.root / "omnia_infer" / "home"

    def legacy(self, *, model: bool = True) -> None:
        """An omnia-llm 0.3 venv: a build, a token store, the model when it got that far."""
        files = [_BUILD_FILE, _TOKENS, Path("config.toml")]
        if model:
            files.append(_MODEL_FILE)
        for name in files:
            path = self.old_home / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name.name, encoding="utf-8")
        (self.root / "omnia_llm" / ".omnia-installed").write_text(
            "ok", encoding="utf-8"
        )

    def run(self, *, model: str = "qwen3-1.7b-q4_k_m", cancelled=lambda: False):
        return self.migration.run(
            token="k" * 43,
            port=50331,
            mode="cpu",
            model=model,
            feedback=lambda _p: None,
            cancelled=cancelled,
        )


@pytest.fixture
def world(tmp_path) -> _World:
    return _World(tmp_path)


class TestNeeded:
    def test_an_old_venv_and_no_new_one(self, world):
        world.legacy()

        assert world.migration.needed()

    def test_not_once_the_new_one_is_installed(self, world):
        world.legacy()
        world.manager.installed = True

        assert not world.migration.needed()

    def test_not_without_an_old_venv(self, world):
        assert not world.migration.needed()


class TestTheMove:
    def test_data_moves_init_keeps_mode_and_model_and_the_key_is_adopted(self, world):
        world.legacy()

        report, left = world.run()

        for name in (_MODEL_FILE, _BUILD_FILE, _TOKENS):
            assert (world.new_home / name).is_file()
        assert world.cli.inits == [("cpu", "qwen3-1.7b-q4_k_m", 50331)]
        assert world.installer.tokens == ["k" * 43]
        assert (report.text, left) == ("qwen3-1.7b-q4_k_m", [])

    def test_the_old_venv_is_removed_and_its_config_not_carried(self, world):
        world.legacy()

        world.run()

        assert not (world.root / "omnia_llm").exists()
        assert not (world.new_home / "config.toml").exists()

    def test_a_half_finished_install_moves_what_it_has_and_starts_with_no_model(
        self, world
    ):
        # omnia-llm 0.3.1 failed at the model download: a build, no model.
        world.legacy(model=False)

        world.run()

        assert (world.new_home / _BUILD_FILE).is_file()
        assert world.cli.inits == [("cpu", "", 50331)]

    def test_no_model_remembered_starts_with_no_model(self, world):
        world.legacy()

        world.run(model="")

        assert world.cli.inits == [("cpu", "", 50331)]

    def test_a_native_envs_spanning_drives_is_moved_by_copy(self, world, monkeypatch):
        import errno

        def across(source, target):
            raise OSError(errno.EXDEV, "Invalid cross-device link")

        monkeypatch.setattr(legacy_migration.os, "replace", across)
        world.legacy()

        world.run()

        assert (world.new_home / _MODEL_FILE).is_file()
        assert (world.new_home / _TOKENS).is_file()

    def test_files_still_held_are_reported(self, world):
        world.legacy()
        world.remover.left = [world.root / "omnia_llm" / "bin" / "python"]

        _, left = world.run()

        assert left == world.remover.left

    def test_it_merges_into_data_already_there(self, world):
        world.legacy()
        kept = world.new_home / "state" / "logs" / "gateway.log"
        kept.parent.mkdir(parents=True)
        kept.write_text("new", encoding="utf-8")

        world.run()

        assert kept.read_text(encoding="utf-8") == "new"
        assert (world.new_home / _TOKENS).is_file()


class TestFailures:
    @pytest.mark.parametrize("step", ["init", "token"])
    def test_a_failure_puts_the_data_back_and_removes_the_new_venv(self, world, step):
        world.legacy()
        world.cli.fail_init = step == "init"
        world.installer.fail_token = step == "token"

        with pytest.raises(ProviderError):
            world.run()

        for name in (_MODEL_FILE, _BUILD_FILE, _TOKENS, Path("config.toml")):
            assert (world.old_home / name).is_file()
        assert world.manager.uninstalls == 1
        assert not (world.root / "omnia_infer").exists()
        assert world.migration.needed()  # the next Install tries again

    def test_a_cancel_stays_a_cancel_when_removing_the_venv_fails(self, world):
        world.legacy()
        presses = iter([False, True, True])

        def broken(spec) -> list:
            raise OSError("held")

        world.manager.uninstall = broken  # type: ignore[method-assign]

        with pytest.raises(InstallCancelledError):
            world.run(cancelled=lambda: next(presses, True))

        assert (world.old_home / _MODEL_FILE).is_file()

    def test_a_failed_adopt_puts_the_key_back_as_it_was(self, world):
        # The revoke went through, the adopt did not: omnia-llm's key must still be there.
        world.legacy()
        world.installer.fail_token = True

        with pytest.raises(ProviderError):
            world.run()

        assert (world.old_home / _TOKENS).read_text(encoding="utf-8") == "tokens.json"

    def test_a_cancel_after_the_key_step_puts_the_key_back(self, world):
        world.legacy()
        presses = iter(
            [False, False, True]
        )  # setup and init pass; pressed after the key

        with pytest.raises(InstallCancelledError):
            world.run(cancelled=lambda: next(presses, True))

        assert len(world.installer.tokens) == 1  # the key step did run
        assert (world.old_home / _TOKENS).read_text(encoding="utf-8") == "tokens.json"

    def test_a_merge_that_stops_half_way_is_put_back_before_the_venv_goes(
        self, world, monkeypatch
    ):
        # A retry after a failed first attempt: the new home has state/ already, so state/
        # is merged file by file, and a file still held (Windows) stops it half-way.
        world.legacy()
        (world.old_home / "state" / "logs").mkdir()
        (world.old_home / "state" / "logs" / "gateway.log").write_text("held")
        (world.new_home / "state" / "logs").mkdir(parents=True)
        real_replace = os.replace
        state_moves: list[str] = []

        def held(source, target):
            # Inside state/, the first file moves and the second is still held.
            if "state" in Path(source).relative_to(world.root).parts:
                state_moves.append(str(source))
                if len(state_moves) == 2:
                    raise PermissionError("in use")
            real_replace(source, target)

        monkeypatch.setattr(legacy_migration.os, "replace", held)

        with pytest.raises(ProviderError, match="“state” folder"):
            world.run()

        assert (world.old_home / _TOKENS).is_file()  # moved, then put back
        assert (world.old_home / "state" / "logs" / "gateway.log").is_file()
        assert (world.old_home / _MODEL_FILE).is_file()

    def test_a_folder_that_cannot_be_put_back_stays_in_a_venv_read_as_not_installed(
        self, world, monkeypatch
    ):
        world.legacy()
        world.cli.fail_init = True
        real = legacy_migration._merge_move
        backs: list[str] = []

        def back(source, target):
            # Putting state/ back hits a file an antivirus still holds.
            if (
                Path(source).parent.parent.name == "omnia_infer"
                and source.name == "state"
            ):
                backs.append(source.name)
                raise PermissionError("held")
            real(source, target)

        monkeypatch.setattr(legacy_migration, "_merge_move", back)

        with pytest.raises(ProviderError, match="could not set up its home"):
            world.run()  # the original failure, not the PermissionError

        assert backs == ["state"]
        assert (world.new_home / _TOKENS).is_file()  # kept, never deleted
        assert (world.old_home / _MODEL_FILE).is_file()  # the others went back
        assert world.manager.uninstalls == 0  # no venv --clear over the kept home
        assert world.manager.installed  # the venv stays as it is …
        assert world.migration.needed()  # … and the next Install finishes the move

    def test_before_an_uninstall_the_kept_folders_go_back(self, world, monkeypatch):
        self.test_a_folder_that_cannot_be_put_back_stays_in_a_venv_read_as_not_installed(
            world, monkeypatch
        )
        monkeypatch.undo()  # the file is no longer held

        assert world.migration.put_back_unfinished()
        assert (world.old_home / _TOKENS).read_text(encoding="utf-8") == "tokens.json"
        assert not (world.new_home / "state").exists()

    def test_a_folder_still_held_refuses_the_uninstall(self, world, monkeypatch):
        self.test_a_folder_that_cannot_be_put_back_stays_in_a_venv_read_as_not_installed(
            world, monkeypatch
        )

        assert not world.migration.put_back_unfinished()
        assert (world.new_home / _TOKENS).is_file()

    def test_no_move_under_way_needs_nothing_put_back(self, world):
        world.legacy()
        world.run()

        assert world.migration.put_back_unfinished()

    def test_a_second_failure_never_deletes_what_the_first_one_kept(
        self, world, monkeypatch
    ):
        world.legacy()
        world.cli.fail_init = True
        real = legacy_migration._merge_move

        def held(source, target):
            # The first rollback cannot put the model cache back (an engine holds it).
            if Path(source).name == ".model-cache" and "omnia_infer" in str(source):
                raise PermissionError("held")
            real(source, target)

        monkeypatch.setattr(legacy_migration, "_merge_move", held)
        with pytest.raises(ProviderError):
            world.run()
        monkeypatch.setattr(legacy_migration, "_merge_move", real)

        with pytest.raises(ProviderError):
            world.run()  # init fails again, for the same reason

        assert (world.new_home / _MODEL_FILE).is_file()  # still there
        assert world.manager.uninstalls == 0
        assert world.migration.needed()

    def test_a_move_killed_half_way_is_finished_by_the_next_run(self, world):
        # Anki was killed after the venv was built and state/ moved: the breadcrumb stays.
        world.legacy()
        world.installer.setup(lambda _p: None, lambda: False)
        world.new_home.mkdir(parents=True, exist_ok=True)
        (world.new_home / ".moving-from-omnia-llm").write_text("x")
        (world.new_home / "state").mkdir()
        (world.old_home / _TOKENS).rename(world.new_home / _TOKENS)

        assert world.manager.installed and world.migration.needed()
        world.run()

        assert (world.new_home / _TOKENS).is_file()
        assert (world.new_home / _MODEL_FILE).is_file()
        assert not (world.new_home / ".moving-from-omnia-llm").exists()
        assert not world.migration.needed()

    def test_a_cancel_after_the_data_moved_puts_it_back(self, world):
        world.legacy()
        presses = iter([False, True, True])  # setup passes; pressed during init

        with pytest.raises(InstallCancelledError):
            world.run(cancelled=lambda: next(presses, True))

        assert (world.old_home / _MODEL_FILE).is_file()
        assert world.installer.tokens == []
        assert world.manager.uninstalls == 1

    def test_a_cancel_before_anything_moved_leaves_everything(self, world):
        world.legacy()

        with pytest.raises(InstallCancelledError):
            world.run(cancelled=lambda: True)

        assert (world.old_home / _MODEL_FILE).is_file()
        assert world.cli.inits == []

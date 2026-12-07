"""Display Interval became a setting (ADR-041); what it shows starts from its old switch.

``show_interval`` took the card's on/off switch's place. Until it is saved, it reads the old
``[plugins.display_interval] enabled`` flag — so whoever had the label keeps it and whoever
never turned it on does not get it — and nothing ever writes that flag (ADR-010, ADR-035).
"""

from __future__ import annotations

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.components.sections import SectionSetting
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.display_interval.config import (
    DisplayIntervalSettings,
)


def _switch(config_dir, enabled: bool) -> None:
    """Store the old card switch, as an earlier build wrote it."""
    with (config_dir / "omnia.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            f"\n[plugins.display_interval]\nenabled = {str(enabled).lower()}\n"
        )


def _shown(config_dir) -> bool:
    repo = ConfigRepository(ConfigLoader(config_dir))
    return repo.feature_settings("display_interval").show_interval


class TestItIsASetting:
    def test_it_is_a_tab_of_the_grading_window_not_a_card(self):
        assert issubclass(DisplayIntervalSetting, SectionSetting)
        assert not DisplayIntervalSetting.switchable
        assert DisplayIntervalSetting.group == "Grading"
        assert DisplayIntervalSetting.switch_setting == "show_interval"

    def test_its_switch_is_off_unless_something_says_otherwise(self):
        assert DisplayIntervalSettings().show_interval is False


class TestTheSwitchItUsedToHave:
    def test_switched_on_before_means_the_label_stays(self, config_dir):
        _switch(config_dir, True)

        assert _shown(config_dir) is True

    def test_switched_off_before_means_it_stays_hidden(self, config_dir):
        _switch(config_dir, False)

        assert _shown(config_dir) is False

    def test_never_touched_means_hidden_as_the_card_was(self, tmp_path):
        bare = tmp_path / "bare"
        bare.mkdir()

        assert _shown(bare) is False

    def test_a_saved_setting_wins_and_the_old_flag_is_never_rewritten(self, config_dir):
        _switch(config_dir, True)
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.update_section("display_interval", {"show_interval": False})

        assert _shown(config_dir) is False
        stored = tomllib.loads((config_dir / "omnia.toml").read_text(encoding="utf-8"))
        assert stored["plugins"]["display_interval"] == {"enabled": True}

    def test_a_section_with_the_new_key_still_reads_on_an_older_model(self):
        # An older build's model knows no `show_interval`; PersistedModel keeps it (ADR-010).
        older = DisplayIntervalSettings.__base__.parse_obj(
            {"show_interval": True, "text_color": "#123456"}
        )

        assert older.dict()["show_interval"] is True


class TestItRunsWhateverTheOldSwitchSays:
    """Always on: the manager starts it either way, and its setting decides what it hooks."""

    @staticmethod
    def _manager(config_dir, tmp_path, monkeypatch):
        from omnia.core import registry
        from omnia.core.manager import PluginManager
        from omnia.core.plugin import AddonPaths

        monkeypatch.setattr(
            registry, "COMPONENT_REGISTRY", {"display_interval": DisplayIntervalSetting}
        )
        manager = PluginManager(
            ConfigRepository(ConfigLoader(config_dir)),
            AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf"),
        )
        manager.setup()
        return manager

    def test_switched_on_before_it_draws_until_its_setting_hides_it(
        self, config_dir, tmp_path, monkeypatch, gui_hooks
    ):
        _switch(config_dir, True)
        manager = self._manager(config_dir, tmp_path, monkeypatch)
        answers = gui_hooks.reviewer_did_show_answer
        try:
            assert manager.is_active("display_interval")
            drawing = answers.count()
            manager.config.update_section("display_interval", {"show_interval": False})
            manager.reload("display_interval")
            assert answers.count() == drawing - 1
        finally:
            manager.teardown()

    def test_switched_off_before_it_runs_and_draws_once_its_setting_says_so(
        self, config_dir, tmp_path, monkeypatch, gui_hooks
    ):
        _switch(config_dir, False)
        manager = self._manager(config_dir, tmp_path, monkeypatch)
        answers = gui_hooks.reviewer_did_show_answer
        try:
            assert manager.is_active("display_interval")
            hidden = answers.count()
            # Turning it on from its tab is a save and a reload: it draws from then on.
            manager.config.update_section("display_interval", {"show_interval": True})
            manager.reload("display_interval")
            assert answers.count() == hidden + 1
        finally:
            manager.teardown()

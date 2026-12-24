"""Tests for the plugin lifecycle manager."""

from __future__ import annotations

import pytest

from omnia.core import registry
from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.components.sections import SectionFacility, SectionSetting
from omnia.core.intelligence.providers.presets import AIChoice, AINeed
from omnia.core.manager import PluginManager, grouped_plugins
from omnia.core.plugin import AddonPaths, FeaturePlugin


@pytest.fixture(autouse=True)
def clean_registry():
    snapshot = dict(registry.COMPONENT_REGISTRY)
    registry.COMPONENT_REGISTRY.clear()
    yield
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY.update(snapshot)


@pytest.fixture
def make_manager(tmp_path, config_dir):
    """Factory: build a PluginManager over a fresh repository (isolated tmp config dir)."""

    def _make():
        repo = ConfigRepository(ConfigLoader(config_dir))
        paths = AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf")
        return PluginManager(repo, paths), repo

    return _make


class TestPluginManager:
    def test_setup_activates_enabled_plugins_only(self, make_manager):
        events = []

        @registry.register("on_plugin")
        class On(FeaturePlugin):
            def on_enable(self, ctx):
                events.append(("enable", "on_plugin"))
                ctx.ease.add_transformer(self.id, lambda c, e, **_: 2)

            def on_disable(self, ctx):
                ctx.ease.remove_transformer(self.id)

        @registry.register("off_plugin")
        class Off(FeaturePlugin):
            def on_enable(self, ctx):
                events.append(("enable", "off_plugin"))

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.set_enabled("on_plugin", True)
        try:
            mgr.setup()
            assert mgr.is_active("on_plugin") is True
            assert mgr.is_active("off_plugin") is False
            assert ("enable", "on_plugin") in events
            assert ("enable", "off_plugin") not in events
        finally:
            mgr.teardown()

    def test_what_one_component_opens_to_read_every_other_is_told(self, make_manager):
        seen = []

        class _Reader(FeaturePlugin):
            def on_enable(self, ctx):
                seen.append(ctx.reading)

            def on_disable(self, ctx):
                pass

        for name in ("one", "two"):
            registry.register(name)(type(name, (_Reader,), {}))
        mgr, repo = make_manager()
        repo.set_enabled("one", True)
        repo.set_enabled("two", True)
        try:
            mgr.setup()
            assert len(seen) == 2 and seen[0] is seen[1]
        finally:
            mgr.teardown()

    def test_each_plugin_gets_its_own_view_of_the_one_hub(self, make_manager):
        # Its unpinned AI calls follow ITS choice under Settings → Per feature (ADR-034).
        seen = {}

        @registry.register("ai_user")
        class AiUser(FeaturePlugin):
            ai_needs = (AINeed("text", "Writes."),)

            def on_enable(self, ctx):
                seen[self.id] = ctx

            def on_disable(self, ctx):
                pass

        @registry.register("other")
        class Other(AiUser):
            pass

        mgr, repo = make_manager()
        repo.set_enabled("ai_user", True)
        repo.set_enabled("other", True)
        repo.set_ai_choice("ai_user", "text", AIChoice("gemini", "flash"))
        try:
            mgr.setup()
            mine, theirs = seen["ai_user"].providers, seen["other"].providers
            assert mine.preset_choice("text") == AIChoice("gemini", "flash")
            assert theirs.preset_choice("text") == AIChoice()
        finally:
            mgr.teardown()

    def test_runtime_toggle_enable_disable(self, make_manager):
        @registry.register("toggle")
        class Toggle(FeaturePlugin):
            def on_enable(self, ctx):
                ctx.ease.add_transformer(self.id, lambda c, e, **_: 2)

            def on_disable(self, ctx):
                ctx.ease.remove_transformer(self.id)

        mgr, repo = make_manager()
        try:
            mgr.setup()
            assert mgr.is_active("toggle") is False
            assert mgr.set_enabled("toggle", True) is True
            assert mgr.is_active("toggle") is True
            assert repo.is_enabled("toggle") is True
            assert mgr.set_enabled("toggle", False) is False
            assert mgr.is_active("toggle") is False
            assert repo.is_enabled("toggle") is False
        finally:
            mgr.teardown()

    def test_every_plugin_shares_the_one_bottom_bar_installed_with_the_seams(
        self, make_manager, gui_hooks
    ):
        seen = {}

        @registry.register("bar_user")
        class BarUser(FeaturePlugin):
            def on_enable(self, ctx):
                seen[self.id] = ctx.bar

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.set_enabled("bar_user", True)
        mgr.setup()
        try:
            assert seen["bar_user"] is mgr._bar
            assert mgr._bar._web is mgr._web  # its messages ride the one pycmd router
            # web + bar + voice input + answer events + the ease pipeline's penalties
            assert gui_hooks.reviewer_did_show_question.count() == 5
        finally:
            mgr.teardown()
        assert gui_hooks.reviewer_did_show_question.count() == 0

    def test_every_plugin_shares_the_one_voice_input(self, make_manager):
        seen = {}

        @registry.register("voice_user")
        class VoiceUser(FeaturePlugin):
            def on_enable(self, ctx):
                seen[self.id] = ctx.voice

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.set_enabled("voice_user", True)
        mgr.setup()
        try:
            assert seen["voice_user"] is mgr._voice
            assert ("voice_input", "expect") in mgr._web._router._handlers
        finally:
            mgr.teardown()
        assert not mgr._web._router._handlers

    def test_enable_failure_is_isolated(self, make_manager):
        @registry.register("bad")
        class Bad(FeaturePlugin):
            def on_enable(self, ctx):
                raise RuntimeError("boom")

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        try:
            mgr.setup()
            assert mgr.set_enabled("bad", True) is False
            assert mgr.is_active("bad") is False
            assert repo.is_enabled("bad") is True  # intent persisted for next session
        finally:
            mgr.teardown()

    def test_typed_settings_reach_the_plugin(self, make_manager):
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        seen = {}

        @registry.register("auto_flip")  # real config id -> typed settings model
        class Fake(FeaturePlugin):
            # The plugin declares its own settings model; the repository resolves it via the
            # registry to validate the raw [auto_flip] namespace into a typed instance.
            config_model = AutoFlipSettings

            def on_enable(self, ctx):
                seen["delay"] = ctx.settings.delay_question_seconds

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            assert seen["delay"] == 3.0  # from config/features.toml default
        finally:
            mgr.teardown()

    def test_config_change_between_disable_and_enable_is_reflected(self, make_manager):
        # Regression (L1): disabling must evict the cached PluginContext so a config edit made
        # while the plugin is off is picked up on re-enable (not the stale prior snapshot).
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        seen: list[float] = []

        @registry.register("auto_flip")
        class Fake(FeaturePlugin):
            config_model = AutoFlipSettings

            def on_enable(self, ctx):
                seen.append(ctx.settings.delay_question_seconds)

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        try:
            mgr.setup()
            assert mgr.set_enabled("auto_flip", True) is True
            assert seen[-1] == 3.0  # default from the example config
            mgr.set_enabled("auto_flip", False)
            repo.update_section("auto_flip", {"delay_question_seconds": 9.0})
            assert mgr.set_enabled("auto_flip", True) is True
            assert seen[-1] == 9.0  # the edit reached the plugin via a fresh context
        finally:
            mgr.teardown()

    def test_plugin_still_enables_with_a_newer_omnias_config_key(self, make_manager):
        # features.toml syncs (ADR-006/ADR-008), so another device's NEWER Omnia can add a key
        # this version never heard of. feature_settings() runs inside _activate's try-block, so
        # a strict model would turn that key into "feature silently never enables".
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        seen: list[float] = []

        @registry.register("auto_flip")
        class Fake(FeaturePlugin):
            config_model = AutoFlipSettings

            def on_enable(self, ctx):
                seen.append(ctx.settings.delay_question_seconds)

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.update_section(
            "auto_flip", {"delay_question_seconds": 4.0, "from_a_newer_omnia": True}
        )
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            assert mgr.is_active("auto_flip") is True
            assert seen == [
                4.0
            ]  # the settings this version DOES understand still applied
        finally:
            mgr.teardown()

    def test_unknown_plugin_raises(self, make_manager):
        mgr, _ = make_manager()
        mgr.setup()
        try:
            with pytest.raises(KeyError):
                mgr.set_enabled("nope", True)
        finally:
            mgr.teardown()


class TestARenamedComponent:
    """``former_ids``: what is stored under the old id is the component's on start (ADR-094)."""

    def test_it_starts_with_the_settings_and_switch_stored_under_its_old_id(
        self, make_manager
    ):
        seen = {}

        @registry.register("renamed")
        class Renamed(FeaturePlugin):
            former_ids = ("old_name",)

            def on_enable(self, ctx):
                seen["section"] = ctx.config.raw_section(self.id)

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.update_section("old_name", {"threshold": 0.85})
        repo.set_enabled("old_name", True)
        try:
            mgr.setup()
            assert mgr.is_active("renamed") is True
            assert seen["section"] == {"threshold": 0.85}
            assert repo.raw_section("old_name") == {}
            assert repo.stored_enabled("old_name") is None
        finally:
            mgr.teardown()

    def test_a_failed_move_is_logged_and_the_component_still_starts(
        self, make_manager, monkeypatch
    ):
        @registry.register("renamed")
        class Renamed(FeaturePlugin):
            former_ids = ("old_name",)
            enabled_by_default = True

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        repo.update_section("old_name", {"threshold": 0.85})

        def broken(*_args):
            raise OSError("disk full")

        monkeypatch.setattr(repo, "adopt_section", broken)
        try:
            mgr.setup()
            assert mgr.is_active("renamed") is True
            assert repo.raw_section("old_name") == {"threshold": 0.85}
        finally:
            mgr.teardown()


class TestNoteTypeSettingsCompletion:
    """Every stored note type scope is a full copy before any component starts (ADR-098)."""

    def test_completion_runs_before_the_first_enable(self, make_manager):
        from omnia.core.components.config.note_types import OVERRIDES_KEY
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        seen = {}

        @registry.register("auto_flip")
        class Fake(FeaturePlugin):
            config_model = AutoFlipSettings

            def on_enable(self, ctx):
                seen["table"] = ctx.config.raw_section(self.id)[OVERRIDES_KEY]

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        stored = {"42": {"name": "B", "values": {"delay_question_seconds": 9.0}}}
        repo.update_section("auto_flip", {OVERRIDES_KEY: stored})
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            values = seen["table"]["42"]["values"]
            assert values["delay_question_seconds"] == 9.0
            assert values["mode"] == "auto" and "delay_answer_seconds" in values
        finally:
            mgr.teardown()

    def test_a_failing_completion_does_not_stop_the_others(
        self, make_manager, monkeypatch
    ):
        from omnia.core.components.config.note_types import (
            OVERRIDES_KEY,
            OverrideCompletion,
        )
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        @registry.register("auto_flip")
        class Flip(FeaturePlugin):
            config_model = AutoFlipSettings

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        @registry.register("overdue_guard")
        class Guard(FeaturePlugin):
            config_model = OverdueGuardSettings

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        real = OverrideCompletion.complete

        def flaky(self, section):
            if self._model is AutoFlipSettings:
                raise ValueError("boom")
            return real(self, section)

        monkeypatch.setattr(OverrideCompletion, "complete", flaky)
        mgr, repo = make_manager()
        stored = {"42": {"name": "B", "values": {"ratio": 3.0}}}
        repo.update_section("overdue_guard", {OVERRIDES_KEY: stored})
        try:
            mgr.setup()
            values = repo.raw_section("overdue_guard")[OVERRIDES_KEY]["42"]["values"]
            assert values["ratio"] == 3.0 and "min_days" in values
        finally:
            mgr.teardown()


class TestAFormerScopeSwitch:
    """``former_scope_switch``: a retired per-scope bool becomes the scopes' switches."""

    def test_adoption_runs_before_completion(self, make_manager, monkeypatch, caplog):
        from omnia.core.components.config.note_types import (
            OVERRIDES_KEY,
            OverrideCompletion,
            ScopeSwitchAdoption,
        )
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        seen = {}
        calls = []
        adopt, complete = ScopeSwitchAdoption.adopt, OverrideCompletion.complete

        def adopting(self, section):
            calls.append("adopt")
            return adopt(self, section)

        def completing(self, section):
            calls.append("complete")
            return complete(self, section)

        monkeypatch.setattr(ScopeSwitchAdoption, "adopt", adopting)
        monkeypatch.setattr(OverrideCompletion, "complete", completing)

        @registry.register("auto_flip")
        class Fake(FeaturePlugin):
            config_model = AutoFlipSettings
            former_scope_switch = "flip_here"

            def on_enable(self, ctx):
                seen["section"] = ctx.config.raw_section(self.id)

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        stored = {
            "42": {
                "name": "B",
                "values": {"flip_here": False, "delay_question_seconds": 9.0},
                "cards": {"c": {"values": {"flip_here": True}}},
            }
        }
        repo.update_section("auto_flip", {"flip_here": True, OVERRIDES_KEY: stored})
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            entry = seen["section"][OVERRIDES_KEY]["42"]
            assert entry["enabled"] is False
            assert entry["cards"]["c"]["enabled"] is True
            # Completed after the key left: every flagged key, and no retired one.
            assert "flip_here" not in entry["values"]
            assert entry["values"]["delay_question_seconds"] == 9.0
            assert "mode" in entry["values"]
            assert "delay_question_seconds" in entry["cards"]["c"]["values"]
            # Feature-wide true changes nothing: left as stored, no run_unlisted written.
            assert seen["section"]["flip_here"] is True
            assert "run_unlisted" not in seen["section"]
            assert calls == ["adopt", "complete"]
        finally:
            mgr.teardown()

    @staticmethod
    def _register_flip_here(seen):
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        @registry.register("auto_flip")
        class Fake(FeaturePlugin):
            config_model = AutoFlipSettings
            former_scope_switch = "flip_here"

            def on_enable(self, ctx):
                seen["section"] = ctx.config.raw_section(self.id)

            def on_disable(self, ctx):
                pass

    def test_a_feature_wide_false_runs_only_on_the_listed_note_types(
        self, make_manager
    ):
        from omnia.core.components.config.note_types import (
            OVERRIDES_KEY,
            NoteTypeOverrides,
        )

        seen = {}
        self._register_flip_here(seen)
        mgr, repo = make_manager()
        stored = {"42": {"name": "B", "values": {"flip_here": True}}}
        repo.update_section("auto_flip", {"flip_here": False, OVERRIDES_KEY: stored})
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            section = seen["section"]
            assert section["run_unlisted"] is False
            assert "flip_here" not in section
            overrides = NoteTypeOverrides.of_section(section)
            assert overrides.enabled("42") is True
            assert overrides.enabled("7") is False
        finally:
            mgr.teardown()
        # A second start finds nothing to move.
        mgr, repo = make_manager()
        before = repo.raw_section("auto_flip")
        try:
            mgr.setup()
            assert repo.raw_section("auto_flip") == before
        finally:
            mgr.teardown()

    def test_a_stored_run_unlisted_wins_over_a_feature_wide_false(self, make_manager):
        seen = {}
        self._register_flip_here(seen)
        mgr, repo = make_manager()
        repo.update_section("auto_flip", {"flip_here": False, "run_unlisted": True})
        repo.set_enabled("auto_flip", True)
        try:
            mgr.setup()
            assert seen["section"]["run_unlisted"] is True
            assert "flip_here" not in seen["section"]
        finally:
            mgr.teardown()

    def test_a_failing_adoption_is_logged_and_startup_continues(
        self, make_manager, monkeypatch, caplog
    ):
        from omnia.core.components.config.note_types import (
            OVERRIDES_KEY,
            ScopeSwitchAdoption,
        )

        @registry.register("switched")
        class Switched(FeaturePlugin):
            former_scope_switch = "here"
            enabled_by_default = True

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        def broken(self, section):
            raise ValueError("boom")

        monkeypatch.setattr(ScopeSwitchAdoption, "adopt", broken)
        mgr, repo = make_manager()
        stored = {"1": {"name": "A", "values": {"here": False}}}
        repo.update_section("switched", {OVERRIDES_KEY: stored})
        try:
            mgr.setup()
            assert mgr.is_active("switched") is True
            assert repo.raw_section("switched")[OVERRIDES_KEY] == stored
            assert "Could not move switched's here" in caplog.text
        finally:
            mgr.teardown()


class TestASettingNoLongerPerMachine:
    """A key that dropped ``per_machine`` leaves ``machine.toml`` before anything starts."""

    def test_a_stored_note_type_takes_the_value_this_computer_had(
        self, make_manager, config_dir
    ):
        import tomli_w

        from omnia.core.components.config.note_types import OVERRIDES_KEY
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

        @registry.register("voice_answer")
        class Voice(FeaturePlugin):
            config_model = VoiceAnswerSettings

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        stored = {"42": {"name": "B", "values": {"mode": "auto"}}}
        repo.update_section("voice_answer", {OVERRIDES_KEY: stored})
        (config_dir / "machine.toml").write_text(
            tomli_w.dumps(
                {"voice_answer": {"microphone": "USB mic", "noise_handling": "robust"}}
            ),
            encoding="utf-8",
        )
        mgr, repo = make_manager()
        try:
            mgr.setup()
            section = repo.raw_section("voice_answer")
            assert section["noise_handling"] == "robust"
            assert section[OVERRIDES_KEY]["42"]["values"]["noise_handling"] == "robust"
            assert repo.feature_settings("voice_answer").microphone == "USB mic"
        finally:
            mgr.teardown()


class TestARenamedSettingInAStoredScope:
    """A note type stored with a setting that was replaced reads its own new value (ADR-098's
    completion runs over the model's pre-validator, and TOML stores what it writes)."""

    def test_a_note_type_with_bias_off_is_stored_at_hint_strength_off(
        self, make_manager
    ):
        from omnia.core.components.config.note_types import OVERRIDES_KEY
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

        @registry.register("voice_answer")
        class Voice(FeaturePlugin):
            config_model = VoiceAnswerSettings

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        mgr, repo = make_manager()
        stored = {"42": {"name": "Longman", "values": {"bias_recognition": False}}}
        repo.update_section(
            "voice_answer", {"bias_recognition": True, OVERRIDES_KEY: stored}
        )
        mgr, repo = make_manager()
        try:
            mgr.setup()
            values = repo.raw_section("voice_answer")[OVERRIDES_KEY]["42"]["values"]
            assert values["hint_strength"] == "off"
        finally:
            mgr.teardown()


class TestAComponentThatIsNotAChoice:
    """A section facility or setting runs whenever Anki does, and never appears in the grid.

    For something another program depends on — ``word_lookup`` serves the clippers — where a card
    would be a switch whose only effect is to break something else, and a user who found it off
    would experience it as the clippers being broken rather than as a setting they changed
    (ADR-063).
    """

    @pytest.fixture
    def plugins(self):
        @registry.register("service")
        class Service(SectionFacility):
            name = "A Service"

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        @registry.register("ordinary")
        class Ordinary(FeaturePlugin):
            name = "An Ordinary Feature"
            group = "Reviewing"

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        @registry.register("a_setting")
        class ASetting(SectionSetting):
            name = "A Setting"
            group = "Reviewing"

            def on_enable(self, ctx):
                pass

            def on_disable(self, ctx):
                pass

        return Service, Ordinary, ASetting

    def test_it_is_activated_without_ever_being_enabled(self, make_manager, plugins):
        # The enable map has no entry for it and must not be consulted: a stale ``enabled =
        # false`` left by an older build would otherwise switch off what the clippers depend on.
        mgr, repo = make_manager()

        mgr.setup()
        try:
            assert mgr.is_active("service") is True
            assert mgr.is_active("a_setting") is True
            assert repo.is_enabled("service") is False, "it wrote a flag nothing reads"
            assert mgr.is_active("ordinary") is False
        finally:
            mgr.teardown()

    def test_a_stored_switch_does_not_stop_it(self, make_manager, plugins):
        mgr, repo = make_manager()
        repo.set_enabled("service", False)

        mgr.setup()
        try:
            assert mgr.is_active("service") is True
        finally:
            mgr.teardown()

    def test_it_is_left_out_of_the_grid(self, make_manager, plugins):
        mgr, _repo = make_manager()
        mgr.setup()
        try:
            groups = grouped_plugins(mgr)
        finally:
            mgr.teardown()

        assert [name for name, _ in groups] == ["Reviewing"]
        shown = {p.id for _name, members in groups for p in members}
        assert shown == {"ordinary"}

    def test_plugins_are_the_features_only(self, make_manager, plugins):
        mgr, _repo = make_manager()
        mgr.setup()
        try:
            assert {p.id for p in mgr.plugins()} == {"ordinary"}
        finally:
            mgr.teardown()

    def test_it_can_still_be_found_by_id(self, make_manager, plugins):
        # Hiding it from the GRID must not hide it from the code that looks one up to reload or
        # configure it.
        mgr, _repo = make_manager()
        mgr.setup()
        try:
            assert mgr.component("service").name == "A Service"
            assert mgr.component("nope") is None
            ids = [c.id for c in mgr.components()]
            assert ids[-3:] == ["service", "ordinary", "a_setting"], "registry order"
        finally:
            mgr.teardown()

    def test_toggling_it_writes_nothing_and_does_not_stop_it(
        self, make_manager, plugins
    ):
        # Nothing in the UI can reach this, but the API must not pretend to have acted: there is
        # no enable flag to set, and writing one leaves a value read by nobody.
        mgr, repo = make_manager()
        mgr.setup()
        try:
            for component_id in ("service", "a_setting"):
                still_active = mgr.set_enabled(component_id, False)

                assert still_active is True
                assert mgr.is_active(component_id) is True
                assert repo.stored_enabled(component_id) is None
        finally:
            mgr.teardown()

"""Tests for the typed config layer (models, loader, repository)."""

from __future__ import annotations

from tests.conftest import REPO_ROOT

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

from pathlib import Path

import pytest
import tomli_w
from pydantic import ValidationError

import omnia.plugins  # noqa: F401 — registers plugins so feature_settings resolves config_model
from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.components.config.models import OmniaConfig
from omnia.core.components.config.repository import SecretResolver
from omnia.core.components.config.storage import deep_merge
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings


@pytest.fixture
def default_on(monkeypatch) -> str:
    """A registered plugin that is on until switched off (no shipped plugin is, today)."""
    from omnia.core.plugin import FeaturePlugin
    from omnia.core.registry import COMPONENT_REGISTRY

    class _DefaultOn(FeaturePlugin):
        enabled_by_default = True

    monkeypatch.setitem(COMPONENT_REGISTRY, "default_on", _DefaultOn)
    return "default_on"


class TestConfigRepository:
    def test_loads_bundled_defaults(self, config_repo):
        cfg = config_repo.config
        # Per-feature settings now come from each plugin's own model (resolved via the
        # registry), not typed fields on OmniaConfig.
        assert config_repo.feature_settings("auto_flip").delay_question_seconds == 3.0
        assert config_repo.feature_settings("answer_grading").threshold == 0.7
        assert config_repo.feature_settings("answer_grading").pass_ease == "good"
        assert config_repo.feature_settings("overdue_guard").min_days == 2
        assert cfg.llm.provider == "gemini_vertex"
        assert cfg.tts.provider == "google_translate"
        # Vertex auth now lives in the per-provider [llm.gemini_vertex] subsection.
        assert cfg.llm.gemini_vertex.location == "global"
        assert cfg.llm.gemini_vertex.text_model == "gemini-2.5-flash"
        assert cfg.llm.active() is cfg.llm.gemini_vertex
        # The AI Studio subsection too: its id drifted to a retired one once (Google 404s
        # "no longer available to new users"), and only a live-credentialed run caught it.
        # Pin BOTH halves — the template and the model default, which are separate sources.
        assert cfg.llm.gemini.text_model == "gemini-3.6-flash"
        # TTS uses the same per-provider shape.
        assert cfg.tts.google_translate.lang == "en"
        assert cfg.tts.active() is cfg.tts.google_translate

    def test_all_plugins_default_disabled(self, config_repo):
        for pid in (
            "auto_flip",
            "answer_grading",
            "display_interval",
            "overdue_guard",
            "smart_notes",
        ):
            assert config_repo.is_enabled(pid) is False

    def test_a_plugin_enabled_by_default_is_on_until_switched_off(
        self, config_dir, default_on
    ):
        # The collection backend never reads omnia.example.toml, so the plugin CLASS is the
        # only place a default-on can live; a stored toggle still wins.
        repo = ConfigRepository(ConfigLoader(config_dir))
        assert repo.is_enabled(default_on) is True

        repo.set_enabled(default_on, False)

        assert repo.is_enabled(default_on) is False
        assert (
            ConfigRepository(ConfigLoader(config_dir)).is_enabled(default_on) is False
        )

    def test_a_stored_table_without_enabled_still_falls_back_to_the_default(
        self, config_dir, default_on
    ):
        # A table holding only a key a newer Omnia wrote is not a decision to switch off.
        (config_dir / "omnia.toml").write_text(
            f"[plugins.{default_on}]\nnewer_key = 1\n", encoding="utf-8"
        )

        assert ConfigRepository(ConfigLoader(config_dir)).is_enabled(default_on)

    def test_stored_enabled_is_only_what_is_stored(self, config_dir, default_on):
        # No default: it is what reads the switch of a plugin that is gone (ADR-040).
        repo = ConfigRepository(ConfigLoader(config_dir))
        assert repo.stored_enabled(default_on) is None
        assert repo.stored_enabled("thread_view") is None

        repo.set_enabled("thread_view", False)

        assert repo.stored_enabled("thread_view") is False

    def test_an_unregistered_plugin_without_a_toggle_is_off(self, config_repo):
        assert config_repo.is_enabled("no_such_plugin") is False

    def test_set_enabled_persists_and_reloads(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_enabled("auto_flip", True)
        assert repo.is_enabled("auto_flip") is True
        # A brand-new repository over the same config dir sees the persisted change
        # (it now lives in omnia.toml's [plugins.auto_flip] section).
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert fresh.is_enabled("auto_flip") is True

    def test_update_section_changes_typed_settings(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.update_section("auto_flip", {"delay_question_seconds": 5.5})
        settings = repo.feature_settings("auto_flip")
        assert settings is not None
        assert settings.delay_question_seconds == 5.5  # type: ignore[attr-defined]
        # The change persisted to features.toml: a fresh repo reads it back.
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert fresh.feature_settings("auto_flip").delay_question_seconds == 5.5

    def test_feature_settings_none_for_unknown(self, config_repo):
        assert config_repo.feature_settings("not_a_plugin") is None

    def test_feature_settings_returns_typed_model_from_namespace(self, config_dir):
        # The plugin's OWN config_model parses its raw [plugin] namespace from the merged dict.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.update_section("answer_grading", {"threshold": 0.42})
        settings = repo.feature_settings("answer_grading")
        assert isinstance(settings, AnswerGradingSettings)
        assert settings.threshold == 0.42

    def test_feature_settings_tolerates_unknown_keys(self, config_dir):
        """An unknown key in a plugin's namespace must NOT break that plugin's settings.

        Changed deliberately (was: asserts a ``ValidationError``). ``features.toml`` lives in
        the synced collection config (ADR-006/ADR-008), so an unknown key is normally a key a
        NEWER Omnia wrote on another device — and this call sits inside ``PluginManager``'s
        activation try-block, so raising meant the feature silently never enabled on the older
        device. The plugin models are ``PersistedModel``s now: the key rides along untouched
        and the known settings still parse.
        """
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.update_section("overdue_guard", {"from_a_newer_omnia": 5})
        settings = repo.feature_settings("overdue_guard")
        assert settings is not None
        assert settings.min_days == 2  # type: ignore[attr-defined]
        assert settings.dict()["from_a_newer_omnia"] == 5  # round-trips, never dropped

    def test_edited_value_wins_over_default(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.update_section("answer_grading", {"threshold": 0.9})
        assert repo.feature_settings("answer_grading").threshold == 0.9
        # untouched defaults still present
        assert repo.feature_settings("auto_flip").delay_question_seconds == 3.0


class TestPerMachineKeys:
    """A feature's ``per_machine`` keys live in ``machine.toml``, never the synced file."""

    def test_they_are_written_beside_the_machine_and_read_back_merged(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.update_section("voice_answer", {"microphone": "USB mic", "mode": "auto"})

        machine = tomllib.loads((config_dir / "machine.toml").read_text())
        features = tomllib.loads((config_dir / "features.toml").read_text())
        assert machine["voice_answer"] == {"microphone": "USB mic"}
        assert "microphone" not in features["voice_answer"]
        settings = ConfigRepository(ConfigLoader(config_dir)).feature_settings(
            "voice_answer"
        )
        assert (settings.microphone, settings.mode) == ("USB mic", "auto")

    def test_the_voice_answer_machine_keys(self, config_repo):
        # The microphone, what is done when it is a Bluetooth headset, and whether the items
        # on the back are said or typed here (TODO 78): noise handling is a synced setting,
        # per note type.
        assert config_repo.machine_keys("voice_answer") == {
            "microphone",
            "bluetooth_headset",
            "done_answer_by",
            "done2_answer_by",
        }
        assert config_repo.machine_keys("auto_flip") == frozenset()
        assert config_repo.machine_keys("llm") == frozenset()

    def test_the_items_typed_here_stay_on_this_computer(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.update_section("voice_answer", {"done_answer_by": "keyboard"})

        machine = tomllib.loads((config_dir / "machine.toml").read_text())
        features = tomllib.loads((config_dir / "features.toml").read_text())
        assert machine["voice_answer"] == {"done_answer_by": "keyboard"}
        assert "done_answer_by" not in features.get("voice_answer", {})
        settings = ConfigRepository(ConfigLoader(config_dir)).feature_settings(
            "voice_answer"
        )
        assert settings.done_answer_by == "keyboard"


class TestReleasingMachineKeys:
    """A key that stopped being per machine moves from ``machine.toml`` into its section."""

    def _machine(self, config_dir, values: dict) -> None:
        (config_dir / "machine.toml").write_text(
            tomli_w.dumps({"voice_answer": values}), encoding="utf-8"
        )

    def test_the_machine_value_becomes_the_features_once(self, config_dir):
        self._machine(
            config_dir,
            {
                "microphone": "USB mic",
                "noise_handling": "robust",
                "voice_strictness": "high",
            },
        )
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.release_machine_keys("voice_answer")

        machine = tomllib.loads((config_dir / "machine.toml").read_text())
        features = tomllib.loads((config_dir / "features.toml").read_text())
        assert machine["voice_answer"] == {"microphone": "USB mic"}
        assert features["voice_answer"]["noise_handling"] == "robust"
        assert features["voice_answer"]["voice_strictness"] == "high"
        settings = repo.feature_settings("voice_answer")
        assert (settings.microphone, settings.noise_handling) == ("USB mic", "robust")

    def test_a_value_the_section_holds_is_kept(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("voice_answer", {"noise_handling": "neural"})
        self._machine(config_dir, {"noise_handling": "robust"})
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.release_machine_keys("voice_answer")

        machine = tomllib.loads((config_dir / "machine.toml").read_text())
        assert "voice_answer" not in machine
        assert repo.feature_settings("voice_answer").noise_handling == "neural"

    def test_robust_saves_and_reads_back_once_released(self, config_dir):
        self._machine(config_dir, {"noise_handling": "standard"})
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.release_machine_keys("voice_answer")

        repo.update_section("voice_answer", {"noise_handling": "robust"})

        settings = ConfigRepository(ConfigLoader(config_dir)).feature_settings(
            "voice_answer"
        )
        assert settings.noise_handling == "robust"

    def test_nothing_to_move_writes_nothing(self, config_dir):
        self._machine(config_dir, {"microphone": "USB mic"})
        before = (config_dir / "machine.toml").read_text()
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.release_machine_keys("voice_answer")
        repo.release_machine_keys("not_a_plugin")

        assert (config_dir / "machine.toml").read_text() == before


class TestRawSection:
    """The read side of a SHALLOW ``update_section``: what is stored, not what parses.

    A caller rewriting a whole sub-map has to start from the stored section, or its write
    deletes the keys its own model cannot read (ADR-010, one layer above the models).
    """

    def test_returns_the_section_as_stored(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("answer_grading", {"threshold": 0.42})

        assert repo.raw_section("answer_grading")["threshold"] == 0.42

    def test_keeps_what_the_typed_read_would_refuse(self, config_dir):
        # A value of the WRONG TYPE makes feature_settings raise for the whole section; the
        # raw read still hands it back, which is what keeps a save from deleting it.
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("overdue_guard", {"min_days": "soon"})

        with pytest.raises(ValidationError):
            repo.feature_settings("overdue_guard")
        assert repo.raw_section("overdue_guard")["min_days"] == "soon"

    def test_an_absent_section_is_an_empty_dict(self, config_repo):
        assert config_repo.raw_section("not_a_plugin") == {}

    def test_the_result_is_a_copy(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("auto_flip", {"per_deck": {"1": {"enabled": False}}})

        section = repo.raw_section("auto_flip")
        section["per_deck"]["1"]["enabled"] = True

        assert repo.raw_section("auto_flip")["per_deck"]["1"]["enabled"] is False


class TestASettingThatReplacedASwitch:
    """``SectionSetting.switch_setting``: until it is stored, it reads the old ``enabled`` flag."""

    @pytest.fixture(autouse=True)
    def former_card(self):
        from omnia.core import registry
        from omnia.core.components.config.base import PersistedModel
        from omnia.core.components.sections import SectionSetting

        class _Settings(PersistedModel):
            visible: bool = True
            corner: str = "top"

        class _FormerCard(SectionSetting):
            switch_setting = "visible"
            config_model = _Settings

        registry.COMPONENT_REGISTRY["former_card"] = _FormerCard
        _FormerCard.id = "former_card"
        yield
        registry.COMPONENT_REGISTRY.pop("former_card", None)

    @staticmethod
    def _repo(config_dir, omnia: str = "", features: str = "") -> ConfigRepository:
        for name, text in (("omnia.toml", omnia), ("features.toml", features)):
            with (config_dir / name).open("a", encoding="utf-8") as handle:
                handle.write("\n" + text)
        return ConfigRepository(ConfigLoader(config_dir))

    def test_a_stored_off_switch_is_the_starting_value(self, config_dir):
        repo = self._repo(config_dir, omnia="[plugins.former_card]\nenabled = false\n")

        assert repo.feature_settings("former_card").visible is False

    def test_without_a_stored_switch_the_model_default_applies(self, config_dir):
        # A table holding only a newer key is not a switch, as in ``is_enabled``.
        repo = self._repo(config_dir, omnia="[plugins.former_card]\nnewer_key = 1\n")

        assert repo.feature_settings("former_card").visible is True

    def test_a_stored_setting_wins_over_the_switch(self, config_dir):
        repo = self._repo(
            config_dir,
            omnia="[plugins.former_card]\nenabled = false\n",
            features="[former_card]\nvisible = true\n",
        )

        assert repo.feature_settings("former_card").visible is True

    def test_the_other_settings_and_the_raw_section_are_untouched(self, config_dir):
        repo = self._repo(
            config_dir,
            omnia="[plugins.former_card]\nenabled = false\n",
            features='[former_card]\ncorner = "bottom"\n',
        )

        assert repo.feature_settings("former_card").corner == "bottom"
        assert repo.raw_section("former_card") == {"corner": "bottom"}

    def test_a_plugin_without_one_gets_nothing_added(self, config_repo):
        # The template stores ``enabled = false`` for Answer Grading; nothing may ride along.
        settings = config_repo.feature_settings("answer_grading")

        assert set(settings.dict()) <= set(type(settings).__fields__)


class TestSectionRejects:
    """The check `update_section` does not do, for the caller that has to do it.

    A section is validated lazily, so writing a value the plugin's model refuses raises
    nothing at the time. What it costs is everything afterwards: the plugin will not
    activate, and `feature_settings` raises for the whole section from then on — including
    for the panel that would let the value be corrected.
    """

    def test_a_value_the_model_refuses_is_reported(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        # WordLookupSettings bounds the port at 1024; 80 is a real port and an invalid one.
        assert repo.section_rejects("word_lookup", {"port": 80})

    def test_the_message_names_the_field(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        # Not pydantic's multi-line dump: this goes in a settings panel.
        message = repo.section_rejects("word_lookup", {"port": 80})
        assert "port" in message
        assert "\n" not in message

    def test_a_value_the_model_accepts_is_not(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        assert repo.section_rejects("word_lookup", {"port": 8080}) == ""

    def test_it_judges_the_MERGE_not_the_keys_handed_in(self, config_dir):
        """A partial write is checked against what is already stored, not on its own.

        The panel sends only the fields it drew. Parsing those alone would reject every
        required field it did not send, and would miss a value that is only invalid beside
        one already in the file.
        """
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("answer_grading", {"threshold": 0.9})

        assert repo.section_rejects("answer_grading", {"pass_ease": "easy"}) == ""

    def test_a_plugin_with_no_model_rejects_nothing(self, config_repo):
        # Nothing to validate against is not the same as invalid.
        assert config_repo.section_rejects("not_a_plugin", {"anything": 1}) == ""

    def test_it_does_not_write(self, config_dir):
        # The point of asking first is that asking changes nothing.
        repo = ConfigRepository(ConfigLoader(config_dir))
        before = repo.raw_section("word_lookup")

        repo.section_rejects("word_lookup", {"port": 80})

        assert repo.raw_section("word_lookup") == before


class TestProviderConfigWrites:
    """The Account dialog's writes: default-model picker + Keys subtab secret edits."""

    def test_set_active_llm_sets_provider_and_text_model(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_active_llm("gemini", text_model="gemini-3.5-flash")
        assert repo.config.llm.provider == "gemini"
        assert repo.config.llm.gemini.text_model == "gemini-3.5-flash"
        # Persisted: a fresh repo reads it back from providers.toml.
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert fresh.config.llm.provider == "gemini"
        assert fresh.config.llm.gemini.text_model == "gemini-3.5-flash"

    def test_set_active_llm_preserves_other_credentials(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_provider_secret("llm", "gemini", "api_key", "keep-me")
        repo.set_active_llm("gemini", text_model="m2")
        assert repo.config.llm.gemini.api_key == "keep-me"
        assert repo.config.llm.gemini.text_model == "m2"

    def test_set_active_llm_image_model_only(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_active_llm("openrouter", image_model="openai/gpt-image-1")
        assert repo.config.llm.provider == "openrouter"
        assert repo.config.llm.openrouter.image_model == "openai/gpt-image-1"

    def test_set_active_tts_sets_voice_for_supported_provider(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_active_tts("edge_tts", voice="vi-VN-HoaiMyNeural")
        assert repo.config.tts.provider == "edge_tts"
        assert repo.config.tts.edge_tts.voice == "vi-VN-HoaiMyNeural"

    def test_set_active_tts_clears_the_endpoint_voice_when_switching_away(
        self, config_dir
    ):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.add_custom_provider("llm", "my-mac")
        repo.set_active_tts("custom:my-mac", voice="af_heart")
        assert repo.config.tts.endpoint_voice == "af_heart"

        repo.set_active_tts("edge_tts", voice="vi-VN-HoaiMyNeural")

        # A later custom default must never speak with a voice saved for another endpoint.
        assert repo.config.tts.endpoint_voice == ""

    def test_set_active_tts_keeps_an_endpoints_model_mode_and_voice(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "my-mac")

        repo.set_active_tts(
            "custom:my-mac", model="kokoro-82m", mode="gpu", voice="af_heart"
        )

        tts = ConfigRepository(ConfigLoader(config_dir)).config.tts
        assert (tts.provider, tts.endpoint_model, tts.endpoint_mode) == (
            "custom:my-mac",
            "kokoro-82m",
            "gpu",
        )
        assert tts.endpoint_voice == "af_heart"

    def test_set_active_tts_clears_the_endpoints_model_when_switching_away(
        self, config_dir
    ):
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "my-mac")
        repo.set_active_tts("custom:my-mac", model="kokoro-82m", mode="gpu")

        repo.set_active_tts("edge_tts")

        tts = repo.config.tts
        assert (tts.endpoint_model, tts.endpoint_mode, tts.endpoint_voice) == (
            "",
            "",
            "",
        )

    def test_set_active_tts_keeps_auto_detect_beside_the_providers_own_voice(
        self, config_dir
    ):
        # Auto-detect is no voice of any provider: a flag of its own, the provider's voice kept.
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.set_active_tts("edge_tts", voice="vi-VN-HoaiMyNeural")

        repo.set_active_tts("edge_tts", voice="auto_voices")
        auto = repo.config.tts
        repo.set_active_tts("edge_tts", voice="")

        assert auto.auto_detect_voice is True
        assert auto.edge_tts.voice == "vi-VN-HoaiMyNeural"
        assert repo.config.tts.auto_detect_voice is False

    def test_set_active_tts_writes_a_cloud_voices_model(self, config_dir):
        repo = ConfigRepository(ConfigLoader(config_dir))

        repo.set_active_tts("openai", model="gpt-4o-mini-tts", voice="nova")

        assert repo.config.tts.openai.model == "gpt-4o-mini-tts"
        assert repo.config.tts.openai.voice == "nova"

    def test_set_auto_voice_writes_language_mapping(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_auto_voice("ja", "edge_tts:ja-JP-NanamiNeural")
        assert repo.config.tts.auto_voices["ja"] == "edge_tts:ja-JP-NanamiNeural"
        # Persisted under [tts.auto_voices].ja — a fresh repo reads it back.
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert fresh.config.tts.auto_voices["ja"] == "edge_tts:ja-JP-NanamiNeural"

    def test_set_auto_voice_empty_value_deletes_the_entry(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_auto_voice("ja", "edge_tts:ja-JP-NanamiNeural")
        repo.set_auto_voice("ja", "")
        assert "ja" not in repo.config.tts.auto_voices
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert "ja" not in fresh.config.tts.auto_voices

    def test_set_active_tts_skips_voice_for_voiceless_provider(self, config_dir):
        # google_translate has no `voice` field; writing one would persist a key the provider
        # never reads. The provider must still switch, and the config must reload cleanly.
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_active_tts("google_translate", voice="ignored")
        assert repo.config.tts.provider == "google_translate"
        assert repo.config.tts.google_translate.lang  # reloaded fine

    def test_set_provider_secret_persists_nested_field(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        repo.set_provider_secret("llm", "gemini_vertex", "project", "my-proj")
        assert repo.config.llm.gemini_vertex.project == "my-proj"
        fresh = ConfigRepository(ConfigLoader(tmp_cfg))
        assert fresh.config.llm.gemini_vertex.project == "my-proj"

    def test_set_provider_secret_rejects_unknown_domain(self, config_dir):
        tmp_cfg = config_dir
        repo = ConfigRepository(ConfigLoader(tmp_cfg))
        with pytest.raises(ValueError):
            repo.set_provider_secret("nope", "gemini", "api_key", "x")


class TestSecretsOutOfConfig:
    """Credentials are stored as references; the TOML never holds the raw secret."""

    def _repo(self, config_dir, tmp_path):
        from omnia.core.components.config.storage.secrets_store import SecretsStore

        tmp_cfg = config_dir
        store = SecretsStore(tmp_path / "secrets")
        return ConfigRepository(ConfigLoader(tmp_cfg), store), tmp_cfg

    def test_secret_field_is_stored_as_reference_not_raw(self, config_dir, tmp_path):
        repo, tmp_cfg = self._repo(config_dir, tmp_path)
        repo.set_provider_fields("llm", "gemini", [("api_key", "secret", "AIza-XYZ")])
        # On disk the TOML holds only a reference; the raw key is nowhere in the file.
        raw = (tmp_cfg / "providers.toml").read_bytes()
        assert b"AIza-XYZ" not in raw
        on_disk = tomllib.loads(raw.decode())["llm"]["gemini"]["api_key"]
        assert on_disk.startswith("secret:")
        # But the loaded config resolves it back to the real key for the providers.
        assert repo.config.llm.gemini.api_key == "AIza-XYZ"

    def test_a_reload_never_publishes_an_unresolved_key(
        self, config_dir, tmp_path, monkeypatch
    ):
        # A generation thread reads the settings while a write reloads them: whatever config
        # it can see must already hold the real key, never the `secret:` reference.
        repo, _tmp_cfg = self._repo(config_dir, tmp_path)
        repo.set_provider_fields("llm", "gemini", [("api_key", "secret", "AIza-XYZ")])
        seen_while_resolving: list = []
        resolve = SecretResolver.resolve_secrets

        def spy(self, config):
            seen_while_resolving.append(repo.config.llm.gemini.api_key)
            resolve(self, config)

        monkeypatch.setattr(SecretResolver, "resolve_secrets", spy)

        repo.update_section("stt", {"provider": "openai"})

        assert seen_while_resolving == ["AIza-XYZ"]
        assert repo.config.llm.gemini.api_key == "AIza-XYZ"

    def test_secret_resolves_on_a_fresh_repo(self, config_dir, tmp_path):
        from omnia.core.components.config.storage.secrets_store import SecretsStore

        repo, tmp_cfg = self._repo(config_dir, tmp_path)
        repo.set_provider_fields(
            "llm", "openrouter", [("api_key", "secret", "sk-or-123")]
        )
        fresh = ConfigRepository(
            ConfigLoader(tmp_cfg), SecretsStore(tmp_path / "secrets")
        )
        assert fresh.config.llm.openrouter.api_key == "sk-or-123"

    def test_non_secret_field_stays_inline(self, config_dir, tmp_path):
        repo, tmp_cfg = self._repo(config_dir, tmp_path)
        repo.set_provider_fields(
            "llm", "gemini_vertex", [("project", "text", "my-proj")]
        )
        on_disk = tomllib.loads((tmp_cfg / "providers.toml").read_text())
        assert on_disk["llm"]["gemini_vertex"]["project"] == "my-proj"

    def test_file_kind_is_skipped_by_set_provider_fields(self, config_dir, tmp_path):
        repo, _ = self._repo(config_dir, tmp_path)
        # A "file" field is imported via Browse, never written by the batch save.
        repo.set_provider_fields(
            "llm", "gemini_vertex", [("credentials_path", "file", "/some/path")]
        )
        assert repo.config.llm.gemini_vertex.credentials_path == ""

    def test_credential_file_imported_and_resolves_to_path(self, config_dir, tmp_path):
        src = tmp_path / "sa.json"
        src.write_text('{"type":"service_account"}')
        repo, _ = self._repo(config_dir, tmp_path)
        resolved = repo.set_provider_credential_file(
            "llm", "gemini_vertex", "credentials_path", str(src)
        )
        # as_posix(): the repository returns a native path (backslashes on Windows).
        assert (
            Path(resolved)
            .as_posix()
            .endswith("secrets/llm.gemini_vertex.credentials_path.json")
        )
        # The loaded config resolves the ref to the absolute path of the secrets copy.
        assert repo.config.llm.gemini_vertex.credentials_path == resolved

    def test_clearing_a_secret_writes_empty(self, config_dir, tmp_path):
        repo, _ = self._repo(config_dir, tmp_path)
        repo.set_provider_fields("llm", "gemini", [("api_key", "secret", "k")])
        repo.set_provider_fields("llm", "gemini", [("api_key", "secret", "")])
        assert repo.config.llm.gemini.api_key == ""

    def test_same_field_name_across_domains_no_collision(self, config_dir, tmp_path):
        # llm.openai.api_key and tts.openai.api_key must not share a secrets file.
        repo, _ = self._repo(config_dir, tmp_path)
        repo.set_provider_fields("llm", "openai", [("api_key", "secret", "llm-key")])
        repo.set_provider_fields("tts", "openai", [("api_key", "secret", "tts-key")])
        assert repo.config.llm.openai.api_key == "llm-key"
        assert repo.config.tts.openai.api_key == "tts-key"


class TestConfigModels:
    def test_model_validation_rejects_bad_pass_ease(self):
        with pytest.raises(ValidationError):
            AnswerGradingSettings(pass_ease="medium")

    def test_model_validation_rejects_out_of_range_threshold(self):
        with pytest.raises(ValidationError):
            AnswerGradingSettings(threshold=1.5)

    def test_omnia_config_keeps_unknown_top_level_key(self):
        cfg = OmniaConfig.parse_obj({"unknown_future_key": 123, "log_level": "DEBUG"})
        assert cfg.log_level == "DEBUG"
        assert cfg.dict()["unknown_future_key"] == 123


class TestPersistedModelForwardCompat:
    """Every model that reaches persisted config must tolerate a NEWER Omnia's keys.

    ``omnia.toml``/``features.toml`` live in the synced collection config, so each device's
    Omnia — possibly a different release — loads and rewrites the same blob. A model that
    rejected unknown keys would brick config load (core) or silently fail to enable the feature
    (plugins) on whichever device is older; one that ignored them would erase the newer
    device's settings on the next write. Hence ``PersistedModel`` (``extra = "allow"``).
    """

    def test_every_registered_plugin_config_model_keeps_unknown_keys(self):
        from omnia.core.registry import get_registered

        models = {
            plugin_id: cls.config_model
            for plugin_id, cls in get_registered().items()
            if cls.config_model is not None
        }
        assert (
            models
        ), "no plugin declares a config_model — the loop would prove nothing"
        for plugin_id, model_cls in models.items():
            settings = model_cls.parse_obj({"from_a_newer_omnia": {"nested": 1}})
            assert settings.dict()["from_a_newer_omnia"] == {"nested": 1}, plugin_id

    def test_provider_settings_keep_unknown_keys(self):
        # [llm]/[tts] are persisted too (providers.toml), and a downgraded add-on must not
        # fail its whole config load over a subsection key it does not know.
        cfg = OmniaConfig.parse_obj(
            {"llm": {"provider": "gemini", "gemini": {"thinking_budget": 2048}}}
        )
        assert cfg.llm.gemini.dict()["thinking_budget"] == 2048
        assert cfg.llm.active() is cfg.llm.gemini

    def test_unknown_provider_subsection_loads_and_round_trips(self):
        """A whole ``[llm.<provider>]``/``[tts.<provider>]`` this release has never heard of.

        ``extra = "allow"`` keeps such a subsection as a raw dict, so config load survives a
        provider a NEWER Omnia added. It must then degrade, not crash: ``active()`` returns
        None (its ``isinstance(sub, BaseModel)`` guard rejects the raw dict, so the factory
        raises the clear "unknown provider" error lazily instead of the config bricking), and
        the subsection is handed back verbatim on the next write.
        """
        raw = {
            "llm": {"provider": "future_llm", "future_llm": {"api_key": "k"}},
            "tts": {"provider": "future_tts", "future_tts": {"voice": "v"}},
        }

        cfg = OmniaConfig.parse_obj(raw)

        assert (cfg.llm.provider, cfg.tts.provider) == ("future_llm", "future_tts")
        assert cfg.llm.active() is None
        assert cfg.tts.active() is None
        dumped = cfg.dict()
        assert dumped["llm"]["future_llm"] == {"api_key": "k"}
        assert dumped["tts"]["future_tts"] == {"voice": "v"}
        # …and it survives the full load → save → load cycle, not just one dump.
        assert OmniaConfig.parse_obj(dumped).dict()["llm"]["future_llm"] == {
            "api_key": "k"
        }

    def test_payload_models_still_reject_unknown_keys(self):
        # The other half of the seam: a model that never reaches storage stays strict.
        from omnia.core.components.config.base import StrictModel

        class Payload(StrictModel):
            value: int = 0

        with pytest.raises(ValidationError):
            Payload(value=1, typo=2)


class TestConfigLoader:
    def test_deep_merge_is_recursive(self):
        base = {"a": {"x": 1, "y": 2}, "b": 1}
        override = {"a": {"y": 3, "z": 4}, "c": 5}
        merged = deep_merge(base, override)
        assert merged == {"a": {"x": 1, "y": 3, "z": 4}, "b": 1, "c": 5}
        assert base == {"a": {"x": 1, "y": 2}, "b": 1}  # base untouched


class TestTomlConfigLoaderTemplateDir:
    """The shipped ``*.example.toml`` templates and the LIVE files can live in separate dirs.

    This is what lets the live config move under ``user_files/config`` (preserved across add-on
    updates) while the templates stay at the add-on root ``config/`` (refreshed each update).
    """

    def test_seeds_live_files_from_separate_template_dir(self, tmp_path):
        from omnia.core.components.config.storage import TomlConfigLoader

        template_dir = tmp_path / "templates"
        live_dir = tmp_path / "live"
        template_dir.mkdir()
        (template_dir / "omnia.example.toml").write_text(
            'log_level = "DEBUG"\n', encoding="utf-8"
        )
        (template_dir / "features.example.toml").write_text(
            "[auto_flip]\ndelay_question_seconds = 4.0\n", encoding="utf-8"
        )
        (template_dir / "providers.example.toml").write_text(
            '[llm]\nprovider = "gemini"\n', encoding="utf-8"
        )

        loader = TomlConfigLoader(live_dir, template_dir=template_dir)
        loader.ensure_live_files()

        # The live files are created in the LIVE dir (created on demand), from the templates.
        for name in ("omnia.toml", "features.toml", "providers.toml"):
            assert (live_dir / name).exists()
            assert not (template_dir / name).exists()
        # Reads come from the live dir; writes stay there, never the template dir.
        assert loader.read_file("omnia.toml") == {"log_level": "DEBUG"}
        loader.write_file("omnia.toml", {"log_level": "WARNING"})
        assert loader.read_file("omnia.toml") == {"log_level": "WARNING"}
        assert not (template_dir / "omnia.toml").exists()

    def test_template_dir_defaults_to_config_dir(self, tmp_path):
        # Single-dir back-compat: with no template_dir, templates + live files share one dir.
        from omnia.core.components.config.storage import TomlConfigLoader

        (tmp_path / "omnia.example.toml").write_text(
            'log_level = "INFO"\n', encoding="utf-8"
        )
        loader = TomlConfigLoader(tmp_path)
        loader.ensure_live_files()
        assert (tmp_path / "omnia.toml").exists()
        assert loader.read_file("omnia.toml") == {"log_level": "INFO"}


class TestShippedModelDefaultsAreOffered:
    """Every model id the add-on ships must be one its own picker offers for that provider.

    This is an ALLOWLIST on purpose. A denylist ("not one of the ids we know are dead") passes
    for a typo and for an id that was never served, which is the same broken-on-first-call
    outcome it is supposed to prevent. Tying the default to the picker also keeps the two
    halves from drifting apart, which is exactly how a retired id survived here before.

    The two Gemini endpoints have separate lists because they retire ids on different
    schedules — AI Studio dropped gemini-2.5-* while Vertex still serves them.
    """

    def test_each_shipped_default_is_in_its_own_providers_picker(self):
        from omnia.core.components.config.models import (
            GeminiLLMSettings,
            GeminiVertexLLMSettings,
        )
        from omnia.core.intelligence.providers.hub.views import catalog

        for provider, settings in (
            ("gemini", GeminiLLMSettings()),
            ("gemini_vertex", GeminiVertexLLMSettings()),
        ):
            offered = catalog.text_models(provider)
            assert offered, f"{provider} offers no text model at all"
            assert (
                settings.text_model in offered
            ), f"{provider} ships {settings.text_model!r} but its picker does not offer it"

    def test_the_factory_fallback_calls_a_model_the_picker_offers(self):
        # `GeminiProvider.from_config`'s own `config.get("model", <default>)` is a third source
        # of truth, reachable whenever a caller builds a provider from a dict with no model.
        # Assert the BEHAVIOUR — the id in the URL it actually requests — rather than scanning
        # source text, which would trip over a retired id merely mentioned in a comment.
        from omnia.core.intelligence.providers.hub.views import catalog
        from omnia.core.intelligence.providers.llm import create_llm_provider

        called: dict[str, str] = {}

        class _CapturingHttp:
            def post_json(self, url, payload, *, headers=None):
                called["url"] = url
                return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

        provider = create_llm_provider(
            {"provider": "gemini", "api_key": "k"}, _CapturingHttp()
        )
        provider.generate_text("hi")

        offered = catalog.text_models("gemini")
        assert any(
            f"/models/{model}:" in called["url"] for model in offered
        ), f"the factory default calls {called['url']!r}, which is not an offered model"

    def test_the_endpoints_keep_separate_lists(self):
        # Regression pin: they were one shared constant, so delisting an id retired on AI Studio
        # silently removed it from Vertex, where it still works and is the shipped default.
        from omnia.core.intelligence.providers.hub.views import catalog

        assert "gemini-2.5-flash" in catalog.text_models("gemini_vertex")
        assert "gemini-2.5-flash" not in catalog.text_models("gemini")


class TestTheExampleDescribesWhatShips:
    """The example TOML is read by someone setting a provider up for the first time, so a claim
    in it that the code does not honour costs them an afternoon.

    This one did: it said a self-hosted endpoint "needs nothing but a base_url", while
    `OpenAICompatibleLLM.from_config` refuses to build without an `api_key` — so an Ollama or
    llama.cpp user, whose server has no key at all, followed the instructions and got a
    ProviderError.
    """

    def _example(self) -> str:
        return (REPO_ROOT / "config" / "providers.example.toml").read_text(
            encoding="utf-8"
        )

    def test_the_provider_really_does_require_a_key(self):
        """The fact the example now documents. If this ever stops being true, the example is
        the thing to fix — which is why the assertion lives next to it."""
        from omnia.core.intelligence.providers.errors import ProviderError
        from omnia.core.intelligence.providers.llm.openai_compatible import (
            OpenAICompatibleProvider,
        )

        with pytest.raises(ProviderError, match="api_key"):
            OpenAICompatibleProvider.from_config(
                {"provider": "openai_compatible", "base_url": "http://x/v1"}, None
            )

    def test_the_example_says_so(self):
        text = self._example()

        assert "api_key is required" in text

    def test_it_does_not_claim_a_base_url_is_enough(self):
        assert "needs nothing but a base_url" not in self._example()

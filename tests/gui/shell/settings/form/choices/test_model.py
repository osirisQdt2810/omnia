"""This computer's endpoints and Omnia's defaults, as a settings form's model fields offer them.

A ``model_source`` field is drawn by the shared single-list control (ADR-073): the user's own
endpoints first, then the cloud providers by name, each wearing its own label and hint.
"""

from __future__ import annotations

from types import SimpleNamespace

from omnia.core.components.config.models import LLMSettings, STTSettings, TTSSettings
from omnia.gui.shell.settings.form.choices.model import ModelChoices


def _repo(**llm) -> SimpleNamespace:
    return SimpleNamespace(
        llm_settings=lambda: LLMSettings.parse_obj(llm),
        tts_settings=TTSSettings,
        stt_settings=STTSettings,
    )


class TestReadingTheSettings:
    def test_the_users_endpoints_and_each_kinds_default_are_read(self):
        choices = ModelChoices.read(_repo(custom={"infer": {"base_url": "http://x"}}))

        assert choices.endpoints == ("custom:infer",)
        # Speech recognition starts with no default (D5): every engine is reached over the
        # network now, and none is offered until the learner sets one up.
        assert choices.defaults["stt"] == {"provider": "", "model": "", "mode": ""}
        # Text-to-speech is kept as the "sound" default; a field asks for it as "tts".
        assert choices.defaults["tts"]["provider"] == "google_translate"

    def test_settings_that_cannot_be_read_offer_the_shipped_providers_only(self):
        def broken():
            raise ValueError("providers.toml will not parse")

        choices = ModelChoices.read(SimpleNamespace(llm_settings=broken))

        assert choices == ModelChoices()


class TestWhatAFieldOffers:
    def test_each_kind_offers_its_own_providers(self):
        choices = ModelChoices(endpoints=("custom:infer",))

        stt = choices.sources("stt").payload()["providers"]
        tts = choices.sources("tts").payload()["providers"]

        # One ordered list, no Builtin/Remote split (ADR-073): the endpoint first, then the
        # cloud engines by name.
        assert [p["id"] for p in stt] == [
            "custom:infer",
            "groq",
            "openai",
            "openai_compatible",
        ]
        assert stt[0]["live"] is True
        assert any(p["id"] == "edge_tts" for p in tts)

    def test_omnias_default_is_offered_only_when_asked_and_says_what_it_is(self):
        choices = ModelChoices(
            defaults={"tts": {"provider": "edge_tts", "model": "en-US-AriaNeural"}}
        )

        assert "inherit" not in choices.sources("tts").payload()
        offered = choices.sources("tts", offers_default=True).payload()
        assert offered["inherit"] == {
            "label": "Omnia’s default — Edge TTS · en-US-AriaNeural"
        }

    def test_a_default_not_read_is_offered_in_bare_words(self):
        offered = ModelChoices().sources("text", offers_default=True).payload()

        assert offered["inherit"] == {"label": "Omnia’s default"}


class TestATranslationField:
    def test_it_offers_what_a_text_field_does_and_follows_the_text_default(self):
        choices = ModelChoices.read(
            _repo(
                provider="custom:gpu",
                custom={"gpu": {"base_url": "http://x", "text_model": "qwen3"}},
            )
        )

        text = choices.sources("text").payload()["providers"]
        translate = choices.preset_sources("translate").payload()

        assert translate["kind"] == "translate"
        assert translate["providers"] == text
        assert translate["providers"][0]["models"] == [
            {"value": "qwen3", "label": "qwen3"}
        ]
        assert "qwen3" in translate["inherit"]["label"]
        assert choices.offers("translate", "gemini")


class TestAnImageField:
    def test_it_offers_only_the_providers_that_make_images(self):
        from omnia.core.intelligence.providers.hub.views.catalog import (
            KIND_IMAGE,
            providers_for,
        )

        offered = ModelChoices().sources("image").payload()
        ids = {p["id"] for p in offered["providers"]}

        assert ids <= set(providers_for(KIND_IMAGE))
        assert "openrouter" not in ids


class TestOnlyWhatCanBeSetUpIsOffered:
    """``openai`` and ``openai_compatible`` have no 🔑 Keys card: offered, they failed with
    "requires an api_key" and nothing said where a key would go."""

    @staticmethod
    def _ids(sources: dict) -> list[str]:
        return [p["id"] for p in sources["providers"]]

    def test_a_fresh_profile_lists_no_provider_it_cannot_set_up(self):
        choices = ModelChoices.read(_repo(custom={"gpu": {"base_url": "http://x"}}))

        stt = self._ids(choices.sources("stt").payload())
        text = self._ids(choices.sources("text").payload())
        tts = self._ids(choices.sources("tts").payload())

        # Every speech-to-text engine needs a key now (D5): a fresh profile offers only its
        # own endpoint.
        assert stt == ["custom:gpu"]
        assert set(text) == {"gemini", "gemini_vertex", "openrouter", "custom:gpu"}
        assert "openai" not in tts and "openrouter" not in tts
        assert "google_cloud" in tts  # signs in with the Vertex card's service account

    def test_a_key_set_by_hand_puts_it_back(self):
        repo = _repo()
        repo.stt_settings = lambda: STTSettings.parse_obj({"openai": {"api_key": "k"}})

        stt = self._ids(ModelChoices.read(repo).sources("stt").payload())

        assert "openai" in stt

    def test_a_stored_choice_it_hides_is_still_accepted(self):
        """Display only (ADR-010): a choice saved before stays savable."""
        choices = ModelChoices.read(_repo())

        assert choices.offers("stt", "openai_compatible")


class TestWhatAFieldAccepts:
    def test_a_kinds_own_providers_and_the_users_endpoints_are_offered(self):
        choices = ModelChoices(endpoints=("custom:infer",))

        assert choices.offers("stt", "openai")
        assert choices.offers("stt", "custom:infer")
        assert choices.offers("text", "gemini")

    def test_a_provider_of_another_kind_or_a_removed_endpoint_is_not(self):
        choices = ModelChoices(endpoints=("custom:infer",))

        assert not choices.offers("stt", "gemini")
        assert not choices.offers("text", "groq")
        assert not choices.offers("text", "custom:gone")
        assert not choices.offers("image", "openrouter")


class TestAnEndpointsCardModels:
    def test_every_kind_offers_the_model_its_card_names(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader
        from omnia.gui.shell.settings.form.choices.model import ModelChoices

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "gpu")
        repo.set_provider_fields(
            "llm",
            "custom:gpu",
            [("text_model", "text", "qwen"), ("stt_model", "text", "whisper")],
        )
        choices = ModelChoices.read(repo)

        def served(kind):
            providers = choices.sources(kind).payload()["providers"]
            entry = next(e for e in providers if e["id"] == "custom:gpu")
            return [m["value"] for m in entry["models"]]

        assert served("text") == ["qwen"]
        assert served("stt") == ["whisper"]
        assert served("image") == []


class TestWhatAStoredChoiceIsShownAs:
    """A picker never shows a provider that is no longer one as an entry ("(saved)")."""

    def test_an_offered_choice_is_shown_as_stored(self):
        choices = ModelChoices(endpoints=("custom:infer",))

        assert choices.shown(
            "stt", {"provider": "custom:infer", "model": "whisper-tiny", "mode": "gpu"}
        ) == {"provider": "custom:infer", "model": "whisper-tiny", "mode": "gpu"}
        assert choices.shown("stt", {"provider": "", "model": ""}) == {
            "provider": "",
            "model": "",
        }

    def test_a_deleted_engine_is_shown_as_what_runs_it_now(self):
        from omnia.core.intelligence.providers.presets import AIChoice

        def translate(kind, choice):
            assert (kind, choice.provider) == ("stt", "faster_whisper")
            return AIChoice("custom:infer", f"whisper-{choice.model}", "cpu")

        choices = ModelChoices(endpoints=("custom:infer",), translate=translate)

        assert choices.shown(
            "stt", {"provider": "faster_whisper", "model": "tiny"}
        ) == {
            "provider": "custom:infer",
            "model": "whisper-tiny",
            "mode": "cpu",
        }

    def test_one_that_cannot_be_translated_is_handed_on_as_stored(self):
        # Never blanked here: a form saves what its pickers hand back, so a blank would
        # overwrite the stored pair. The picker shows it as Omnia's default instead.
        from omnia.core.intelligence.providers.errors import ProviderError

        def no_local_endpoint(kind, choice):
            raise ProviderError("install omnia-infer first")

        choices = ModelChoices(translate=no_local_endpoint)
        stored = {"provider": "faster_whisper", "model": "tiny"}

        assert choices.shown("stt", stored) == stored
        # A removed endpoint, or a build without the translator: the same.
        gone = {"provider": "custom:gone", "model": "x"}
        assert ModelChoices().shown("text", gone) == gone

    def test_read_translates_through_the_hubs_translator(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "omnia-infer (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-infer (local)",
            [
                ("base_url", "text", "http://127.0.0.1:8771/v1"),
                ("api_key", "secret", "k" * 20),
                ("runtime", "text", "omnia_infer"),
            ],
        )

        shown = ModelChoices.read(repo).shown(
            "stt", {"provider": "faster_whisper", "model": "tiny"}
        )

        assert shown["provider"] == "custom:omnia-infer (local)"
        assert shown["model"] == "whisper-tiny"


class TestASentenceEmbeddingField:
    """Sentence embedding has no shipped provider: the user's endpoints alone (ADR-071)."""

    def test_it_offers_and_accepts_the_endpoints_alone(self):
        choices = ModelChoices(endpoints=("custom:infer",))

        offered = choices.sources("embeddings").payload()

        assert [p["id"] for p in offered["providers"]] == ["custom:infer"]
        assert offered["kind"] == "embeddings"
        assert choices.offers("embeddings", "custom:infer")
        assert not choices.offers("embeddings", "openai")

    def test_omnias_default_is_the_embeddings_section_with_the_cards_model(
        self, config_dir
    ):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "gpu")
        repo.set_provider_fields(
            "llm",
            "custom:gpu",
            [("embedding_model", "text", "minilm"), ("embedding_mode", "text", "gpu")],
        )
        repo.update_section("embeddings", {"provider": "custom:gpu"})

        choices = ModelChoices.read(repo)

        assert choices.defaults["embeddings"] == {
            "provider": "custom:gpu",
            "model": "minilm",
            "mode": "gpu",
        }
        assert choices.served[("custom:gpu", "embeddings")] == ("minilm",)

    def test_the_voice_activity_default_is_the_cards_model(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader

        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.add_custom_provider("llm", "box")
        repo.set_provider_fields(
            "llm", "custom:box", [("vad_model", "text", "silero-vad")]
        )

        choices = ModelChoices.read(repo)

        assert choices.defaults["vad"]["model"] == "silero-vad"
        assert choices.served[("custom:box", "vad")] == ("silero-vad",)

    def test_a_fresh_profile_has_no_default_to_name(self):
        assert ModelChoices.read(_repo()).defaults["embeddings"] == {
            "provider": "",
            "model": "",
        }

"""``ModelUsages``: every place that uses one endpoint model, and each falling back once it is
removed (a real repository over the bundled templates; components are stand-ins)."""

from __future__ import annotations

import pytest
from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.endpoints import ModelUsages
from omnia.core.intelligence.providers.presets import (
    AI_PRESETS_SECTION,
    AUTO_VOICES,
    AIChoice,
    ModelPlace,
)
from omnia.core.language.i18n import Text, set_language
from omnia.core.plugin import FeaturePlugin

_MODEL = "whisper-small.en"


def _endpoint(repo, label: str = "gpu") -> str:
    provider = repo.add_custom_provider("llm", label)
    repo.set_provider_fields(
        "llm",
        provider,
        [
            ("base_url", "text", "http://gpu.example/v1"),
            ("stt_model", "text", _MODEL),
            ("stt_mode", "text", "gpu"),
            ("tts_model", "text", "kokoro-82m"),
        ],
    )
    return provider


class _Settings(PersistedModel):
    """A feature with one model choice of its own, as Voice Answer's re-check is."""

    recheck_provider: str = ""
    recheck_mode: str = ""
    recheck_model: str = Field(
        "",
        title=Text("Re-check with", "Kiểm tra lại bằng"),
        renders_as="model_source",
        model_kind="stt",
        provider_key="recheck_provider",
        mode_key="recheck_mode",
    )


class _Feature(FeaturePlugin):
    id = "listener"
    name = "Listener"
    config_model = _Settings

    def on_enable(self, ctx):  # pragma: no cover - never enabled here
        pass

    def on_disable(self, ctx):  # pragma: no cover
        pass


class _Pinning:
    """A component that keeps its model choices elsewhere (as Smart Notes' pins are)."""

    id = "pinner"
    name = "Pinner"

    def __init__(self) -> None:
        self.cleared: list[str] = []

    def model_places(self, repo):
        return [
            ModelPlace(
                "component",
                self.id,
                "Deck A\nAudio",
                "tts",
                AIChoice("custom:gpu", "kokoro-82m", voice="af_heart"),
                Text("Pinner · Audio", "Pinner · Audio"),
                ModelPlace.TO_DEFAULT,
            )
        ]

    def without_model(self, repo, place):
        self.cleared.append(place.key)


class TestPlaces:
    def test_nothing_uses_a_model_nobody_named(self, config_repo):
        provider = _endpoint(config_repo)

        assert ModelUsages(config_repo).places(provider, "llama-3") == []

    def test_the_card_omnias_default_presets_and_components_in_that_order(
        self, config_repo
    ):
        provider = _endpoint(config_repo)
        config_repo.set_active_stt(provider, model=_MODEL, mode="cpu")
        config_repo.set_ai_choice("assistant", "stt", AIChoice(provider, _MODEL, "gpu"))
        config_repo.update_section(
            "listener", {"recheck_provider": provider, "recheck_model": _MODEL}
        )

        places = ModelUsages(config_repo, [_Feature()]).places(provider, _MODEL)

        assert [(p.source, p.owner, p.key) for p in places] == [
            ("card", provider, "stt_model"),
            ("default", "stt", "stt"),
            ("preset", "assistant", "stt"),
            ("component", "listener", "recheck_model"),
        ]
        assert [str(p.after) for p in places] == [
            "(not set)",
            "(not set)",
            "Omnia’s default",
            "(not set)",
        ]

    def test_each_place_says_where_it_is_in_both_languages(self, config_repo):
        provider = _endpoint(config_repo)
        config_repo.set_ai_choice("assistant", "stt", AIChoice(provider, _MODEL))

        card, preset = ModelUsages(config_repo).places(provider, _MODEL)

        assert str(card.label) == "🔑 Keys · gpu · Speech recognition"
        assert str(preset.label) == "Omnia Assistant · Speech recognition"
        set_language("vi")
        assert preset.label.vi == "Trợ lý Omnia · Nhận dạng giọng nói"
        assert card.after.vi == "(chưa đặt)" and preset.after.vi == "Mặc định của Omnia"

    def test_a_former_label_is_the_same_endpoint(self, config_repo):
        provider = _endpoint(config_repo, "old")
        renamed = config_repo.rename_custom_provider("llm", provider, "new")
        config_repo.set_ai_choice("assistant", "stt", AIChoice(provider, _MODEL))

        sources = [p.source for p in ModelUsages(config_repo).places(renamed, _MODEL)]

        assert sources == ["card", "preset"]

    def test_every_mode_counts(self, config_repo):
        provider = _endpoint(config_repo)
        config_repo.set_ai_choice("assistant", "stt", AIChoice(provider, _MODEL, "cpu"))

        _card, preset = ModelUsages(config_repo).places(provider, _MODEL)

        assert preset.choice.mode == "cpu"  # the card runs it on the GPU: both listed

    def test_another_endpoints_model_of_the_same_id_is_not_this_one(self, config_repo):
        provider = _endpoint(config_repo)
        other = _endpoint(config_repo, "other")
        config_repo.set_ai_choice("assistant", "stt", AIChoice(other, _MODEL))

        sources = [p.source for p in ModelUsages(config_repo).places(provider, _MODEL)]

        assert sources == ["card"]

    def test_a_components_own_places_are_asked_of_it(self, config_repo):
        provider = _endpoint(config_repo)

        places = ModelUsages(config_repo, [_Pinning()]).places(provider, "kokoro-82m")

        assert [(p.source, p.key) for p in places] == [
            ("card", "tts_model"),
            ("component", "Deck A\nAudio"),
        ]


class TestFallingBack:
    def test_every_place_falls_back(self, config_repo):
        provider = _endpoint(config_repo)
        config_repo.set_active_stt(provider, model=_MODEL, mode="gpu")
        config_repo.set_ai_choice("assistant", "stt", AIChoice(provider, _MODEL))
        config_repo.update_section(
            "listener",
            {
                "recheck_provider": provider,
                "recheck_model": _MODEL,
                "recheck_mode": "gpu",
                "kept": 3,
            },
        )
        usages = ModelUsages(config_repo, [_Feature()])

        usages.fall_back(usages.places(provider, _MODEL))

        card = config_repo.llm_settings().subsection(provider)
        assert (card.stt_model, card.stt_mode) == ("", "")
        assert card.tts_model == "kokoro-82m"  # another kind's model stays
        stt = config_repo.stt_settings()
        assert (stt.provider, stt.endpoint_model, stt.endpoint_mode) == (
            provider,
            "",
            "",
        )
        assert config_repo.raw_section(AI_PRESETS_SECTION)["assistant"]["stt"] == {
            "provider": "",
            "model": "",
        }
        section = config_repo.raw_section("listener")
        assert section["recheck_model"] == "" and section["recheck_provider"] == ""
        assert section["recheck_mode"] == "" and section["kept"] == 3
        assert usages.places(provider, _MODEL) == []

    def test_omnias_default_sound_loses_its_model_and_voice(self, config_repo):
        provider = _endpoint(config_repo)
        config_repo.set_active_tts(provider, model="piper-vi", mode="cpu", voice="v")
        usages = ModelUsages(config_repo)

        (place,) = usages.places(provider, "piper-vi")
        usages.fall_back([place])

        tts = config_repo.tts_settings()
        assert (tts.provider, tts.endpoint_model, tts.endpoint_voice) == (
            provider,
            "",
            "",
        )

    def test_omnias_default_sound_keeps_its_auto_detect_voice(self, config_repo):
        # Auto-detect is no voice of the removed model: it outlives it.
        provider = _endpoint(config_repo)
        config_repo.set_active_tts(provider, model="piper-vi", voice=AUTO_VOICES)
        usages = ModelUsages(config_repo)

        (place,) = usages.places(provider, "piper-vi")
        usages.fall_back([place])

        tts = config_repo.tts_settings()
        assert (tts.endpoint_model, tts.auto_detect_voice) == ("", True)

    def test_a_component_falls_its_own_place_back(self, config_repo):
        provider = _endpoint(config_repo)
        pinning = _Pinning()
        usages = ModelUsages(config_repo, [pinning])

        usages.fall_back(
            [p for p in usages.places(provider, "kokoro-82m") if p.owner == "pinner"]
        )

        assert pinning.cleared == ["Deck A\nAudio"]

    def test_one_place_that_cannot_fall_back_does_not_stop_the_others(
        self, config_repo
    ):
        provider = _endpoint(config_repo)

        class _Broken(_Pinning):
            def without_model(self, repo, place):
                raise OSError("disk full")

        usages = ModelUsages(config_repo, [_Broken()])
        places = usages.places(provider, "kokoro-82m")

        usages.fall_back(list(reversed(places)))

        card = config_repo.llm_settings().subsection(provider)
        assert card.tts_model == ""


class TestAFeaturesSentenceEmbeddingChoice:
    """Voice Answer's own sentence-embedding model (its meaning check), ADR-034."""

    @pytest.fixture
    def repo(self, config_repo):
        import omnia.plugins  # noqa: F401  (registers voice_answer, whose need it is)

        return config_repo

    def test_it_is_listed_under_the_feature(self, repo):
        from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin

        provider = _endpoint(repo)
        repo.set_ai_choice(
            "voice_answer", "embeddings", AIChoice(provider, "minilm", "cpu")
        )

        (place,) = ModelUsages(repo, [VoiceAnswerPlugin()]).places(provider, "minilm")

        assert (place.source, place.owner, place.key, place.kind) == (
            "preset",
            "voice_answer",
            "embeddings",
            "embeddings",
        )
        assert str(place.label) == "Voice Answer · Sentence embedding"
        assert place.label.vi == "Voice Answer · Nhúng câu (sentence embedding)"
        assert place.after == ModelPlace.TO_DEFAULT

    def test_removing_the_model_falls_it_back_to_omnias_default(self, repo):
        provider = _endpoint(repo)
        repo.set_ai_choice("voice_answer", "embeddings", AIChoice(provider, "minilm"))
        repo.set_ai_choice("voice_answer", "stt", AIChoice(provider, _MODEL))
        usages = ModelUsages(repo)

        usages.fall_back(usages.places(provider, "minilm"))

        preset = repo.ai_preset("voice_answer")
        assert preset.choice("embeddings") == AIChoice()
        assert preset.choice("stt") == AIChoice(provider, _MODEL)  # another kind stays
        assert usages.places(provider, "minilm") == []

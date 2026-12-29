"""An AI feature's model choices in its pane, over a real config repository (ADR-034, ADR-048).

One model choice per kind of AI work a feature declares, stored where the choice always was:
``[ai_presets].<owner>.<kind>`` = ``{provider, model}``, the blank pair being Omnia's default.
On a settings form each is a row beside the setting that uses it (``place``); a page that draws
itself shows them as one section (``payload``).
"""

from __future__ import annotations

import pytest

import omnia.plugins  # noqa: F401  (registration side effect)
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels


@pytest.fixture
def repo(config_dir):
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage import ConfigLoader

    return ConfigRepository(ConfigLoader(config_dir))


def _section(owner: str) -> FeatureModels:
    section = FeatureModels.of(owner)
    assert section is not None, owner
    return section


def _need(payload: dict, kind: str) -> dict:
    return next(need for need in payload["needs"] if need["kind"] == kind)


class TestWhoHasASection:
    def test_each_feature_that_does_ai_work_has_one_with_its_kinds_in_its_order(self):
        assert [need.kind for need in _section("voice_answer").needs] == [
            "stt",
            "text",
            "embeddings",
            "tts",
        ]
        assert [need.kind for need in _section("smart_notes").needs] == [
            "text",
            "image",
            "tts",
        ]
        assert [need.kind for need in _section("phrase_check").needs] == ["text"]

    def test_the_assistant_has_one_though_it_is_not_a_plugin(self):
        assert [need.kind for need in _section("assistant").needs] == ["text", "stt"]

    def test_a_feature_without_ai_work_or_an_unknown_id_has_none(self):
        assert FeatureModels.of("auto_flip") is None
        assert FeatureModels.of("no_such_feature") is None


class TestWhatItDraws:
    def test_one_row_per_need_with_its_words_and_omnias_default_first(self, repo):
        payload = _section("voice_answer").payload(repo)

        assert payload["owner"] == "voice_answer"
        assert payload["heading"] == "Model"
        assert "AI → Settings" in payload["intro"]
        assert payload["saved"] == "Saved"
        assert payload["labels"]["inherit"] == "Omnia’s default"
        stt = _need(payload, "stt")
        assert stt["label"] == "Speech"
        assert stt["purpose"] == "Turns your spoken answer into text."
        assert stt["value"] == {"provider": "", "model": ""}
        assert stt["sources"]["inherit"]["label"].startswith("Omnia’s default")
        # Every speech-to-text engine needs a key now (D5): a fresh profile offers none.
        assert stt["sources"]["providers"] == []
        assert _need(payload, "text")["label"] == "Text"

    def test_it_starts_on_the_stored_choice(self, repo):
        repo.set_ai_choice("phrase_check", "text", AIChoice("openrouter", "gpt-x"))

        need = _need(_section("phrase_check").payload(repo), "text")

        assert need["value"] == {"provider": "openrouter", "model": "gpt-x"}

    def test_an_older_setting_shows_as_the_starting_choice_and_is_not_written(
        self, repo
    ):
        # Phrase Check's own `model` from before presets: that model on Omnia's provider.
        repo.update_section("phrase_check", {"model": "gpt-4o"})

        need = _need(_section("phrase_check").payload(repo), "text")

        assert need["value"]["model"] == "gpt-4o"
        assert repo.raw_section("ai_presets") == {}

    def test_an_image_need_offers_only_the_providers_that_draw(self, repo):
        image = _need(_section("smart_notes").payload(repo), "image")["sources"]

        assert "openrouter" not in [p["id"] for p in image["providers"]]

    def test_its_words_follow_omnias_language(self, repo):
        from omnia.core.language import i18n

        i18n.set_language("vi")

        payload = _section("voice_answer").payload(repo)

        assert payload["heading"] == "Model"
        assert payload["saved"] == "Đã lưu"
        assert "AI → Cài đặt" in payload["intro"]
        assert _need(payload, "stt")["label"] == "Giọng nói"
        assert (
            _need(payload, "stt")["purpose"] == "Chuyển câu trả lời bạn nói thành chữ."
        )
        assert payload["labels"]["inherit"] == "Mặc định của Omnia"


class TestSavingAChoice:
    def test_it_writes_the_same_ai_presets_keys(self, repo):
        answer = _section("voice_answer").save(
            repo, {"kind": "stt", "provider": "openai", "model": "whisper-1"}
        )

        assert "error" not in answer
        assert repo.raw_section("ai_presets") == {
            "voice_answer": {"stt": {"provider": "openai", "model": "whisper-1"}}
        }
        assert _need(answer["models"], "stt")["value"] == {
            "provider": "openai",
            "model": "whisper-1",
        }

    def test_omnias_default_round_trips_as_the_blank_pair(self, repo):
        section = _section("phrase_check")
        section.save(repo, {"kind": "text", "provider": "openrouter", "model": "m"})

        # A model only means something on the provider it was picked for.
        answer = section.save(repo, {"kind": "text", "provider": "", "model": "m"})

        assert repo.raw_section("ai_presets") == {
            "phrase_check": {"text": {"provider": "", "model": ""}}
        }
        assert _need(answer["models"], "text")["value"] == {"provider": "", "model": ""}

    def test_a_stored_blank_choice_beats_an_older_setting(self, repo):
        repo.update_section("phrase_check", {"model": "gpt-4o"})
        section = _section("phrase_check")

        section.save(repo, {"kind": "text", "provider": "", "model": ""})

        assert _need(section.payload(repo), "text")["value"] == {
            "provider": "",
            "model": "",
        }

    def test_the_assistants_choice_is_stored_under_its_consumer_id(self, repo):
        _section("assistant").save(
            repo, {"kind": "text", "provider": "gemini", "model": "x"}
        )

        assert repo.stored_ai_preset("assistant").choice("text") == AIChoice(
            "gemini", "x"
        )

    @pytest.mark.parametrize(
        ("kind", "provider"),
        [("text", "no-such-provider"), ("stt", "gemini"), ("text", "faster_whisper")],
    )
    def test_a_provider_the_kind_cannot_use_is_refused(self, repo, kind, provider):
        answer = _section("voice_answer").save(
            repo, {"kind": kind, "provider": provider, "model": "m"}
        )

        assert provider in answer["error"]
        assert repo.raw_section("ai_presets") == {}
        assert answer["models"]["owner"] == "voice_answer"

    def test_one_of_the_users_endpoints_may_be_chosen(self, repo):
        repo.update_section(
            "llm", {"custom": {"infer": {"base_url": "http://localhost:1/v1"}}}
        )

        answer = _section("voice_answer").save(
            repo, {"kind": "stt", "provider": "custom:infer", "model": "whisper"}
        )

        assert "error" not in answer
        assert repo.stored_ai_preset("voice_answer").choice("stt") == AIChoice(
            "custom:infer", "whisper"
        )

    def test_an_endpoints_model_is_stored_with_its_mode_and_drawn_with_it(self, repo):
        repo.update_section(
            "llm", {"custom": {"infer": {"base_url": "http://localhost:1/v1"}}}
        )

        answer = _section("voice_answer").save(
            repo,
            {"kind": "stt", "provider": "custom:infer", "model": "w", "mode": "gpu"},
        )

        assert repo.stored_ai_preset("voice_answer").choice("stt") == AIChoice(
            "custom:infer", "w", "gpu"
        )
        assert _need(answer["models"], "stt")["value"] == {
            "provider": "custom:infer",
            "model": "w",
            "mode": "gpu",
        }

    @pytest.mark.parametrize(
        "data",
        [
            {"kind": "stt", "provider": "custom:infer", "model": "w", "mode": "tpu"},
            {"kind": "stt", "provider": "custom:infer", "model": "", "mode": "gpu"},
        ],
    )
    def test_a_mode_without_a_model_or_unknown_is_not_stored(self, repo, data):
        repo.update_section(
            "llm", {"custom": {"infer": {"base_url": "http://localhost:1/v1"}}}
        )

        _section("voice_answer").save(repo, data)

        assert repo.stored_ai_preset("voice_answer").choice("stt").mode == ""

    def test_a_kind_the_feature_does_not_declare_is_refused(self, repo):
        answer = _section("phrase_check").save(
            repo, {"kind": "stt", "provider": "", "model": ""}
        )

        assert answer["error"]
        assert repo.raw_section("ai_presets") == {}

    def test_another_features_and_another_kinds_choices_survive(self, repo):
        repo.set_ai_choice("smart_notes", "image", AIChoice("openai", "img"))
        voice = _section("voice_answer")
        voice.save(repo, {"kind": "text", "provider": "gemini", "model": "t"})

        voice.save(repo, {"kind": "stt", "provider": "openai", "model": ""})

        assert repo.raw_section("ai_presets") == {
            "smart_notes": {"image": {"provider": "openai", "model": "img"}},
            "voice_answer": {
                "text": {"provider": "gemini", "model": "t"},
                "stt": {"provider": "openai", "model": ""},
            },
        }


def _form(fields: list) -> list[dict]:
    from omnia.gui.shell.settings.form import panel_payload

    return panel_payload(plugin_id="x", name="X", fields=fields, values={})["fields"]


def _bool(key: str, section: str = "") -> object:
    from omnia.core.components.config.fields import ConfigField

    return ConfigField(
        key=key, label=key.title(), kind="bool", default=False, section=section
    )


def _text(key: str, section: str = "") -> object:
    from omnia.core.components.config.fields import ConfigField

    return ConfigField(
        key=key, label=key.title(), kind="text", default="", section=section
    )


class TestPlacingTheRowsInAForm:
    """Each need's model is a row of the form, beside what uses it: no section of its own."""

    def _place(self, repo, needs, fields) -> list[dict]:
        return FeatureModels("x", needs).place(_form(fields), repo)

    def test_a_need_under_a_switch_is_its_dependent_row_hidden_while_off(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("text", "Writes.", requires="feedback"),),
            [_bool("feedback", "Checking"), _text("after", "Checking")],
        )

        assert [row["key"] for row in rows] == ["feedback", "ai_presets.text", "after"]
        row = rows[1]
        assert row["control"] == "ai_model"
        assert (row["requires"], row["requiresLabel"]) == ("feedback", "Feedback")
        assert row["section"] == "Checking"

    def test_an_always_used_need_follows_its_field_in_that_fields_group(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("stt", "Hears.", after="shortcut"),),
            [_text("shortcut", "Recording"), _bool("mode", "Recording")],
        )

        assert [row["key"] for row in rows] == ["shortcut", "ai_presets.stt", "mode"]
        assert rows[1]["section"] == "Recording"
        assert "requires" not in rows[1]

    def test_a_requires_that_is_not_a_switch_places_but_never_hides(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("text", "Writes.", requires="name"),),
            [_text("name")],
        )

        assert rows[1]["key"] == "ai_presets.text"
        assert "requires" not in rows[1]

    def test_two_needs_after_one_field_keep_their_order(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("text", "a", after="a"), AINeed("image", "b", after="a")),
            [_text("a"), _text("b")],
        )

        assert [row["key"] for row in rows] == [
            "a",
            "ai_presets.text",
            "ai_presets.image",
            "b",
        ]

    def test_a_need_after_a_field_goes_ahead_of_one_placed_before_the_next(self, repo):
        """A row placed before ``b`` belongs to ``b``: one placed after ``a`` (the field
        before ``b``) is drawn ahead of it, never between it and ``b``."""
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("text", "a", before="b"), AINeed("image", "b", after="a")),
            [_text("a"), _text("b")],
        )

        assert [row["key"] for row in rows] == [
            "a",
            "ai_presets.image",
            "ai_presets.text",
            "b",
        ]

    def test_a_field_the_form_does_not_draw_costs_the_place_not_the_choice(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        rows = self._place(
            repo,
            (AINeed("text", "a", after="gone"), AINeed("image", "b")),
            [_text("a")],
        )

        assert [row["key"] for row in rows] == [
            "a",
            "ai_presets.text",
            "ai_presets.image",
        ]

    def test_a_row_carries_its_choice_words_and_both_sources(self, repo):
        from omnia.core.intelligence.providers.presets import AINeed

        repo.set_ai_choice("phrase_check", "text", AIChoice("gemini", "flash"))
        section = FeatureModels(
            "phrase_check", (AINeed("text", Text("Corrects.", "Sửa.")),)
        )
        (row,) = section.place([], repo)

        assert row["owner"] == "phrase_check"
        assert row["kind"] == "text"
        assert row["label"] == "Model"  # its only need: nothing else is meant
        assert row["value"] == {"provider": "gemini", "model": "flash"}
        # The row's line says what the feature does with it; its ⓘ, that and where Omnia's
        # default comes from.
        assert row["help"] == "Corrects."
        assert row["info"].startswith("What it is\n")
        assert "What it's for\n• Corrects." in row["info"]
        assert "AI → Settings" in row["info"]
        assert "inherit" in row["sources"]
        assert row["labels"]["inherit"] == "Omnia’s default"

    def test_a_feature_with_several_needs_names_each_by_its_kind(self, repo):
        rows = _section("voice_answer").place([], repo)

        assert [row["label"] for row in rows] == [
            "Speech model",
            "Text model",
            "Sentence embedding model",
            "Sound model",
        ]

    def test_the_rows_speak_omnias_language(self, repo):
        from omnia.core.language import i18n

        i18n.set_language("vi")

        rows = _section("voice_answer").place([], repo)

        assert [row["label"] for row in rows] == [
            "Model giọng nói",
            "Model văn bản",
            "Model nhúng câu (sentence embedding)",
            "Model âm thanh",
        ]
        assert "Mặc định của Omnia" in rows[0]["info"]

    def test_the_form_it_was_given_is_left_as_it_was(self, repo):
        fields = _form([_text("a")])

        _section("voice_answer").place(fields, repo)

        assert [row["key"] for row in fields] == ["a"]

    def test_voice_answer_places_speech_first_in_recognition_and_text_under_feedback(
        self, repo
    ):
        from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin

        rows = _section("voice_answer").place(
            _form(VoiceAnswerPlugin().config_schema()), repo
        )
        keys = [row["key"] for row in rows]

        # The first row of Recognition, right after Listening's last; it opens the group, so
        # it carries the group's own line.
        speech = rows[keys.index("ai_presets.stt")]
        assert keys[keys.index("ai_presets.stt") + 1] == "hint_strength"
        assert keys[keys.index("ai_presets.stt") - 1] == "done_next_after_seconds"
        assert speech["section"] == "Recognition"
        assert speech["sectionHelp"] == rows[keys.index("hint_strength")]["sectionHelp"]
        assert keys[keys.index("llm_feedback") + 1] == "ai_presets.text"
        text = rows[keys.index("ai_presets.text")]
        assert text["requires"] == "llm_feedback"

    def test_voice_answer_places_its_sound_model_under_speak_aloud(self, repo):
        from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin

        rows = _section("voice_answer").place(
            _form(VoiceAnswerPlugin().config_schema()), repo
        )
        keys = [row["key"] for row in rows]

        # After Make missing sounds, on its Sounds tab (TODO 83); but the parent switch's
        # child, not Make missing sounds': the prompt is spoken by it too, so it must act with
        # only "Ask for an item aloud" on.
        assert keys[keys.index("done_aloud_make_sounds") + 1] == "ai_presets.tts"
        row = rows[keys.index("ai_presets.tts")]
        assert row["requires"] == "done_aloud"
        assert row["requiresLabel"] == "Speak aloud with the items"
        assert (row["view"], row["viewValue"], row["subtab"]) == (
            "mode",
            "answer",
            "sounds",
        )
        assert (row["kind"], row["label"]) == ("tts", "Sound model")

    def test_voice_answer_places_sentence_embedding_under_the_meaning_check(self, repo):
        from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin

        rows = _section("voice_answer").place(
            _form(VoiceAnswerPlugin().config_schema()), repo
        )
        keys = [row["key"] for row in rows]

        assert keys[keys.index("semantic_check") + 1] == "ai_presets.embeddings"
        row = rows[keys.index("ai_presets.embeddings")]
        # Shown only while the meaning check is on, in its group, like the feedback's model.
        assert row["requires"] == "semantic_check"
        assert row["requiresLabel"] == "Also check meaning"
        assert row["section"] == rows[keys.index("semantic_check")]["section"]
        assert (row["kind"], row["label"]) == ("embeddings", "Sentence embedding model")


class TestASentenceEmbeddingChoice:
    """Voice Answer's meaning-check model: endpoints only, Omnia's default first."""

    @pytest.fixture
    def endpoint(self, repo):
        repo.add_custom_provider("llm", "gpu")
        repo.set_provider_fields(
            "llm",
            "custom:gpu",
            [
                ("base_url", "text", "http://gpu.example/v1"),
                ("embedding_model", "text", "minilm"),
                ("embedding_mode", "text", "cpu"),
            ],
        )
        return "custom:gpu"

    def test_it_offers_the_endpoints_alone_and_says_omnias_default(
        self, repo, endpoint
    ):
        repo.update_section("embeddings", {"provider": endpoint})

        need = _need(_section("voice_answer").payload(repo), "embeddings")

        assert need["label"] == "Sentence embedding"
        assert need["value"] == {"provider": "", "model": ""}
        (offered,) = need["sources"]["providers"]
        assert (offered["id"], offered["live"]) == (endpoint, True)
        assert [m["value"] for m in offered["models"]] == ["minilm"]
        assert need["sources"]["kind"] == "embeddings"
        assert need["sources"]["inherit"]["label"] == (
            "Omnia’s default — gpu · minilm · CPU"
        )

    def test_an_endpoints_model_is_stored_with_its_mode(self, repo, endpoint):
        answer = _section("voice_answer").save(
            repo,
            {"kind": "embeddings", "provider": endpoint, "model": "bge", "mode": "gpu"},
        )

        assert "error" not in answer
        assert repo.stored_ai_preset("voice_answer").choice("embeddings") == AIChoice(
            endpoint, "bge", "gpu"
        )

    def test_a_shipped_provider_is_refused(self, repo, endpoint):
        answer = _section("voice_answer").save(
            repo, {"kind": "embeddings", "provider": "openai", "model": "x"}
        )

        assert "error" in answer
        assert repo.raw_section("ai_presets") == {}


class TestARenamedEndpoint:
    """A synced preset pinned to omnia-llm's endpoint id, after the rename (ADR-010)."""

    @pytest.fixture
    def renamed(self, repo):
        repo.add_custom_provider("llm", "omnia-llm (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-llm (local)",
            [("base_url", "text", "http://127.0.0.1:8771/v1")],
        )
        repo.set_ai_choice(
            "voice_answer",
            "stt",
            AIChoice("custom:omnia-llm (local)", "whisper-small.en"),
        )
        repo.rename_custom_provider(
            "llm", "custom:omnia-llm (local)", "omnia-infer (local)"
        )
        return repo

    def test_it_is_drawn_as_the_endpoint_it_now_is(self, renamed):
        stt = _need(_section("voice_answer").payload(renamed), "stt")

        assert stt["value"] == {
            "provider": "custom:omnia-infer (local)",
            "model": "whisper-small.en",
        }

    def test_saving_its_former_id_is_accepted_as_the_endpoint(self, renamed):
        answer = _section("voice_answer").save(
            renamed,
            {"kind": "stt", "provider": "custom:omnia-llm (local)", "model": "w"},
        )

        assert "error" not in answer
        stored = renamed.ai_preset("voice_answer").choice("stt").to_raw()
        assert stored == {"provider": "custom:omnia-infer (local)", "model": "w"}


def _add_local_endpoint(repo, label: str = "omnia-infer (local)") -> str:
    repo.add_custom_provider("llm", label)
    repo.set_provider_fields(
        "llm",
        f"custom:{label}",
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "k" * 20),
            ("runtime", "text", "omnia_infer"),
        ],
    )
    return f"custom:{label}"


class TestAStoredChoiceOfADeletedEngine:
    """A stored ``faster_whisper`` choice is never shown as "faster_whisper (saved)"."""

    def test_it_is_shown_as_the_endpoint_model_the_hub_reads_it_as(self, repo):
        endpoint = _add_local_endpoint(repo)
        repo.set_ai_choice("voice_answer", "stt", AIChoice("faster_whisper", "tiny"))

        need = _need(_section("voice_answer").payload(repo), "stt")

        assert need["value"]["provider"] == endpoint
        assert need["value"]["model"] == "whisper-tiny"
        assert endpoint in [p["id"] for p in need["sources"]["providers"]]

    def test_without_a_local_endpoint_it_is_handed_on_as_stored(self, repo):
        # The picker shows it as Omnia's default; the stored pair is never rewritten by it.
        repo.set_ai_choice("voice_answer", "stt", AIChoice("faster_whisper", "tiny"))

        need = _need(_section("voice_answer").payload(repo), "stt")
        (row,) = [
            row
            for row in _section("voice_answer").place([], repo)
            if row.get("kind") == "stt"
        ]

        assert need["value"] == {"provider": "faster_whisper", "model": "tiny"}
        assert row["value"] == {"provider": "faster_whisper", "model": "tiny"}
        assert "faster_whisper" not in [p["id"] for p in need["sources"]["providers"]]

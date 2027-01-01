"""Voice Answer's settings form: the language dropdown, its groups and its dependent fields.

What the learner sees is decided by the model's declarations (``Field(choices=, section=,
requires=, step=)``) and drawn by the generic panel, so it is checked through the same path the
settings page takes: the plugin's schema, then the panel payload.
"""

from __future__ import annotations

from itertools import groupby

import pytest
from pydantic import ValidationError

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeSettings,
    OverrideCompletion,
)
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.listening.endpointing import NoiseHandling
from omnia.core.language import i18n
from omnia.gui.shell.settings.form import panel_payload
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.answer_side.overlap import (
    OverlapLine,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer


def _rows(*, for_scope: bool = False, **values: object) -> dict[str, dict]:
    plugin = VoiceAnswerPlugin()
    payload = panel_payload(
        plugin_id=plugin.id,
        name=plugin.name,
        fields=plugin.config_schema(),
        values={**VoiceAnswerSettings().dict(), **values},
        for_scope=for_scope,
    )
    return {row["key"]: row for row in payload["fields"]}


class TestTheLanguageIsADropdown:
    def test_it_offers_detect_first_then_the_languages(self):
        row = _rows()["language"]

        assert row["control"] == "dropdown"
        assert row["choices"][0] == ""
        assert row["choiceLabels"][0] == "Detect automatically"
        assert row["choiceLabels"][row["choices"].index("en")] == "English"

    def test_the_stored_code_is_what_is_selected(self):
        assert _rows(language="vi")["language"]["value"] == "vi"

    def test_a_code_it_does_not_offer_is_kept_and_shown_as_itself(self):
        row = _rows(language="yue")["language"]

        assert row["value"] == "yue"
        assert row["choices"][-1] == "yue"
        assert row["choiceLabels"][-1] == "yue"

    def test_such_a_code_still_loads(self):
        # ADR-010: the dropdown is presentation; another build's value is never refused.
        assert VoiceAnswerSettings(language="yue").language == "yue"

    def test_the_names_follow_the_language(self):
        i18n.set_language("vi")

        row = _rows()["language"]

        assert row["choiceLabels"][0] == "Tự nhận ra"
        assert row["choiceLabels"][row["choices"].index("en")] == "Tiếng Anh"


class TestTheForm:
    def test_the_fields_are_grouped_in_order(self):
        sections = [row["section"] for row in _rows().values()]

        # Five sections in the order a take flows, Grading's four sub-groups inside it
        # (TODO 49), every title in sentence case: Answer match and Key phrases first, then
        # Grade spoken answers (a Grading row) and its two children (TODO 52).
        assert [name for name, _ in groupby(sections)] == [
            "Listening",
            "Recognition",
            "The card's answer",
            "Answer match",
            "Key phrases",
            "Grading",
            "Spoken score",
            "Grade bands",
            "After answering",
        ]

    def test_grading_holds_its_four_sub_groups(self):
        rows = _rows()

        sub_groups = ("Answer match", "Key phrases", "Spoken score", "Grade bands")
        # Every row of every sub-group, not only the last one of each.
        inside = [row for row in rows.values() if row["section"] in sub_groups]
        assert {row["section"] for row in inside} == set(sub_groups)
        assert {row.get("within", "") for row in inside} == {"Grading"}

    def test_each_group_holds_its_settings_in_order(self):
        rows = _rows()

        def of(section: str) -> list[str]:
            return [key for key, row in rows.items() if row["section"] == section]

        assert of("Listening") == [
            "shortcut",
            "show_button",
            "language",
            "microphone",
            # What is done when the microphone is a Bluetooth headset, at Microphone's level.
            "bluetooth_headset",
            "noise_handling",
            "voice_strictness",
            "vad_model",
            "speech_threshold",
            "mode",
            "question_overlap",
            "listen_after_seconds",
            "end_silence_seconds",
            "start_timeout_seconds",
            "listen_again",
            "listen_again_times",
            "max_duration_seconds",
            "sensitivity",
            # The answer side: its panel, the verdict, moving on after it, then "done", the
            # fallback.
            "answer_panel",
            "say_verdict",
            "verdict_pause_seconds",
            "verdict_when_correct",
            "move_on_when_right",
            "say_again_when_wrong",
            "say_again_tries",
            "say_again_practise",
            # Round 1's own (its switch first), then how both rounds listen.
            "done_enabled",
            "done_answer_by",
            "done_typed_reviews",
            "done_over_audio",
            "done_items",
            "done_tries",
            "done_word_forms",
            "done_word_too",
            "done_mode",
            "done_listen_after_seconds",
            "done_end_silence_seconds",
            "done_sensitivity",
            "done_idle_minutes",
            "answer_by_shortcut",
            "done2_enabled",
            "done2_when",
            "done2_answer_by",
            "done2_typed_reviews",
            "done2_over_audio",
            "done2_items",
            "done2_tries",
            "done2_word_forms",
            "done2_word_too",
            # How both rounds speak (TODO 58), and the items' sounds.
            "done_aloud",
            "done_aloud_ask",
            "done_aloud_result",
            "done_aloud_item",
            "done_aloud_make_sounds",
            # What follows a try, on the Advanced sub-tab (ADR-156).
            "retry_told_by",
            "speak_at_once",
            "done_next_after_seconds",
        ]
        assert of("Recognition") == [
            "hint_strength",
            "scoring_method",
            "scoring_model",
            "sounds_scoring_model",
            "acoustic_ratio",
            "context_fields",
            "lead_in_fields",
            "neighbours",
            "ignore_speech_case",
        ]
        assert of("The card's answer") == ["answer_fields", "key_phrases_field"]
        assert of("Grading") == ["grade_from_coverage"]
        assert of("Answer match") == [
            "word_match",
            "word_sound",
            "word_sound_share",
            "match_strategy",
            "match_coverage",
            "max_attempts",
            "extra_token_cap",
            "stem",
        ]
        assert of("Key phrases") == [
            "phrase_threshold",
            "semantic_check",
            "semantic_threshold",
        ]
        assert of("Spoken score") == [
            "grace_seconds",
            "slow_floor",
            "hesitation_cost",
            "self_correction_penalty",
            "penalty_per_try",
        ]
        assert of("Grade bands") == ["good_from"]
        assert of("After answering") == [
            "submit_after_transcribing",
            "on_silence",
            "check_shortcut",
            "llm_feedback",
        ]

    def test_the_mode_row_switches_between_the_question_and_the_answer(self):
        rows = _rows()

        assert rows["mode"]["views"] == {
            "options": ["question", "answer"],
            "labels": ["On the question", "On the answer"],
            # TODO 82: "On the answer" in sub-tabs, four dimmed by their switch.
            "subtabs": {
                "answer": [
                    {
                        "name": "your_answer",
                        "label": "Your answer",
                        "switch": "",
                        "hides": False,
                    },
                    {
                        "name": "both_rounds",
                        "label": "Both rounds",
                        "switch": "done_enabled",
                        "hides": True,
                    },
                    {
                        "name": "move_on",
                        "label": "Round 1",
                        "switch": "done_enabled",
                        "hides": False,
                    },
                    {
                        "name": "round_2",
                        "label": "Round 2",
                        "switch": "done2_enabled",
                        "hides": False,
                    },
                    {
                        "name": "sounds",
                        "label": "Sounds",
                        "switch": "done_aloud",
                        "hides": False,
                    },
                    {
                        "name": "advanced",
                        "label": "Advanced",
                        "switch": "",
                        "hides": False,
                    },
                ]
            },
        }
        assert {
            key: row["viewValue"]
            for key, row in rows.items()
            if row.get("view") == "mode"
        } == {
            "question_overlap": "question",
            "listen_after_seconds": "question",
            "end_silence_seconds": "question",
            "start_timeout_seconds": "question",
            "listen_again": "question",
            "listen_again_times": "question",
            "max_duration_seconds": "question",
            "sensitivity": "question",
            "answer_panel": "answer",
            "say_verdict": "answer",
            "verdict_pause_seconds": "answer",
            "verdict_when_correct": "answer",
            "move_on_when_right": "answer",
            "say_again_when_wrong": "answer",
            "say_again_tries": "answer",
            "say_again_practise": "answer",
            "done_enabled": "answer",
            "done_items": "answer",
            "done_tries": "answer",
            "done_word_forms": "answer",
            "done_word_too": "answer",
            "done2_enabled": "answer",
            "done2_when": "answer",
            "done2_answer_by": "answer",
            "done2_typed_reviews": "answer",
            "done2_over_audio": "answer",
            "done2_items": "answer",
            "done2_tries": "answer",
            "done2_word_forms": "answer",
            "done2_word_too": "answer",
            "done_aloud": "answer",
            "done_aloud_ask": "answer",
            "done_aloud_result": "answer",
            "done_aloud_item": "answer",
            "done_aloud_make_sounds": "answer",
            "done_mode": "answer",
            "done_answer_by": "answer",
            "done_typed_reviews": "answer",
            "done_over_audio": "answer",
            "answer_by_shortcut": "answer",
            "done_listen_after_seconds": "answer",
            "done_end_silence_seconds": "answer",
            "done_sensitivity": "answer",
            "done_idle_minutes": "answer",
            "retry_told_by": "answer",
            "speak_at_once": "answer",
            "done_next_after_seconds": "answer",
        }

    def test_each_row_on_the_answer_is_on_its_sub_tab(self):
        """TODO 82: the first answer's result, moving on by a word (what both rounds
        share, then each round's own), and the items' sounds; the question's rows have no sub-tab.
        """
        rows = _rows()
        tabs: dict[str, list[str]] = {}
        for key, row in rows.items():
            if row.get("view") == "mode":
                tabs.setdefault(row.get("subtab", ""), []).append(key)

        assert tabs["your_answer"] == [
            "answer_panel",
            "say_verdict",
            "verdict_pause_seconds",
            "verdict_when_correct",
            "move_on_when_right",
            "say_again_when_wrong",
            "say_again_tries",
            "say_again_practise",
        ]
        assert tabs["both_rounds"] == [
            "done_mode",
            "done_listen_after_seconds",
            "done_end_silence_seconds",
            "done_sensitivity",
            "done_idle_minutes",
            "answer_by_shortcut",
            "done_aloud",
            "done_aloud_ask",
            "done_aloud_result",
            "done_aloud_item",
        ]
        assert tabs["move_on"] == [
            "done_enabled",
            "done_answer_by",
            "done_typed_reviews",
            "done_over_audio",
            "done_items",
            "done_tries",
            "done_word_forms",
            "done_word_too",
        ]
        assert tabs["round_2"] == [
            "done2_enabled",
            "done2_when",
            "done2_answer_by",
            "done2_typed_reviews",
            "done2_over_audio",
            "done2_items",
            "done2_tries",
            "done2_word_forms",
            "done2_word_too",
        ]
        assert tabs["sounds"] == ["done_aloud_make_sounds"]
        assert tabs["advanced"] == [
            "retry_told_by",
            "speak_at_once",
            "done_next_after_seconds",
        ]
        assert all(
            rows[key]["viewValue"] == "question" for key in tabs[""]
        ), "only the question's rows have no sub-tab"
        # The tick boxes and the joined wait are drawn on their switch's row, on its tab.
        assert rows["say_again_when_wrong"]["companion"]["key"] == "say_again_overlap"
        assert "companion" not in rows["done_enabled"]
        assert rows["done_aloud_ask"]["inline"]["key"] == "done_aloud_ask_pause_seconds"

    def test_the_view_names_follow_the_language(self):
        i18n.set_language("vi")

        views = _rows()["mode"]["views"]
        assert views["labels"] == ["Ở câu hỏi", "Ở đáp án"]
        assert [tab["label"] for tab in views["subtabs"]["answer"]] == [
            "Câu trả lời của bạn",
            "Cả hai lượt",
            "Lượt 1",
            "Lượt 2",
            "Âm thanh",
            "Nâng cao",
        ]

    def test_what_follows_a_try_speaks_and_opens_at_once_by_default(self):
        settings = VoiceAnswerSettings(done_overlap=True)  # an older build's tick

        assert (settings.retry_told_by, settings.speak_at_once) == ("voice", True)
        rows = _rows()
        assert rows["retry_told_by"]["choiceLabels"] == ["Short tone", "Voice"]
        for key in ("retry_told_by", "speak_at_once"):
            assert "Your answer to the question" in str(rows[key])

    def test_saying_done_is_off_until_switched_on(self):
        settings = VoiceAnswerSettings()

        assert (settings.done_enabled, settings.done_mode) == (False, "auto")
        assert settings.done_idle_minutes == 5

    def test_no_items_move_on_and_done_does_by_default(self):
        settings = VoiceAnswerSettings()

        assert (settings.done_items, settings.done_word_too) == ([], True)

    def test_the_items_row_lists_fields_with_their_rules_on_a_note_type_only(self):
        (field,) = [
            field
            for field in VoiceAnswerPlugin().config_schema()
            if field.key == "done_items"
        ]

        assert (field.kind, field.rules_folder) == ("item_sources", "voice_answer")
        assert field.scoped_only and field.per_note_type

    @pytest.mark.parametrize(
        ("stored", "read"),
        [
            ([{"field": "Synonyms"}, "Antonyms", 3], [{"field": "Synonyms"}]),
            ("Synonyms", []),
            ({"field": "Synonyms"}, []),
            (None, []),
        ],
    )
    def test_the_items_keep_only_the_tables_of_a_list(self, stored, read):
        assert VoiceAnswerSettings(done_items=stored).done_items == read

    def test_each_group_says_its_role_in_one_line(self):
        rows = _rows()

        assert all(row.get("sectionHelp") for row in rows.values())
        i18n.set_language("vi")
        assert all(row.get("sectionHelp") for row in _rows().values())

    def test_the_two_matchings_and_the_spoken_score_fold_away(self):
        rows = _rows()

        assert rows["word_match"]["collapsible"]
        assert rows["phrase_threshold"]["collapsible"]
        assert rows["grace_seconds"]["collapsible"]
        assert not rows["good_from"].get("collapsible")
        assert not rows["grade_from_coverage"].get("collapsible")

    def test_the_key_phrases_group_says_it_decides_the_spoken_verdict(self):
        info = _rows()["phrase_threshold"]["sectionInfo"]

        assert "spoken verdict" in info

    def test_how_noise_is_handled_is_three_tabs_none_greyed(self):
        row = _rows()["noise_handling"]

        assert (row["control"], row["tabs"]) == ("segmented", True)
        assert row["choices"] == ["standard", "robust", "neural"]
        assert row["choiceLabels"] == ["Standard", "Robust", "AI"]
        assert not any(row.get("choiceUnavailable", []))
        assert "omnia-infer" in row["choiceHelp"][2] and "delay" in row["choiceHelp"][2]

    def test_the_ai_tab_offers_its_models_download(self):
        assert _rows()["vad_model"]["action"] == "Download a model…"

    def test_each_dependent_field_names_its_switch(self):
        rows = _rows()

        assert {
            key: (row["requires"], row.get("requiresValue", ""))
            for key, row in rows.items()
            if "requires" in row
        } == {
            "question_overlap": ("mode", "auto"),
            "listen_after_seconds": ("mode", "auto"),
            "start_timeout_seconds": ("mode", "auto"),
            "listen_again": ("mode", "auto"),
            "listen_again_times": ("listen_again", ""),
            "end_silence_seconds": ("mode", "auto"),
            "max_duration_seconds": ("mode", "auto"),
            "sensitivity": ("mode", "auto"),
            "voice_strictness": ("noise_handling", "robust"),
            "word_sound_share": ("word_sound", "ipa"),
            "vad_model": ("noise_handling", "neural"),
            "speech_threshold": ("noise_handling", "neural"),
            "done_items": ("done_enabled", ""),
            "done_tries": ("done_enabled", ""),
            "done_word_forms": ("done_enabled", ""),
            "done_word_too": ("done_enabled", ""),
            "done2_enabled": ("done_enabled", ""),
            "done2_when": ("done2_enabled", ""),
            "done2_answer_by": ("done2_enabled", ""),
            "done2_typed_reviews": ("done2_answer_by", "auto"),
            "done2_over_audio": ("done2_enabled", ""),
            "done2_items": ("done2_enabled", ""),
            "done2_tries": ("done2_enabled", ""),
            "done2_word_forms": ("done2_enabled", ""),
            "done2_word_too": ("done2_enabled", ""),
            "done_aloud": ("done_enabled", ""),
            "done_aloud_ask": ("done_aloud", ""),
            "done_aloud_result": ("done_aloud", ""),
            "done_aloud_item": ("done_aloud_result", ""),
            "done_aloud_make_sounds": ("done_aloud_result", ""),
            "done_mode": ("done_enabled", ""),
            "done_answer_by": ("done_enabled", ""),
            "done_typed_reviews": ("done_answer_by", "auto"),
            "done_over_audio": ("done_enabled", ""),
            "answer_by_shortcut": ("done_enabled", ""),
            "done_listen_after_seconds": ("done_mode", "auto"),
            "done_end_silence_seconds": ("done_enabled", ""),
            "done_sensitivity": ("done_enabled", ""),
            "done_idle_minutes": ("done_enabled", ""),
            "acoustic_ratio": ("hint_strength", "acoustic|word_list"),
            "scoring_method": ("hint_strength", "acoustic|word_list"),
            "context_fields": ("hint_strength", "light"),
            "lead_in_fields": ("hint_strength", "lead_in"),
            "neighbours": ("hint_strength", "sound_alikes"),
            "semantic_threshold": ("semantic_check", ""),
            "say_again_tries": ("say_again_when_wrong", ""),
            "say_again_practise": ("say_again_when_wrong", ""),
            "max_attempts": ("match_strategy", "tolerant"),
            "match_coverage": ("match_strategy", "tolerant"),
            "extra_token_cap": ("match_strategy", "tolerant"),
            "self_correction_penalty": ("grade_from_coverage", ""),
            "good_from": ("grade_from_coverage", ""),
            "penalty_per_try": ("self_correction_penalty", ""),
            "on_silence": ("submit_after_transcribing", ""),
            "verdict_pause_seconds": ("say_verdict", ""),
            "verdict_when_correct": ("say_verdict", ""),
            "grace_seconds": ("grade_from_coverage", ""),
            "slow_floor": ("grade_from_coverage", ""),
            "hesitation_cost": ("grade_from_coverage", ""),
            "scoring_model": ("scoring_method", "words"),
            "sounds_scoring_model": ("scoring_method", "sounds"),
        }

    def test_the_top_of_the_meaning_scale_is_on_the_grid(self):
        # Tenths stop at 0.9 on a 0.3–0.95 scale; twentieths land on 0.95 exactly.
        row = _rows()["semantic_threshold"]

        assert row["step"] == 0.05
        assert round(row["max"] / row["step"], 9) == 19


class TestTheAnswerPanelRow:
    """ "Answer panel": three tabs, first on "On the answer" › "Your answer", Full by default."""

    def test_it_is_three_tabs_full_by_default(self):
        row = _rows()["answer_panel"]

        assert (row["label"], row["control"], row["value"]) == (
            "Answer panel",
            "segmented",
            "full",
        )
        assert row["choices"] == ["full", "compact", "off"]
        assert row["choiceLabels"] == ["Full", "Compact", "Off"]
        assert VoiceAnswerSettings().answer_panel == "full"

    def test_it_reads_in_vietnamese_too(self):
        i18n.set_language("vi")

        row = _rows()["answer_panel"]

        assert row["label"] == "Khung câu trả lời"
        assert row["choiceLabels"] == ["Đầy đủ", "Gọn", "Tắt"]

    def test_it_heads_the_your_answer_tab(self):
        row = _rows()["answer_panel"]

        assert (row["section"], row["view"], row["viewValue"]) == (
            "Listening",
            "mode",
            "answer",
        )
        assert row.get("subtab", "your_answer") == "your_answer"
        assert "requires" not in row

    def test_its_info_says_what_each_tab_draws(self):
        info = _rows()["answer_panel"]["info"]

        assert "Compact: only You said" in info
        assert "More opens the full panel" in info
        assert "Off: no panel, and the AI is not asked" in info

    def test_a_note_type_or_a_card_has_its_own(self):
        section = {
            OVERRIDES_KEY: {
                "1": {
                    "name": "Vocabulary",
                    "values": {"answer_panel": "compact"},
                    "cards": {"Spell": {"values": {"answer_panel": "off"}}},
                }
            }
        }
        scoped = NoteTypeSettings(VoiceAnswerSettings, section)

        assert scoped.for_note_type(1).answer_panel == "compact"
        assert scoped.for_note_type(1, "Spell").answer_panel == "off"
        assert scoped.for_note_type(2).answer_panel == "full"

    def test_a_panel_this_build_does_not_offer_still_loads(self):
        # ADR-010: the view draws an unknown one as Full.
        assert VoiceAnswerSettings(answer_panel="tiny").answer_panel == "tiny"


class TestTheBluetoothHeadsetRow:
    """What is done when the microphone is a Bluetooth headset the speakers are too: right under
    Microphone, at its level, three tabs, this computer's own, with Wait's row under Wait.
    """

    def test_it_sits_right_under_the_microphone_at_its_level(self):
        rows = _rows()
        keys = list(rows)

        at = keys.index("microphone")
        assert keys[at + 1 : at + 3] == ["bluetooth_headset", "noise_handling"]
        # A sibling of Microphone: no switch frees it, no view holds it.
        for key in ("microphone", "bluetooth_headset"):
            assert rows[key]["section"] == "Listening"
            assert "requires" not in rows[key] and "view" not in rows[key]

    def test_it_is_two_tabs_waiting_by_default(self):
        row = _rows()["bluetooth_headset"]

        assert (row["label"], row["control"], row["value"]) == (
            "Bluetooth headset",
            "segmented",
            "wait",
        )
        assert row["choices"] == ["wait", "keep_open"]
        assert row["choiceLabels"] == ["Wait for the switch", "Keep the mic open"]
        # Tabs, not cards: what each one does is behind the row's ⓘ.
        assert "choiceHelp" not in row
        assert "Keep the mic open:" in row["info"]

    def test_it_reads_in_vietnamese_too(self):
        i18n.set_language("vi")

        row = _rows()["bluetooth_headset"]

        assert row["label"] == "Tai nghe Bluetooth"
        assert row["choiceLabels"] == ["Chờ chuyển xong", "Giữ micro mở"]

    def test_it_belongs_to_this_computer_like_the_microphone(self):
        rows = _rows()

        assert all(
            rows[key].get("perMachine") for key in ("microphone", "bluetooth_headset")
        )

    def test_wait_for_the_switch_has_nothing_to_set(self):
        # It waits on its own until the headset is back: no row of its own, no stored key.
        assert "headset_wait_seconds" not in _rows()
        assert "headset_wait_seconds" not in VoiceAnswerSettings.__fields__

    def test_each_choice_is_kept(self):
        for mode in ("wait", "keep_open"):
            assert VoiceAnswerSettings(bluetooth_headset=mode).bluetooth_headset == mode

    def test_a_stored_off_reads_as_waiting(self):
        # Off is gone: Wait already does nothing without a shared headset or a switch.
        for stored in ("off", "anything"):
            settings = VoiceAnswerSettings(bluetooth_headset=stored)
            assert settings.bluetooth_headset == "wait"

    def test_its_line_says_whether_the_two_are_one_headset(self, monkeypatch):
        from omnia.core.intelligence.speech.audio.headset import HeadsetProbe

        seen: list[str] = []

        def shared(_probe, microphone: str = "") -> str:
            seen.append(microphone)
            return "AeroPhones X2" if not microphone else ""

        monkeypatch.setattr(HeadsetProbe, "shared", shared)

        same = _rows()["bluetooth_headset"]["status"]
        other = _rows(microphone="MacBook Air Microphone")["bluetooth_headset"][
            "status"
        ]

        assert same.endswith("the same Bluetooth headset: AeroPhones X2")
        assert other.endswith("different devices — nothing to do")
        assert seen == ["", "MacBook Air Microphone"]

    def test_without_devices_to_read_there_is_no_line(self, monkeypatch):
        import sys

        # Headless: Qt is not there, so nothing can be told.
        monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", None)

        assert "status" not in _rows()["bluetooth_headset"]


class TestTheMeaningCheck:
    """Its model is no longer only a local one: it is chosen just below the switch."""

    def test_it_is_titled_without_a_local_model_in_both_languages(self):
        assert _rows()["semantic_check"]["label"] == "Also check meaning"
        i18n.set_language("vi")
        assert _rows()["semantic_check"]["label"] == "Kiểm tra cả nghĩa"

    def test_it_says_its_model_is_chosen_just_below_in_both_languages(self):
        field = VoiceAnswerSettings.__fields__["semantic_check"].field_info
        description = field.description

        assert "chosen just below once this is on" in description
        assert "chọn ngay bên dưới khi mục này được bật" in description.vi
        assert "🔑" not in description


class TestTheCardSettings:
    """What the old per-note-type map held is now part of the settings every scope has."""

    def test_their_blanks_say_what_they_mean(self):
        rows = _rows(for_scope=True)

        assert rows["answer_fields"]["control"] == "fields_picker"
        assert rows["answer_fields"]["blankLabel"] == "Detect from the card"
        assert rows["key_phrases_field"]["control"] == "field_picker"
        assert (
            rows["key_phrases_field"]["options"][0]["label"] == "Detect from the card"
        )
        assert rows["language"]["label"] == "Language you answer in"

    def test_the_field_settings_have_no_global_value(self):
        # Every note type: no field to pick, a line pointing to Note types / cards instead.
        rows = _rows()

        for key in ("answer_fields", "key_phrases_field"):
            assert rows[key]["control"] == "scope_note"
            assert rows[key]["note"].startswith("Pick a note type / card")

    def test_a_stored_global_field_value_is_never_read(self):
        settings = NoteTypeSettings(
            VoiceAnswerSettings,
            {"answer_fields": "Back, Say", "key_phrases_field": "Points"},
        ).base

        assert (settings.answer_fields, settings.key_phrases_field) == ("", "")

    def test_ai_feedback_is_in_after_answering_itself(self):
        rows = _rows()

        assert rows["llm_feedback"]["section"] == "After answering"
        assert not rows["llm_feedback"].get("collapsible")
        assert not rows["submit_after_transcribing"].get("collapsible")

    def test_after_transcribing_keeps_its_words(self):
        rows = _rows()
        parent, child = rows["submit_after_transcribing"], rows["on_silence"]

        assert (parent["label"], parent["value"]) == (
            "Show the answer after transcribing",
            True,
        )
        assert "press Enter (or Show Answer) yourself" in parent["info"]
        assert (child["label"], child["value"]) == (
            "When still nothing is heard",
            "show",
        )
        assert child["choices"] == ["show", "stay"]
        assert child["choiceLabels"][1] == "Stay on the question"

    def test_the_defaults_answer_every_card_by_voice(self):
        settings = VoiceAnswerSettings()

        assert (
            settings.answer_fields,
            settings.key_phrases_field,
            settings.stem,
            settings.submit_after_transcribing,
            settings.on_silence,
        ) == ("", "", True, True, "show")


#: Read once at enable, for every card, or a model: never a note type's or a card's own.
#: This computer's microphone, and what is done when it is a Bluetooth headset, are per
#: machine, never per note type.
_PER_MACHINE = {"microphone", "bluetooth_headset"}
#: A model is one choice for every note type (ADR-090): the voice-activity and Scoring models.
_GLOBAL_ONLY = {
    "shortcut",
    "show_button",
    "check_shortcut",
    "answer_by_shortcut",
    "vad_model",
    "scoring_model",
    "sounds_scoring_model",
} | _PER_MACHINE


class TestEverythingPerCardIsScopable:
    """The whole block may differ per note type and card (Note types / cards)."""

    def test_every_drawn_setting_but_the_global_ones_is_scopable(self):
        drawn = {key for key, row in _rows().items()}
        scopable = NoteTypeSettings.overridable_keys(VoiceAnswerSettings)

        # The bands track is drawn as its lead; its members are scopable with it.
        assert drawn - scopable == _GLOBAL_ONLY
        assert {"hard_from", "easy_from"} <= scopable

    def test_a_note_type_reads_its_own_noise_handling(self):
        # A noisy commute deck listens Robust; the rest of the collection stays Standard.
        section = {
            "noise_handling": "standard",
            OVERRIDES_KEY: {
                "42": {
                    "name": "Commute",
                    "values": {"noise_handling": "robust", "voice_strictness": "high"},
                }
            },
        }
        settings = NoteTypeSettings(VoiceAnswerSettings, section)

        commute = settings.for_note_type(42)
        assert (commute.noise_handling, commute.voice_strictness) == ("robust", "high")
        assert settings.for_note_type(7).noise_handling == "standard"

    def test_the_button_is_offered(self):
        from omnia.gui.shell.settings.note_types.listing import NoteTypeListing

        repo = type("Repo", (), {"raw_section": lambda self, _id: {}})()
        plugin = VoiceAnswerPlugin()
        plugin.id = "voice_answer"

        assert NoteTypeListing.badge(plugin, repo) == 0


class TestTheSpokenScore:
    """Folded inside Grading: speed, then hesitation beside self-correction."""

    def test_its_rows_fold_inside_grading(self):
        rows = _rows()
        spoken = [key for key, row in rows.items() if row["section"] == "Spoken score"]

        assert spoken == [
            "grace_seconds",
            "slow_floor",
            "hesitation_cost",
            "self_correction_penalty",
            "penalty_per_try",
        ]
        assert all(rows[key]["collapsible"] for key in spoken)
        assert all(rows[key]["within"] == "Grading" for key in spoken)

    def test_its_info_gives_the_formula_with_an_example(self):
        row = _rows()["grace_seconds"]

        assert (
            "score = correctness × speed × (1 − hesitation) × (1 − self-correction)"
            in row["sectionInfo"]
        )
        assert "= 83% → Good" in row["sectionInfo"]

    def test_grace_and_hesitation_each_carry_their_second_number(self):
        rows = _rows()

        assert (
            rows["grace_seconds"]["inline"]["key"] == "grace_per_extra_phrase_seconds"
        )
        assert rows["hesitation_cost"]["inline"]["key"] == "hesitation_cap"
        assert rows["hesitation_cost"]["inline"]["joiner"] == "per hesitation, at most"
        assert (
            rows["hesitation_cost"]["inline"]["inline"]["key"]
            == "hesitation_long_pause_seconds"
        )
        assert (
            rows["hesitation_cost"]["value"],
            rows["hesitation_cost"]["inline"]["value"],
        ) == (
            0.05,
            0.15,
        )

    def test_every_row_explains_itself_with_an_example(self):
        rows = _rows()

        assert "3.5 s" in rows["grace_seconds"]["info"]
        assert "× 0.88" in rows["slow_floor"]["info"]
        assert "−5%" in rows["hesitation_cost"]["info"]
        assert "0%: hesitation is left out" in rows["hesitation_cost"]["info"]
        assert (
            "min(cap, max(0, hesitations − key phrases) × cost)"
            in rows["hesitation_cost"]["info"]
        )
        assert "1.6 s" in rows["hesitation_cost"]["info"]

    def test_the_removed_settings_are_gone(self):
        assert not set(VoiceAnswerSettings.__fields__) & {
            "graded_correctness",
            "phrase_credit_floor",
            "score_speed",
            "score_hesitation",
            "self_correction_per_phrase",
            "position",
            "note_types",
        }
        assert not set(_rows()) & {
            "graded_correctness",
            "phrase_credit_floor",
            "score_speed",
            "score_hesitation",
            "self_correction_per_phrase",
            "position",
            "note_types",
        }

    def test_a_stored_removed_key_is_ignored(self):
        settings = VoiceAnswerSettings.parse_obj(
            {"score_speed": False, "position": "top_left", "note_types": {"X": {}}}
        )

        from omnia.plugins.reviewing.voice_answer.matching.score import ScoreOptions

        # Kept as an unknown key (ADR-010), read by nothing: the score is as by default.
        assert ScoreOptions.from_settings(settings) == ScoreOptions.from_settings(
            VoiceAnswerSettings()
        )


class TestHandsFree:
    """Auto mode's settings: one choice, four settings that only act under it."""

    def test_manual_is_the_default_and_today_s_behaviour(self):
        settings = VoiceAnswerSettings()

        assert settings.mode == "manual"
        assert (
            settings.start_timeout_seconds,
            settings.max_duration_seconds,
            settings.sensitivity,
        ) == (6.0, 60.0, "medium")
        # A deliberately tuned default (not a behavioural invariant); read it
        # from the field instead of pinning a literal that may be retuned.
        assert (
            settings.end_silence_seconds
            == VoiceAnswerSettings.__fields__["end_silence_seconds"].default
        )

    def test_the_mode_is_two_cards_that_say_what_they_do(self):
        row = _rows()["mode"]

        assert row["choices"] == ["manual", "auto"]
        assert row["choiceLabels"] == ["Manual", "Auto (hands-free)"]
        assert all(row["choiceHelp"])
        assert row["section"] == "Listening"

    def test_the_timings_are_numbers_with_a_unit_in_their_ranges(self):
        rows = _rows()

        assert {
            key: (
                rows[key]["control"],
                rows[key]["unit"],
                rows[key]["min"],
                rows[key]["max"],
            )
            for key in (
                "start_timeout_seconds",
                "end_silence_seconds",
                "max_duration_seconds",
            )
        } == {
            "start_timeout_seconds": ("number", "s", 2.0, 30.0),
            "end_silence_seconds": ("slider", "s", 0.5, 3.0),
            "max_duration_seconds": ("number", "s", 10.0, 90.0),
        }

    def test_sensitivity_is_three_words(self):
        row = _rows()["sensitivity"]

        assert row["control"] == "segmented"
        assert row["choiceLabels"] == ["Low", "Medium", "High"]

    def test_start_listening_after_has_its_default_and_never_less(self):
        field = VoiceAnswerSettings.__fields__["listen_after_seconds"]
        row = _rows()["listen_after_seconds"]

        assert VoiceAnswerSettings().listen_after_seconds == field.default
        assert (field.field_info.ge, field.field_info.le) == (0.0, 10.0)
        assert (row["label"], row["unit"], row["section"]) == (
            "Start listening after",
            "s",
            "Listening",
        )
        # 0, 0.25, 0.5, …: the slider and its number box share the bounds and the step.
        assert (row["control"], row["min"], row["max"], row["step"]) == (
            "slider",
            0.0,
            10.0,
            0.25,
        )
        assert VoiceAnswerSettings(listen_after_seconds=0).listen_after_seconds == 0
        with pytest.raises(ValidationError):
            VoiceAnswerSettings(listen_after_seconds=-0.25)

    def test_the_mode_says_headphones_are_not_needed(self):
        help_text = VoiceAnswerSettings.__fields__["mode"].field_info.description

        assert "headphones are not needed" in help_text
        assert "không cần tai nghe" in help_text.vi

    def test_listening_over_the_questions_audio_is_off_per_card_and_says_why_not(self):
        (field,) = [
            field
            for field in VoiceAnswerPlugin().config_schema()
            if field.key == "question_overlap"
        ]
        row = _rows(mode="auto")["question_overlap"]

        assert VoiceAnswerSettings().question_overlap is False
        assert field.per_note_type and isinstance(field.status_from, OverlapLine)
        assert (row["label"], row["control"], row["section"]) == (
            "Listen while the card's audio plays",
            "switch",
            "Listening",
        )
        assert row["info"]  # its ⓘ
        i18n.set_language("vi")
        assert _rows()["question_overlap"]["label"] == (
            "Nghe trong lúc audio của thẻ đang phát"
        )

    def test_tries_at_the_items_sit_under_the_items_three_or_no_limit(self):
        rows = _rows(done_enabled=True)
        keys = list(rows)
        row = rows["done_tries"]

        assert VoiceAnswerSettings().done_tries == 3
        assert keys.index("done_tries") == keys.index("done_items") + 1
        assert (row["label"], row["control"], row["offLabel"], row["onValue"]) == (
            "Tries at most",
            "number",
            "No limit",
            3,
        )
        assert (row["min"], row["max"], row["requires"]) == (0, 10, "done_enabled")
        assert row["info"]  # its ⓘ
        with pytest.raises(ValidationError):
            VoiceAnswerSettings(done_tries=-1)

    def test_listening_again_after_a_silence_is_a_switch(self):
        assert _rows()["listen_again"]["control"] == "switch"
        assert VoiceAnswerSettings().listen_again is True

    @pytest.mark.parametrize(
        ("stored", "again"), [(0, False), (0.5, True), (3.0, True)]
    )
    def test_the_wait_it_replaced_is_read(self, stored, again):
        # 0 s was "Stop": it stays off; any wait is now none at all.
        assert VoiceAnswerSettings(listen_again_seconds=stored).listen_again is again

    def test_a_note_type_stored_with_stop_stays_off(self):
        # A scope is a full copy of the old keys: its own 0 s is read, not the new default.
        section = {
            "listen_again_seconds": 3.0,
            OVERRIDES_KEY: {
                "1": {"name": "Basic", "values": {"listen_again_seconds": 0.0}},
                "2": {"name": "Cloze", "values": {"listen_again_seconds": 1.5}},
            },
        }
        settings = NoteTypeSettings(VoiceAnswerSettings, section)

        assert settings.base.listen_again is True
        assert settings.for_note_type(1).listen_again is False
        assert settings.for_note_type(2).listen_again is True
        # And it is stored so once each scope is completed.
        full = OverrideCompletion(VoiceAnswerSettings).complete(section)
        assert full is not None
        assert full["1"]["values"]["listen_again"] is False
        assert full["2"]["values"]["listen_again"] is True

    def test_a_take_stays_within_the_manual_recording_cap(self):
        # The longest wait plus the longest answer: no longer than a manual recording may run.
        from omnia.plugins.reviewing.voice_answer.listening.controller import (
            MAX_RECORDING_MS,
        )

        fields = VoiceAnswerSettings.__fields__
        longest = (
            fields["start_timeout_seconds"].field_info.le
            + fields["max_duration_seconds"].field_info.le
        )

        assert longest * 1000 <= MAX_RECORDING_MS


#: "Say a word to move on" and the rows under it, in the order drawn.
_SAY_A_WORD = [
    "done_enabled",
    "done_answer_by",
    "done_typed_reviews",
    "done_over_audio",
    "done_items",
    "done_tries",
    "done_word_forms",
    "done_word_too",
    "done_mode",
    "done_listen_after_seconds",
    "done_end_silence_seconds",
    "done_sensitivity",
    "done_idle_minutes",
    "done_aloud",
    "done_aloud_ask",
    "done_aloud_result",
    "done_aloud_item",
    "done_aloud_make_sounds",
    "done_next_after_seconds",
]


class TestTheModeOnTheAnswer:
    """The items' Mode: first of what both rounds share, two tabs, Auto's wait under it."""

    def test_round_ones_own_rows_then_what_both_rounds_share(self):
        keys = [key for key in _rows() if key.startswith("done_")]

        assert keys == _SAY_A_WORD

    def test_a_note_types_form_draws_the_same_order(self):
        keys = [key for key in _rows(for_scope=True) if key.startswith("done_")]

        assert keys == _SAY_A_WORD

    @pytest.mark.parametrize("for_scope", [False, True])
    def test_it_is_two_tabs_not_cards(self, for_scope):
        row = _rows(for_scope=for_scope)["done_mode"]

        assert row["control"] == "segmented"
        assert (row["choices"], row["choiceLabels"]) == (
            ["manual", "auto"],
            ["Manual", "Auto (hands-free)"],
        )
        # A line per option would draw each one as a card (05-form.js choiceCards).
        assert "choiceHelp" not in row
        assert row["value"] == "auto"

    def test_auto_frees_start_listening_after_and_both_free_the_pause(self):
        rows = _rows()

        wait = rows["done_listen_after_seconds"]
        pause = rows["done_end_silence_seconds"]
        assert (wait["requires"], wait["requiresValue"]) == ("done_mode", "auto")
        assert (pause["requires"], "requiresValue" in pause) == ("done_enabled", False)

    def test_each_tab_is_said_behind_its_info(self):
        info = _rows()["done_mode"]["info"]

        assert "Manual: on the back, press the record shortcut or the 🎤 once" in info
        assert "Auto (hands-free): it listens once the back's audio ends" in info

    def test_it_speaks_vietnamese(self):
        i18n.set_language("vi")

        row = _rows()["done_mode"]

        assert (row["label"], row["choiceLabels"]) == (
            "Chế độ ở đáp án",
            ["Thủ công", "Tự động (rảnh tay)"],
        )
        assert "Thủ công: ở mặt sau, nhấn phím ghi âm" in row["info"]
        assert "Tự động (rảnh tay): nó tự nghe" in row["info"]


class TestAnswerTheItemsBy:
    """Voice | Keyboard | Auto (TODO 78): each round's own, right under its switch."""

    @pytest.mark.parametrize("for_scope", [False, True])
    @pytest.mark.parametrize(
        ("key", "tab"), [("done_answer_by", "move_on"), ("done2_answer_by", "round_2")]
    )
    def test_it_is_three_tabs_on_each_rounds_tab(self, for_scope, key, tab):
        row = _rows(for_scope=for_scope)[key]

        assert row["subtab"] == tab
        assert row["control"] == "segmented"
        assert (row["choices"], row["choiceLabels"]) == (
            ["voice", "keyboard", "auto"],
            ["Voice", "Keyboard", "Auto"],
        )
        assert row["value"] == "voice"

    def test_it_is_a_note_types_own_and_acts_with_round_one(self):
        row = _rows()["done_answer_by"]

        assert "perMachine" not in row and row["requires"] == "done_enabled"

    def test_its_key_is_ctrl_shift_v_for_both_rounds(self):
        row = _rows()["answer_by_shortcut"]

        assert (row["value"], row["subtab"]) == ("Ctrl+Shift+V", "both_rounds")

    def test_round_two_is_as_round_one_until_its_own_is_stored(self):
        assert VoiceAnswerSettings().done2_answer_by == "voice"
        typed = VoiceAnswerSettings(done_answer_by="keyboard")
        assert typed.done2_answer_by == "keyboard"
        own = VoiceAnswerSettings(done_answer_by="keyboard", done2_answer_by="voice")
        assert own.done2_answer_by == "voice"

    def test_it_speaks_vietnamese(self):
        i18n.set_language("vi")

        row = _rows()["done_answer_by"]

        assert (row["label"], row["choiceLabels"]) == (
            "Trả lời các mục bằng",
            ["Giọng", "Bàn phím", "Tự động"],
        )


class TestHandsFreeAndOlderBuilds:
    """ADR-010: new keys only; what one build writes, another still reads."""

    def test_the_new_keys_are_new(self):
        new = {
            "mode",
            "start_timeout_seconds",
            "end_silence_seconds",
            "max_duration_seconds",
            "sensitivity",
        }

        assert new <= set(VoiceAnswerSettings.__fields__)
        # Every key an earlier build stored is still there, under its old name.
        assert {
            "shortcut",
            "show_button",
            "language",
            "answer_fields",
            "key_phrases_field",
            "speech_provider",
            "local_model",
        } <= set(VoiceAnswerSettings.__fields__)

    def test_recognition_is_hinted_in_full_by_default_and_an_older_section_reads_so_too(
        self,
    ):
        assert VoiceAnswerSettings().hint_strength == "full"
        assert VoiceAnswerSettings.parse_obj({"shortcut": "F9"}).hint_strength == "full"

    def test_the_former_bias_switch_reads_as_its_level(self):
        on = VoiceAnswerSettings.parse_obj({"bias_recognition": True})
        off = VoiceAnswerSettings.parse_obj({"bias_recognition": False})
        assert (on.hint_strength, off.hint_strength) == ("full", "off")

    def test_a_note_type_stored_with_the_switch_reads_its_own_level(self):
        # The section's Full does not reach a note type that switched bias off.
        section = {
            "bias_recognition": True,
            OVERRIDES_KEY: {
                "42": {"name": "Longman", "values": {"bias_recognition": False}}
            },
        }
        settings = NoteTypeSettings(VoiceAnswerSettings, section)
        assert settings.for_note_type(42).hint_strength == "off"
        assert settings.for_note_type(7).hint_strength == "full"

    def test_a_section_without_them_reads_as_manual(self):
        assert VoiceAnswerSettings.parse_obj({"shortcut": "F9"}).mode == "manual"

    def test_a_mode_or_sensitivity_from_a_newer_build_still_loads(self):
        settings = VoiceAnswerSettings.parse_obj(
            {"mode": "push_to_talk", "sensitivity": "adaptive"}
        )

        assert (settings.mode, settings.sensitivity) == ("push_to_talk", "adaptive")


class TestTheReCheckModel:
    def test_the_form_offers_no_re_check_row(self):
        rows = _rows()

        assert not set(rows) & {
            "recheck_model",
            "check_provider",
            "check_model",
            "check_mode",
        }

    def test_the_last_pick_is_three_plain_keys_that_load_anything(self):
        settings = VoiceAnswerSettings.parse_obj(
            {
                "check_provider": "custom:gone",
                "check_model": "huge",
                "check_mode": "tpu",
            }
        )

        assert (settings.check_provider, settings.check_model, settings.check_mode) == (
            "custom:gone",
            "huge",
            "tpu",
        )


class TestTheGradeBands:
    """Coverage grading: three cutoffs, four bands that always grade, drawn as one track."""

    def test_the_defaults_are_hard_from_half_good_from_80_easy_from_95(self):
        settings = VoiceAnswerSettings()

        assert (settings.hard_from, settings.good_from, settings.easy_from) == (
            0.5,
            0.8,
            0.95,
        )

    def test_cutoffs_in_order_load_as_they_are(self):
        settings = VoiceAnswerSettings(hard_from=0.3, good_from=0.6, easy_from=0.6)

        assert (settings.hard_from, settings.good_from, settings.easy_from) == (
            0.3,
            0.6,
            0.6,
        )

    def test_out_of_order_cutoffs_are_put_in_order_around_good(self):
        # Synced values: an older build stored a Good mark above the new Easy default.
        settings = VoiceAnswerSettings.parse_obj({"good_from": 0.97, "hard_from": 0.99})

        assert (settings.hard_from, settings.good_from, settings.easy_from) == (
            0.97,
            0.97,
            0.97,
        )

    def test_a_cutoff_off_the_scale_is_refused(self):
        with pytest.raises(ValidationError):
            VoiceAnswerSettings(easy_from=1.2)

    def test_they_are_one_track_with_four_fixed_bands(self):
        rows = _rows()
        track = rows["good_from"]

        assert not {"hard_from", "easy_from"} & set(rows)
        assert (track["control"], track["label"]) == (
            "bands",
            "Grade bands for spoken answers",
        )
        assert [c["key"] for c in track["cutoffs"]] == [
            "hard_from",
            "good_from",
            "easy_from",
        ]
        assert [c["value"] for c in track["cutoffs"]] == [0.5, 0.8, 0.95]
        assert [b["label"] for b in track["bands"]] == ["Again", "Hard", "Good", "Easy"]
        # No band can be switched to "No": none has a toggle field.
        assert [(b["key"], b["fixed"]) for b in track["bands"]] == [("", True)] * 4
        assert track["topClosedValue"] is None

    def test_the_track_follows_the_coverage_switch(self):
        track = _rows()["good_from"]

        assert (track["requires"], track["requiresLabel"]) == (
            "grade_from_coverage",
            "Grade spoken answers",
        )

    def test_its_line_says_what_the_grade_is_from(self):
        track = _rows()["good_from"]

        assert track["help"] == (
            "Graded from the answer's one judgement: its key phrases you said or how "
            "closely you said it, whichever is higher, on speaking, typing-box and choice "
            "cards alike; no AI model decides the grade."
        )
        assert "written without spaces is not graded." in track["info"]

    def test_it_speaks_vietnamese(self):
        i18n.set_language("vi")

        track = _rows()["good_from"]

        assert track["label"] == "Các dải điểm cho câu trả lời nói"
        assert [c["label"] for c in track["cutoffs"]] == [
            "Hard từ",
            "Good từ",
            "Easy từ",
        ]
        assert "không có model AI" in track["help"]


class TestTheMatchingSettings:
    def test_the_strategies_are_offered_with_tolerant_by_default(self):
        row = _rows()["match_strategy"]

        assert row["value"] == "tolerant"
        assert set(row["choices"]) == {"tolerant", "exact"}
        assert row["section"] == "Answer match"

    def test_the_tolerance_defaults(self):
        settings = VoiceAnswerSettings()

        assert (
            settings.max_attempts,
            settings.match_coverage,
            settings.extra_token_cap,
            settings.word_match,
            settings.self_correction_penalty,
            settings.penalty_per_try,
        ) == (3, 0.9, 3.0, 0.9, 0.25, False)

    def test_a_strategy_from_a_newer_build_still_loads(self):
        # ADR-010: a choice this build does not offer is kept, never refused.
        assert VoiceAnswerSettings(match_strategy="newer").match_strategy == "newer"

    def test_the_self_correction_penalty_is_under_grading(self):
        row = _rows()["self_correction_penalty"]

        assert (row["section"], row["label"]) == (
            "Spoken score",
            "Penalty for self-correction",
        )
        assert "100% × (1 − 0.25) = 75% → Hard" in row["info"]

    @pytest.mark.parametrize("strategy", ["tolerant", "exact"])
    def test_the_word_match_row_shows_with_either_strategy(self, strategy):
        rows = _rows(match_strategy=strategy)
        row = rows["word_match"]
        keys = list(rows)

        assert (row["section"], row["label"]) == (
            "Answer match",
            "Word match (spelling + sound)",
        )
        assert "requires" not in row
        # One row of its own, above both matchings that use it.
        assert keys.index("word_match") < keys.index("match_strategy")
        assert keys.index("word_match") < keys.index("phrase_threshold")
        assert "Answer match and by each key phrase's line-up" in row["info"]
        assert "Used for: verdict and grade." in row["info"]
        assert "“pounds” for “pounce”" in row["info"] and "0.90" in row["info"]

    def test_the_examples_are_what_the_scorer_says(self):
        def score(expected: str, heard: str, **rule) -> str:
            scorer = FuzzyPhoneticScorer("en", sound=SoundRule(**rule))
            return f"{scorer.score(expected, heard):.2f}"

        rows = _rows()
        assert score("pounce", "pounds") == "0.72"
        assert "spelling 0.67, sound 0.75, so 0.72" in rows["word_match"]["info"]
        assert score("adopt", "adapt") == "0.80"
        assert score("adopt", "adapt", algorithm="metaphone") == "0.90"
        assert "0.80, so 0.80" in rows["word_sound"]["info"]
        assert score("cereal", "serial") == "0.87"
        assert score("cereal", "serial", ipa_share=0.5) == "0.83"
        assert "0.4 × 0.67 = 0.87; at 50%: 0.83" in rows["word_sound_share"]["info"]

    def test_sounds_are_compared_on_two_tabs_ipa_first(self):
        rows = _rows()
        row = rows["word_sound"]

        assert (row["control"], row["tabs"], row["value"]) == ("segmented", True, "ipa")
        assert row["choices"] == ["ipa", "metaphone"]
        assert row["choiceLabels"] == ["IPA", "Double Metaphone"]
        assert all(row["choiceHelp"])
        # The threshold belongs to neither tab: it shows with both.
        assert "requires" not in rows["word_match"]
        i18n.set_language("vi")
        assert _rows()["word_sound"]["choiceHelp"] != row["choiceHelp"]

    def test_the_weight_of_sound_is_in_the_ipa_tab_only(self):
        row = _rows()["word_sound_share"]

        assert (row["requires"], row["requiresValue"]) == ("word_sound", "ipa")
        assert (row["label"], row["value"], row["format"]) == (
            "Weight of sound",
            0.6,
            "percent",
        )

    def test_a_note_type_may_compare_sounds_its_own_way(self):
        fields = VoiceAnswerSettings.__fields__

        for key in ("word_match", "word_sound", "word_sound_share"):
            assert fields[key].field_info.extra["per_note_type"] is True
        settings = VoiceAnswerSettings(word_sound="metaphone", word_sound_share=0.3)
        assert settings.sound_rule == SoundRule("metaphone", 0.3)

    def test_a_way_from_a_newer_build_compares_as_ipa(self):
        settings = VoiceAnswerSettings(word_sound="newer")

        scorer = FuzzyPhoneticScorer("en", sound=settings.sound_rule)
        assert scorer.score("adopt", "adapt") == pytest.approx(0.8)
        # The form says so too: the IPA tab is picked, which shows its weight.
        row = _rows(word_sound="newer")["word_sound"]
        assert (row["value"], row["choices"]) == ("ipa", ["ipa", "metaphone"])

    def test_every_matching_setting_explains_itself_with_an_example(self):
        rows = _rows()
        keys = (
            "match_strategy",
            "max_attempts",
            "match_coverage",
            "extra_token_cap",
            "word_match",
            "word_sound",
            "word_sound_share",
            "self_correction_penalty",
            "penalty_per_try",
        )

        assert all(rows[key]["info"] for key in keys)
        i18n.set_language("vi")
        assert all(_rows()[key]["info"] for key in keys)

    def test_the_strategy_and_word_match_link_to_the_guide(self):
        rows = _rows()

        assert rows["match_strategy"]["guideLink"]["label"] == "See how →"
        assert rows["word_match"]["guideLink"]["href"] == (
            "README.md#4a-answer-match-b"
        )

    def test_the_labels_follow_the_language(self):
        i18n.set_language("vi")

        assert _rows()["max_attempts"]["label"] == "Lần thử tối đa cho mỗi từ"


class TestFieldsDeclaredInOtherModules:
    """``x: bool = recognition_fields.BIAS`` is pydantic's ``x: bool = Field(...)``."""

    def test_every_default_is_a_value_not_a_field_object(self):
        from pydantic.fields import FieldInfo

        settings = VoiceAnswerSettings()

        assert not [
            name
            for name in VoiceAnswerSettings.__fields__
            if isinstance(getattr(settings, name), FieldInfo)
        ]
        assert (
            settings.hint_strength,
            settings.acoustic_ratio,
            settings.neighbours,
            settings.word_match,
            settings.self_correction_penalty,
        ) == ("full", 0.85, 3, 0.9, 0.25)

    def test_their_constraints_hold(self):
        with pytest.raises(ValueError):
            VoiceAnswerSettings(self_correction_penalty=2.0)


class TestTheCheckWindowsOwnPicks:
    """The Pronunciation check's own picks (hint, Listen to, sounds model; ADR-101): kept
    with the settings, tolerant of a newer build's value, never on the form."""

    def test_the_defaults_are_words_and_no_sounds_model(self):
        settings = VoiceAnswerSettings()
        assert (
            settings.check_listens_to,
            settings.sounds_provider,
            settings.sounds_model,
            settings.sounds_mode,
        ) == ("words", "", "", "")

    def test_an_unknown_mode_loads_and_is_heard_as_words(self):
        from omnia.core.intelligence.speech.pronunciation.modes import MODES, WordsMode

        settings = VoiceAnswerSettings.parse_obj({"check_listens_to": "a-newer-mode"})
        assert isinstance(MODES.create(settings.check_listens_to), WordsMode)

    def test_the_hint_is_on_by_default(self):
        assert VoiceAnswerSettings().check_hint is True

    def test_none_of_them_is_drawn_on_the_form(self):
        drawn = set(_rows())

        assert not drawn & {
            "check_hint",
            "check_listens_to",
            "sounds_provider",
            "sounds_model",
            "sounds_mode",
        }

    def test_the_removed_settings_are_gone_from_the_model(self):
        assert not set(VoiceAnswerSettings.__fields__) & {
            "recognition_content",
            "recognition_template",
            "recognition_retry",
            "recognition_floor",
            "recognition_in_grading",
            "recognition_in_check",
        }


class TestHintStrength:
    """Bias recognition replaces the bias switch: seven levels by increasing hint, one segmented
    row, the levels the chosen models cannot use greyed with why."""

    def test_it_is_one_segmented_row_of_seven_levels(self):
        row = _rows()["hint_strength"]
        assert row["control"] == "segmented"
        assert row["choices"] == [
            "off",
            "acoustic",
            "light",
            "lead_in",
            "sound_alikes",
            "word_list",
            "full",
        ]

    def test_a_stored_note_type_is_completed_at_its_own_level(self):
        from omnia.core.components.config.note_types.completion import (
            OverrideCompletion,
        )

        section = {
            "bias_recognition": True,
            OVERRIDES_KEY: {
                "42": {
                    "name": "Longman",
                    "values": {"bias_recognition": False, "stem": True},
                }
            },
        }
        completed = OverrideCompletion(VoiceAnswerSettings, "voice_answer").complete(
            section
        )

        assert completed["42"]["values"]["hint_strength"] == "off"

    def test_levels_the_models_cannot_use_are_greyed_with_why(self):
        from types import SimpleNamespace

        repo = SimpleNamespace(
            llm_settings=lambda: SimpleNamespace(
                custom_providers=lambda: [], endpoint_models=lambda p, k: []
            ),
            stt_settings=lambda: SimpleNamespace(provider="", endpoint_model=""),
            ai_preset=lambda pid: SimpleNamespace(
                choice=lambda kind: AIChoice("custom:home", "moonshine-base")
            ),
        )
        field = next(
            f
            for f in VoiceAnswerPlugin().config_schema(repo)
            if f.key == "hint_strength"
        )

        assert set(field.choice_unavailable) == {
            "acoustic",
            "light",
            "lead_in",
            "sound_alikes",
            "word_list",
            "full",
        }
        assert "moonshine-base" in field.choice_unavailable["full"]

    @staticmethod
    def _greyed_on_scope(values):
        """Bias recognition's greyed levels on a scope's form whose shared model is Whisper."""
        from types import SimpleNamespace

        repo = SimpleNamespace(
            llm_settings=lambda: SimpleNamespace(
                custom_providers=lambda: ["custom:home"],
                endpoint_models=lambda p, k: [],
            ),
            stt_settings=lambda: SimpleNamespace(provider="", endpoint_model=""),
            ai_preset=lambda pid: SimpleNamespace(
                choice=lambda kind: AIChoice("custom:home", "whisper-small.en")
            ),
        )
        field = next(
            f
            for f in VoiceAnswerPlugin().scope_schema(repo, values)
            if f.key == "hint_strength"
        )
        return set(field.choice_unavailable or {})

    def test_a_scope_s_own_speech_model_greys_its_levels(self):
        own = {
            "own_speech_provider": "custom:home",
            "own_speech_model": "parakeet-tdt-0.6b-v2",
        }
        assert self._greyed_on_scope(own) == {
            "light",
            "lead_in",
            "sound_alikes",
            "word_list",
            "full",
        }

    def test_a_scope_without_its_own_reads_the_shared_model(self):
        assert self._greyed_on_scope({}) == set()

    def test_values_the_model_refuses_read_the_shared_model(self):
        assert self._greyed_on_scope({"neighbours": "many"}) == set()


class TestTheModelsAScopeReads:
    """A note type's or card's own speech and Scoring models (ADR-115); blank: the shared."""

    def test_blank_own_speech_model_is_voice_answers_choice(self):
        assert VoiceAnswerSettings().speech_choice() == AIChoice()

    def test_an_own_speech_model_is_its_pin(self):
        settings = VoiceAnswerSettings(
            own_speech_provider="custom:home",
            own_speech_model="whisper-small",
            own_speech_mode="cpu",
        )
        assert settings.speech_choice() == AIChoice(
            "custom:home", "whisper-small", "cpu"
        )

    def test_the_scoring_model_is_the_scope_s_own_else_the_shared(self):
        shared = {"scoring_provider": "custom:home", "scoring_model": "whisper-base"}
        assert VoiceAnswerSettings(**shared).scoring_choice() == AIChoice(
            "custom:home", "whisper-base"
        )
        own = VoiceAnswerSettings(
            **shared, own_scoring_provider="custom:gpu", own_scoring_model="large-v3"
        )
        assert own.scoring_choice() == AIChoice("custom:gpu", "large-v3")

    def test_by_sounds_the_scoring_model_is_the_phoneme_model(self):
        both = {
            "scoring_provider": "custom:home",
            "scoring_model": "whisper-base",
            "sounds_scoring_provider": "custom:home",
            "sounds_scoring_model": "wav2vec2-phonemes-large",
        }
        assert VoiceAnswerSettings(**both).scoring_choice().model == "whisper-base"
        sounds = VoiceAnswerSettings(**both, scoring_method="sounds")
        assert sounds.by_sounds
        assert sounds.scoring_choice() == AIChoice(
            "custom:home", "wav2vec2-phonemes-large"
        )
        own = VoiceAnswerSettings(
            **both,
            scoring_method="sounds",
            own_sounds_scoring_provider="custom:gpu",
            own_sounds_scoring_model="wav2vec2-phonemes-large",
        )
        assert own.scoring_choice().provider == "custom:gpu"

    def test_a_note_type_tells_speech_from_noise_with_its_own_model(self):
        shared = {
            "vad_provider": "custom:home",
            "vad_model": "silero",
            "vad_mode": "cpu",
        }
        every = NoiseHandling.from_settings(VoiceAnswerSettings(**shared))
        own = NoiseHandling.from_settings(
            VoiceAnswerSettings(
                **shared, own_vad_provider="custom:gpu", own_vad_model="other"
            )
        )

        assert (every.vad_provider, every.vad_model, every.vad_mode) == (
            "custom:home",
            "silero",
            "cpu",
        )
        # The whole choice is its own: the shared model's mode does not leak into it.
        assert (own.vad_provider, own.vad_model, own.vad_mode) == (
            "custom:gpu",
            "other",
            "",
        )

    def test_by_words_is_the_default(self):
        assert VoiceAnswerSettings().scoring_method == "words"


class TestTheKeyPhraseRows:
    """TODO 49: what acts only on key phrases follows a note type's Key phrases field."""

    def test_the_key_phrases_field_offers_none(self):
        row = _rows(for_scope=True)["key_phrases_field"]

        assert [(o["value"], o["label"]) for o in row["options"][:2]] == [
            ("", "Detect from the card"),
            ("{none}", "None"),
        ]

    def test_on_a_note_types_page_they_are_hidden_while_it_is_none(self):
        rows = _rows(for_scope=True)
        wanted = ("key_phrases_field", "{none}", True)

        for key in ("phrase_threshold", "semantic_check"):
            row = rows[key]
            assert (
                row["requires"],
                row["requiresValue"],
                row["requiresNot"],
            ) == wanted
            assert "sharedNote" not in row
        # The grace's second number, on its row: hidden there.
        member = rows["grace_seconds"]["inline"]
        assert (member["key"], member["requires"], member["requiresValue"]) == (
            "grace_per_extra_phrase_seconds",
            "key_phrases_field",
            "{none}",
        )
        # The meaning threshold follows its own switch, which follows the field.
        assert rows["semantic_threshold"]["requires"] == "semantic_check"

    def test_on_the_features_own_page_they_are_shown_saying_where_they_act(self):
        rows = _rows()

        for key in ("phrase_threshold", "semantic_check"):
            assert "requires" not in rows[key]
            assert rows[key]["sharedNote"] == "Only for note types with key phrases"
        assert "requires" not in rows["grace_seconds"]["inline"]
        assert rows["grace_seconds"]["inline"]["sharedNote"] == (
            "Only for note types with key phrases"
        )
        assert rows["key_phrases_field"]["control"] == "scope_note"

    def test_the_note_follows_the_language(self):
        i18n.set_language("vi")

        assert _rows()["phrase_threshold"]["sharedNote"] == (
            "Chỉ cho note type có cụm từ khóa"
        )

    def test_none_means_no_key_phrases_even_with_a_field_named_like_them(self):
        from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
            CardView,
            ModelAnswerResolver,
        )

        card = CardView(
            "Interview", fields={"Back": "Pay off.", "KeyPhrases": "pay off"}
        )
        detect = ModelAnswerResolver(VoiceAnswerSettings())
        none = ModelAnswerResolver(VoiceAnswerSettings(key_phrases_field="{none}"))

        assert detect.key_phrases_field(card) == "KeyPhrases"
        assert none.key_phrases_field(card) == ""


class TestSpeakingAloudWithTheItems:
    """One switch under the items, with two children, per note type (TODO 58)."""

    def test_the_ask_row_is_a_switch_carrying_its_wait(self):
        rows = _rows()

        assert "done_aloud_ask_pause_seconds" not in rows
        ask = rows["done_aloud_ask"]
        assert (ask["control"], ask["value"]) == ("switch", False)
        wait = ask["inline"]
        assert (wait["key"], wait["value"], wait["joiner"]) == (
            "done_aloud_ask_pause_seconds",
            0.3,
            "then wait",
        )
        assert (wait["min"], wait["step"], wait["requires"]) == (
            0.0,
            0.1,
            "done_aloud_ask",
        )

    def test_the_rows_speak_english_and_vietnamese(self):
        def labels() -> list[str]:
            rows = _rows()
            keys = (
                "done_aloud",
                "done_aloud_ask",
                "done_aloud_result",
                "done_aloud_item",
            )
            return [rows[key]["label"] for key in (*keys, "done_aloud_make_sounds")]

        assert labels() == [
            "Speak aloud with the items",
            "Ask for an item aloud",
            "Say the result and the item",
            "Read the item back",
            "Make missing sounds with TTS",
        ]
        i18n.set_language("vi")
        assert labels() == [
            "Đọc thành tiếng cùng các mục",
            "Hỏi một mục thành tiếng",
            "Đọc kết quả và mục",
            "Đọc lại mục",
            "Tạo âm thanh còn thiếu bằng TTS",
        ]
        assert _rows()["done_aloud_ask"]["inline"]["joiner"] == "rồi chờ"

    def test_the_ask_rows_info_says_it_asks_once_a_back(self):
        assert "It asks once on each back" in _rows()["done_aloud_ask"]["info"]
        i18n.set_language("vi")
        assert "Nó chỉ hỏi một lần ở mỗi mặt sau" in _rows()["done_aloud_ask"]["info"]

    def test_the_results_info_says_how_an_item_names_its_sound(self):
        info = _rows()["done_aloud_result"]["info"]

        assert "_omnia_tts_<item>.mp3" in info and "_omnia_tts_dũng_cảm.mp3" in info

    def test_the_help_points_at_where_the_sound_model_row_is(self):
        rows = _rows()

        # The row is the first under the parent switch, drawn whenever anything is spoken.
        for key in ("done_aloud_ask", "done_aloud_make_sounds"):
            assert "the first row under Speak aloud with the items" in rows[key]["info"]
            assert "under Make missing sounds" not in rows[key]["info"]

    def test_a_note_type_keeps_its_own_through_its_scope(self):
        from omnia.plugins.reviewing.voice_answer.listening.items_aloud import (
            AloudSetup,
        )
        from tests.plugins.reviewing.voice_answer.voice_fakes import (
            FakeCard,
            scoped,
            scoped_section,
        )

        own = {
            "done_aloud": True,
            "done_aloud_ask": True,
            "done_aloud_ask_pause_seconds": 0.5,
            "done_aloud_result": True,
            "done_aloud_make_sounds": True,
        }
        settings = scoped(scoped_section(note_type=own))

        card = settings.for_card(FakeCard())
        elsewhere = settings.for_card(FakeCard(note_type_id=99))

        assert {key: getattr(card, key) for key in own} == own
        assert AloudSetup.of(card) == AloudSetup(True, True, 500, True, True)
        assert AloudSetup.of(elsewhere) == AloudSetup()
        # Stored and read back, as a scope's full copy is (ADR-098).
        assert VoiceAnswerSettings.parse_obj(card.dict()).dict() == card.dict()

"""The settings a sample may preset per note type or card, per feature (restated, ADR-019).

The library may not import the features it presets (ADR-019), so the keys each one lets a note
type or a card have of its own (its settings model's ``per_note_type`` fields, ADR-090) are
restated here, and pinned by a test against each model (ADR-027): a field a feature adds or
drops fails that test until it is restated. What a value may be is the feature's model's to
say: the library checks each preset with it on install.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping

#: Per feature section, the settings a sample may preset for its note type or a card of it.
PRESET_KEYS: Mapping[str, frozenset[str]] = {
    "answer_grading": frozenset(
        {
            "again_ease",
            "again_threshold",
            "case_sensitive",
            "choice_good_from",
            "choice_hard_from",
            "choice_slow_penalty",
            "choice_slow_seconds",
            "fail_ease",
            "high_ease",
            "high_threshold",
            "pass_ease",
            "threshold",
        }
    ),
    "audio_speed": frozenset(
        {
            "answer_rate",
            "max_rate",
            "min_rate",
            "rate",
            "remember_rate",
            "show_tooltip",
            "step",
        }
    ),
    "auto_flip": frozenset(
        {
            "delay_answer_seconds",
            "delay_question_seconds",
            "mode",
            "show_timer",
            "wait_for_audio",
        }
    ),
    "voice_answer": frozenset(
        {
            "acoustic_ratio",
            "answer_fields",
            "answer_panel",
            "bias_recognition",
            "context_fields",
            "done2_answer_by",
            "done2_enabled",
            "done2_hide_items",
            "done2_hide_seconds",
            "done2_items",
            "done2_over_audio",
            "done2_tries",
            "done2_when",
            "done2_typed_reviews",
            "done2_word_forms",
            "done2_word_too",
            "done_answer_by",
            "done_enabled",
            "done_end_silence_seconds",
            "done_hide_items",
            "done_hide_seconds",
            "done_idle_minutes",
            "done_items",
            "done_over_audio",
            "done_aloud",
            "done_aloud_ask",
            "done_aloud_ask_pause_seconds",
            "done_aloud_item",
            "done_aloud_make_sounds",
            "done_aloud_result",
            "done_listen_after_seconds",
            "done_mode",
            "done_next_after_seconds",
            "done_sensitivity",
            "done_tries",
            "done_typed_reviews",
            "done_word_forms",
            "done_word_too",
            "easy_from",
            "end_silence_seconds",
            "extra_token_cap",
            "good_from",
            "grace_per_extra_phrase_seconds",
            "grace_seconds",
            "grade_from_coverage",
            "hard_from",
            "hesitation_cap",
            "hesitation_cost",
            "hesitation_long_pause_seconds",
            "hint_strength",
            "ignore_speech_case",
            "key_phrases_field",
            "language",
            "lead_in_fields",
            "listen_after_seconds",
            "listen_again",
            "listen_again_times",
            "listen_again_seconds",
            "llm_feedback",
            "match_coverage",
            "match_strategy",
            "max_attempts",
            "max_duration_seconds",
            "mode",
            "move_on_when_right",
            "neighbours",
            "noise_handling",
            "on_silence",
            "own_scoring_mode",
            "own_scoring_model",
            "own_scoring_provider",
            "own_sounds_scoring_mode",
            "own_sounds_scoring_model",
            "own_sounds_scoring_provider",
            "own_sound_mode",
            "own_sound_model",
            "own_sound_provider",
            "own_sound_voice",
            "own_vad_mode",
            "own_vad_model",
            "own_vad_provider",
            "own_speech_mode",
            "own_speech_model",
            "own_speech_provider",
            "penalty_per_try",
            "phrase_threshold",
            "question_overlap",
            "retry_told_by",
            "say_again_overlap",
            "say_again_practise",
            "say_again_tries",
            "say_again_when_wrong",
            "say_verdict",
            "scoring_method",
            "self_correction_penalty",
            "semantic_check",
            "semantic_threshold",
            "sensitivity",
            "slow_floor",
            "speak_at_once",
            "speech_threshold",
            "start_timeout_seconds",
            "stem",
            "submit_after_transcribing",
            "verdict_pause_seconds",
            "verdict_when_correct",
            "voice_strictness",
            "word_match",
            "word_sound",
            "word_sound_share",
        }
    ),
}

#: How a value names fields of the sample's note type (the field's ``renders_as``): one field,
#: several joined by commas in order, or item sources (``[{"field", "items", "answer_part"}]``,
#: :class:`~omnia.core.language.notes.items.ItemSource` tables).
NOTE_FIELD = "note_field"
NOTE_FIELDS = "note_fields"
ITEM_SOURCES = "item_sources"
#: The preset keys whose value names fields, by how (restated and pinned like the keys).
FIELD_KEYS: Mapping[str, str] = {
    "answer_fields": NOTE_FIELDS,
    "context_fields": NOTE_FIELDS,
    "done2_items": ITEM_SOURCES,
    "done_items": ITEM_SOURCES,
    "key_phrases_field": NOTE_FIELD,
    "lead_in_fields": NOTE_FIELDS,
}

"""One note type's setup, read leniently from its stored entry (ADR-010, ADR-091)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)

_TEMPLATES = ["word2mean", "mean2word", "wordweb"]


class TestTemplateSpec:
    def test_reads_every_key(self):
        spec = TemplateSpec.of(
            "mean2word",
            {
                "answer_field": " Word ",
                "answer_mode": "say",
                "choices_field": "Word (quiz)",
                "cue_style": "scramble",
                "swap_from": "Definition",
                "swap_to": "Example 1",
                "swap_share": 0.5,
                "swap_mask": False,
                "back_audio": ["A", "B"],
                "unlocks_after": "word2mean",
            },
        )
        assert spec.answer_field == "Word" and spec.spoken and spec.asks
        assert spec.cue_style == "scramble" and spec.swaps
        assert (spec.swap_share, spec.swap_mask) == (0.5, False)
        assert spec.back_audio == ("A", "B", "")
        assert spec.unlocks_after == "word2mean"

    def test_unreadable_values_are_defaults(self):
        spec = TemplateSpec.of(
            "t",
            {
                "answer_mode": "sing",
                "swap_share": "lots",
                "swap_mask": "yes",
                "back_audio": "Definition",
                "answer_field": 3,
            },
        )
        assert spec == TemplateSpec("t")
        assert TemplateSpec.of("t", ["not", "a", "table"]) == TemplateSpec("t")
        assert TemplateSpec.of("t", {"swap_share": 7}).swap_share == 1.0

    def test_fields_and_pool(self):
        spec = TemplateSpec("t", answer_field="A", group_field="G", choices_field="C")
        assert spec.fields() == ["A", "C", "G"]
        assert spec.pool_fields() == ("A", "G", "")

    def test_back_audio_only_on_a_self_asking_card(self):
        assert TemplateSpec("t", back_audio=("A", "B", "C")).switches_audio
        assert not TemplateSpec(
            "t", answer_field="W", back_audio=("A", "B", "C")
        ).switches_audio


class TestNoteTypeSetup:
    def test_every_template_gets_a_spec(self):
        setup = NoteTypeSetup.of(
            "Vocab",
            {"templates": {"mean2word": {"answer_field": "Word"}}},
            _TEMPLATES,
            [],
        )
        assert list(setup.templates) == _TEMPLATES
        assert setup.spec("mean2word").asks
        assert not setup.spec("wordweb").asks
        assert setup.spec("missing") is None

    def test_shared_values(self):
        setup = NoteTypeSetup.of(
            "Vocab",
            {
                "templates": {},
                "choice_below": 0.5,
                "daily_unlock_cap": 4,
                "cue_penalties": {"scramble": 0.2},
            },
            _TEMPLATES,
            [],
        )
        assert setup.policy.choice_below == 0.5
        assert setup.daily_unlock_cap == 4
        assert setup.penalties.for_style(HintStyle.SCRAMBLE) == 0.2

    def test_a_malformed_entry_or_table_reads_as_defaults(self):
        setup = NoteTypeSetup.of("Vocab", "broken", _TEMPLATES, [])
        assert setup.daily_unlock_cap == 10
        bad = NoteTypeSetup.of(
            "Vocab", {"templates": "broken", "daily_unlock_cap": "ten"}, _TEMPLATES, []
        )
        assert bad.daily_unlock_cap == 10
        assert not any(spec.asks for spec in bad.templates.values())

    def test_an_old_entry_is_translated_on_read(self):
        old = {
            "core_templates": ["word2mean", "mean2word"],
            "relation_templates": ["wordweb"],
        }
        setup = NoteTypeSetup.of("Vocab", old, _TEMPLATES, ["mean2word"])
        assert setup.spec("wordweb").unlocks_after == "mean2word"

"""One note type's setup, read leniently from its stored entry (ADR-010, ADR-091)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.quiz import HintStyle
from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
    IMPLIED_ANY,
    IMPLIED_AUDIO,
    NoteTypeSetup,
    SwapLink,
    SwapPair,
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
                "front_swaps": [{"from": "Definition", "to": "Example 1", "with": []}],
                "back_swaps": [
                    {"from": "A", "to": "B", "with": []},
                    {"from": "A", "to": "C", "with": []},
                ],
                "swap_share": 0.5,
                "swap_mask": False,
                "unlocks_after": "word2mean",
            },
        )
        # An older Omnia's answer_mode is read and ignored: there is one box.
        assert spec.answer_field == "Word" and spec.asks
        assert not hasattr(spec, "answer_mode")
        assert spec.cue_style == "scramble" and spec.swaps
        assert (spec.swap_share, spec.swap_mask) == (0.5, False)
        assert spec.front_swaps == (SwapPair("Definition", "Example 1"),)
        assert spec.back_swaps == (SwapPair("A", "B"), SwapPair("A", "C"))
        assert spec.swap_fields() == ["Definition", "Example 1", "A", "B", "C"]
        assert spec.unlocks_after == "word2mean"

    def test_unreadable_values_are_defaults(self):
        spec = TemplateSpec.of(
            "t",
            {
                "answer_mode": "sing",
                "swap_share": "lots",
                "swap_mask": "yes",
                "front_swaps": "Definition",
                "back_swaps": [
                    ["A", "B"],
                    {"from": "A"},
                    {"from": "A", "to": "A"},
                ],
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

    def test_a_pair_is_listed_once(self):
        pairs = [
            {"from": "A", "to": "B", "with": []},
            {"from": " A ", "to": "B", "with": []},
        ]
        assert SwapPair.read_list(pairs) == (SwapPair("A", "B"),)
        assert SwapPair("A", "B").stored() == {"from": "A", "to": "B", "with": []}

    def test_a_group_reads_its_direction_and_linked_pairs(self):
        (group,) = SwapPair.read_list(
            [
                {
                    "from": "Definition",
                    "to": "Example 1",
                    "both": True,
                    "with": [
                        {"from": "Definition (audio)", "to": "Example 1 (audio)"},
                        {"from": "Definition", "to": "Example 2"},  # names one again
                        {"from": "X", "to": ""},  # incomplete
                    ],
                }
            ]
        )

        assert group == SwapPair(
            "Definition",
            "Example 1",
            both=True,
            links=(SwapLink("Definition (audio)", "Example 1 (audio)"),),
        )
        assert group.stored() == {
            "from": "Definition",
            "to": "Example 1",
            "both": True,
            "with": [{"from": "Definition (audio)", "to": "Example 1 (audio)"}],
        }
        assert SwapLink("A", "B", both=True).mapping() == [("A", "B"), ("B", "A")]

    def test_a_group_stored_before_links_reads_as_implied(self):
        assert SwapPair.read_list([{"from": "A", "to": "B"}]) == (
            SwapPair("A", "B", implied=IMPLIED_ANY),
        )
        # The back's old audio list swaps only audio companions.
        old = TemplateSpec.of("t", {"back_audio_swaps": [{"from": "A", "to": "B"}]})
        assert old.back_swaps == (SwapPair("A", "B", implied=IMPLIED_AUDIO),)

    def test_any_card_may_swap_on_either_side(self):
        assert TemplateSpec("t", back_swaps=(SwapPair("A", "B"),)).swaps
        assert TemplateSpec(
            "t", answer_field="W", front_swaps=(SwapPair("A", "B"),)
        ).swaps
        assert not TemplateSpec("t", answer_field="W").swaps


class TestTheOldSwapKeys:
    def test_swap_from_and_to_are_one_front_pair(self):
        spec = TemplateSpec.of("t", {"swap_from": "Definition", "swap_to": "Example 1"})
        assert spec.front_swaps == (
            SwapPair("Definition", "Example 1", implied=IMPLIED_ANY),
        )
        assert TemplateSpec.of("t", {"swap_from": "Definition"}).front_swaps == ()

    def test_back_audio_reads_as_weak_to_strong_then_middle(self):
        spec = TemplateSpec.of("t", {"back_audio": ["Def", "Ex 1", "Ex 2"]})
        assert spec.back_swaps == (
            SwapPair("Def", "Ex 2", implied=IMPLIED_AUDIO),
            SwapPair("Def", "Ex 1", implied=IMPLIED_AUDIO),
        )
        only_strong = TemplateSpec.of("t", {"back_audio": ["Def", "", "Ex 2"]})
        assert only_strong.back_swaps == (
            SwapPair("Def", "Ex 2", implied=IMPLIED_AUDIO),
        )
        assert TemplateSpec.of("t", {"back_audio": ["", "Ex 1", "Ex 2"]}).swaps is False

    def test_a_list_of_its_own_wins_even_when_empty(self):
        spec = TemplateSpec.of(
            "t",
            {
                "swap_from": "Definition",
                "swap_to": "Example 1",
                "front_swaps": [],
                "back_audio": ["Def", "", "Ex 2"],
                "back_swaps": [{"from": "A", "to": "B", "with": []}],
            },
        )
        assert spec.front_swaps == ()
        assert spec.back_swaps == (SwapPair("A", "B"),)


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

"""One note type's setup checks, one test per finding (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.auto_flip.timing.delays import effective_delays
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import (
    BLOCKING,
    AutoFlipDecks,
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    SwapPair,
    TemplateSpec,
)

_FIELDS = (
    "Front",
    "Back",
    "Example",
    "Audio",
    "Audio 2",
    "Picture",
    "Options",
    "Phrases",
)
_CARD1 = TemplateFront(
    "Card 1",
    "{{Front}}",
    "{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}{{Audio}}",
)
_CARD2 = TemplateFront("Card 2", "{{Back}}", "{{FrontSide}}<hr id=answer>{{Front}}")
_NOTES = [
    {
        "Front": word,
        "Back": f"the meaning of {word}",
        "Example": f"She was {word} today.",
        "Audio": "[sound:a.mp3]",
        "Audio 2": "b.mp3",
        "Picture": '<img src="p.png">',
    }
    for word in ("resilient", "curious", "fragile", "stubborn", "bounce back")
]


def _run(
    *specs: TemplateSpec,
    notes=None,
    fronts=(_CARD1, _CARD2),
    cloze=False,
    flipped=frozenset(),
    flips_question=True,
    graded=True,
) -> list[SetupWarning]:
    templates = {f.name: TemplateSpec(f.name) for f in fronts}
    templates.update({s.name: s for s in specs})
    return SetupChecks(
        NoteTypeModel("Basic+Example", _FIELDS, tuple(fronts), is_cloze=cloze),
        NoteTypeSetup("Basic+Example", templates=templates),
        _NOTES if notes is None else notes,
        flipped,
        auto_flips_question=flips_question,
        answers_graded=graded,
    ).run()


def _codes(found: list[SetupWarning]) -> list[str]:
    return [w.code for w in found]


def _card2(**values) -> TemplateSpec:
    return TemplateSpec("Card 2", answer_field="Front", **values)


def _front(source: str, target: str) -> tuple[SwapPair, ...]:
    return (SwapPair(source, target),)


def _card1_audio(source: str, target: str) -> TemplateSpec:
    return TemplateSpec("Card 1", back_audio_swaps=(SwapPair(source, target),))


class TestAGoodSetup:
    def test_finds_nothing(self):
        spec = _card2(front_swaps=_front("Back", "Example"), unlocks_after="Card 1")
        assert _run(spec) == []

    def test_back_audio_finds_nothing(self):
        assert _run(_card1_audio("Audio", "Audio 2")) == []


class TestBlocking:
    def test_field_missing(self):
        found = _run(_card2(choices_field="Distractors"))
        assert _codes(found) == ["field_missing"]
        assert found[0].blocks and dict(found[0].params)["field"] == "Distractors"

    def test_template_missing(self):
        assert _codes(_run(_card2(unlocks_after="Card 9"))) == ["template_missing"]

    def test_unlock_cycle(self):
        found = _run(
            TemplateSpec("Card 1", unlocks_after="Card 2"),
            _card2(unlocks_after="Card 1"),
        )
        assert _codes(found) == ["unlock_cycle"]
        assert dict(found[0].params)["templates"] == "Card 1 → Card 2 → Card 1"

    def test_swap_to_answer(self):
        assert _codes(_run(_card2(front_swaps=_front("Back", "Front")))) == [
            "swap_to_answer"
        ]

    def test_back_without_answer(self):
        back = TemplateFront("Card 2", "{{Back}}", "{{Example}}")
        found = _run(_card2(answer_mode="say"), fronts=(_CARD1, back))
        assert _codes(found) == ["back_without_answer"]

    def test_kind_mismatch(self):
        assert _codes(_run(_card2(front_swaps=_front("Back", "Audio")))) == [
            "kind_mismatch"
        ]

    def test_not_audio_on_the_back(self):
        found = _run(_card1_audio("Back", "Audio 2"))
        assert _codes(found) == ["not_audio"] and found[0].blocks
        assert _codes(_run(_card1_audio("Audio", "Picture"))) == ["not_audio"]

    def test_a_back_pair_to_the_answer(self):
        spec = TemplateSpec(
            "Card 2", answer_field="Front", back_audio_swaps=_front("Audio", "Front")
        )
        assert _codes(_run(spec)) == ["swap_to_answer"]

    def test_field_empty_all(self):
        notes = [{**note, "Example": ""} for note in _NOTES]
        found = _run(_card2(front_swaps=_front("Back", "Example")), notes=notes)
        assert "field_empty_all" in _codes(found)

    def test_every_blocking_code_is_tested_here(self):
        assert {
            "field_missing",
            "template_missing",
            "unlock_cycle",
            "swap_to_answer",
            "back_without_answer",
            "kind_mismatch",
            "not_audio",
            "field_empty_all",
        } == BLOCKING


class TestWarnings:
    def test_field_empty_some_with_its_share(self):
        notes = [{**_NOTES[0], "Example": ""}, *_NOTES[1:]]
        found = _run(_card2(front_swaps=_front("Back", "Example")), notes=notes)
        assert _codes(found) == ["field_empty_some"]
        assert dict(found[0].params)["percent"] == 20 and not found[0].blocks

    def test_mask_unmatched(self):
        notes = [{**note, "Example": "Nothing to see."} for note in _NOTES]
        found = _run(_card2(front_swaps=_front("Back", "Example")), notes=notes)
        assert _codes(found) == ["mask_unmatched"]

    def test_swap_not_on_front(self):
        front = TemplateFront("Card 2", "{{#Back}}{{type:Back}}{{/Back}}", _CARD2.back)
        found = _run(
            _card2(front_swaps=_front("Back", "Example")), fronts=(_CARD1, front)
        )
        assert _codes(found) == ["swap_not_on_front"] and not found[0].blocks
        found = _run(_card2(front_swaps=_front("Example", "Back")))
        assert _codes(found) == ["swap_not_on_front"]

    def test_audio_not_on_back(self):
        found = _run(_card1_audio("Audio 2", "Audio"))
        assert _codes(found) == ["audio_not_on_back"] and not found[0].blocks

    def test_every_pair_is_checked(self):
        spec = _card2(
            front_swaps=(SwapPair("Back", "Example"), SwapPair("Back", "Front"))
        )
        assert _codes(_run(spec)) == ["swap_to_answer"]

    def test_choices_unreadable(self):
        notes = [{**note, "Options": "{not json"} for note in _NOTES]
        assert _codes(_run(_card2(choices_field="Options"), notes=notes)) == [
            "choices_unreadable"
        ]

    def test_cue_phrases_unmatched(self):
        notes = [{**note, "Phrases": "elsewhere"} for note in _NOTES]
        found = _run(_card2(cue_phrases_field="Phrases"), notes=notes)
        assert _codes(found) == ["cue_phrases_unmatched"]

    def test_template_reports(self):
        quiz = TemplateFront(
            "Card 2",
            '{{Back}}<script>pycmd("omnia:answer:quiz:1:1")</script>',
            "{{Front}}",
        )
        assert _codes(_run(_card2(), fronts=(_CARD1, quiz))) == ["template_reports"]

    def test_overlay_cloze(self):
        assert _codes(_run(_card2(), cloze=True)) == ["overlay_cloze"]

    def test_spoken_auto_flip(self):
        spoken = _card2(answer_mode="say")
        assert _codes(_run(spoken, flipped=frozenset({"Card 2"}))) == [
            "spoken_auto_flip"
        ]
        assert _run(spoken, flipped=frozenset({"Card 2"}), flips_question=False) == []

    def test_answers_not_graded(self):
        # ADR-094: with nothing grading typed and chosen answers, a click changes nothing.
        found = _run(_card2(), graded=False)
        assert _codes(found) == ["answers_not_graded"] and not found[0].blocks
        assert _run(_card2(answer_mode="say"), graded=False) == []  # Voice Answer's
        assert _run(_card2()) == []


class TestSentences:
    def test_every_code_has_its_sentence_in_both_languages(self):
        from omnia.gui.reviewing.word_mastery.help import HelpBook

        book = HelpBook.shipped()
        codes = {*BLOCKING} | {
            "field_empty_some",
            "mask_unmatched",
            "swap_not_on_front",
            "audio_not_on_back",
            "choices_unreadable",
            "cue_phrases_unmatched",
            "template_reports",
            "overlay_cloze",
            "spoken_auto_flip",
            "answers_not_graded",
        }
        for language in ("en", "vi"):
            assert {f"warn_{c}" for c in codes} <= set(book.text(language).ui)


class TestAutoFlipDecks:
    _SECTION = {
        "per_deck": {
            "1": {"use_global": True, "enabled": False},
            "2": {"use_global": False, "enabled": False},
            "3": {"use_global": False, "enabled": True},
            "4": {},
            "5": "not a table",
        }
    }

    @pytest.mark.parametrize("deck_id", [1, 2, 3, 4, 6])
    def test_the_gate_matches_auto_flips_own(self, deck_id):
        # ADR-027: the restated gate is pinned to the owner's logic over its own model.
        section = {
            "per_deck": {k: v for k, v in self._SECTION["per_deck"].items() if k != "5"}
        }
        owner = effective_delays(AutoFlipSettings.parse_obj(section), deck_id)[0]
        assert AutoFlipDecks.from_section(True, section).flips(deck_id) is owner

    @pytest.mark.parametrize("mode", ["auto", "semi_auto", "a newer mode"])
    def test_the_mode_matches_auto_flips_own(self, mode):
        # ADR-027: the restated mode rule is pinned to the owner's model.
        owner = AutoFlipSettings.parse_obj({"mode": mode}).flips_question
        assert AutoFlipDecks.from_section(True, {"mode": mode}).flips_question is owner
        assert AutoFlipDecks.from_section(True, {}).flips_question

    def test_an_unreadable_row_reads_as_no_override(self):
        assert AutoFlipDecks.from_section(True, self._SECTION).flips(5)

    def test_nothing_flips_while_auto_flip_is_off(self):
        assert not AutoFlipDecks.from_section(False, {}).flips(1)
        assert not AutoFlipDecks().flips(1)

    def test_the_card_templates_with_a_flipped_deck(self):
        decks = AutoFlipDecks.from_section(True, self._SECTION)
        assert decks.templates({"A": {2}, "B": {2, 3}, "C": set()}) == {"B"}


class TestTheFindingsPair:
    SETUP = NoteTypeSetup(
        "Basic+Example",
        templates={
            "Card 1": TemplateSpec(
                "Card 1", back_audio_swaps=(SwapPair("Audio", "Audio 2"),)
            ),
            "Card 2": _card2(
                front_swaps=(SwapPair("Back", "Example"), SwapPair("Back", "Front"))
            ),
        },
    )

    def _pair(self, code: str, **params) -> dict[str, str] | None:
        return SetupWarning.of(code, **params).pair(self.SETUP)

    def test_a_front_finding_names_its_front_pair(self):
        assert self._pair("mask_unmatched", template="Card 2", field="Example") == {
            "template": "Card 2",
            "side": "front_swaps",
            "from": "Back",
            "to": "Example",
        }

    def test_a_back_finding_names_its_back_pair(self):
        assert self._pair("not_audio", template="Card 1", field="Audio 2") == {
            "template": "Card 1",
            "side": "back_audio_swaps",
            "from": "Audio",
            "to": "Audio 2",
        }

    def test_a_swap_to_the_answer_names_the_pair_that_does_it(self):
        pair = self._pair("swap_to_answer", template="Card 2", field="Front")
        assert pair is not None and pair["to"] == "Front"

    def test_the_answer_field_empty_is_no_pairs(self):
        assert self._pair("field_empty_all", template="Card 2", field="Front") is None
        found = self._pair("field_empty_some", template="Card 1", field="Audio 2")
        assert found is not None and found["side"] == "back_audio_swaps"

    def test_a_finding_about_no_pair_names_none(self):
        assert self._pair("overlay_cloze") is None
        assert self._pair("choices_unreadable", template="Card 2", field="Back") is None
        assert self._pair("kind_mismatch", template="Card 9", field="Example") is None
        assert self._pair("not_audio", template="Card 2", field="Example") is None

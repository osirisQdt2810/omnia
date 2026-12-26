"""One note type's setup checks, one test per finding (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
    BLOCKING,
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)
from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
    NoteTypeSetup,
    SwapLink,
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
    graded=True,
) -> list[SetupWarning]:
    templates = {f.name: TemplateSpec(f.name) for f in fronts}
    templates.update({s.name: s for s in specs})
    return SetupChecks(
        NoteTypeModel("Basic+Example", _FIELDS, tuple(fronts), is_cloze=cloze),
        NoteTypeSetup("Basic+Example", templates=templates),
        _NOTES if notes is None else notes,
        answers_graded=graded,
    ).run()


def _codes(found: list[SetupWarning]) -> list[str]:
    return [w.code for w in found]


def _card2(**values) -> TemplateSpec:
    return TemplateSpec("Card 2", answer_field="Front", **values)


def _front(source: str, target: str) -> tuple[SwapPair, ...]:
    return (SwapPair(source, target),)


def _card1_audio(source: str, target: str) -> TemplateSpec:
    return TemplateSpec("Card 1", back_swaps=(SwapPair(source, target),))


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
        assert _codes(_run(_card2(unlocks_after="Deck *"))) == ["template_missing"]
        assert "template_missing" not in _codes(_run(_card2(unlocks_after="Card *")))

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

    def test_another_kind_inside_markup(self):
        # The front uses Back in an attribute: audio there cannot work.
        front = TemplateFront(
            "Card 2", '<div title="{{Back}}">{{Back}}</div>', "{{FrontSide}}{{Front}}"
        )
        found = _run(
            _card2(front_swaps=_front("Back", "Audio")), fronts=(_CARD1, front)
        )
        assert _codes(found) == ["kind_in_markup"] and found[0].blocks

    def test_another_kind_used_inside_markup_only_through_type_is_no_block(self):
        # `{{type:Back}}` in a script is left as it is by the swap: the kinds only differ.
        front = TemplateFront(
            "Card 2",
            "<script>var a = '{{type:Back}}';</script>{{Back}}",
            "{{FrontSide}}{{Front}}",
        )
        found = _run(
            _card2(front_swaps=_front("Back", "Audio")), fronts=(_CARD1, front)
        )
        assert "kind_in_markup" not in _codes(found)
        assert "kind_differs" in _codes(found)

    def test_a_back_pair_to_the_answer(self):
        spec = TemplateSpec(
            "Card 2", answer_field="Front", back_swaps=_front("Audio", "Front")
        )
        assert "swap_to_answer" in _codes(_run(spec))

    def test_a_back_pair_from_the_answer_one_way_takes_it_off_the_back(self):
        spec = TemplateSpec(
            "Card 2", answer_field="Front", back_swaps=_front("Front", "Example")
        )
        found = _run(spec)
        assert _codes(found) == ["swap_to_answer"] and found[0].blocks
        assert dict(found[0].params)["field"] == "Front"

    def test_a_front_pair_moving_the_answer_both_ways(self):
        both = (SwapPair("Front", "Example", both=True),)
        assert _codes(_run(_card2(front_swaps=both))) == ["swap_to_answer"]

    def test_field_empty_all(self):
        notes = [{**note, "Example": ""} for note in _NOTES]
        found = _run(_card2(front_swaps=_front("Back", "Example")), notes=notes)
        assert "field_empty_all" in _codes(found)

    def test_answer_empty_all_is_the_answer_fields_own(self):
        notes = [{**note, "Front": ""} for note in _NOTES]
        found = _run(_card2(), notes=notes)
        assert _codes(found) == ["answer_empty_all"]
        assert found[0].blocks and found[0].row == "answer_field"

    def test_every_blocking_code_is_tested_here(self):
        assert {
            "field_missing",
            "template_missing",
            "unlock_cycle",
            "swap_to_answer",
            "kind_in_markup",
            "field_empty_all",
            "answer_empty_all",
            # The trial render's (asking/render_trial.py, tested there).
            "render_failed",
            "front_empty",
            "back_render_failed",
            "regex_invalid",
        } == BLOCKING

    def test_regex_invalid(self):
        level_two = {
            "targets": [
                {"field": "Phrases", "items": {"mode": "regex", "pattern": "("}}
            ]
        }
        spec = TemplateSpec.of(
            "Card 2", {"answer_field": "Front", "level_two": level_two}
        )
        found = _run(spec)
        assert _codes(found) == ["regex_invalid"] and found[0].blocks

    def test_a_level_two_field_the_note_type_lacks(self):
        level_two = {"targets": [{"field": "Synonyms"}]}
        spec = TemplateSpec.of(
            "Card 2", {"answer_field": "Front", "level_two": level_two}
        )
        assert _codes(_run(spec)) == ["field_missing"]


class TestWarnings:
    def test_a_level_two_target_no_note_fills(self):
        level_two = {"targets": [{"field": "Phrases"}]}
        spec = TemplateSpec.of(
            "Card 2", {"answer_field": "Front", "level_two": level_two}
        )
        found = _run(spec)
        assert _codes(found) == ["level_two_no_items"] and not found[0].blocks
        filled = [{**note, "Phrases": "a, b"} for note in _NOTES]
        assert _run(spec, notes=filled) == []

    def test_field_empty_some_with_its_share(self):
        notes = [{**_NOTES[0], "Example": ""}, *_NOTES[1:]]
        found = _run(_card2(front_swaps=_front("Back", "Example")), notes=notes)
        assert _codes(found) == ["field_empty_some"]
        assert dict(found[0].params)["percent"] == 20 and not found[0].blocks
        # A swapped-in field's: shown under its pair, not under a setting.
        assert found[0].row == ""

    def test_answer_empty_some_counts_the_notes_and_sits_under_the_answer_field(self):
        notes = [{**_NOTES[0], "Front": ""}, *_NOTES[1:]]
        found = _run(_card2(), notes=notes)
        assert _codes(found) == ["answer_empty_some"]
        params = dict(found[0].params)
        assert (params["count"], params["total"], params["field"]) == (1, 5, "Front")
        assert not found[0].blocks and found[0].row == "answer_field"

    def test_the_answer_field_swapped_in_too_is_said_once_as_the_answer(self):
        spec = TemplateSpec(
            "Card 2",
            answer_field="Front",
            back_swaps=(SwapPair("Front", "Example", both=True),),
        )
        notes = [{**_NOTES[0], "Front": ""}, *_NOTES[1:]]
        assert _codes(_run(spec, notes=notes)) == ["answer_empty_some"]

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

    def test_swap_not_on_back(self):
        found = _run(_card1_audio("Audio 2", "Audio"))
        assert _codes(found) == ["swap_not_on_back"] and not found[0].blocks

    def test_another_kind_is_said_not_refused(self):
        found = _run(_card2(front_swaps=_front("Back", "Audio")))
        assert _codes(found) == ["kind_differs"] and not found[0].blocks
        # The back too: any field may stand in for any other.
        back = _run(_card1_audio("Back", "Audio 2"))
        assert _codes(back) == ["kind_differs"]

    def test_the_answer_may_change_places_on_the_back(self):
        spec = TemplateSpec(
            "Card 2",
            answer_field="Front",
            back_swaps=(SwapPair("Front", "Example", both=True),),
        )
        assert "swap_to_answer" not in _codes(_run(spec))

    def test_a_linked_pair_is_checked_like_the_groups_own(self):
        group = SwapPair("Back", "Example", links=(SwapLink("Options", "Front"),))
        assert _codes(_run(_card2(front_swaps=(group,)))) == ["swap_to_answer"]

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

    def test_template_reports(self):
        quiz = TemplateFront(
            "Card 2",
            '{{Back}}<script>pycmd("omnia:answer:quiz:1:1")</script>',
            "{{Front}}",
        )
        assert _codes(_run(_card2(), fronts=(_CARD1, quiz))) == ["template_reports"]

    def test_overlay_cloze(self):
        assert _codes(_run(_card2(), cloze=True)) == ["overlay_cloze"]

    def test_answers_not_graded(self):
        # ADR-094: with nothing grading typed and chosen answers, a click changes nothing.
        found = _run(_card2(), graded=False)
        assert _codes(found) == ["answers_not_graded"] and not found[0].blocks
        assert _run(_card2()) == []


class TestSentences:
    def test_every_code_has_its_sentence_in_both_languages(self):
        from omnia.gui.reviewing.memory_stage.help import HelpBook

        book = HelpBook.shipped()
        codes = {*BLOCKING} | {
            "field_empty_some",
            "answer_empty_some",
            "mask_unmatched",
            "swap_not_on_front",
            "swap_not_on_back",
            "kind_differs",
            "choices_unreadable",
            "template_reports",
            "overlay_cloze",
            "answers_not_graded",
            "front_unmasked",
            "level_two_no_items",
        }
        for language in ("en", "vi"):
            assert {f"warn_{c}" for c in codes} <= set(book.text(language).ui)


class TestTheFindingsPair:
    SETUP = NoteTypeSetup(
        "Basic+Example",
        templates={
            "Card 1": TemplateSpec(
                "Card 1", back_swaps=(SwapPair("Audio", "Audio 2"),)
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
        assert self._pair("back_render_failed", template="Card 1", field="Audio 2") == {
            "template": "Card 1",
            "side": "back_swaps",
            "from": "Audio",
            "to": "Audio 2",
        }

    def test_a_swap_to_the_answer_names_the_pair_that_does_it(self):
        pair = self._pair("swap_to_answer", template="Card 2", field="Front")
        assert pair is not None and pair["to"] == "Front"

    def test_the_answer_field_empty_is_no_pairs(self):
        assert self._pair("answer_empty_all", template="Card 2", field="Front") is None
        assert self._pair("answer_empty_some", template="Card 2", field="Front") is None
        found = self._pair("field_empty_some", template="Card 1", field="Audio 2")
        assert found is not None and found["side"] == "back_swaps"

    def test_a_finding_under_its_pair_or_its_setting_is_shown_in_place(self):
        def placed(code: str, **params) -> bool:
            return SetupWarning.of(code, **params).shown_in_place(self.SETUP)

        assert placed("answer_empty_some", template="Card 2", field="Front")
        assert placed("field_empty_some", template="Card 1", field="Audio 2")
        assert not placed("overlay_cloze")
        assert not placed("choices_unreadable", template="Card 2", field="Back")

    def test_a_finding_about_no_pair_names_none(self):
        assert self._pair("overlay_cloze") is None
        assert self._pair("choices_unreadable", template="Card 2", field="Back") is None
        assert self._pair("kind_differs", template="Card 9", field="Example") is None
        assert (
            self._pair("swap_not_on_back", template="Card 2", field="Example") is None
        )

    def test_a_finding_on_a_linked_pair_names_that_pair_on_its_side(self):
        setup = NoteTypeSetup(
            "Basic+Example",
            templates={
                "Card 2": _card2(
                    front_swaps=(
                        SwapPair(
                            "Back", "Example", links=(SwapLink("Audio", "Audio 2"),)
                        ),
                    )
                )
            },
        )
        warning = SetupWarning.of(
            "kind_differs", template="Card 2", field="Audio 2", side="front_swaps"
        )
        assert warning.pair(setup) == {
            "template": "Card 2",
            "side": "front_swaps",
            "from": "Audio",
            "to": "Audio 2",
        }


class TestAnAnswerFieldOfIds:
    IDS = [{**note, "Picture": f"06-28{i}3"} for i, note in enumerate(_NOTES)]

    def test_ids_in_the_answer_field_are_said(self):
        spec = TemplateSpec("Card 1", answer_field="Picture")

        (found,) = [
            w for w in _run(spec, notes=self.IDS) if w.code == "answer_looks_like_id"
        ]

        assert dict(found.params) == {
            "template": "Card 1",
            "field": "Picture",
            "example": "06-2803",
        }
        assert not found.blocks

    def test_words_or_repeated_values_are_answers(self):
        words = TemplateSpec("Card 1", answer_field="Front")
        assert not [w for w in _run(words) if w.code == "answer_looks_like_id"]
        same = [{**note, "Picture": "B2"} for note in _NOTES]
        repeated = TemplateSpec("Card 1", answer_field="Picture")
        assert not [
            w for w in _run(repeated, notes=same) if w.code == "answer_looks_like_id"
        ]

    def test_too_few_notes_say_nothing(self):
        spec = TemplateSpec("Card 1", answer_field="Picture")
        found = _run(spec, notes=self.IDS[:2])
        assert not [w for w in found if w.code == "answer_looks_like_id"]

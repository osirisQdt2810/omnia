"""The setup checks run when Memory Stages' settings are saved, one check at a time."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import LANGUAGE_CODES as LANGUAGES
from omnia.gui.reviewing.word_mastery.help import HelpBook
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.auto_flip.timing.delays import effective_delays
from omnia.plugins.reviewing.word_mastery.overlay.builder import OverlaySpec
from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import (
    BLOCKING,
    AutoFlipDecks,
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)
from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT

_FIELDS = ("Phrasal", "Meaning", "Meaning (vi)", "Example", "Family")
_TYPED = TemplateFront("Meaning → Phrasal", "{{Meaning}}<br>{{type:Phrasal}}")
_EXAMPLE = TemplateFront("Example", "{{Example}} {{hint:Meaning}}")
_FAMILY = TemplateFront("Other particles", "{{Family}}: what does each mean?")
_MODEL = NoteTypeModel("Phrasal Verbs", _FIELDS, (_TYPED, _EXAMPLE, _FAMILY))
_ROLES = NoteTypeRoles.of(
    core=[_TYPED.name, _EXAMPLE.name], relation=[_FAMILY.name], truth=[_TYPED.name]
)
_SPEC = OverlaySpec(answer_field="Phrasal", cue_field="Meaning (vi)")


def _note(phrasal: str = "give up", family: str = "") -> dict[str, str]:
    return {"Phrasal": phrasal, "Meaning (vi)": "từ bỏ", "Family": family}


def _checks(**overrides) -> SetupChecks:
    values = {
        "model": _MODEL,
        "roles": _ROLES,
        "spec": _SPEC,
        "notes": [_note() for _ in range(10)],
    }
    values.update(overrides)
    return SetupChecks(**values)


def _codes(warnings: list[SetupWarning]) -> list[str]:
    return [w.code for w in warnings]


class TestAGoodSetup:
    def test_the_phrasal_verbs_example_raises_nothing(self):
        assert _checks().run() == []


class TestMainCardTypes:
    def test_no_truth_or_core_card_type(self):
        roles = NoteTypeRoles.of(core=[], relation=[_FAMILY.name], truth=[])
        assert _codes(_checks(roles=roles).main_card_types()) == ["no_main"]

    def test_one_core_card_type_is_enough(self):
        roles = NoteTypeRoles.of(core=[_EXAMPLE.name], relation=[], truth=[])
        assert _checks(roles=roles).main_card_types() == []


class TestTruthTyping:
    def _untyped_truth(
        self, flipped: frozenset[str], spec: OverlaySpec | None = None
    ) -> list[SetupWarning]:
        roles = NoteTypeRoles.of(
            core=[_TYPED.name, _EXAMPLE.name], relation=[], truth=[_EXAMPLE.name]
        )
        return _checks(
            roles=roles, spec=spec or OverlaySpec(), auto_flipped=flipped
        ).truth_typing()

    def test_an_untyped_truth_card_in_an_auto_flipped_deck(self):
        warnings = self._untyped_truth(frozenset({_EXAMPLE.name}))
        assert warnings == [SetupWarning.of("truth_untyped", template="Example")]

    def test_fine_when_the_overlay_asks_on_it(self):
        # The overlay's choice or typing box measures it, and holds Auto Flip's timer.
        flipped = frozenset({_EXAMPLE.name})
        assert self._untyped_truth(flipped, _SPEC) == []
        switched_off = OverlaySpec(answer_field="Phrasal", templates={"Example": False})
        assert _codes(self._untyped_truth(flipped, switched_off)) == ["truth_untyped"]

    def test_fine_while_auto_flip_does_not_grade_its_deck(self):
        assert self._untyped_truth(frozenset({_TYPED.name})) == []

    def test_a_typed_truth_card_is_fine_with_auto_flip(self):
        assert _checks(auto_flipped=frozenset({_TYPED.name})).truth_typing() == []


class TestRelationCards:
    def test_a_relation_card_asking_the_main_question_is_flagged(self):
        twin = TemplateFront("Typed again", "{{type:Phrasal}} {{Meaning}}")
        model = NoteTypeModel("P", _FIELDS, (_TYPED, twin))
        roles = NoteTypeRoles.of(core=[_TYPED.name], relation=[twin.name], truth=[])
        warnings = _checks(model=model, roles=roles).relation_cards()
        assert warnings == [
            SetupWarning.of("relation_main", template="Typed again", main=_TYPED.name)
        ]

    def test_showing_the_answer_beside_other_fields_is_a_real_relation_card(self):
        synonym = TemplateFront("Synonyms", "{{Phrasal}} → {{Family}}?")
        shown = TemplateFront("Phrasal → Meaning", "{{Phrasal}}")
        model = NoteTypeModel("P", _FIELDS, (shown, synonym))
        roles = NoteTypeRoles.of(core=[shown.name], relation=[synonym.name], truth=[])
        assert _checks(model=model, roles=roles).relation_cards() == []

    def test_a_back_revealing_another_field_is_a_real_relation_card(self):
        shown = TemplateFront(
            "Phrasal → Meaning", "{{Phrasal}}", "{{FrontSide}}<hr>{{Meaning}}"
        )
        synonym = TemplateFront(
            "Synonyms", "{{Phrasal}}: same meaning?", "{{FrontSide}} {{Family}}"
        )
        model = NoteTypeModel("P", _FIELDS, (shown, synonym))
        roles = NoteTypeRoles.of(core=[shown.name], relation=[synonym.name], truth=[])
        assert _checks(model=model, roles=roles).relation_cards() == []

    def test_a_back_revealing_what_the_main_back_does_is_still_the_main_question(self):
        shown = TemplateFront(
            "Phrasal → Meaning", "{{Phrasal}}", "{{FrontSide}}<hr>{{Meaning}}"
        )
        again = TemplateFront("Again", "{{Phrasal}}?", "{{Meaning}}")
        model = NoteTypeModel("P", _FIELDS, (shown, again))
        roles = NoteTypeRoles.of(core=[shown.name], relation=[again.name], truth=[])
        warnings = _checks(model=model, roles=roles).relation_cards()
        assert warnings == [
            SetupWarning.of("relation_main", template="Again", main=shown.name)
        ]

    def test_a_relation_card_not_using_the_answer_is_fine(self):
        assert _checks().relation_cards() == []

    def test_without_an_answer_field_there_is_nothing_to_compare(self):
        twin = TemplateFront("Typed again", _TYPED.source)
        model = NoteTypeModel("P", _FIELDS, (_TYPED, twin))
        roles = NoteTypeRoles.of(core=[_TYPED.name], relation=[twin.name], truth=[])
        assert _checks(model=model, roles=roles, spec=OverlaySpec()).run() == []

    def test_the_ankivocabulary_sample_is_not_flagged(self):
        sample = REPO_ROOT / "docs" / "samples" / "ankivocabulary"
        document = SampleDocument.read(sample / DOCUMENT_FILE)
        data, roles = document.note_type, document.manifest
        model = NoteTypeModel(
            data["name"],
            tuple(f["name"] if isinstance(f, dict) else f for f in data["fields"]),
            tuple(TemplateFront(t["name"], t["front"]) for t in data["templates"]),
        )
        mastery = roles["word_mastery"]
        checks = SetupChecks(
            model,
            NoteTypeRoles.of(
                mastery["core_templates"],
                mastery["relation_templates"],
                mastery["truth_templates"],
            ),
            OverlaySpec(answer_field="Word"),
        )
        assert checks.run() == []


class TestOverlayCardTypes:
    def test_a_cloze_note_type_cannot_take_the_overlay(self):
        model = NoteTypeModel("Cloze", _FIELDS, (_TYPED,), is_cloze=True)
        assert _codes(_checks(model=model).overlay_card_types()) == ["overlay_cloze"]
        assert _checks(model=model, spec=OverlaySpec()).overlay_card_types() == []

    def test_a_card_type_running_its_own_quiz(self):
        quiz = TemplateFront(
            _EXAMPLE.name, _EXAMPLE.source, 'pycmd("omnia:word_mastery:score:1:1")'
        )
        model = NoteTypeModel("P", _FIELDS, (_TYPED, quiz, _FAMILY))
        assert _checks(model=model).overlay_card_types() == [
            SetupWarning.of("template_reports", template="Example")
        ]

    def test_not_listed_where_the_overlay_is_off(self):
        quiz = TemplateFront(_FAMILY.name, "{{Family}}", "omnia:word_mastery:score")
        model = NoteTypeModel("P", _FIELDS, (_TYPED, quiz))
        assert _checks(model=model).overlay_card_types() == []  # a relation card type


class TestTemplateFront:
    def test_uses_tells_typed_shown_and_hinted_apart_and_skips_sections(self):
        front = TemplateFront(
            "t",
            "{{#Note}}{{Note}}{{/Note}}{{^X}}{{/X}}{{type:Word}}{{edit:Word}}"
            "{{edit:hint:Meaning}}{{tts en_US:Audio}}",
        )
        assert front.uses() == {
            "Note": {"show"},
            "Word": {"type", "show"},
            "Meaning": {"hint"},
            "Audio": {"show"},
        }
        assert front.asks_typing


class TestAnswerField:
    def test_a_field_the_note_type_does_not_have(self):
        spec = OverlaySpec(answer_field="Word")
        assert _checks(spec=spec).answer_field() == [
            SetupWarning.of("answer_missing", field="Word")
        ]

    def test_empty_in_more_than_a_fifth_of_the_notes(self):
        notes = [_note() for _ in range(7)] + [_note("<br>") for _ in range(3)]
        assert _checks(notes=notes).answer_field() == [
            SetupWarning.of(
                "answer_empty", field="Phrasal", count=3, total=10, percent=30
            )
        ]

    def test_a_fifth_is_still_fine(self):
        notes = [_note() for _ in range(8)] + [_note("") for _ in range(2)]
        assert _checks(notes=notes).answer_field() == []

    def test_no_sample_no_share_warning(self):
        assert _checks(notes=[]).answer_field() == []


class TestCueField:
    def test_the_cue_field_is_the_answer_field(self):
        spec = OverlaySpec(answer_field="Phrasal", cue_field="Phrasal")
        assert _codes(_checks(spec=spec).cue_field()) == ["cue_is_answer"]

    def test_a_cue_field_the_note_type_does_not_have(self):
        spec = OverlaySpec(answer_field="Phrasal", cue_field="Hint")
        assert _codes(_checks(spec=spec).cue_field()) == ["cue_missing"]


class TestChoicesField:
    _SPEC = OverlaySpec(answer_field="Phrasal", choices_field="Family")

    def test_unreadable_in_more_than_a_fifth_of_the_notes_that_fill_it(self):
        notes = (
            [_note(family="give in || give out") for _ in range(3)]
            + [_note(family="{broken json") for _ in range(2)]
            + [_note() for _ in range(5)]
        )
        assert _checks(spec=self._SPEC, notes=notes).choices_field() == [
            SetupWarning.of(
                "choices_unreadable", field="Family", count=2, total=5, percent=40
            )
        ]

    def test_empty_fields_are_not_counted(self):
        notes = [_note(family="give in || give out")] + [_note() for _ in range(9)]
        assert _checks(spec=self._SPEC, notes=notes).choices_field() == []

    def test_a_choices_field_the_note_type_does_not_have(self):
        spec = OverlaySpec(answer_field="Phrasal", choices_field="Options")
        assert _codes(_checks(spec=spec).choices_field()) == ["choices_missing"]


class TestCuePhrasesField:
    _SPEC = OverlaySpec(answer_field="Example", cue_phrases_field="Family")

    @staticmethod
    def _note(example: str, phrases: str) -> dict[str, str]:
        return {"Phrasal": "give up", "Example": example, "Family": phrases}

    def test_a_cue_phrases_field_the_note_type_does_not_have(self):
        spec = OverlaySpec(answer_field="Phrasal", cue_phrases_field="KeyPhrases")
        assert _checks(spec=spec).cue_phrases_field() == [
            SetupWarning.of("cue_phrases_missing", field="KeyPhrases")
        ]

    def test_phrases_missing_the_answer_in_more_than_a_fifth_of_the_notes(self):
        notes = (
            [self._note("she gave up smoking", "give up || smoking") for _ in range(3)]
            + [self._note("she gave up smoking", "carry on") for _ in range(2)]
            + [self._note("she gave up smoking", "") for _ in range(5)]
        )
        assert _checks(spec=self._SPEC, notes=notes).cue_phrases_field() == [
            SetupWarning.of(
                "cue_phrases_unmatched", field="Family", count=2, total=5, percent=40
            )
        ]

    def test_phrases_found_in_any_inflection_are_fine(self):
        notes = [self._note("she gave up smoking", "give up") for _ in range(10)]
        assert _checks(spec=self._SPEC, notes=notes).cue_phrases_field() == []

    def test_notes_without_an_answer_are_not_counted(self):
        notes = [self._note("", "carry on") for _ in range(10)]
        assert _checks(spec=self._SPEC, notes=notes).cue_phrases_field() == []


class TestScopeFields:
    def test_group_and_distinct_fields_the_note_type_does_not_have(self):
        spec = OverlaySpec(
            answer_field="Phrasal", group_field="Section", distinct_field="Topic"
        )
        assert _checks(spec=spec).scope_fields() == [
            SetupWarning.of("group_missing", field="Section"),
            SetupWarning.of("distinct_missing", field="Topic"),
        ]

    def test_one_field_cannot_be_both(self):
        spec = OverlaySpec(
            answer_field="Phrasal", group_field="Family", distinct_field="Family"
        )
        assert _checks(spec=spec).scope_fields() == [
            SetupWarning.of("group_is_distinct", field="Family")
        ]

    def test_existing_distinct_fields_are_fine(self):
        spec = OverlaySpec(
            answer_field="Phrasal", group_field="Family", distinct_field="Meaning"
        )
        assert _checks(spec=spec).scope_fields() == []


class TestSpokenAutoFlip:
    _SPOKEN = OverlaySpec(answer_field="Phrasal", answer_mode="say")

    def test_spoken_answers_on_an_auto_flipped_overlay_card_type(self):
        flipped = frozenset({_TYPED.name, _FAMILY.name})
        warnings = _checks(spec=self._SPOKEN, auto_flipped=flipped).spoken_auto_flip()
        # The relation card type gets no panel, so only the Truth card type is listed.
        assert warnings == [SetupWarning.of("spoken_auto_flip", template=_TYPED.name)]

    def test_typed_answers_or_no_auto_flip_say_nothing(self):
        flipped = frozenset({_TYPED.name})
        assert _checks(auto_flipped=flipped).spoken_auto_flip() == []
        assert _checks(spec=self._SPOKEN).spoken_auto_flip() == []

    def test_nothing_to_say_in_semi_auto_where_the_learner_flips(self):
        flipped = frozenset({_TYPED.name})
        checks = _checks(
            spec=self._SPOKEN, auto_flipped=flipped, auto_flips_question=False
        )
        assert checks.spoken_auto_flip() == []

    def test_it_is_part_of_the_full_run(self):
        flipped = frozenset({_TYPED.name})
        codes = _codes(_checks(spec=self._SPOKEN, auto_flipped=flipped).run())
        assert codes == ["spoken_auto_flip"]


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

    def test_the_card_types_with_a_flipped_deck(self):
        decks = AutoFlipDecks.from_section(True, self._SECTION)
        assert decks.templates({"A": {2}, "B": {2, 3}, "C": set()}) == {"B"}


class TestWarningText:
    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_code_has_a_sentence_taking_its_values(self, language):
        ui = HelpBook.shipped().text(language).ui
        samples = [
            SetupWarning.of("no_main"),
            SetupWarning.of("truth_untyped", template="T"),
            SetupWarning.of("relation_main", template="R", main="M"),
            SetupWarning.of("answer_missing", field="F"),
            SetupWarning.of("answer_empty", field="F", count=3, total=10, percent=30),
            SetupWarning.of("cue_is_answer", field="F"),
            SetupWarning.of("cue_missing", field="F"),
            SetupWarning.of("choices_missing", field="F"),
            SetupWarning.of(
                "choices_unreadable", field="F", count=2, total=5, percent=40
            ),
            SetupWarning.of("overlay_cloze"),
            SetupWarning.of("template_reports", template="T"),
            SetupWarning.of("cue_phrases_missing", field="F"),
            SetupWarning.of(
                "cue_phrases_unmatched", field="F", count=2, total=5, percent=40
            ),
            SetupWarning.of("group_missing", field="F"),
            SetupWarning.of("distinct_missing", field="F"),
            SetupWarning.of("group_is_distinct", field="F"),
            SetupWarning.of("spoken_auto_flip", template="T"),
        ]
        for warning in samples:
            assert warning.text(ui).strip(), warning.code
        # Every sentence the language files hold is reachable from a sample above.
        assert {f"warn_{w.code}" for w in samples} == {
            key for key in ui if key.startswith("warn_")
        }


class TestWhatBlocksASave:
    """A setup that cannot work as written is not saved; one that only looks wrong is."""

    def test_every_blocking_code_is_one_a_check_says(self):
        ui = HelpBook.shipped().text("en").ui

        assert {f"warn_{code}" for code in BLOCKING} <= set(ui)

    @pytest.mark.parametrize(
        ("code", "blocks"),
        [
            ("no_main", True),
            ("answer_missing", True),
            ("group_is_distinct", True),
            ("cue_is_answer", False),
            ("answer_empty", False),
            ("spoken_auto_flip", False),
        ],
    )
    def test_a_warning_says_whether_it_blocks(self, code, blocks):
        assert SetupWarning.of(code).blocks is blocks

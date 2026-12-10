"""Which fields a spoken answer is compared with, on any note type (pure).

The order under test: the note type's own entry, then the older global setting when it is
stored, then what the card shows, then the older default. A field the note type does not have
never stops the search.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    CardView,
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.samples.sample_library.catalog.document import SampleDocument
from tests.conftest import REPO_ROOT

_BASIC_FRONT = "{{Front}}"
_BASIC_BACK = "{{FrontSide}}<hr id=answer>{{Back}}"
_REVERSED_FRONT = "{{Back}}"
_REVERSED_BACK = "{{FrontSide}}<hr id=answer>{{Front}}"
_BASIC = {"Front": "der Hund", "Back": "the dog"}


def _resolver(**section) -> ModelAnswerResolver:
    """A resolver over ``section`` as STORED (so it knows which keys the learner saved)."""
    return ModelAnswerResolver(VoiceAnswerSettings.parse_obj(section))


def _card(note_type="Basic", front=_BASIC_FRONT, back=_BASIC_BACK, fields=None, ord=0):
    return CardView(
        note_type=note_type,
        front=front,
        back=back,
        fields=_BASIC if fields is None else fields,
        ordinal=ord,
    )


class TestWhatTheCardShows:
    def test_basic_is_compared_with_its_back(self):
        assert _resolver().answer(_card()).text == "the dog"

    def test_the_reversed_card_is_compared_with_its_front(self):
        card = _card(front=_REVERSED_FRONT, back=_REVERSED_BACK, ord=1)

        assert _resolver().answer(card).text == "der Hund"

    def test_a_cloze_card_is_compared_with_what_its_deletions_hide(self):
        fields = {
            "Text": "{{c1::Paris}} is on the {{c2::Seine}}, like {{c1::the Louvre}}.",
            "Back Extra": "Notes",
        }
        cloze = dict(front="{{cloze:Text}}", back="{{cloze:Text}}<br>{{Back Extra}}")

        first = _resolver().answer(_card("Cloze", fields=fields, ord=0, **cloze))
        second = _resolver().answer(_card("Cloze", fields=fields, ord=1, **cloze))

        assert first.text == "Paris\nthe Louvre"
        assert second.text == "Seine"

    def test_an_empty_field_or_a_pictures_field_is_passed_over(self):
        fields = {
            "Front": "Q",
            "Extra": "",
            "Picture": '<img src="a.png"> Figure 1: the flow',
            "Back": "A",
        }
        card = _card(back="{{Extra}}{{Picture}}{{Back}}", fields=fields)

        assert _resolver().answer(card).text == "A"

    def test_with_nothing_shown_it_is_the_older_default(self):
        fields = {"Front": "Q", "Back": "A", "Say": "B"}

        assert _resolver().answer(_card(back="", fields=fields)).text == "A\nB"


class TestInterviewSpeakingsAskCard:
    """Derived from the sample's real templates, with no setting at all."""

    @pytest.fixture(scope="class")
    def ask(self):
        text = (
            REPO_ROOT / "docs" / "samples" / "interview-speaking" / "sample.md"
        ).read_text(encoding="utf-8")
        note_type = SampleDocument.parse(text).note_type
        template = next(t for t in note_type["templates"] if t["name"] == "Ask")
        fields = dict.fromkeys(note_type["fields"], "")
        fields.update(
            AskCard="1",
            Prompt="Why should we train staff?",
            Answer="Training pays off in the long run.",
            Back="Why: retention",
            KeyPhrases="pay off || in the long run",
        )
        return _card("Interview Speaking", template["front"], template["back"], fields)

    def test_its_answer_is_the_answer_field(self, ask):
        assert _resolver().answer(ask).text == "Training pays off in the long run."

    def test_its_key_phrases_are_found_by_name(self, ask):
        assert _resolver().answer(ask).key_phrases == ("pay off", "in the long run")


class TestTheNoteTypesOwnEntry:
    def test_its_fields_win_over_everything(self):
        resolver = _resolver(
            answer_fields="Back",
            note_types={"Basic": {"answer_fields": "Front"}},
        )

        assert resolver.answer(_card()).text == "der Hund"

    def test_a_blank_entry_detects_from_the_card_skipping_the_older_setting(self):
        resolver = _resolver(
            answer_fields="Front",
            note_types={"Basic": {"answer_fields": ""}},
        )

        assert resolver.answer(_card()).text == "the dog"

    def test_an_entry_naming_only_fields_the_note_lacks_detects_too(self):
        resolver = _resolver(note_types={"Basic": {"answer_fields": "Gone"}})

        assert resolver.answer(_card()).text == "the dog"

    def test_an_entry_that_is_not_a_table_is_no_entry(self):
        resolver = _resolver(note_types={"Basic": "oops"}, answer_fields="Front")

        assert resolver.answer(_card()).text == "der Hund"


class TestTheOlderGlobalSetting:
    def test_when_stored_it_still_wins_over_what_the_card_shows(self):
        resolver = _resolver(answer_fields="Front")

        assert resolver.answer(_card()).text == "der Hund"

    def test_when_not_stored_its_default_does_not_count(self):
        # The model's default is "Back, Say": on the reversed card it would read the question.
        card = _card(front=_REVERSED_FRONT, back=_REVERSED_BACK, ord=1)

        assert _resolver().answer(card).text == "der Hund"

    def test_it_is_skipped_on_a_note_type_that_has_none_of_its_fields(self):
        fields = {"Text": "{{c1::Paris}}", "Back Extra": ""}
        card = _card("Cloze", "{{cloze:Text}}", "{{cloze:Text}}", fields)

        assert _resolver(answer_fields="Back, Say").answer(card).text == "Paris"


class TestKeyPhrases:
    _FIELDS = {"Front": "Q", "Back": "A", "Points": "a || b", "Key Phrases": "c"}

    def test_the_entrys_field_wins(self):
        resolver = _resolver(note_types={"Basic": {"key_phrases_field": "Points"}})

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ("a", "b")

    def test_an_explicit_none_means_none(self):
        resolver = _resolver(note_types={"Basic": {"key_phrases_field": ""}})

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ()

    def test_without_one_a_field_named_key_phrases_is_found(self):
        assert _resolver().answer(_card(fields=self._FIELDS)).key_phrases == ("c",)

    def test_the_older_setting_applies_where_there_is_no_entry(self):
        resolver = _resolver(key_phrases_field="Points")

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ("a", "b")

    def test_the_older_explicit_none_still_means_none(self):
        resolver = _resolver(key_phrases_field="")

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ()

    def test_a_field_the_note_lacks_is_no_key_phrases(self):
        # A ticked card names its key phrases; nothing stands in for them (ADR-095).
        resolver = _resolver(note_types={"Basic": {"key_phrases_field": "Gone"}})

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ()

    def test_a_card_that_names_none_reads_the_forms_default(self):
        resolver = _resolver(note_types={"Basic": {"answer_fields": "Back"}})
        fields = {**self._FIELDS, "KeyPhrases": "d"}

        assert resolver.answer(_card(fields=fields)).key_phrases == ("d",)


def _cards(**cards) -> dict:
    """A per-card entry for Basic (``ALL`` stands for "*", every card)."""
    return {"Basic": {"cards": {k.replace("ALL", "*"): v for k, v in cards.items()}}}


class TestCards:
    _FIELDS = {"Front": "Q", "Back": "A", "Word": "resilience", "Points": "x"}

    def test_an_entry_from_before_cards_is_every_card(self):
        resolver = _resolver(note_types={"Basic": {"key_phrases_field": "Points"}})

        assert resolver.runs_on("Basic", "Card 2")
        card = _card(fields=self._FIELDS)
        assert resolver.answer(replace(card, template="Card 2")).key_phrases == ("x",)

    def test_a_card_not_ticked_is_not_run_on(self):
        resolver = _resolver(note_types=_cards(**{"Card 1": {}}))

        assert resolver.runs_on("Basic", "Card 1")
        assert not resolver.runs_on("Basic", "Card 2")
        assert resolver.runs_on(
            "Other", "Card 2"
        )  # a note type with no entry: every card
        card = replace(_card(fields=self._FIELDS), template="Card 2")
        assert resolver.answer(card) == ModelAnswer()

    def test_each_ticked_card_has_its_own_key_phrases_and_stemming(self):
        resolver = _resolver(
            note_types=_cards(
                **{
                    "Card 1": {"key_phrases_field": "Word", "stem": False},
                    "Card 2": {"key_phrases_field": "Points"},
                }
            )
        )
        card = _card(fields=self._FIELDS)

        first = resolver.answer(replace(card, template="Card 1"))
        second = resolver.answer(replace(card, template="Card 2"))

        assert (first.key_phrases, first.stem) == (("resilience",), False)
        assert (second.key_phrases, second.stem) == (("x",), True)

    def test_all_cards_serves_every_template(self):
        resolver = _resolver(note_types=_cards(ALL={"key_phrases_field": "Word"}))

        card = replace(_card(fields=self._FIELDS), template="Anything")
        assert resolver.answer(card).key_phrases == ("resilience",)

    def test_language_and_mode_are_the_cards_own(self):
        resolver = _resolver(
            language="en",
            note_types=_cards(**{"Card 1": {"language": "vi", "mode": "auto"}}),
        )

        assert resolver.language_for("Basic", "Card 1") == "vi"
        assert resolver.hands_free("Basic", "Card 1")
        assert not resolver.hands_free("Basic", "Card 2")  # not ticked: never listens
        assert resolver.hands_free_anywhere()

    def test_a_stem_value_that_is_not_true_or_false_is_on(self):
        resolver = _resolver(note_types=_cards(ALL={"stem": "no"}))

        assert resolver.stems("Basic", "Card 1")


class TestLanguage:
    def test_a_note_types_own_language_wins(self):
        resolver = _resolver(language="en", note_types={"French": {"language": "fr"}})

        assert resolver.language_for("French") == "fr"
        assert resolver.language_for("Basic") == "en"

    def test_a_blank_one_is_the_default_language(self):
        resolver = _resolver(language="vi", note_types={"Basic": {"language": ""}})

        assert resolver.language_for("Basic") == "vi"

    def test_the_default_may_be_detect(self):
        assert _resolver(language="").language_for("Basic") == ""


class TestHandsFree:
    def test_the_mode_applies_to_every_note_type_without_its_own(self):
        assert _resolver(mode="auto").hands_free("Basic")
        assert not _resolver().hands_free("Basic")

    def test_a_note_types_own_mode_wins_either_way(self):
        resolver = _resolver(
            mode="auto",
            note_types={"Quiz": {"mode": "manual"}, "Talk": {"mode": "auto"}},
        )
        manual = _resolver(note_types={"Talk": {"mode": "auto"}})

        assert not resolver.hands_free("Quiz")
        assert manual.hands_free("Talk") and not manual.hands_free("Basic")

    def test_a_blank_or_unknown_entry_follows_the_mode(self):
        resolver = _resolver(
            mode="auto", note_types={"A": {"mode": ""}, "B": {"mode": "robot"}}
        )

        assert resolver.hands_free("A") and resolver.hands_free("B")

    def test_an_unknown_mode_is_manual(self):
        assert not _resolver(mode="push_to_talk").hands_free("Basic")

    def test_whether_any_card_can_listen(self):
        assert _resolver(mode="auto").hands_free_anywhere()
        assert _resolver(note_types={"T": {"mode": "auto"}}).hands_free_anywhere()
        assert not _resolver(note_types={"T": "odd"}).hands_free_anywhere()
        assert not _resolver().hands_free_anywhere()

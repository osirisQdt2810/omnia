"""Which fields a spoken answer is compared with, for the settings a card reads (pure).

The order under test: the fields the settings name, then what the card shows, then the older
default. A field the note type does not have never stops the search. Which settings a card
reads (card > note type > global) is ``NoteTypeSettings``' job, tested in ``test_scopes``.
"""

from __future__ import annotations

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


def _resolver(**settings) -> ModelAnswerResolver:
    """A resolver over the settings a card reads."""
    return ModelAnswerResolver(VoiceAnswerSettings.parse_obj(settings))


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

    def test_with_nothing_shown_there_is_no_model_answer(self):
        # No "Back, Say" stands in any more: nothing to go by is nothing to compare with.
        fields = {"Front": "Q", "Back": "A", "Say": "B"}

        assert _resolver().answer(_card(back="", fields=fields)).text == ""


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


class TestTheNamedFields:
    def test_they_win_over_what_the_card_shows(self):
        assert _resolver(answer_fields="Front").answer(_card()).text == "der Hund"

    def test_blank_detects_from_the_card(self):
        assert _resolver(answer_fields="").answer(_card()).text == "the dog"

    def test_naming_only_fields_the_note_lacks_detects_too(self):
        assert _resolver(answer_fields="Gone").answer(_card()).text == "the dog"

    def test_they_are_skipped_on_a_note_type_that_has_none_of_them(self):
        fields = {"Text": "{{c1::Paris}}", "Back Extra": ""}
        card = _card("Cloze", "{{cloze:Text}}", "{{cloze:Text}}", fields)

        assert _resolver(answer_fields="Back, Say").answer(card).text == "Paris"

    def test_the_default_is_to_detect(self):
        # On the reversed card "Back, Say" would read the question.
        card = _card(front=_REVERSED_FRONT, back=_REVERSED_BACK, ord=1)

        assert _resolver().answer(card).text == "der Hund"


class TestKeyPhrases:
    _FIELDS = {"Front": "Q", "Back": "A", "Points": "a || b", "Key Phrases": "c"}

    def test_the_named_field_is_read(self):
        resolver = _resolver(key_phrases_field="Points")

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ("a", "b")

    def test_none_named_detects_a_field_named_like_key_phrases(self):
        resolver = _resolver(key_phrases_field="")

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ("c",)

    def test_none_named_and_none_found_is_none(self):
        fields = {"Front": "Q", "Back": "A", "Points": "a || b"}

        assert _resolver().answer(_card(fields=fields)).key_phrases == ()

    def test_the_default_finds_a_field_spelt_another_way(self):
        assert _resolver().answer(_card(fields=self._FIELDS)).key_phrases == ("c",)

    def test_an_exact_name_wins_over_a_loose_one(self):
        fields = {**self._FIELDS, "KeyPhrases": "d"}

        assert _resolver().answer(_card(fields=fields)).key_phrases == ("d",)

    def test_a_field_the_note_lacks_is_no_key_phrases(self):
        # The key phrases are what the card is graded on; nothing stands in (ADR-095).
        resolver = _resolver(key_phrases_field="Gone")

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ()


class TestTheCardsOwnSwitches:
    _FIELDS = {"Front": "Q", "Back": "A", "Word": "resilience"}

    def test_answer_by_voice_off_answers_nothing(self):
        resolver = _resolver(answer_by_voice=False, mode="auto")

        assert not resolver.runs and not resolver.hands_free
        assert resolver.answer(_card(fields=self._FIELDS)) == ModelAnswer()

    def test_stem_off_reaches_the_answer(self):
        answer = _resolver(key_phrases_field="Word", stem=False).answer(
            _card(fields=self._FIELDS)
        )

        assert (answer.key_phrases, answer.stem) == (("resilience",), False)

    def test_the_language_may_be_detect(self):
        assert _resolver(language="vi").language == "vi"
        assert _resolver(language="").language == ""


class TestHandsFree:
    def test_auto_listens_and_manual_does_not(self):
        assert _resolver(mode="auto").hands_free
        assert not _resolver().hands_free

    def test_an_unknown_mode_is_manual(self):
        assert not _resolver(mode="push_to_talk").hands_free

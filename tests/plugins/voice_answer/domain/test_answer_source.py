"""Which fields a spoken answer is compared with, on any note type (pure).

The order under test: the note type's own entry, then the older global setting when it is
stored, then what the card shows, then the older default. A field the note type does not have
never stops the search.
"""

from __future__ import annotations

import pytest

from omnia.plugins.sample_library.domain.document import SampleDocument
from omnia.plugins.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.voice_answer.domain.answer_source import (
    CardView,
    ModelAnswerResolver,
)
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
        text = (REPO_ROOT / "samples" / "interview-speaking" / "sample.md").read_text(
            encoding="utf-8"
        )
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

    def test_a_field_the_note_lacks_falls_back_to_the_name(self):
        resolver = _resolver(note_types={"Basic": {"key_phrases_field": "Gone"}})

        assert resolver.answer(_card(fields=self._FIELDS)).key_phrases == ("c",)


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

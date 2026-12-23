"""The settings a card reads: its card's own, else its note type's, else the global ones.

Voice Answer's whole settings block may differ per note type and per card of it (the Note
types / cards button). ``CardReader`` asks ``NoteTypeSettings`` for the card on screen; these
tests pin the precedence on what Voice Answer actually does with it: the fields it reads, its
language, mode and timings, its checks, its grading and its spoken score.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.recognition import HintAids
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import ScoreOptions
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    scoped,
    scoped_section,
)

_FIELDS = {"Front": "Q", "Back": "A", "Word": "resilience", "KeyPhrases": "a || b"}


def _reader(section: dict) -> CardReader:
    return CardReader(VoiceAnswerSettings(), FakeBridge(), scoped(section))


#: The global settings, the note type's own over them, and Card 2's own over those.
_SECTION = scoped_section(
    {
        "language": "vi",
        "listen_after_seconds": 2.0,
        "start_timeout_seconds": 10.0,
        "good_from": 0.6,
    },
    {"Card 2": {"language": "fr", "key_phrases_field": "Word", "stem": False}},
    language="en",
    listen_after_seconds=1.0,
    grade_from_coverage=True,
)
_CARD_1 = FakeCard(fields=_FIELDS)
_CARD_2 = FakeCard(fields=_FIELDS, template="Card 2")
_OTHER = FakeCard(fields=_FIELDS, note_type_id=2002)


class TestThePrecedence:
    @pytest.mark.parametrize(
        ("card", "language"), [(_CARD_2, "fr"), (_CARD_1, "vi"), (_OTHER, "en")]
    )
    def test_card_over_note_type_over_global(self, card, language):
        assert _reader(_SECTION).language(card) == language

    def test_a_card_reads_its_note_types_values_it_does_not_set(self):
        settings = _reader(_SECTION).settings(_CARD_2)

        assert (settings.listen_after_seconds, settings.good_from) == (2.0, 0.6)
        assert settings.grade_from_coverage  # the global, under both

    def test_the_card_fields_follow_the_scope(self):
        reader = _reader(_SECTION)

        first, second = reader.model_answer(_CARD_1), reader.model_answer(_CARD_2)

        assert (first.key_phrases, first.stem) == (("a", "b"), True)
        assert (second.key_phrases, second.stem) == (("resilience",), False)

    def test_only_one_card_of_a_note_type_answered_by_voice(self):
        section = scoped_section(
            {}, {"Card 2": {}}, switches={"": False, "Card 2": True}
        )
        reader = _reader(section)

        assert not reader.runs_on(_CARD_1)
        assert reader.runs_on(_CARD_2)
        assert reader.runs_on(_OTHER)

    def test_a_card_switched_off_has_no_answer_and_is_not_hands_free(self):
        section = scoped_section(
            {"mode": "auto"}, {"Card 2": {}}, switches={"": False, "Card 2": True}
        )
        reader = _reader(section)

        assert not reader.hands_free(_CARD_1)
        assert reader.hands_free(_CARD_2)
        assert reader.model_answer(_CARD_1) == ModelAnswer()
        # Its settings are kept: they still read as stored.
        assert reader.settings(_CARD_1).mode == "auto"

    def test_without_scopes_every_card_reads_the_global_settings(self):
        reader = CardReader(VoiceAnswerSettings(language="de"), FakeBridge())

        assert reader.language(_CARD_2) == "de"
        assert reader.settings(_OTHER).language == "de"


class TestWhatTheScopeReaches:
    def test_the_hands_free_timings(self):
        reader = _reader(_SECTION)

        def timing(card):
            return Endpointing.from_settings(reader.settings(card)).start_timeout_ms

        assert (timing(_CARD_1), timing(_CARD_2), timing(_OTHER)) == (
            10000,
            10000,
            6000,
        )
        assert reader.settings(_CARD_1).listen_after_seconds == 2.0
        assert reader.settings(_OTHER).listen_after_seconds == 1.0

    def test_the_grade_bands_and_the_spoken_score(self):
        section = scoped_section(
            cards={"Card 2": {"hesitation_cost": 0.0, "slow_floor": 0.5}},
            grade_from_coverage=True,
        )
        reader = _reader(section)

        options = ScoreOptions.from_settings(reader.settings(_CARD_2))
        default = CoverageGrader.from_settings(reader.settings(_CARD_1))

        assert (options.hesitation_cost, options.slow_floor) == (0.0, 0.5)
        assert default == CoverageGrader.from_settings(
            VoiceAnswerSettings(grade_from_coverage=True)
        )

    def test_grading_can_be_switched_off_for_one_card(self):
        section = scoped_section(cards={"Card 2": {"grade_from_coverage": False}})
        reader = _reader({**section, "grade_from_coverage": True})
        answer = reader.model_answer(_CARD_1)

        assert reader.grades(_CARD_1, answer)
        assert not reader.grades(_CARD_2, reader.model_answer(_CARD_2))

    def test_what_happens_after_transcribing(self):
        section = scoped_section(
            {"submit_after_transcribing": False},
            {"Card 2": {"submit_after_transcribing": True, "on_silence": "stay"}},
        )
        reader = _reader(section)

        assert not reader.after(_CARD_1).shows_answer
        assert reader.after(_CARD_2).stays_when_silent
        assert reader.after(_OTHER).shows_answer


class TestDeclaredAnswers:
    """A question that declared several right answers (Memory Stages' Level 2)."""

    def test_the_hint_lists_them_and_a_take_meets_the_closest(self):
        from omnia.core.reviewer.answer_events import AcceptedAnswers

        accepted = AcceptedAnswers()
        bridge = FakeBridge(box=True)
        bridge.expected_typed = "tough, hardy"
        reader = CardReader(VoiceAnswerSettings(), bridge, accepted=accepted)
        card = bridge.card
        assert reader.expected(card) == "tough, hardy"
        accepted.declare(int(card.id), ["tough", "hardy"])
        assert reader.expected(card) == "tough\nhardy"
        assert reader.typed_answer(card, "hardie") == "hardy"
        assert reader.box_answer(card, "tuff").text == "tough"


class TestTheHint:
    """Each card is hinted by its own Bias recognition, over its answer, key phrases and context."""

    _NOTE = {
        "Word": "pounce",
        "Definition": "To jump forward suddenly to attack someone, after waiting.",
        "Example": "The cat <b>pounced</b> on the mouse.",
        "Back": "pounce",
    }

    def test_light_reads_the_card_s_context_by_name_with_the_answer_masked(self):
        card = FakeCard(fields=self._NOTE)
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(card),
            scoped(scoped_section({"hint_strength": "light", "answer_fields": "Back"})),
        )

        hint = reader.hint(card)

        assert hint.strength == "light"
        assert hint.prompt().text == (
            "To jump forward suddenly to attack someone, after waiting. The cat … on the "
            "mouse."
        )

    def test_a_lender_with_no_context_keeps_the_card_s_own(self):
        """A lent turn passes the lender's context; an empty one ("") is no context, so the
        card's own Context fields still hint the speech model."""
        card = FakeCard(fields=self._NOTE)
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(card),
            scoped(scoped_section({"hint_strength": "light", "answer_fields": "Back"})),
        )

        own = reader.hint(card).prompt().text
        lent = reader.hint(card, expected="pounce", context="").prompt().text

        assert lent == own and "attack" in lent

    def test_lead_in_cuts_the_card_s_example_by_name_before_the_answer(self):
        card = FakeCard(fields=self._NOTE)
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(card),
            scoped(
                scoped_section({"hint_strength": "lead_in", "answer_fields": "Back"})
            ),
        )

        hint = reader.hint(card)

        assert hint.strength == "lead_in"
        assert hint.prompt().text == "The cat"

    def test_lead_in_reads_a_sentence_answer_s_question_by_name(self):
        note = {
            "Prompt": "Tell me about a time you fixed a slow query.",
            "Back": "I added an index on the join column.",
        }
        card = FakeCard(fields=note)
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(card),
            scoped(
                scoped_section({"hint_strength": "lead_in", "answer_fields": "Back"})
            ),
        )

        assert reader.hint(card).prompt().text == note["Prompt"]

    def test_a_card_reads_its_own_level_count_and_ratio(self):
        card = FakeCard(fields=self._NOTE)
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(card),
            scoped(
                scoped_section(
                    {
                        "hint_strength": "sound_alikes",
                        "neighbours": 5,
                        "acoustic_ratio": 0.7,
                    }
                )
            ),
        )

        hint = reader.hint(card)

        assert (hint.strength, hint.card.neighbours, hint.card.accept_ratio) == (
            "sound_alikes",
            5,
            0.7,
        )
        assert (
            reader.hint(FakeCard(fields=self._NOTE, note_type_id=2002)).strength
            == "full"
        )

    def test_the_card_reads_its_own_scoring_method(self):
        card = FakeCard(fields=self._NOTE)

        def read(section):
            reader = CardReader(
                VoiceAnswerSettings(), FakeBridge(card), scoped(scoped_section(section))
            )
            return reader.hint(card).card.by_sounds, reader.scoring_method(card)

        assert read({"scoring_method": "sounds"}) == (True, "sounds")
        assert read({}) == (False, "words")

    def test_no_card_is_no_hint(self):
        assert _reader({}).hint(None).prompt().text == ""


class TestTheModelsACardIsHeardWith:
    """A note type's or card's own speech and Scoring models (ADR-115); blank: the shared."""

    _OWN = scoped_section(
        {
            "own_speech_provider": "custom:home",
            "own_speech_model": "whisper-small",
            "own_speech_mode": "cpu",
        },
        {
            "Card 2": {
                "own_scoring_provider": "custom:gpu",
                "own_scoring_model": "whisper-large-v3",
            }
        },
        scoring_provider="custom:home",
        scoring_model="whisper-base",
    )

    def test_a_note_type_s_own_speech_model_is_the_pin(self):
        reader = _reader(self._OWN)
        assert reader.speech_pin(_CARD_1) == {
            "provider": "custom:home",
            "model": "whisper-small",
            "mode": "cpu",
        }
        # Another note type, and no card at all, follow Voice Answer's own choice.
        assert reader.speech_pin(_OTHER) == {} and reader.speech_pin(None) == {}

    def test_each_scope_hints_with_its_own_scoring_model(self):
        built: list[AIChoice] = []

        def scorers(choice):
            built.append(choice)
            return lambda audio, candidates, language: [0.0] * len(candidates)

        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(),
            scoped(self._OWN),
            aids=HintAids(scorers=scorers),
        )
        reader.aids(_CARD_2), reader.aids(_CARD_1), reader.aids(_CARD_2)
        # Built once per scope: the card's own, then its note type's (the shared one).
        assert built == [
            AIChoice("custom:gpu", "whisper-large-v3"),
            AIChoice("custom:home", "whisper-base"),
        ]

    def test_a_scoring_model_on_another_endpoint_is_warned_about_once(self, caplog):
        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(),
            scoped(self._OWN),
            aids=HintAids(scorers=lambda choice: lambda audio, cands, lang: [0.0]),
        )

        with caplog.at_level("WARNING"):
            reader.aids(_CARD_2), reader.aids(_CARD_1)

        warned = [
            r.getMessage()
            for r in caplog.records
            if "uploaded to both" in r.getMessage()
        ]
        # Card 2 scores on custom:gpu while its note type hears on custom:home; the note
        # type's own Scoring model shares custom:home.
        assert (
            len(warned) == 1
            and "custom:gpu" in warned[0]
            and "custom:home" in warned[0]
        )

    def test_the_speech_model_scores_only_while_its_endpoint_is_known_to(self):
        # No Scoring model chosen anywhere; the note type hears on custom:home.
        section = scoped_section(
            {"own_speech_provider": "custom:home", "own_speech_model": "whisper-small"}
        )
        known: set[str] = set()
        built: list[AIChoice] = []

        def scorers(choice):
            if not choice.provider:
                return None
            built.append(choice)
            return lambda audio, candidates, language: [0.0] * len(candidates)

        reader = CardReader(
            VoiceAnswerSettings(),
            FakeBridge(),
            scoped(section),
            aids=HintAids(
                scorers=scorers, can_score=lambda speech: speech.provider in known
            ),
        )

        assert reader.aids(_CARD_1).scorer is None  # its catalog is not read yet
        known.add("custom:home")  # a model picker read it since
        assert reader.aids(_CARD_1).scorer is not None
        known.clear()  # it refused to score since: the next take asks nothing
        assert reader.aids(_CARD_1).scorer is None
        assert built == [AIChoice("custom:home", "whisper-small")]

    def test_the_level_and_a_hint_at_another_level(self):
        reader = _reader(scoped_section({"hint_strength": "light"}))
        assert reader.level(_CARD_1) == "light" and reader.level(_OTHER) == "full"
        assert reader.hint(_CARD_1).strength == "light"
        assert reader.hint(_CARD_1, "acoustic").strength == "acoustic"

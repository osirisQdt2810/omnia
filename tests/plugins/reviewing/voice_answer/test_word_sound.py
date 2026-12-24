"""How a card compares sounds (``word_sound``, ``word_sound_share``) reaches every scorer.

Each test sets it on the note type and looks at what the feature then does, at a pair the
algorithms score apart: "adapt" for "adopt" (0.80 by IPA, 0.90 by Double Metaphone), "elegy"
for "allege" (0.44, 0.75, and 0.50 by spelling alone).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.fit import CheckCard, FitAnswer
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on.reader import BackReader
from omnia.plugins.reviewing.voice_answer.listening.recognition import HintAids
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    scoped,
    scoped_section,
)

_IPA = {"word_sound": "ipa"}
_METAPHONE = {"word_sound": "metaphone"}
#: The spelling alone.
_NO_SOUND = {"word_sound": "ipa", "word_sound_share": 0.0}


def _checker(**settings) -> AnswerChecker:
    return AnswerChecker(
        VoiceAnswerSettings(**settings), embedder=lambda: None, llm=lambda: None
    )


class _Scorer:
    """A Scoring model that finds every candidate unlikely, and keeps what it was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def __call__(self, audio, candidates, language):
        self.asked += list(candidates)
        return [0.0] + [-9.0] * (len(candidates) - 1)


def _card_reader(own: dict, card: FakeCard, scorer: _Scorer) -> CardReader:
    return CardReader(
        VoiceAnswerSettings(),
        FakeBridge(card),
        scoped(scoped_section({"language": "en", **own})),
        aids=HintAids(scorer=scorer),
    )


class TestTheAnswerCheck:
    def test_the_whole_answer(self):
        def accepted(**settings) -> bool:
            attempt = _checker(**settings).attempt("adapt", ModelAnswer("adopt"), "en")
            return attempt is not None and attempt.accepted

        assert not accepted(word_match=0.9, **_IPA)
        assert accepted(word_match=0.9, **_METAPHONE)

    def test_a_key_phrase(self):
        def score(**settings) -> float:
            answer = ModelAnswer("", ("adopt",))
            report = _checker(**settings).first("adapt", answer, "en")
            assert report is not None
            return report.phrases[0].score

        assert score(word_match=0.9, **_IPA) == 0.0
        assert score(word_match=0.9, **_METAPHONE) == 0.9

    def test_the_weight_of_sound(self):
        def scores(share: float) -> tuple[float, float]:
            checker = _checker(word_match=0.6, word_sound_share=share)
            attempt = checker.attempt("serial", ModelAnswer("cereal"), "en")
            report = checker.first("serial", ModelAnswer("", ("cereal",)), "en")
            assert attempt is not None and report is not None
            return round(attempt.score, 2), round(report.phrases[0].score, 2)

        assert scores(1.0) == (1.0, 1.0)
        assert scores(0.6) == (0.87, 0.87)
        assert scores(0.0) == (0.67, 0.67)


class TestTheItemsOnTheBack:
    """The item a take fits best is the one the Acoustic check is asked about."""

    def _checked(self, items: str, **own) -> list[str]:
        card = FakeCard(fields={"Front": "Q", "Back": "A", "Synonyms": items})
        scorer = _Scorer()
        own = {
            "hint_strength": "acoustic",
            "done_enabled": True,
            "done_items": [{"field": "Synonyms"}],
            **own,
        }
        reader = BackReader(
            card=_card_reader(own, card, scorer),
            bridge=FakeBridge(card),
            checker=_checker(),
            result_for=lambda _card: None,
            speaker=SimpleNamespace(warm=lambda *_a, **_k: None),
        )
        reader.ready(card)
        assert reader.done.recheck is not None
        reader.done.recheck(Transcript("elegy", 0.4, "en"), b"wav", "en")
        return scorer.asked

    def test_the_way_sounds_are_compared(self):
        assert self._checked("allege, energy", **_IPA) == ["elegy", "energy"]
        assert self._checked("allege, energy", **_METAPHONE) == ["elegy", "allege"]

    def test_the_weight_of_sound(self):
        assert self._checked("allege, leg", **_IPA) == ["elegy", "allege"]
        assert self._checked("allege, leg", **_NO_SOUND) == ["elegy", "leg"]


#: A long answer said without "zebra": "allege" is put in for "elegy" where the two pair.
_LONG = "they allege zebra then"
_HEARD = "They elegy then"
_STRETCH = "They allege then"
_WAYS = pytest.mark.parametrize(
    ("own", "paired"),
    [(_IPA, False), (_METAPHONE, True), (_NO_SOUND, True)],
    ids=["ipa", "metaphone", "no sound"],
)


class TestTheStretchesOfALongAnswer:
    @_WAYS
    def test_the_acoustic_check_weighs_them(self, own, paired):
        card = FakeCard(fields={"Front": "Q", "Back": _LONG})
        scorer = _Scorer()
        own = {"hint_strength": "acoustic", "answer_fields": "Back", **own}
        stt = SimpleNamespace(
            transcribe=lambda *_a, **_k: Transcript(_HEARD, 0.4, "en")
        )

        _card_reader(own, card, scorer).hint(card).transcribe(stt, b"wav")

        assert scorer.asked[0] == _HEARD
        assert (_STRETCH in scorer.asked) is paired

    @_WAYS
    def test_the_fit_to_the_answer_weighs_them(self, own, paired):
        card = FakeCard(fields={"Front": "Q", "Back": _LONG})
        scorer = _Scorer()
        reader = _card_reader(own, card, scorer)

        def run(op, done, _failed) -> None:
            done(op())

        fit = CheckCard(lambda: reader, lambda: None, run).fit(card, b"wav")
        fit.weigh(FitAnswer(_LONG, (), "en"), _HEARD, lambda: None)

        assert (_STRETCH in scorer.asked) is paired

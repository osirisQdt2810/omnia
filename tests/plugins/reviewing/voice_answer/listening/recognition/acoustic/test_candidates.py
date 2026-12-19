"""What an Acoustic check scores, written as the transcript is, and what the scores accept."""

from __future__ import annotations

import math

from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic import (
    AcousticCandidates,
    AcousticVerdict,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.candidates import (
    MAX_CANDIDATES,
)


def test_the_answer_is_scored_in_the_transcript_s_own_style():
    candidates = AcousticCandidates("Pounds.", ["pounce"])
    assert candidates.texts == ["Pounds.", "Pounce."] and candidates.needed


def test_a_transcript_that_already_says_the_answer_needs_no_score():
    assert not AcousticCandidates("Pounce!", ["pounce"]).needed


def test_the_answer_is_accepted_at_the_ratio():
    candidates = AcousticCandidates("Pounds.", ["pounce"])
    # The pounce/pounds TTS clip on whisper-base: -1.3648 against -0.9004 (63%).
    accepted = candidates.judge([-0.9004, -1.3648], 0.5)
    assert accepted == AcousticVerdict("Pounce.", math.exp(-1.3648 + 0.9004))
    assert candidates.judge([-0.9004, -1.3648], 0.7) is None


def test_a_missed_key_phrase_is_put_where_something_like_it_was_heard():
    heard = "We looked at the patency first and then the budget."
    candidates = AcousticCandidates(
        heard,
        ["We looked at the latency first and then the budget."],
        key_phrases=("latency", "budget"),
    )

    assert candidates.texts[2] == "We looked at the latency first and then the budget."
    verdict = candidates.judge([-1.0, -3.0, -1.2], 0.5)
    assert verdict is not None and verdict.phrases == ("latency",)
    assert verdict.text == "We looked at the latency first and then the budget."
    assert round(verdict.ratio, 3) == round(math.exp(-0.2), 3)


def test_a_phrase_nothing_like_it_was_heard_is_not_scored():
    candidates = AcousticCandidates(
        "We talked about the weather all day long today.",
        ["x y z w v"],
        key_phrases=("latency",),
    )
    assert len(candidates.texts) == 2


def test_a_short_answer_scores_no_phrase_and_scores_must_match_the_candidates():
    candidates = AcousticCandidates("Pounds.", ["pounce"], key_phrases=("pounce",))
    assert len(candidates.texts) == 2
    assert candidates.judge([-1.0], 0.5) is None


class TestALongAnswerWithoutKeyPhrases:
    ANSWER = ["Felt yes zebra then."]

    def test_aligned_stretches_are_scored_instead_of_only_the_whole_answer(self):
        candidates = AcousticCandidates("Fell yes then.", self.ANSWER)
        assert candidates.texts == [
            "Fell yes then.",
            "Felt yes zebra then.",
            "Felt yes then.",
        ]
        (stretch,) = [c for c in candidates.candidates if c.aligned]
        assert (stretch.target, stretch.replaced, stretch.span) == (
            "Felt",
            "Fell",
            (0, 1),
        )

    def test_a_stretch_is_accepted_at_the_ratio_when_the_whole_answer_loses(self):
        candidates = AcousticCandidates("Fell yes then.", self.ANSWER)
        verdict = candidates.judge([-1.0, -4.0, -1.1], 0.85)
        assert verdict is not None and verdict.text == "Felt yes then."
        assert verdict.phrases == ("Felt",)
        assert candidates.judge([-1.0, -4.0, -1.1], 0.95) is None

    def test_candidates_are_capped(self):
        answer = " ".join(f"w{i}x{i}q" for i in range(30))
        heard = " ".join(f"w{i}x{i}z" if i % 2 else f"w{i}x{i}q" for i in range(30))
        candidates = AcousticCandidates(heard, [answer])
        assert len(candidates.texts) == MAX_CANDIDATES

    def test_a_card_with_key_phrases_scores_no_aligned_stretch(self):
        candidates = AcousticCandidates(
            "Fell yes then.", self.ANSWER, key_phrases=("zebra crossing",)
        )
        assert not any(c.aligned for c in candidates.candidates)

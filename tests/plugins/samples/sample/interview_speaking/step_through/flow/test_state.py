"""One showing's walk through its parts (:class:`StepState`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    AskedPart,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.flow import StepState
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    SAID,
    PartScore,
)

PARTS = AnswerParts.of("one two three four || five six || seven eight", "")


def _state(measures=True):
    asked = [AskedPart("say")] * 3
    return StepState(7, 2, PARTS, asked, measures=measures)


class TestTheWalk:
    def test_open_until_every_part_is_in(self):
        state = _state()

        assert state.open and state.showing == (7, 2)
        assert state.record(PartScore(0, SAID, 1.0))
        assert state.record(PartScore(1, SAID, 0.5))
        assert state.open
        assert state.record(PartScore(2, SAID, 0.0))
        assert state.finished and not state.open

    def test_a_part_is_kept_once_and_only_while_open(self):
        state = _state()

        assert state.record(PartScore(0, SAID, 1.0))
        assert not state.record(PartScore(0, SAID, 0.0))
        assert not state.record(PartScore(9, SAID, 0.0))
        state.close()
        assert not state.record(PartScore(1, SAID, 1.0))

    def test_closing_early_skips_the_parts_not_reached(self):
        state = _state()
        state.record(PartScore(0, SAID, 1.0))
        state.close()

        assert [s.kind for s in state.scores()] == ["said", "skipped", "skipped"]
        assert state.card_score().score == 4 / 8

    def test_with_nothing_measuring_closing_scores_nothing(self):
        state = _state(measures=False)
        state.close()

        assert state.card_score().score is None
        assert state.last_scores() == [None, None, None]

    def test_what_the_page_is_handed_of_each_part(self):
        drawn = _state().parts_payload()

        assert drawn[0] == {
            "text": "one two three four",
            "words": 4,
            "form": "say",
            "key_phrases": [],
        }

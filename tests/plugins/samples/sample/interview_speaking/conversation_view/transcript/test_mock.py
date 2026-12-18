"""A mock interview's view: scenario, rubric, and which thread notes are its pushbacks."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    MockView,
)

_SPEC = ThreadSpec()


class TestMockView:
    def test_its_pushbacks_are_the_threads_non_mocks(self):
        mock = _SPEC.read(
            1,
            ["thread::m", "thread-step::1"],
            {"Prompt": "Design a feed.", "MockCard": "45", "Back": "clarify || size"},
        )
        other_mock = _SPEC.read(2, ["thread::m", "thread-step::2"], {"MockCard": "45"})
        pushback = _SPEC.read(3, ["thread::m", "thread-step::3"], {"Prompt": "Why?"})

        view = MockView(mock)

        assert [n.note_id for n in view.notes([mock, other_mock, pushback])] == [1, 3]
        assert view.payload() == {
            "scenario": "Design a feed.",
            "rubric": ["clarify", "size"],
        }

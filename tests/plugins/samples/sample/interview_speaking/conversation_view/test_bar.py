"""The hiring bar a note's ``bar::`` tag gives its question, and how a step carries it."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.reviewer.side import ANSWER
from omnia.plugins.samples.sample.interview_speaking.conversation_view.bar import (
    HIRE,
    STRONG_HIRE,
    HiringBar,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    FollowUpsSource,
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    PanelOptions,
    PanelView,
)

_SPEC = ThreadSpec()


class TestReadingTheTags:
    @pytest.mark.parametrize(
        ("tags", "level"),
        [
            (["ip", "bar::hire"], HIRE),
            (["bar::strong-hire"], STRONG_HIRE),
            (["bar::hire", "bar::strong-hire"], STRONG_HIRE),
            (["Bar::Strong-Hire"], STRONG_HIRE),
            (["bar::hire::draft"], HIRE),
        ],
    )
    def test_the_strongest_bar_tagged(self, tags, level):
        assert HiringBar.of_tags(tags) == HiringBar(level)

    @pytest.mark.parametrize(
        "tags", [[], ["ip", "verify"], ["bar::other"], ["barbar::hire"], ["bar::"]]
    )
    def test_no_bar_without_its_tag(self, tags):
        assert HiringBar.of_tags(tags) is None

    def test_strongest_skips_none(self):
        bars = [None, HiringBar(HIRE), HiringBar(STRONG_HIRE), None]

        assert HiringBar.strongest(bars) == HiringBar(STRONG_HIRE)
        assert HiringBar.strongest([None]) is None

    def test_its_label_follows_the_interface_language(self):
        assert HiringBar(STRONG_HIRE).payload() == {
            "level": STRONG_HIRE,
            "label": "Strong-hire bar",
        }
        i18n.set_language("vi")
        assert HiringBar(HIRE).payload()["label"] == "Mức Hire"


class TestEachStepCarriesIt:
    def test_a_note_reads_its_bar(self):
        note = _SPEC.read(1, ["thread::a", "bar::hire"], {"Prompt": "Q"})

        assert note.bar == HiringBar(HIRE)

    def test_a_step_shows_its_notes_strongest_and_a_bare_question_none(self):
        notes = [
            _SPEC.read(
                1,
                ["thread::a", "thread-step::1", "bar::hire"],
                {"Prompt": "Why?", "Answer": "A", "FollowUps": "And then?"},
            ),
            _SPEC.read(
                2,
                ["thread::a", "thread-step::2", "thread-part::1", "bar::hire"],
                {"Prompt": "How?", "Answer": "B"},
            ),
            _SPEC.read(
                3,
                ["thread::a", "thread-step::2", "thread-part::2", "bar::strong-hire"],
                {"Prompt": "How?", "Answer": "C"},
            ),
            _SPEC.read(4, ["thread::a", "thread-step::3"], {"Prompt": "Q?"}),
        ]
        conversation = ThreadNotesSource().conversation(notes[0], notes)

        steps = PanelView(conversation, notes[0], ANSWER, {}, PanelOptions()).steps()

        assert [s["bar"] for s in steps] == [
            {"level": HIRE, "label": "Hire bar"},
            {"level": STRONG_HIRE, "label": "Strong-hire bar"},
            None,
            None,  # "And then?": a question only FollowUps lists
        ]

    def test_a_single_note_conversation_carries_its_bar(self):
        note = _SPEC.read(
            1, ["bar::strong-hire"], {"Prompt": "Why?", "FollowUps": "And?"}
        )

        first, listed = FollowUpsSource().conversation(note, [note]).steps

        assert (first.bar, listed.bar) == (HiringBar(STRONG_HIRE), None)

"""Every part of a showing asked in its form (:class:`AskPlan`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    AskPlan,
    PartChoices,
    PoolNote,
)

PARTS = AnswerParts.of("Part one here. || Part two here. || Part three here.", "")
POOL = [
    PoolNote(n, "g", (f"Other {n} one.", f"Other {n} two.", f"Other {n} three."))
    for n in range(2, 6)
]


def _ask(forms, pool=POOL):
    return AskPlan(PartChoices(pool)).ask(PARTS, forms, note_id=1, group="g", seed="s")


class TestAskPlan:
    def test_a_choice_carries_its_options(self):
        asked = _ask(["choice", "choice", "choice"])

        assert [a.form for a in asked] == ["choice"] * 3
        assert all(len(a.choice.options) == 4 for a in asked)

    def test_a_choice_with_too_few_others_is_a_cue(self):
        asked = AskPlan(PartChoices([])).ask(
            AnswerParts.of("One. || Two.", ""),
            ["choice", "choice"],
            note_id=1,
            group="",
            seed="s",
        )

        assert [a.form for a in asked] == ["cue", "cue"]
        assert asked[0].cue == "One. …"

    def test_typing_and_saying_show_nothing_more(self):
        asked = _ask(["type", "say", "cue"])

        assert [(a.form, a.choice) for a in asked[:2]] == [
            ("type", None),
            ("say", None),
        ]
        assert asked[2].cue == "Part …"  # three words or fewer: the first one only

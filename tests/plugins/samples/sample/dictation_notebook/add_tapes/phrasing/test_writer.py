"""What a text model chose, and what is kept of it."""

from __future__ import annotations

import json

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing import (
    Named,
    PhraseWriter,
)

_TAPE = {
    "A": "The waiter's carrying a tray.",
    "B": "Some passengers are waiting on a crowded platform beside a train.",
}


class _Model:
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    def generate_text(self, prompt, *, system):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def _write(said, tapes=(_TAPE,)):
    return PhraseWriter(_Model(json.dumps(said))).write(tapes)


class TestKept:
    def test_a_title_and_the_phrases_of_each_line(self):
        said = {
            "title": "Before the journey",
            "phrases": {
                "A": ["carrying a tray"],
                "B": ["waiting on a crowded platform", "beside a train"],
            },
        }
        assert _write({"1": said}) == [
            Named(
                "Before the journey",
                {
                    "A": ("carrying a tray",),
                    "B": ("waiting on a crowded platform", "beside a train"),
                },
            )
        ]

    def test_what_is_not_in_the_line_or_too_much_is_left_out(self):
        said = {
            "title": "",
            "phrases": {
                "A": ["carrying the tray"],
                "B": ["waiting on a crowded platform", "a crowded platform"],
            },
        }
        assert _write({"1": said})[0].phrases == {
            "B": ("waiting on a crowded platform",)
        }

    def test_a_short_line_has_one_phrase(self):
        said = {"phrases": {"A": ["carrying a tray", "waiter's"]}}
        assert _write({"1": said})[0].phrases == {"A": ("carrying a tray",)}

    def test_a_title_that_gives_a_blank_away_is_dropped(self):
        said = {"title": "A tray of coffee", "phrases": {"A": ["carrying a tray"]}}
        assert _write({"1": said})[0].title == ""

    def test_a_reply_that_does_not_read(self):
        writer = PhraseWriter(_Model("Sorry, I cannot."))
        assert writer.write([_TAPE]) == [Named()]

    def test_other_shapes_than_asked(self):
        assert _write({"1": {"title": 3, "phrases": ["x"]}, "2": "x"}) == [Named()]


class TestAsking:
    def test_a_dozen_tapes_a_request_and_a_stop_between(self):
        model, told, checks = _Model("{}", "{}"), [], []
        writer = PhraseWriter(model, check=lambda: checks.append(1))

        named = writer.write([_TAPE] * 13, lambda *done: told.append(done))
        assert (len(named), told, len(checks)) == (13, [(12, 13), (13, 13)], 2)
        assert '"12"' in model.prompts[0] and '"2"' not in model.prompts[1]

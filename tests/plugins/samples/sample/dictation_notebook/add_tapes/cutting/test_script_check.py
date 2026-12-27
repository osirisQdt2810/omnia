"""The script held against what was heard."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.cutting import (
    ScriptCheck,
)

_SCRIPT = {
    "A": "He's rowing home against the tied.",
    "B": "The harbour is empty.",
    "C": "Two lampposts are being painted.",
}


class TestDiffers:
    def test_only_the_line_that_says_something_else(self):
        heard = (
            "A. He is rowing home against the tide. B. The harbor is empty. "
            "C. 2 lamp posts are being painted."
        )
        assert ScriptCheck.differs(_SCRIPT, heard) == {
            "A": "He is rowing home against the tide."
        }

    def test_a_word_the_script_does_not_have(self):
        heard = (
            "A. He's rowing home against the tied. B. The old harbour is empty now. "
            "C. Two lampposts are being painted."
        )
        assert ScriptCheck.differs(_SCRIPT, heard) == {
            "B": "The old harbour is empty now."
        }

    def test_a_letter_that_was_not_heard(self):
        heard = (
            "He's rowing home against the tied. The harbour is empty. "
            "Two lampposts are being painted."
        )
        assert ScriptCheck.differs(_SCRIPT, heard) == {}

    def test_nothing_heard(self):
        assert set(ScriptCheck.differs(_SCRIPT, "")) == {"A", "B", "C"}


@pytest.mark.parametrize(
    ("heard", "same"),
    [
        ("he is late", True),
        ("He's late.", True),
        ("He's very late", False),
        ("", False),
    ],
)
def test_same(heard, same):
    assert ScriptCheck.same("He's late.", heard) is same

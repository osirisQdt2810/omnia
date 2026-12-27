"""What the Add tapes window says of a deck, and of the tapes made."""

from __future__ import annotations

from pathlib import Path

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.dictation_notebook.add_tapes.choice import (  # isort: skip
    DeckPage,
)
from omnia.gui.samples.sample.dictation_notebook.add_tapes.review import (  # isort: skip
    DoubtsPage,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (  # isort: skip
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (  # isort: skip
    NOT_CUT,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (  # isort: skip
    old_tape,
)


class TestADeck:
    def test_new_ones_and_where_they_go(self):
        assert DeckPage.told(3, 1, "D::Set 9") == (
            "Tapes to make: 3. Already made: 1.\nThey go to D::Set 9."
        )

    def test_all_made_or_none_there(self):
        assert DeckPage.told(0, 4, "D") == "Tapes to make: 0. Already made: 4."
        assert DeckPage.told(0, 0, "D") == "No such notes in this deck."


class TestTheTapesMade:
    def test_how_many_doubts_and_what_was_left_out(self):
        good = TapeDraft(old_tape(1), (DraftLine("A", "x", heard="y"),))
        bad = [TapeDraft(old_tape(n), problem=NOT_CUT) for n in range(2, 9)]

        said = DoubtsPage.told(TapesDraft(Path(), [good, *bad]))
        assert said.startswith(
            "Tapes ready: 1. Lines that differ from the sound: 1.\nA ticked line"
        )
        assert said.count("Left out:") == 5 and said.endswith("And 2 more.")

    def test_nothing_to_look_at(self):
        said = DoubtsPage.told(TapesDraft(Path(), [TapeDraft(old_tape())]))
        assert said == "Tapes ready: 1. Lines that differ from the sound: 0."

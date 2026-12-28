"""What the window says of a deck."""

from __future__ import annotations

from types import SimpleNamespace

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.dictation_notebook.add_tapes.decks import (  # isort: skip
    DeckContent,
    DeckForm,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (  # isort: skip
    old_tape,
)


def _form(**more) -> DeckForm:
    return DeckForm(["A", "A::B", "C"], "A::B", **{"installed": True, **more})


class TestADeck:
    def test_until_it_is_read_nothing_can_be_made(self):
        said = _form().payload(codec=True)

        assert (said["chosen"], said["looking"], said["ready"]) == ("A::B", True, False)

    def test_new_ones_and_where_they_go(self):
        form = _form()
        form.content = DeckContent([old_tape(1), old_tape(2)], 1, "D::B")
        said = form.payload(codec=True)

        assert (said["new"], said["made"], said["ready"]) == (2, 1, True)
        assert (said["found"], said["target"]) == (
            "The new tapes go to {deck}.",
            "D::B",
        )
        assert not form.payload(codec=False)["ready"]

    def test_all_made_or_none_there(self):
        assert DeckForm.told(0, 4, "D").startswith("Every tape of this deck is made")
        assert DeckForm.told(0, 0, "D") == "No such notes in this deck."

    def test_another_deck_is_read_anew_and_the_same_one_is_not(self):
        form = _form()
        form.content = DeckContent([old_tape()], 0, "D")

        assert not form.choose("A::B") and not form.choose("gone") and form.tapes
        assert form.choose("C") and form.tapes == ()

    def test_without_the_sample_it_says_so(self):
        said = _form(installed=False).payload(codec=True)

        assert not said["looking"] and said["found"].startswith("Install the sample")

    def test_a_deck_that_is_gone_and_no_decks(self):
        assert DeckForm(["A"], "gone", installed=True).chosen == "A"
        assert DeckForm([], "", installed=True).chosen == ""


class TestWho:
    def test_the_models_and_where_there_is_none(self):
        stt, llm = SimpleNamespace(model="ears", name=""), SimpleNamespace(model="")
        here = DeckForm.who(SimpleNamespace(stt=stt, llm=llm, compare=True))
        off = DeckForm.who(SimpleNamespace(stt=stt, llm=None, compare=False))

        assert "Hears the sounds: ears." in here and "your text model" in here
        assert "switched off" in off and "phrases: none" in off

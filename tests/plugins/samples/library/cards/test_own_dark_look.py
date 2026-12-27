"""A card with its own dark look is not darkened a second time by Anki."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.library.cards import OwnDarkLook
from tests.conftest import REPO_ROOT

_OWN = types.SimpleNamespace(
    css=".card { color: black } .nightMode .x { color-scheme: dark }"
)
_PLAIN = types.SimpleNamespace(css=".card { color: black }")


@pytest.fixture
def forced(monkeypatch):
    """The reviewer's forced dark mode, on as after a change of theme."""
    state = types.SimpleNamespace(on=True, card=None)

    def switch(on):
        changed, state.on = state.on != on, on
        return changed

    monkeypatch.setattr(anki_compat, "set_forced_dark", switch)
    monkeypatch.setattr(anki_compat, "card_styling", lambda card: card.css)
    monkeypatch.setattr(anki_compat, "current_card", lambda: state.card)
    return state


@pytest.fixture
def look(forced):
    found = OwnDarkLook()
    found.install()
    yield found
    found.uninstall()


def _show(card):
    anki_compat.gui_hooks().reviewer_did_show_question.fire(card)


class TestOwnDarkLook:
    def test_off_for_a_card_with_its_own_and_back_for_another(self, look, forced):
        _show(_OWN)
        assert not forced.on
        _show(_PLAIN)
        assert forced.on

    def test_what_anki_never_switched_on_stays_off(self, look, forced):
        forced.on = False
        _show(_OWN)
        _show(_PLAIN)
        assert not forced.on

    def test_a_change_of_theme_with_the_card_on_screen(self, look, forced):
        forced.card = _OWN
        anki_compat.gui_hooks().theme_did_change.fire()
        assert not forced.on

    def test_stopped_it_leaves_the_page_as_anki_had_it(self, look, forced):
        _show(_OWN)
        look.uninstall()
        assert forced.on

    def test_the_deck_list_after_the_review_is_as_anki_has_it(self, look, forced):
        _show(_OWN)
        anki_compat.gui_hooks().reviewer_will_end.fire()
        assert forced.on

    @pytest.mark.parametrize(
        ("css", "own"),
        [
            (".x { color-scheme: dark; color: red }", True),
            (".x{color-scheme:light dark}", True),
            # Only parts of it: Anki's own dark mode does the rest.
            (".nightMode .x { color: red }", False),
            (".x { color-scheme: light } .dark { color: red }", False),
            ("", False),
        ],
    )
    def test_which_styling_has_one(self, css, own):
        assert OwnDarkLook.has_own(css) is own

    def test_the_samples_it_is_for(self):
        """Seen one by one after a change of theme; AnkiVocabulary's is dark in parts."""
        samples = REPO_ROOT / "docs/samples"
        own = {
            path.parent.name
            for path in samples.glob("*/sample.md")
            if OwnDarkLook.has_own(path.read_text("utf-8"))
        }
        assert {"movie-listening", "ielts-reading", "dictation-notebook"} <= own
        assert "ankivocabulary" not in own

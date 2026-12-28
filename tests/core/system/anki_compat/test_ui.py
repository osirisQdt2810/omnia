"""Tooltips, pickers and the Tools menu (``core/system/anki_compat/ui``)."""

from __future__ import annotations

import sys
import types
from unittest.mock import Mock

import pytest

from omnia.core.system import anki_compat


class TestTheToolsMenuSeam:
    """What the main window still holds after a plugin has been torn down.

    ``QWidget.removeAction`` detaches an action from the MENU and leaves it parented to the
    window. Every action here is created with ``mw`` as its parent, so without disposal a
    plugin toggled ten times leaves seventy behind — and anything that asks the window what it
    contains then sees a plugin's own retired actions. That is not hypothetical: the clash
    check below reported them as the thing holding the plugin's keys, and told the user to
    uninstall the add-on it is part of.
    """

    @staticmethod
    def _window(monkeypatch):
        import aqt
        from aqt.qt import FakeMainWindow

        window = FakeMainWindow()
        monkeypatch.setattr(aqt, "mw", window, raising=False)
        return window

    def test_a_removed_action_is_no_longer_on_the_window(self, monkeypatch):
        from aqt.qt import QAction

        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            remove_tools_menu_action,
        )

        window = self._window(monkeypatch)
        action = add_tools_menu_action("Omnia · Test", lambda _c: None, shortcut="]")
        assert window.findChildren(QAction) == [action]

        remove_tools_menu_action(action)

        assert window.findChildren(QAction) == []

    def test_teardown_and_re_enable_does_not_accumulate(self, monkeypatch):
        from aqt.qt import QAction

        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            remove_tools_menu_action,
        )

        window = self._window(monkeypatch)
        for _ in range(5):
            action = add_tools_menu_action(
                "Omnia · Test", lambda _c: None, shortcut="]"
            )
            remove_tools_menu_action(action)

        assert window.findChildren(QAction) == []

    def test_an_unlisted_action_keeps_its_key_and_never_shows_in_the_menu(
        self, monkeypatch
    ):
        from omnia.core.system import anki_compat

        window = self._window(monkeypatch)
        listed = window.form.menuTools.addAction = Mock()

        action = anki_compat.add_tools_menu_action(
            "Omnia · Test", lambda _c: None, shortcut="]", listed=False
        )

        assert anki_compat.shortcut_already_taken("]") == ["Omnia · Test"]
        listed.assert_not_called()

        anki_compat.remove_tools_menu_action(action)

        assert anki_compat.shortcut_already_taken("]") == []

    def test_removing_nothing_is_harmless(self, monkeypatch):
        from omnia.core.system.anki_compat import remove_tools_menu_action

        self._window(monkeypatch)
        remove_tools_menu_action(None)  # must not raise

    def test_the_menu_relabels_its_actions_in_the_current_language(self, monkeypatch):
        # A language switch reaches the Tools menu without reloading the plugins that own
        # its actions (which would reset Auto Flip's session toggle): it relabels on open.
        from omnia.core.language import i18n
        from omnia.core.language.i18n import Text
        from omnia.core.system import anki_compat

        window = self._window(monkeypatch)
        shown: list = []
        window.form.menuTools.aboutToShow = types.SimpleNamespace(connect=shown.append)
        monkeypatch.setattr(anki_compat.ui, "_relabelling_menu", None)
        action = anki_compat.add_tools_menu_action(
            Text("Audio: speed up", "Âm thanh: tăng tốc"), lambda _c: None
        )
        assert action.text() == "Audio: speed up"

        i18n.set_language("vi")
        (on_show,) = shown
        on_show()

        assert action.text() == "Âm thanh: tăng tốc"
        anki_compat.remove_tools_menu_action(action)
        assert action not in anki_compat.ui._tools_labels


class TestShortcutAlreadyTaken:
    """Whether a key sequence is spoken for, asked before a plugin binds its own."""

    @staticmethod
    def _window(monkeypatch):
        import aqt
        from aqt.qt import FakeMainWindow

        window = FakeMainWindow()
        monkeypatch.setattr(aqt, "mw", window, raising=False)
        return window

    def test_a_free_sequence_is_reported_free(self, monkeypatch):
        from omnia.core.system.anki_compat import shortcut_already_taken

        self._window(monkeypatch)
        assert shortcut_already_taken("]") == []

    def test_it_names_the_action_holding_the_key(self, monkeypatch):
        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            shortcut_already_taken,
        )

        self._window(monkeypatch)
        add_tools_menu_action("Speed Up Audio", lambda _c: None, shortcut="]")

        assert shortcut_already_taken("]") == ["Speed Up Audio"]

    def test_a_different_key_is_not_a_clash(self, monkeypatch):
        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            shortcut_already_taken,
        )

        self._window(monkeypatch)
        add_tools_menu_action("Speed Up Audio", lambda _c: None, shortcut="]")

        assert shortcut_already_taken("[") == []

    def test_an_ampersand_accelerator_is_not_part_of_the_name(self, monkeypatch):
        # Qt menu text carries "&" to mark the Alt accelerator; it is not part of what the
        # user sees, and printing it back at them reads as a typo.
        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            shortcut_already_taken,
        )

        self._window(monkeypatch)
        add_tools_menu_action("&Speed Up", lambda _c: None, shortcut="]")

        assert shortcut_already_taken("]") == ["Speed Up"]

    def test_an_empty_sequence_matches_nothing(self, monkeypatch):
        # Most actions have no shortcut at all; treating "" as a match would name every one.
        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            shortcut_already_taken,
        )

        self._window(monkeypatch)
        add_tools_menu_action("No Shortcut", lambda _c: None)

        assert shortcut_already_taken("") == []

    def test_a_retired_action_is_not_reported(self, monkeypatch):
        # The defect this whole class exists for: reconfiguring a plugin tears its actions
        # down and re-enables it, and the check ran against the corpses.
        from omnia.core.system.anki_compat import (
            add_tools_menu_action,
            remove_tools_menu_action,
            shortcut_already_taken,
        )

        self._window(monkeypatch)
        action = add_tools_menu_action(
            "Omnia · Audio: speed up", lambda _c: None, shortcut="]"
        )
        remove_tools_menu_action(action)

        assert shortcut_already_taken("]") == []

    def test_no_main_window_is_answered_not_raised(self, monkeypatch):
        # A diagnostic that breaks the feature it is diagnosing is worse than no diagnostic.
        import aqt

        from omnia.core.system.anki_compat import shortcut_already_taken

        monkeypatch.setattr(aqt, "mw", None, raising=False)
        assert shortcut_already_taken("]") == []


class _Web:
    """A card view: what it was asked to run."""

    def __init__(self) -> None:
        self.evaluated: list[str] = []
        self.gesture: list[bool] = []

    def eval(self, js: str) -> None:
        self.evaluated.append(js)

    def setPlaybackRequiresGesture(self, value: bool) -> None:
        self.gesture.append(value)


class _Card:
    """A card whose sides are rendered as Anki renders them, with a typing box."""

    ord = 1

    def __init__(self, autoplay: bool = True) -> None:
        self._autoplay = autoplay
        self.rendered = 0

    def question(self, reload: bool = False) -> str:
        self.rendered += 1 if reload else 0
        return "Front [[type:Word]]"

    def answer(self) -> str:
        return "Front [[type:Word]]<hr id=answer>resilient"

    def autoplay(self) -> bool:
        return self._autoplay

    def question_av_tags(self) -> list[str]:
        return ["q.mp3"]

    def answer_av_tags(self) -> list[str]:
        return ["a.mp3"]


@pytest.fixture
def viewer(monkeypatch, gui_hooks):
    """Anki's main window, player and theme, as a card view meets them; what they were asked."""
    played: list = []
    stopped: list = []
    window = types.SimpleNamespace(
        prepare_card_text_for_display=lambda text: f"<{text}>",
        col=types.SimpleNamespace(
            compare_answer=lambda expected, given: f"compared {given} with {expected}",
            media=types.SimpleNamespace(escape_media_filenames=lambda text: text),
        ),
    )
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    import aqt.sound

    monkeypatch.setattr(
        aqt.sound,
        "av_player",
        types.SimpleNamespace(
            play_tags=played.append, stop_and_clear_queue=lambda: stopped.append(1)
        ),
        raising=False,
    )
    theme = types.ModuleType("aqt.theme")
    theme.theme_manager = types.SimpleNamespace(
        body_classes_for_card_ord=lambda ord_: f"card card{ord_ + 1}"
    )
    monkeypatch.setitem(sys.modules, "aqt.theme", theme)
    # Anki's hook is called with the text and hands back what its handlers made of it.
    monkeypatch.setattr(
        gui_hooks, "card_will_show", lambda text, card, kind: f"{text}|{kind}"
    )
    return types.SimpleNamespace(played=played, stopped=stopped)


class TestACardDrawnAsThePreviewerDrawsIt:
    def test_its_front_is_rendered_afresh_without_the_typing_box(self, viewer):
        web, card = _Web(), _Card()

        anki_compat.show_card_side(web, card, answer=False)

        assert card.rendered == 1
        (js,) = web.evaluated
        assert js.startswith('_showQuestion("<Front >|previewQuestion"')
        assert "[[type:" not in js.split(",")[0]
        assert js.endswith('"card card2");')
        assert viewer.played == [["q.mp3"]] and web.gesture == [False]

    def test_its_back_compares_what_was_typed_in_place_of_the_box(self, viewer):
        web = _Web()

        anki_compat.show_card_side(
            web, _Card(), answer=True, typed=("resilient", "resilent")
        )

        (js,) = web.evaluated
        assert js.startswith("_showAnswer(")
        assert "compared resilent with resilient" in js and "[[type:" not in js
        assert "previewAnswer" in js and viewer.played == [["a.mp3"]]

    def test_the_answer_rule_moves_above_the_comparison(self, viewer):
        # _showAnswer scrolls to the rule: below the comparison, a long card hides it.
        web = _Web()

        anki_compat.show_card_side(
            web, _Card(), answer=True, typed=("resilient", "resilent")
        )

        (js,) = web.evaluated
        assert js.count("<hr id=answer>") == 1
        assert js.index("<hr id=answer>") < js.index("compared resilent")

    def test_a_deck_that_plays_no_audio_by_itself_plays_none(self, viewer):
        web = _Web()

        anki_compat.show_card_side(web, _Card(autoplay=False), answer=False)

        assert viewer.played == [] and viewer.stopped == [1]
        assert web.gesture == [True]


class TestACardsFsrsParameters:
    @staticmethod
    def _col(conf: dict, asked: list):
        def config_dict_for_deck_id(deck_id):
            asked.append(deck_id)
            return conf

        return types.SimpleNamespace(
            decks=types.SimpleNamespace(config_dict_for_deck_id=config_dict_for_deck_id)
        )

    def test_the_newest_set_of_its_home_decks_preset(self):
        asked: list = []
        conf = {"fsrsParams6": [0.1] * 21, "fsrsParams5": [0.2] * 19}
        card = types.SimpleNamespace(did=9, odid=4)

        params = anki_compat.card_fsrs_params(card, self._col(conf, asked))

        assert params == [0.1] * 21 and asked == [4]

    def test_an_older_set_when_it_has_no_newer_and_none_at_all(self):
        card = types.SimpleNamespace(did=9, odid=0)

        older = anki_compat.card_fsrs_params(
            card, self._col({"fsrsParams6": [], "fsrsWeights": [1, 2]}, [])
        )
        none = anki_compat.card_fsrs_params(card, self._col({}, []))

        assert older == [1.0, 2.0] and none == []


class TestShowDeck:
    @staticmethod
    def _main(monkeypatch, state="deckBrowser"):
        from omnia.core.system import anki_compat

        calls = []
        decks = types.SimpleNamespace(
            id_for_name={"Films::A": 7}.get,
            select=lambda deck_id: calls.append(("select", deck_id)),
        )
        main = types.SimpleNamespace(
            col=types.SimpleNamespace(decks=decks),
            state=state,
            moveToState=lambda name: calls.append(("state", name)),
        )
        monkeypatch.setattr(anki_compat, "main_window", lambda: main)
        return calls

    def test_the_deck_opens_ready_to_study(self, monkeypatch):
        from omnia.core.system.anki_compat import show_deck

        calls = self._main(monkeypatch)
        show_deck("Films::A")

        assert calls == [("select", 7), ("state", "overview")]

    def test_a_review_goes_on_and_an_unknown_deck_is_nothing(self, monkeypatch):
        from omnia.core.system.anki_compat import show_deck

        calls = self._main(monkeypatch, state="review")
        show_deck("Films::A")
        self._main(monkeypatch)
        show_deck("Gone")
        assert calls == []

        calls = self._main(monkeypatch, state="review")
        show_deck("Films::A", leave_review=True)
        assert calls == [("select", 7), ("state", "overview")]

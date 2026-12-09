"""The Browser entries: added while Phrase Check is on, gone when it is off."""

from __future__ import annotations

import sys
import types

import pytest

from omnia.plugins.intelligence.phrase_check.batch import FixPhrasesMenu


class _Signal:
    def __init__(self):
        self.slots: list = []

    def connect(self, slot):
        self.slots.append(slot)


class _Action:
    def __init__(self, text, parent):
        self.text, self.triggered = text, _Signal()

    def setToolTip(self, tip):
        pass

    def setStatusTip(self, tip):
        pass


class _Menu:
    def __init__(self):
        self.actions: list = []

    def addSeparator(self):
        pass

    def addAction(self, action):
        self.actions.append(action)

    def removeAction(self, action):
        self.actions.remove(action)

    def setToolTipsVisible(self, on):
        pass


@pytest.fixture(autouse=True)
def _qt(monkeypatch):
    qt = types.ModuleType("aqt.qt")
    qt.QAction = _Action
    monkeypatch.setitem(sys.modules, "aqt.qt", qt)


class TestTheEntries:
    def test_the_notes_menu_gets_it_and_loses_it(self, gui_hooks):
        chosen: list = []
        menu = FixPhrasesMenu(chosen.append)
        browser = types.SimpleNamespace(form=types.SimpleNamespace(menu_Notes=_Menu()))

        menu.install()
        gui_hooks.browser_menus_did_init.fire(browser)
        entry = browser.form.menu_Notes.actions[0]
        entry.triggered.slots[0]()
        menu.uninstall()

        assert "Fix phrases" in entry.text
        assert chosen == [browser]
        assert browser.form.menu_Notes.actions == []

    def test_the_right_click_menu_gets_it_while_installed(self, gui_hooks):
        menu = FixPhrasesMenu(lambda browser: None)
        context = _Menu()

        menu.install()
        gui_hooks.browser_will_show_context_menu.fire(object(), context)
        menu.uninstall()
        gui_hooks.browser_will_show_context_menu.fire(object(), _Menu())

        assert len(context.actions) == 1

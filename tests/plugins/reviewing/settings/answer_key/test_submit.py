"""The key that submits a typed answer (ADR-144): its setting, and its script in a page (node):
the chosen key becomes the Enter a box knows, Enter itself goes nowhere, every other key and
every other box is left alone."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.settings.answer_key import AnswerKeySetting
from omnia.plugins.reviewing.settings.answer_key.config import AnswerKeySettings
from omnia.plugins.reviewing.settings.answer_key.page.press import page_press

#: Anki's box (it hears keypress), one of Omnia's (it hears keydown), and a box of no answer. A
#: press goes to the window's capture listeners first, then to the box, as in a browser.
_PAGE = """
const captured = [];
window.addEventListener = function (type, fn) { if (type === "keydown") { captured.push(fn); } };
window.KeyboardEvent = global.KeyboardEvent = function (type, init) {
  Object.assign(this, init, {type: type, isTrusted: false, defaultPrevented: false});
};
const heard = [];
function boxed(id, marked, type) {
  const node = make(document.body, "input", {id: id});
  if (marked) { node.setAttribute("data-omnia-answer-box", ""); }
  node.dispatchEvent = function (event) {
    event.preventDefault = function () { event.defaultPrevented = true; };
    if (event.type === type) {
      heard.push(id + ":" + event.key);
      if (type === "keydown") { event.preventDefault(); }
    }
    return !event.defaultPrevented;
  };
  return node;
}
const anki = boxed("typeans", false, "keypress");
const omnia = boxed("bar", true, "keydown");
const other = boxed("search", false, "keydown");
/** A real press; whether it reached the box by itself. */
function press(node, key, more) {
  let through = true;
  const event = Object.assign({key: key, target: node, isTrusted: true,
    preventDefault: function () { through = false; },
    stopImmediatePropagation: function () { through = false; }}, more || {});
  captured.forEach(function (fn) { fn(event); });
  return through;
}
"""


def _run(run_in_page, key: str, *steps: str) -> list:
    return run_in_page(_PAGE, AnswerKeySetting.script(key), *steps)


class TestTheSetting:
    def test_ankis_own_key_by_default(self):
        assert AnswerKeySettings().submit_key == ""
        assert not AnswerKeySettings().letters_off

    @pytest.mark.parametrize(
        ("stored", "key"),
        [("enter", ""), ("tab", "Tab"), ("ctrl_enter", "Ctrl+Return"), ("F8", "F8")],
    )
    def test_a_key_an_earlier_build_stored_by_name_is_kept(self, stored, key):
        assert AnswerKeySettings(submit_key=stored).submit_key == key

    @pytest.mark.parametrize(
        ("portable", "press"),
        [
            ("", None),
            ("Return", None),  # what every box knows
            ("Tab", ("Tab", False, False, False)),
            ("Shift+Backtab", ("Tab", False, False, True)),
            ("Ctrl+Return", ("Enter", True, False, False)),
            ("Meta+Alt+Down", ("ArrowDown", True, True, False)),
            ("Ctrl++", ("+", True, False, False)),
            ("+", ("+", False, False, False)),
        ],
    )
    def test_a_key_as_the_page_hears_it(self, portable, press):
        told = page_press(portable)

        assert (told and tuple(told.values())) == press

    def test_it_is_a_tab_of_the_reviewing_window(self):
        from omnia.core.components.sections import registered_sections

        assert registered_sections()["Reviewing"].settings == ("answer_key",)


class TestThePage:
    def test_tab_is_the_enter_each_box_knows(self, run_in_page):
        through, heard = _run(
            run_in_page,
            "Tab",
            "out.push([press(anki, 'Tab'), press(omnia, 'Tab')]); out.push(heard);",
        )

        assert through == [False, False]  # the focus stays in the box
        assert heard == ["typeans:Enter", "bar:Enter"]

    @pytest.mark.parametrize("key", ["Tab", "Ctrl+Return", "F8"])
    def test_enter_then_does_nothing(self, run_in_page, key):
        (out,) = _run(run_in_page, key, "out.push([press(anki, 'Enter'), heard]);")

        assert out == [False, []]

    def test_control_or_command_enter(self, run_in_page):
        (heard,) = _run(
            run_in_page,
            "Ctrl+Return",
            "press(anki, 'Enter', {ctrlKey: true}); press(omnia, 'Enter', {metaKey: true});"
            "out.push(heard);",
        )

        assert heard == ["typeans:Enter", "bar:Enter"]

    def test_with_enter_every_key_is_left_alone(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "",
            "out.push([press(anki, 'Enter'), press(anki, 'Tab')]);",
        )

        assert out == [True, True]

    def test_other_keys_and_other_boxes_are_left_alone(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "Tab",
            "out.push([press(anki, 'a'), press(anki, 'Tab', {shiftKey: true}),"
            " press(other, 'Tab'), press(other, 'Enter'), heard]);",
        )

        assert out == [True, True, True, True, []]

    def test_an_input_method_still_composing_keeps_its_keys(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "Tab",
            "out.push([press(anki, 'Tab', {isComposing: true}),"
            " press(anki, 'Enter', {isComposing: true}), heard]);",
        )

        assert out == [True, True, []]

    def test_a_key_held_down_submits_once(self, run_in_page):
        (heard,) = _run(
            run_in_page,
            "Tab",
            "press(anki, 'Tab'); press(anki, 'Tab', {repeat: true}); out.push(heard);",
        )

        assert heard == ["typeans:Enter"]

    def test_the_key_changed_is_read_at_the_next_side(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "Tab",
            AnswerKeySetting.script(""),
            "out.push([captured.length, press(anki, 'Tab')]);",
        )

        assert out == [1, True]

    def test_any_key_recorded_submits_with_exactly_its_modifiers(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "Shift+F8",
            "out.push([press(anki, 'F8'), press(anki, 'F8', {shiftKey: true}), heard]);",
        )

        assert out == [True, False, ["typeans:Enter"]]


class TestTheLetters:
    """Anki's letters go off with a review and come back after it."""

    @pytest.fixture
    def asked(self, monkeypatch):
        asked: list = []
        self.hooks: dict = {}
        monkeypatch.setattr(anki_compat, "turn_off_letter_shortcuts", asked.append)
        monkeypatch.setattr(
            anki_compat,
            "subscribe_hook",
            lambda name, act: self.hooks.setdefault(name, act),
        )
        monkeypatch.setattr(
            anki_compat, "unsubscribe_hook", lambda name, _act: self.hooks.pop(name, 0)
        )
        monkeypatch.setattr(anki_compat, "reviewing", lambda: self.review)
        self.review = False
        return asked

    @staticmethod
    def _ctx(**values):
        web = types.SimpleNamespace(add_asset=lambda *_a: None, remove=lambda *_a: None)
        return types.SimpleNamespace(settings=AnswerKeySettings(**values), web=web)

    def test_only_while_it_reviews(self, asked):
        AnswerKeySetting().on_enable(self._ctx(letters_off=True))
        self.review = True
        self.hooks["state_did_change"]("review", "overview")
        self.hooks["reviewer_did_show_question"](object())
        self.review = False
        self.hooks["state_did_change"]("overview", "review")

        assert asked == [False, True, True, False]

    def test_left_alone_while_the_setting_is_off(self, asked):
        AnswerKeySetting().on_enable(self._ctx())

        assert asked == [] and self.hooks == {}

    def test_switched_off_they_are_ankis_again(self, asked):
        setting, ctx = AnswerKeySetting(), self._ctx(letters_off=True)
        setting.on_enable(ctx)
        setting.on_disable(ctx)

        assert asked[-1] is False and self.hooks == {}

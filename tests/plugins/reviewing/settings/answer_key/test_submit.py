"""The key that submits a typed answer (ADR-144): its setting, and its script in a page (node):
the chosen key becomes the Enter a box knows, Enter itself goes nowhere, every other key and
every other box is left alone."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.settings.answer_key import AnswerKeySetting
from omnia.plugins.reviewing.settings.answer_key.config import AnswerKeySettings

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
    def test_enter_by_default_and_for_a_key_this_build_does_not_know(self):
        assert AnswerKeySettings().submit_key == "enter"
        assert AnswerKeySetting.script("f13") == AnswerKeySetting.script("enter")

    def test_it_is_a_tab_of_the_reviewing_window(self):
        from omnia.core.components.sections import registered_sections

        assert registered_sections()["Reviewing"].settings == ("answer_key",)


class TestThePage:
    def test_tab_is_the_enter_each_box_knows(self, run_in_page):
        through, heard = _run(
            run_in_page,
            "tab",
            "out.push([press(anki, 'Tab'), press(omnia, 'Tab')]); out.push(heard);",
        )

        assert through == [False, False]  # the focus stays in the box
        assert heard == ["typeans:Enter", "bar:Enter"]

    @pytest.mark.parametrize("key", ["tab", "ctrl_enter"])
    def test_enter_then_does_nothing(self, run_in_page, key):
        (out,) = _run(run_in_page, key, "out.push([press(anki, 'Enter'), heard]);")

        assert out == [False, []]

    def test_control_or_command_enter(self, run_in_page):
        (heard,) = _run(
            run_in_page,
            "ctrl_enter",
            "press(anki, 'Enter', {ctrlKey: true}); press(omnia, 'Enter', {metaKey: true});"
            "out.push(heard);",
        )

        assert heard == ["typeans:Enter", "bar:Enter"]

    def test_with_enter_every_key_is_left_alone(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "enter",
            "out.push([press(anki, 'Enter'), press(anki, 'Tab')]);",
        )

        assert out == [True, True]

    def test_other_keys_and_other_boxes_are_left_alone(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "tab",
            "out.push([press(anki, 'a'), press(anki, 'Tab', {shiftKey: true}),"
            " press(other, 'Tab'), press(other, 'Enter'), heard]);",
        )

        assert out == [True, True, True, True, []]

    def test_an_input_method_still_composing_keeps_its_keys(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "tab",
            "out.push([press(anki, 'Tab', {isComposing: true}),"
            " press(anki, 'Enter', {isComposing: true}), heard]);",
        )

        assert out == [True, True, []]

    def test_a_key_held_down_submits_once(self, run_in_page):
        (heard,) = _run(
            run_in_page,
            "tab",
            "press(anki, 'Tab'); press(anki, 'Tab', {repeat: true}); out.push(heard);",
        )

        assert heard == ["typeans:Enter"]

    def test_the_key_changed_is_read_at_the_next_side(self, run_in_page):
        (out,) = _run(
            run_in_page,
            "tab",
            AnswerKeySetting.script("enter"),
            "out.push([captured.length, press(anki, 'Tab')]);",
        )

        assert out == [1, True]

"""The items' typing bar (TODO 78): its statements (pure) and its script in a page (node): drawn
under the card with the keyboard, Enter sent and its reply drawn, every key kept from the card's
other key handlers, Esc giving the keys back, and Voice Answer's own card watch leaving it be.
"""

from __future__ import annotations

import json
import re

from omnia.plugins.reviewing.voice_answer.panel.typing_bar import (
    CSS,
    BarOnPage,
    TypingBar,
)
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

#: What the page needs beyond the fake DOM: focus that fires focus and blur, ``innerHTML``,
#: Anki's ``#qa``, and a ``pycmd`` that answers with the reply a test queued.
_PAGE = """
var focused = null;
Node.prototype.focus = function () {
  if (focused !== this) { focused = this; fire(this, "focus"); }
};
Node.prototype.blur = function () {
  if (focused === this) { focused = null; fire(this, "blur"); }
};
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return this._html || ""; },
  set: function (v) { this._html = String(v); },
});
var scrolled = [];
Node.prototype.scrollIntoView = function (how) { scrolled.push([this.id, how]); };
var replies = [];
pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb(replies.shift() || null); } };
var qa = make(document.body, "div", {id: "qa"});
function box() { return document.getElementById("omnia-typed-box"); }
function key(name) {
  var prevented = false;
  fire(box(), "keydown", {key: name, preventDefault: function () { prevented = true; }});
  return prevented;
}
function sent() {
  return calls.filter(function (c) { return c.indexOf("omnia:{") === 0; }).map(function (c) {
    var m = JSON.parse(c.slice(6)); return [m.op, m.data];
  });
}
"""


def _show() -> str:
    return TypingBar.show_js("Type an item…", "Enter checks what you typed.")


class TestTheStatements:
    def test_every_placeholder_is_filled(self):
        for js in (_show(), TypingBar.remove_js()):
            assert re.search(r"__[A-Z]+__", js) is None

    def test_drawn_once_anki_has_drawn_the_back(self):
        # Anki swaps #qa in a queued action: anything drawn before it would be wiped.
        assert _show().startswith(VoiceView.after_render("")[:40])

    def test_its_words_reach_the_page_as_json(self):
        assert json.dumps({"placeholder": 'a"<b>', "title": "t"}) in TypingBar.show_js(
            'a"<b>', "t"
        )

    def test_ankis_comparison_goes_by_class_not_by_its_ids(self):
        html = (
            '<code id=typeans><span class=typeGood>brav</span><br><span id="typearrow">'
            "&darr;</span><br>brave</code>"
        )

        shown = TypingBar.comparison(html)

        assert "id=" not in shown
        assert 'class="omnia-typed-compare"' in shown
        assert 'class="omnia-typed-arrow"' in shown
        assert "<span class=typeGood>brav</span>" in shown

    def test_the_bar_is_centred_under_the_card(self):
        assert "#omnia-typed {" in CSS and "margin: 1.2em auto 0" in CSS


class TestTheBarInAPage:
    def test_it_is_drawn_in_the_card_with_the_keyboard(self, run_in_page):
        (drawn,) = run_in_page(
            _PAGE,
            _show(),
            "out.push([box().parentNode.parentNode.id, focused === box(),"
            " box().placeholder, sent()]);",
        )

        assert drawn == [
            "qa",
            True,
            "Type an item…",
            [["typed_focus", {"focused": True}]],
        ]

    def test_drawn_again_it_keeps_what_is_typed(self, run_in_page):
        (kept,) = run_in_page(
            _PAGE,
            _show(),
            "box().value = 'fear';",
            _show(),
            "out.push([document.querySelectorAll('#omnia-typed').length, box().value]);",
        )

        assert kept == [1, "fear"]

    def test_enter_sends_what_is_typed(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "box().value = 'fearless';",
            "var prevented = key('Enter');",
            "out.push([prevented, sent().slice(-1)[0]]);",
        )

        assert out == [True, ["typed", {"text": "fearless"}]]

    def test_a_wrong_one_is_shown_and_the_box_emptied_for_another_try(
        self, run_in_page
    ):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "replies.push({ok: true, right: false, compare: '<b>x</b>'});",
            "box().value = 'timid';",
            "key('Enter');",
            "var result = document.querySelector('.omnia-typed-result');",
            "out.push([box().value, focused === box(), result.innerHTML, !!box().readOnly]);",
        )

        assert out == ["", True, "<b>x</b>", False]

    def test_the_reply_is_scrolled_into_view_with_the_keys_kept(self, run_in_page):
        # A long back puts the bar near the window's foot: the comparison drawn under it would
        # be below the window.
        wrong, right = run_in_page(
            _PAGE,
            _show(),
            "replies.push({ok: true, right: false, compare: '<b>x</b>'});",
            "replies.push({ok: true, right: true, compare: 'ok'});",
            "box().value = 'timid'; key('Enter');"
            " out.push([scrolled.slice(), focused === box()]);",
            "box().value = 'fearless'; key('Enter');"
            " out.push([scrolled.slice(), focused === box()]);",
        )

        assert wrong == [[["omnia-typed", {"block": "nearest"}]], True]
        assert right == [[["omnia-typed", {"block": "nearest"}]] * 2, True]

    def test_nothing_is_scrolled_before_a_reply(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "box().value = 'timid'; key('Enter');",
            "out.push(scrolled.length);",
        )

        assert out == 0

    def test_a_right_one_stays_and_takes_no_more(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "replies.push({ok: true, right: true, compare: 'ok'});",
            "box().value = 'fearless';",
            "key('Enter');",
            "out.push([box().value, box().readOnly]);",
        )

        assert out == ["fearless", True]

    def test_a_refused_enter_changes_nothing(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "replies.push({ok: false});",
            "box().value = 'fearless';",
            "key('Enter');",
            "out.push(box().value);",
        )

        assert out == "fearless"

    def test_its_keys_never_reach_the_cards_own_key_handlers(self, run_in_page):
        (seen,) = run_in_page(
            _PAGE,
            "var heard = [];",
            "document.addEventListener('keydown', function (e) { heard.push(e.key); });",
            _show(),
            "key('1'); key(' '); key('Enter'); key('a');",
            "out.push(heard);",
        )

        assert seen == []

    def test_esc_gives_the_keys_back(self, run_in_page):
        (out,) = run_in_page(
            _PAGE,
            _show(),
            "key('Escape');",
            "out.push([focused, sent().slice(-1)[0]]);",
        )

        assert out == [None, ["typed_focus", {"focused": False}]]

    def test_removed_it_is_gone(self, run_in_page):
        (out,) = run_in_page(
            _PAGE, _show(), TypingBar.remove_js(), "out.push(box() === null);"
        )

        assert out is True

    def test_voice_answers_card_watch_leaves_its_keys_alone(self, run_in_page):
        # Esc in the bar gives the keys back; it never cancels what the back is doing, and a
        # key typed in it is no takeover.
        (out,) = run_in_page(
            _PAGE,
            VoiceView.watch_js(),
            _show(),
            "key('Escape'); box().focus(); key('d');",
            "out.push(calls.filter(function (c) {"
            " return c.indexOf('omnia:voice_answer:') === 0; }));",
        )

        assert out == []


class TestTheBarOnThePage:
    def _bar(self) -> tuple[BarOnPage, list]:
        did: list = []
        return BarOnPage(did.append, did.append), did

    def test_drawn_again_it_keeps_what_is_typed_unless_drawn_anew(self):
        bar, did = self._bar()
        show = TypingBar.show_js("Type an item…", "")

        bar.show("Type an item…", "")
        bar.show("Type an item…", "")
        assert did == [show, show]
        bar.show("Type an item…", "", anew=True)

        assert did[2:] == [TypingBar.remove_js(), show]

    def test_the_keys_are_held_only_while_it_is_drawn_and_given_back_with_it(self):
        bar, did = self._bar()
        bar.hold_keys(True)
        assert did == []

        bar.show("", "")
        bar.hold_keys(True)
        bar.hold_keys(True)
        bar.remove()
        bar.remove()

        assert did[1:] == [True, TypingBar.remove_js(), False]

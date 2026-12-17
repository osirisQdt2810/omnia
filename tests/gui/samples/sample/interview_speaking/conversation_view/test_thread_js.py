"""The shipped reviewer script (``gui/samples/sample/interview_speaking/conversation_view/web/thread.js``), run in node over a small DOM.

The shared page of the reviewer scripts' tests (``tests/fake_dom.js``, fixture ``run_in_page``),
a ``pycmd`` that keeps its callbacks, and snapshots of what a learner would see. The reply it
draws is built by the real :class:`~omnia.plugins.samples.sample.interview_speaking.conversation_view.turns.Conversation`, so the script
and the payload are tested together.
"""

from __future__ import annotations

import json

from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.samples.sample.interview_speaking.conversation_view import (
    reviewer as thread_reviewer,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    ThreadButton,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.turns import (
    Conversation,
)

_SPEC = ThreadSpec()
_NOTES = [
    _SPEC.read(1, ["thread::a", "thread-step::1", "thread-part::1"], {"Prompt": "Why us?", "Answer": "Because."}),
    _SPEC.read(2, ["thread::a", "thread-step::2", "thread-part::1"], {"Prompt": "A project?", "Answer": "First"}),
    _SPEC.read(3, ["thread::a", "thread-step::2", "thread-part::2"], {"Prompt": "A project?", "Answer": "Then"}),
    _SPEC.read(4, ["thread::a", "thread-step::3", "thread-part::1"], {"Prompt": "Questions?", "Answer": "Yes."}),
]  # fmt: skip

#: The panel's page over ``tests/fake_dom.js``: the plugin's stylesheet, a ``pycmd`` that keeps
#: each callback so a test answers it when it likes, and what a learner would see.
_PANEL_PAGE = r"""
calls = [];
pycmd = function (msg, cb) { calls.push({ msg: msg, cb: cb }); };
make(document.head, "style", {id: "omnia-style-thread_view"});

function root() { return document.getElementById("omnia-thread-view"); }
function q(cls) { return root().querySelector("." + cls); }
function hiddenBySpoiler(n) {
  var revealed = false;
  for (var a = n; a; a = a.parentNode) { if (a.classList.contains("omnia-tv--revealed")) { revealed = true; } }
  if (revealed) { return false; }
  for (var b = n; b; b = b.parentNode) { if (b.classList.contains("omnia-tv__spoiler")) { return true; } }
  return false;
}
// The words a learner sees in the panel body, in order.
function seen() {
  return q("omnia-tv__body").all().filter(function (n) {
    return n._text && !hiddenBySpoiler(n);
  }).map(function (n) { return n._text; });
}
function snap(label) {
  var r = root();
  out.push({ label: label, present: !!r, open: !!r && r.classList.contains("omnia-tv--open"),
    corner: r ? r.className.split(" ")[0] : null,
    seen: r ? seen() : [], calls: calls.map(function (c) { return c.msg; }),
    current: r ? r.all().filter(function (n) { return n.classList.contains("omnia-tv__turn--current"); })
      .map(function (n) { return n.getAttribute("aria-current"); }) : [] });
}
"""


def _run(run_in_page, steps: str) -> list[dict]:
    return run_in_page(_PANEL_PAGE, thread_reviewer._LIB_JS, steps)


def _render(side: str, note_id: int = 2, position: str = "top_left") -> str:
    payload = json.dumps(ThreadButton(note_id, side, position).payload())
    return f"window.omniaThreadView.render({payload});"


def _reply(side: str, current: int = 1, *, show_later: bool = False) -> str:
    """The reply ``ThreadReviewer.on_load`` gives for ``_NOTES[current]``'s card."""
    turns = Conversation.of("a", _NOTES).panel_turns(
        _NOTES[current], side, show_later=show_later
    )
    return json.dumps({"ok": True, "turns": turns})


_CLICK_BUTTON = 'fire(q("omnia-tv__button"), "click");'


class TestThePanel:
    def test_the_button_loads_nothing_until_clicked(self, run_in_page):
        drawn, opened = _run(
            run_in_page,
            _render(QUESTION) + 'snap("drawn");' + _CLICK_BUTTON + 'snap("opened");',
        )
        assert (drawn["present"], drawn["open"], drawn["calls"]) == (True, False, [])
        assert drawn["corner"] == "omnia-tv--top_left"
        assert opened["open"] is True
        assert opened["calls"] == ["omnia:thread_view:load:2:question"]
        assert opened["seen"] == ["Loading…"]

    def test_the_question_side_hides_this_answer_and_what_follows(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("shown");',
        )
        assert shown["seen"] == [
            "Turn 1",
            "Interviewer:",
            "Why us?",
            "You:",
            "Because.",
            "Turn 2",
            "Interviewer:",
            "A project?",
            "Show the rest",
        ]
        assert shown["current"] == ["step"]

    def test_show_the_rest_reveals_and_hides_again(self, run_in_page):
        revealed, hidden = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'fire(q("omnia-tv__toggle"), "click"); snap("revealed");'
            + 'fire(q("omnia-tv__toggle"), "click"); snap("hidden");',
        )
        assert revealed["seen"][7:] == [
            "A project?",
            "Hide the rest",
            "You:",
            "First",
            "Then",
            "Turn 3",
            "Interviewer:",
            "Questions?",
            "You:",
            "Yes.",
        ]
        assert hidden["seen"][-2:] == ["A project?", "Show the rest"]
        assert revealed["open"] is True  # a click inside never closes the panel

    def test_the_answer_side_shows_this_part_and_puts_the_toggle_after_it(
        self, run_in_page
    ):
        (shown,) = _run(
            run_in_page,
            _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER)});"
            + 'snap("shown");',
        )
        assert shown["seen"][-4:] == ["A project?", "You:", "First", "Show the rest"]

    def test_esc_the_close_button_and_a_click_outside_dismiss_it(self, run_in_page):
        esc, closed, outside = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'fire(document.body, "keydown", {key: "Escape"}); snap("esc");'
            + _CLICK_BUTTON
            + 'fire(q("omnia-tv__close"), "click"); snap("closed");'
            + _CLICK_BUTTON
            + 'fire(document.body, "click"); snap("outside");',
        )
        assert [esc["open"], closed["open"], outside["open"]] == [False, False, False]
        assert [esc["present"], closed["present"], outside["present"]] == [True] * 3

    def test_an_open_panel_reloads_on_the_answer_side_of_the_same_card(
        self, run_in_page
    ):
        (flipped,) = _run(
            run_in_page,
            _render(QUESTION) + _CLICK_BUTTON + _render(ANSWER) + 'snap("flipped");',
        )
        assert flipped["open"] is True
        assert flipped["calls"] == [
            "omnia:thread_view:load:2:question",
            "omnia:thread_view:load:2:answer",
        ]

    def test_the_answer_side_with_show_later_on_has_nothing_to_toggle(
        self, run_in_page
    ):
        (shown,) = _run(
            run_in_page,
            _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER, show_later=True)});"
            + 'snap("shown");',
        )
        assert "Show the rest" not in shown["seen"]
        assert shown["seen"][-6:] == [
            "Then",
            "Turn 3",
            "Interviewer:",
            "Questions?",
            "You:",
            "Yes.",
        ]

    def test_a_stale_reply_never_folds_away_what_the_learner_opened(self, run_in_page):
        # Opened, closed and opened again before the first reply came back: two loads.
        (state,) = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'fire(q("omnia-tv__close"), "click");'
            + _CLICK_BUTTON
            + f"calls[1].cb({_reply(QUESTION)});"
            + 'fire(q("omnia-tv__toggle"), "click");'
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("after the stale reply");',
        )
        assert len(state["calls"]) == 2
        assert "Hide the rest" in state["seen"]
        assert "Questions?" in state["seen"]

    def test_the_next_card_closes_it_and_a_late_reply_is_dropped(self, run_in_page):
        (late,) = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + _render(QUESTION, note_id=4, position="bottom_right")
            + f"calls[0].cb({_reply(QUESTION)});"
            + 'snap("late");',
        )
        assert late["open"] is False
        assert late["corner"] == "omnia-tv--bottom_right"
        assert late["seen"] == ["Loading…"]  # the old card's conversation never drawn

    def test_an_error_reply_is_shown(self, run_in_page):
        (failed,) = _run(
            run_in_page,
            _render(QUESTION)
            + _CLICK_BUTTON
            + 'calls[0].cb({ok: false, error: "This note no longer exists."});'
            + 'snap("failed");',
        )
        assert failed["seen"] == ["This note no longer exists."]

    def test_clear_takes_the_button_off_and_render_brings_it_back(self, run_in_page):
        cleared, back = _run(
            run_in_page,
            _render(QUESTION)
            + "window.omniaThreadView.clear(); snap('cleared');"
            + _render(QUESTION)
            + "snap('back');",
        )
        assert (cleared["present"], back["present"]) == (False, True)

    def test_remove_detaches_listeners_style_and_library(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _render(QUESTION)
            + "window.omniaThreadView.remove();"
            + "out.push({left: docListeners.length, lib: !!window.omniaThreadView,"
            + " style: !!document.getElementById('omnia-style-thread_view')});",
        )
        assert state == {"left": 0, "lib": False, "style": False}


class TestTheScriptStaysSafe:
    def test_every_string_goes_in_as_text(self):
        # Field text is the learner's own content: never parsed as markup.
        code = "\n".join(
            line
            for line in thread_reviewer._LIB_JS.splitlines()
            if not line.strip().startswith("//")
        )
        assert "innerHTML" not in code
        assert "insertAdjacentHTML" not in code
        assert "textContent" in code


#: A card webview over ``tests/fake_dom.js``: Anki's #qa, whose content a card template fills,
#: here with the Interview Speaking sample's top row and the slot at its end.
_CARD_PAGE = """
var qa = make(document.body, "div", {id: "qa"});
function card(withSlot) {
  qa.children.slice().forEach(function (c) { qa.removeChild(c); });
  var top = make(qa, "div", {class: "iv-top"});
  make(top, "span", {class: "chip"}, "Section");
  if (withSlot) { make(top, "span", {class: "omnia-slot", "data-omnia": "thread_view"}); }
  mutated(qa);
}
function snap(label) {
  var root = document.getElementById("omnia-thread-view");
  var host = root && root.parentNode;
  out.push({label: label, present: !!root,
    where: !root ? null : host === document.body ? "body"
      : host.getAttribute("data-omnia") === "thread_view" ? "slot" : "elsewhere",
    cls: root ? root.className : null, slotLib: !!window.omniaSlot, calls: calls.slice()});
}
"""


def _placed(side: str, position: str = "card_slot", note_id: int = 2) -> str:
    payload = json.dumps(ThreadButton(note_id, side, position).payload())
    return f"window.omniaThreadView.render({payload});"


class TestInTheCardsSlot:
    def _run(self, run_in_page, *steps: str) -> list[dict]:
        return run_in_page(_CARD_PAGE, thread_reviewer._LIB_JS, *steps)

    def test_a_card_with_a_slot_holds_the_button_in_its_top_row(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(true);", _placed(QUESTION), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("slot", "omnia-tv--slot")

    def test_a_card_without_one_gets_it_in_the_top_left_corner(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(false);", _placed(QUESTION), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("body", "omnia-tv--top_left")

    def test_a_chosen_corner_ignores_the_slot(self, run_in_page):
        (state,) = self._run(
            run_in_page, "card(true);", _placed(QUESTION, "bottom_left"), 'snap("x");'
        )
        assert (state["where"], state["cls"]) == ("body", "omnia-tv--bottom_left")

    def test_it_follows_the_card_to_its_answer_side_with_the_panel_open(
        self, run_in_page
    ):
        # Anki may redraw #qa after the show-time script ran: the button must follow.
        (state,) = self._run(
            run_in_page,
            "card(true);",
            _placed(QUESTION),
            'fire(document.getElementById("omnia-thread-view")'
            '.querySelector(".omnia-tv__button"), "click");',
            _placed(ANSWER),
            "card(true);",
            'snap("answer side");',
        )
        assert state["where"] == "slot"
        assert state["cls"] == "omnia-tv--slot omnia-tv--open"
        assert state["calls"][-1] == "omnia:thread_view:load:2:answer"

    def test_a_card_out_of_the_thread_takes_it_away_and_lets_the_slot_go(
        self, run_in_page
    ):
        (state,) = self._run(
            run_in_page,
            "card(true);",
            _placed(QUESTION),
            "card(true);",
            "window.omniaThreadView.clear();",
            'snap("cleared");',
        )
        assert (state["present"], state["slotLib"]) == (False, False)

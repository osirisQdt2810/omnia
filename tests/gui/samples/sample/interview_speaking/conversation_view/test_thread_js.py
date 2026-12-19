"""The shipped reviewer script (``gui/samples/sample/interview_speaking/conversation_view/web/thread.js``), run in node over a small DOM.

The shared page of the reviewer scripts' tests (``tests/fake_dom.js``, fixture ``run_in_page``),
a ``pycmd`` that keeps its callbacks, and snapshots of what a learner would see. The reply it
draws is built by the real source and panel view (``sources.ThreadNotesSource``,
``transcript.PanelView``), so the script and the payload are tested together.
"""

from __future__ import annotations

import json

from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    ThreadButton,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer import (
    panel as thread_reviewer,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    PanelOptions,
    PanelView,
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


def _reply(
    side: str, current: int = 1, *, show_later: bool = False, progress=None
) -> str:
    """The reply ``ThreadReviewer.on_load`` gives for ``_NOTES[current]``'s card."""
    conversation = ThreadNotesSource().conversation(_NOTES[current], _NOTES)
    steps = PanelView(
        conversation,
        _NOTES[current],
        side,
        progress or {},
        PanelOptions(show_later=show_later),
    ).steps()
    return json.dumps(
        {"ok": True, "kind": "conversation", "steps": steps, "practice": False}
    )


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
            "▶ Practise the whole conversation",
            "Turn 1",
            "new",
            "Interviewer:",
            "Why us?",
            "You:",
            "Because.",
            "Turn 2",
            "new",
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
        seen = revealed["seen"]
        assert seen[seen.index("A project?") :] == [
            "A project?",
            "Hide the rest",
            "You:",
            "First",
            "Then",
            "Turn 3",
            "new",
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
        assert shown["seen"][-7:] == [
            "Then",
            "Turn 3",
            "new",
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


def _envelopes() -> str:
    """JS: the JSON ops the page sent, as ``[op, data]`` (the compact load messages left out)."""
    return (
        "function ops() { return calls.filter(function (c) {"
        " return c.msg.indexOf('omnia:{') === 0; }).map(function (c) {"
        " var e = JSON.parse(c.msg.slice(6)); return [e.op, e.data]; }); }"
        "function last(op) { return calls.filter(function (c) {"
        " return c.msg.indexOf('\"op\": \"' + op + '\"') > 0 ||"
        " c.msg.indexOf('\"op\":\"' + op + '\"') > 0; }).pop(); }"
    )


def _with_progress() -> str:
    from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
        LEARNING,
        NoteProgress,
        Topic,
    )

    topic = Topic("sd::caching", "caching", "Prep::SD::1 Learn::04 Caching")
    progress = {
        1: NoteProgress(LEARNING, recall=0.874, topics=(topic,)),
        4: NoteProgress(locked=True, waits_for=(("caching", 3),), topics=(topic,)),
    }
    return _reply(ANSWER, show_later=True, progress=progress)


class TestStepsCarryTheirProgress:
    def test_a_status_r_a_lock_with_its_reason_and_the_ways_on(self, run_in_page):
        shown, sent = _run(
            run_in_page,
            _envelopes()
            + _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_with_progress()});"
            + 'snap("shown");'
            + 'fire(q("omnia-tv__chip"), "click");'
            + 'fire(q("omnia-tv__learn"), "click");'
            + "out.push(ops());",
        )

        seen = shown["seen"]
        assert seen[1:5] == ["Turn 1", "learning", "R 87 %", "caching"]
        assert "🔒 Locked" in seen
        assert (
            "Opens when its topics are learned: caching (3 more cards secure)." in seen
        )
        assert "Open the Learn deck" in seen
        assert sent == [
            ["topic", {"topic": "sd::caching"}],
            ["learn", {"deck": "Prep::SD::1 Learn::04 Caching"}],
        ]

    def test_a_question_without_a_model_answer_says_so(self, run_in_page):
        reply = json.dumps(
            {
                "ok": True,
                "kind": "conversation",
                "practice": False,
                "steps": [
                    {
                        "title": "Turn 1",
                        "current": True,
                        "hidden": False,
                        "questions": ["Why?"],
                        "parts": [],
                        "answered": False,
                        "keyPhrases": [],
                        "noteId": 0,
                        "progress": None,
                    }
                ],
            }
        )
        (shown,) = _run(
            run_in_page,
            _render(ANSWER) + _CLICK_BUTTON + f"calls[0].cb({reply});" + 'snap("x");',
        )
        assert shown["seen"][-3:] == ["Why?", "You:", "No model answer yet."]

    def test_a_step_shows_its_hiring_bar_beside_its_title(self, run_in_page):
        notes = [
            _SPEC.read(1, ["thread::a", "thread-step::1", "bar::strong-hire"], {"Prompt": "Why?", "Answer": "A"}),
            _SPEC.read(2, ["thread::a", "thread-step::2"], {"Prompt": "How?", "Answer": "B"}),
        ]  # fmt: skip
        conversation = ThreadNotesSource().conversation(notes[0], notes)
        steps = PanelView(conversation, notes[0], ANSWER, {}, PanelOptions()).steps()
        reply = json.dumps(
            {"ok": True, "kind": "conversation", "steps": steps, "practice": False}
        )

        shown, bars = _run(
            run_in_page,
            _render(ANSWER, note_id=1)
            + _CLICK_BUTTON
            + f"calls[0].cb({reply});"
            + 'snap("x");'
            + "out.push(root().querySelectorAll('.omnia-tv__bar')"
            + ".map(function (b) { return b.className; }));",
        )

        assert shown["seen"][1:3] == ["Turn 1", "Strong-hire bar"]
        assert bars == ["omnia-tv__bar omnia-tv__bar--strong-hire"]


class TestAMockInterview:
    def test_its_scenario_rubric_to_tick_and_pushbacks(self, run_in_page):
        reply = json.dumps(
            {
                "ok": True,
                "kind": "mock",
                "practice": False,
                "scenario": "Design a feed.",
                "rubric": ["clarify", "size"],
                "steps": json.loads(_reply(ANSWER, show_later=True))["steps"][:1],
            }
        )
        shown, ticked = _run(
            run_in_page,
            _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({reply});"
            + 'snap("shown");'
            + 'var box = q("omnia-tv__rubric").querySelectorAll("input")[1];'
            + 'box.checked = true; fire(box, "change"); snap("ticked");',
        )
        seen = shown["seen"]
        assert seen[1:8] == [
            "Scenario",
            "Design a feed.",
            "Rubric: tick what you covered",
            "0 of 2",
            "clarify",
            "size",
            "Pushbacks",
        ]
        assert "1 of 2" in ticked["seen"]
        assert shown["calls"][0] == "omnia:thread_view:load:2:answer"


_PRACTISE = 'fire(q("omnia-tv__practise"), "click");'


class TestPractisingTheConversation:
    def test_each_step_is_asked_heard_checked_and_summed_up(self, run_in_page):
        listening, checking, summary, sent = _run(
            run_in_page,
            _envelopes()
            + _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER, show_later=True)});"
            + _PRACTISE
            + 'last("listen").cb({voice: true}); snap("listening");'
            + 'window.omniaThreadView.heard({phase: "recording", done: false});'
            + 'window.omniaThreadView.heard({phase: "idle", done: true, text: "Because."});'
            + 'snap("checking");'
            + 'last("check").cb({ok: true, covered: [], missed: ["mission"], slow: true,'
            + ' said: "0 of 1 key phrases", slowWords: "slow start: 7 s"});'
            + 'last("listen").cb({voice: true});'
            + 'window.omniaThreadView.heard({phase: "idle", done: true, text: "First"});'
            + 'last("check").cb({ok: true, covered: [], missed: [], slow: false, said: ""});'
            + 'last("listen").cb({voice: true});'
            + 'window.omniaThreadView.heard({phase: "idle", done: true, note: "Nothing"});'
            + 'last("check").cb({ok: true, covered: [], missed: [], slow: false, said: ""});'
            + 'snap("summary");'
            + "out.push(ops());",
        )

        assert listening["seen"][-3:] == [
            "Why us?",
            "Listening… answer aloud.",
            "I'm done",
        ]
        assert checking["seen"][-2:] == ["You said:", "Because."]
        assert summary["seen"] == [
            "How it went",
            "Turn 1",
            "Missed: mission",
            "slow start: 7 s",
            "Practise again",
            "Back to the conversation",
        ]
        names = [op for op, _data in sent]
        assert names == [
            "listen",
            "check",
            "listen",
            "check",
            "listen",
            "check",
            "cancel",
        ]
        first_check = sent[1][1]
        assert (first_check["note"], first_check["text"]) == (1, "Because.")
        assert first_check["startMs"] >= 0

    def test_without_voice_answer_the_learner_reveals_and_ticks(self, run_in_page):
        revealed, sent = _run(
            run_in_page,
            _envelopes()
            + _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER, show_later=True)});"
            + _PRACTISE
            + 'last("listen").cb({voice: false});'
            + 'fire(q("omnia-tv__reveal"), "click"); snap("revealed");'
            + 'fire(q("omnia-tv__next"), "click");'
            + "out.push(ops());",
        )
        assert "Voice Answer is off" in revealed["seen"][-4]
        assert revealed["seen"][-3:] == ["You:", "Because.", "Next question"]
        assert sent[-1] == [
            "check",
            {"note": 1, "startMs": sent[-1][1]["startMs"], "ticks": []},
        ]

    def test_stop_and_closing_the_panel_drop_the_answer_in_progress(self, run_in_page):
        stopped, closed = _run(
            run_in_page,
            _envelopes()
            + _render(ANSWER)
            + _CLICK_BUTTON
            + f"calls[0].cb({_reply(ANSWER, show_later=True)});"
            + _PRACTISE
            + 'fire(q("omnia-tv__stop"), "click");'
            + "out.push(ops().map(function (o) { return o[0]; }));"
            + 'fire(q("omnia-tv__again"), "click");'
            + 'fire(q("omnia-tv__close"), "click");'
            + "out.push(ops().map(function (o) { return o[0]; }));",
        )
        assert stopped == ["listen", "cancel"]
        assert closed == ["listen", "cancel", "listen", "cancel"]

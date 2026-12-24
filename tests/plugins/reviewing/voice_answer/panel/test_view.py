"""The reviewer snippets: every placeholder filled, every value passed as JSON (pure)."""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.reviewer.placement.corner import corner_css
from omnia.plugins.reviewing.voice_answer.panel.view import CSS, LABELS, VoiceView


class TestVoiceView:
    def test_every_snippet_has_its_placeholders_filled(self):
        snippets = [
            VoiceView.button_js(True),
            VoiceView.state_js("recording", "Recording…", "stop"),
            VoiceView.fill_js("x", True),
            VoiceView.render_js({"transcript": "x"}),
            VoiceView.watch_js(),
            VoiceView.remove_js(),
            VoiceView.heard_js("x"),
        ]
        for js in snippets:
            # A placeholder is ``__NAME__``; the scripts' own ``window.__omnia…`` are not.
            assert re.search(r"__[A-Z]+__", js) is None
            assert js.startswith("(function")

    def test_a_transcript_reaches_the_page_as_json_not_markup(self):
        said = 'He said "<b>hi</b>" \\ then left'
        fill = VoiceView.fill_js(said, False)
        assert json.dumps(said) in fill
        render = VoiceView.render_js({"transcript": said})
        assert json.dumps({"transcript": said, "labels": LABELS}) in render
        assert "innerHTML" not in render

    def test_the_button_can_be_hidden(self):
        assert VoiceView.button_js(False).rstrip().endswith('})(false, "bottom_left");')

    def test_the_button_goes_in_the_corner_it_is_given(self):
        assert (
            VoiceView.button_js(True, "top_right")
            .rstrip()
            .endswith('})(true, "top_right");')
        )

    def test_the_render_publishes_the_template_contract(self):
        js = VoiceView.render_js({})
        assert "window.omniaVoice = payload" in js
        assert 'new CustomEvent("omnia:voice"' in js
        assert "cancelable: true" in js

    def test_a_corner_is_placed_by_the_shared_corner_rules(self):
        assert CSS.startswith(corner_css("#omnia-voice-btn", "omnia-voice-at--"))
        # voice.css restates no offset of its own.
        assert "left: 12px" not in CSS and "bottom: 12px" not in CSS

    def test_every_pending_tier_has_a_label(self):
        assert {"pending_meaning", "pending_feedback"} <= set(LABELS)

    def test_an_empty_answer_has_its_words(self):
        assert LABELS["no_answer"] == "No answer"


#: What the answer panel needs beyond the fake DOM: the template contract's event.
_EVENTS = """
function CustomEvent(type, init) { this.type = type; this.detail = init.detail; }
document.dispatchEvent = function () { return true; };
"""


class TestTheCardWatch:
    """Esc and answering the card another way reach Python (hands-free takes only act)."""

    def test_esc_cancels(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            "fire(document.body, 'keydown', {key: 'Escape'}); out.push(calls);",
        )

        assert sent == ["omnia:voice_answer:cancel"]

    def test_a_press_on_a_control_of_the_card_takes_over(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            "var option = make(document.body, 'button', {class: 'omw-ov__option'});"
            "var words = make(option, 'span', {}, 'two');"
            "fire(words, 'pointerdown'); out.push(calls);",
        )

        assert sent == ["omnia:voice_answer:interact"]

    def test_a_press_on_the_microphone_button_is_the_buttons_own(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            "var mic = make(document.body, 'button', {id: 'omnia-voice-btn'});"
            "var icon = make(mic, 'span', {}, '🎤');"
            "fire(icon, 'pointerdown'); out.push(calls);",
        )

        assert sent == []

    def test_a_press_and_a_key_in_a_side_panel_are_the_panels_own(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            VoiceView.retry_js(True),
            "var panel = make(document.body, 'aside', {class: 'omnia-drawer'});"
            "var chip = make(panel, 'button', {}, 'Compare');"
            "var box = make(panel, 'textarea', {});"
            "fire(chip, 'pointerdown'); fire(box, 'keydown', {key: 'a'});"
            "fire(box, 'keydown', {key: 'Escape'}); out.push(calls);",
        )

        assert sent == []

    def test_a_press_on_the_text_of_the_card_is_nothing(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            "var text = make(document.body, 'div', {}, 'Why train staff?');"
            "fire(text, 'pointerdown'); out.push(calls);",
        )

        assert sent == []

    def test_typing_into_a_box_is_said_once(self, run_in_page):
        (sent,) = run_in_page(
            VoiceView.watch_js(),
            "var box = make(document.body, 'input', {id: 'typeans'});"
            "fire(box, 'keydown', {key: 'p'}); fire(box, 'keydown', {key: 'a'});"
            "out.push(calls);",
        )

        assert sent == ["omnia:voice_answer:interact"]

    def test_while_it_waits_to_listen_again_any_key_or_click_takes_over(
        self, run_in_page
    ):
        armed, disarmed = run_in_page(
            VoiceView.watch_js(),
            VoiceView.retry_js(True),
            "var text = make(document.body, 'div', {}, 'Why train staff?');"
            "fire(document.body, 'keydown', {key: 'j'}); fire(text, 'pointerdown');"
            "var mic = make(document.body, 'button', {id: 'omnia-voice-btn'});"
            "fire(mic, 'pointerdown'); out.push(calls.splice(0));",
            VoiceView.retry_js(False),
            "fire(document.body, 'keydown', {key: 'j'}); fire(text, 'pointerdown');"
            "out.push(calls);",
        )

        assert armed == ["omnia:voice_answer:interact"] * 2
        assert disarmed == []

    def test_it_is_installed_once_and_removed_with_the_rest(self, run_in_page):
        twice, removed = run_in_page(
            VoiceView.watch_js(),
            VoiceView.watch_js(),
            "fire(document.body, 'keydown', {key: 'Escape'}); out.push(calls.splice(0));",
            VoiceView.remove_js(),
            "fire(document.body, 'keydown', {key: 'Escape'}); out.push(calls);",
        )

        assert twice == ["omnia:voice_answer:cancel"]
        assert removed == []


class TestTheEmptyAnswer:
    def test_the_panel_says_no_answer_where_the_words_would_be(self, run_in_page):
        (heard,) = run_in_page(
            _EVENTS,
            VoiceView.render_js({"transcript": "", "coverage": None}),
            "out.push(document.querySelector('.omnia-voice-heard').textContent);",
        )

        assert heard == "No answer"

    def test_words_are_quoted_as_before(self, run_in_page):
        (heard,) = run_in_page(
            _EVENTS,
            VoiceView.render_js({"transcript": "it pays off", "coverage": None}),
            "out.push(document.querySelector('.omnia-voice-heard').textContent);",
        )

        assert heard == "“it pays off”"


class TestARepairedAnswer:
    def test_the_answer_is_shown_and_what_was_heard_is_a_small_note(self, run_in_page):
        (shown,) = run_in_page(
            _EVENTS,
            VoiceView.render_js(
                {
                    "transcript": "handstand",
                    "heard": "Headstand Handstand",
                    "coverage": None,
                }
            ),
            "out.push([document.querySelector('.omnia-voice-heard').textContent,"
            " document.querySelector('.omnia-voice-note').textContent]);",
        )

        assert shown == ["“handstand”", "heard: Headstand Handstand"]


class TestTheMatchingNote:
    def test_a_self_corrected_answer_says_so_under_the_score(self, run_in_page):
        coverage = {
            "summary": "1/1 key phrases (100%)",
            "phrases": [],
            "attempt": {
                "verdict": "self_corrected",
                "note": "Self-corrected (2 tries)",
            },
        }
        (notes,) = run_in_page(
            _EVENTS,
            VoiceView.render_js(
                {"transcript": "robust resilient", "coverage": coverage}
            ),
            "out.push([].map.call(document.querySelectorAll('.omnia-voice-note'),"
            " function (n) { return n.textContent; }));",
        )

        assert notes == ["Self-corrected (2 tries)"]

    def test_a_fluent_answer_adds_no_line(self, run_in_page):
        coverage = {"summary": "1/1", "phrases": [], "attempt": {"note": ""}}
        (count,) = run_in_page(
            _EVENTS,
            VoiceView.render_js({"transcript": "resilient", "coverage": coverage}),
            "out.push(document.querySelectorAll('.omnia-voice-note').length);",
        )

        assert count == 0


#: Anki's reviewer queue, held: ``flush()`` runs what was queued, as Anki does once the card's
#: images and stylesheets have loaded and ``#qa`` has been swapped. A rejected action would stop
#: every later one, as a rejected promise stops Anki's chain.
_QUEUE = """
var queued = [];
var broken = false;
function _queueAction(action) { queued.push(action); }
function flush() {
  var pending = queued; queued = [];
  pending.forEach(function (action) {
    if (broken) { return; }
    try { action(); } catch (e) { broken = true; }
  });
}
"""


class TestDrawnAfterAnkisRender:
    """Anki swaps ``#qa`` in a queued action, after the back's images load: the snippets join it."""

    def test_the_panel_waits_for_the_queue_and_lands_in_the_new_card(self, run_in_page):
        (state,) = run_in_page(
            _EVENTS,
            _QUEUE,
            "make(document.body, 'div', {id: 'qa'});",
            VoiceView.render_js({"transcript": "it pays off", "coverage": None}),
            "var before = !!document.getElementById('omnia-voice-panel');",
            "flush();",
            "out.push({before: before,"
            " after: !!document.getElementById('omnia-voice-panel'), broken: broken});",
        )
        assert state == {"before": False, "after": True, "broken": False}

    def test_a_throwing_snippet_never_breaks_anki_s_queue(self, run_in_page):
        (state,) = run_in_page(
            _QUEUE,
            # No CustomEvent on this page: the panel's script throws inside the queue.
            "make(document.body, 'div', {id: 'qa'});",
            VoiceView.render_js({"transcript": "x"}),
            "var next = false; _queueAction(function () { next = true; });",
            "flush();",
            "out.push({broken: broken, next: next});",
        )
        assert state == {"broken": False, "next": True}

    def test_outside_a_reviewer_page_it_runs_at_once(self, run_in_page):
        (drawn,) = run_in_page(
            _EVENTS,
            VoiceView.render_js({"transcript": "x"}),
            "out.push(!!document.getElementById('omnia-voice-panel'));",
        )
        assert drawn is True


class TestTheHeardLine:
    """A card its own page answered by voice: one line on the back, where the back starts."""

    def test_it_goes_after_ankis_answer_rule(self, run_in_page):
        (state,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {}, 'front'); make(qa, 'hr', {id: 'answer'});",
            "make(qa, 'div', {}, 'a long back');",
            VoiceView.heard_js("the second one"),
            VoiceView.heard_js("number two"),
            "out.push({order: qa.children.map(function (n) { return n.id || n.tagName; }),"
            " text: document.getElementById('omnia-voice-heard').textContent});",
        )
        assert state["order"] == ["DIV", "answer", "omnia-voice-heard", "DIV"]
        assert state["text"] == "Heard:“number two”"

    def test_without_a_rule_it_opens_the_card(self, run_in_page):
        (first,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {}, 'card');",
            VoiceView.heard_js("B"),
            "out.push(qa.children[0].id);",
        )
        assert first == "omnia-voice-heard"


class TestThePanelKeepsItsPlace:
    def test_a_redraw_stays_where_it_was_and_keeps_the_check_under_it(
        self, run_in_page
    ):
        (order,) = run_in_page(
            _EVENTS,
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {}, 'back');",
            VoiceView.render_js({"transcript": "it pays off", "pending": ["meaning"]}),
            "make(qa, 'div', {id: 'omnia-pron'});",
            "make(qa, 'div', {}, 'template footer');",
            VoiceView.render_js({"transcript": "it pays off", "pending": []}),
            "out.push(qa.children.map(function (n) { return n.id || n.textContent; }));",
        )
        assert order == ["back", "omnia-voice-panel", "omnia-pron", "template footer"]


#: A spoken answer with every line the full panel draws: a missed key phrase, the meaning line,
#: the acoustic check's note and the AI feedback.
_ANSWERED = {
    "transcript": "it pays off",
    "verdict": "incorrect",
    "coverage": {
        "summary": "1/2 key phrases (50%)",
        "phrases": [
            {"phrase": "pay off", "covered": True, "how": "words"},
            {"phrase": "in the long run", "covered": False, "how": "words"},
        ],
        "similarity": 0.81,
        "feedback": {"covered": ["cost"], "missed": ["time"], "suggestion": "Add one."},
    },
    "notes": ["accepted by acoustic check"],
    "pending": [],
}
#: What a page test reads of the panel: whether it is there, its words, its "More" toggle and
#: whether the full panel under it is folded.
_READ = (
    "var panel = document.getElementById('omnia-voice-panel');"
    "var more = document.querySelector('.omnia-voice-more');"
    "var details = document.querySelector('.omnia-voice-details');"
    "out.push(panel ? {text: panel.textContent, more: more ? more.textContent : null,"
    " folded: details ? details.hasAttribute('hidden') : null,"
    " lines: document.querySelectorAll('.omnia-voice-line').length} : null);"
)


class TestTheAnswerPanelModes:
    """The card's "Answer panel": Full (every line), Compact (what was heard and the verdict;
    "More" opens the rest when AI feedback is on) and Off (nothing drawn)."""

    def test_full_draws_every_line(self, run_in_page):
        (panel,) = run_in_page(_EVENTS, VoiceView.render_js(_ANSWERED, "full"), _READ)

        for line in (
            "You said:",
            "“it pays off”",
            "1/2 key phrases (50%)",
            "in the long run",
            "Meaning close to the model answer: 81%",
            "accepted by acoustic check",
            "AI feedback:",
            "→ Add one.",
        ):
            assert line in panel["text"]
        assert (panel["more"], panel["lines"]) == (None, 0)
        assert "Not quite" not in panel["text"]

    def test_full_is_the_default_and_an_unknown_mode_reads_as_full(self, run_in_page):
        default, unknown = run_in_page(
            _EVENTS,
            VoiceView.render_js(_ANSWERED),
            _READ,
            VoiceView.render_js(_ANSWERED, "tiny"),
            _READ,
        )

        assert default == unknown
        assert "AI feedback:" in default["text"]

    @pytest.mark.parametrize(
        ("verdict", "mark"),
        [("correct", "✓ Correct"), ("incorrect", "✗ Not quite")],
    )
    def test_compact_shows_what_was_heard_and_the_verdict_only(
        self, run_in_page, verdict, mark
    ):
        payload = {**_ANSWERED, "verdict": verdict}
        payload["coverage"] = {**_ANSWERED["coverage"], "feedback": None}
        (panel,) = run_in_page(_EVENTS, VoiceView.render_js(payload, "compact"), _READ)

        assert panel == {
            "text": "You said:“it pays off”" + mark,
            "more": None,
            "folded": None,
            "lines": 1,
        }

    def test_compact_says_no_answer_once(self, run_in_page):
        payload = {"transcript": "", "verdict": "no_answer", "coverage": None}
        (panel,) = run_in_page(_EVENTS, VoiceView.render_js(payload, "compact"), _READ)

        assert panel["text"] == "You said:No answer"

    def test_compact_folds_the_ai_feedback_behind_more(self, run_in_page):
        folded, opened, closed = run_in_page(
            _EVENTS,
            VoiceView.render_js(_ANSWERED, "compact"),
            _READ,
            "fire(document.querySelector('.omnia-voice-more'), 'click');",
            _READ,
            "fire(document.querySelector('.omnia-voice-more'), 'click');",
            _READ,
        )

        assert (folded["more"], folded["folded"]) == ("More", True)
        # The full panel is under the line, folded until More is pressed.
        assert "AI feedback:" in folded["text"]
        assert (opened["more"], opened["folded"]) == ("Less", False)
        assert (closed["more"], closed["folded"]) == ("More", True)

    def test_more_shows_while_the_ai_feedback_is_still_asked(self, run_in_page):
        payload = {**_ANSWERED, "pending": ["feedback"]}
        payload["coverage"] = {**_ANSWERED["coverage"], "feedback": None}
        (panel,) = run_in_page(_EVENTS, VoiceView.render_js(payload, "compact"), _READ)

        assert panel["more"] == "More"
        assert "Asking the AI for feedback…" in panel["text"]

    def test_an_opened_panel_stays_open_when_the_feedback_arrives(self, run_in_page):
        asked = {**_ANSWERED, "pending": ["feedback"]}
        asked["coverage"] = {**_ANSWERED["coverage"], "feedback": None}
        (panel,) = run_in_page(
            _EVENTS,
            "make(document.body, 'div', {id: 'qa'});",
            VoiceView.render_js(asked, "compact"),
            "fire(document.querySelector('.omnia-voice-more'), 'click');",
            VoiceView.render_js(_ANSWERED, "compact"),
            _READ,
        )

        assert (panel["more"], panel["folded"]) == ("Less", False)
        assert "→ Add one." in panel["text"]

    def test_pressing_more_is_never_a_takeover(self, run_in_page):
        (sent,) = run_in_page(
            _EVENTS,
            VoiceView.watch_js(),
            VoiceView.render_js(_ANSWERED, "compact"),
            "fire(document.querySelector('.omnia-voice-more'), 'pointerdown');"
            "out.push(calls);",
        )

        assert sent == []

    def test_off_draws_nothing_and_still_publishes_the_answer(self, run_in_page):
        drawn, published = run_in_page(
            _EVENTS,
            "make(document.body, 'div', {id: 'qa'});",
            VoiceView.render_js(_ANSWERED, "full"),
            VoiceView.render_js(_ANSWERED, "off"),
            _READ,
            "out.push(window.omniaVoice.transcript);",
        )

        assert drawn is None
        assert published == "it pays off"


class TestTheCompactWords:
    def test_each_verdict_has_its_mark_in_both_languages(self):
        assert (LABELS["verdict_correct"], LABELS["verdict_incorrect"]) == (
            "✓ Correct",
            "✗ Not quite",
        )
        assert LABELS["verdict_correct"].vi == "✓ Đúng"
        assert (LABELS["more"].vi, LABELS["less"].vi) == ("Xem thêm", "Thu gọn")

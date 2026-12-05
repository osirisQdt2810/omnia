"""The reviewer snippets: every placeholder filled, every value passed as JSON (pure)."""

from __future__ import annotations

import json
import re

from omnia.core.reviewer.placement.corner import corner_css
from omnia.plugins.reviewing.voice_answer.ui.view import CSS, LABELS, VoiceView


class TestVoiceView:
    def test_every_snippet_has_its_placeholders_filled(self):
        snippets = [
            VoiceView.button_js(True),
            VoiceView.state_js("recording", "Recording…", "stop"),
            VoiceView.fill_js("x", True),
            VoiceView.render_js({"transcript": "x"}),
            VoiceView.watch_js(),
            VoiceView.remove_js(),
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

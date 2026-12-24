"""The Assistant's page script, run in node: the composer, the stream, the chips, the reader."""

from __future__ import annotations

import json

from omnia.gui.shell.assistant import AssistantDocument
from omnia.gui.shell.kit.assets import with_i18n
from tests.gui.model_menu_page import MENU_STEPS

_DOM = """
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) { this.children = []; this._text = String(v); },
  get: function () { return this._text; },
});
Node.prototype.focus = function () { document.activeElement = this; };
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
window.setTimeout = function () { return 1; };
window.clearTimeout = function () {};
const body = document.body;
const root = make(body, "div", {id: "as-root"});
const main = make(root, "section", {id: "as-main"});
make(main, "h1", {id: "as-title"});
const convName = make(main, "p", {id: "as-conv-name", "data-new": "true"});
const guideButton = make(main, "button", {id: "as-guide"});
const asksOpen = make(main, "button", {id: "as-asks-open", "aria-expanded": "false"});
const asksBox = make(main, "div", {id: "as-asks"});
asksBox.hidden = true;
["as-asks-back", "as-asks-key", "as-asks-add"].forEach(function (id) {
  make(asksBox, "button", {id: id});
});
make(asksBox, "span", {id: "as-asks-state"});
make(asksBox, "input", {id: "as-asks-button"});
make(asksBox, "ul", {id: "as-asks-list"});
make(asksBox, "p", {id: "as-asks-empty"});
const bookmarkButton = make(main, "button", {id: "as-bookmark", "aria-pressed": "false"});
bookmarkButton.disabled = true;
const convButton = make(main, "button", {id: "as-convs", "aria-expanded": "false"});
const historyBox = make(main, "div", {id: "as-history"});
historyBox.hidden = true;
const historyQuery = make(historyBox, "input", {id: "as-history-q"});
historyQuery.value = "";
const convList = make(historyBox, "ul", {id: "as-conv-list"});
const bmGroup = make(historyBox, "div", {id: "as-bm"});
bmGroup.hidden = true;
const bmToggle = make(bmGroup, "button", {id: "as-bm-toggle", "aria-expanded": "false"});
const bmCount = make(bmToggle, "span", {id: "as-bm-count"});
const bmList = make(bmGroup, "ul", {id: "as-bm-list"});
bmList.hidden = true;
const newButton = make(main, "button", {id: "as-new"});
const thread = make(main, "div", {id: "as-thread"});
const intro = make(thread, "div", {id: "as-intro"});
const suggestions = make(intro, "div", {id: "as-suggestions"});
const statusLine = make(main, "p", {id: "as-status"});
const modelBox = make(main, "div", {id: "as-model-box"});
modelBox.hidden = true;
const form = make(main, "form", {id: "as-composer"});
const input = make(form, "textarea", {id: "as-input"});
input.value = "";
const share = make(form, "input", {id: "as-share"});
const cards = make(form, "input", {id: "as-cards"});
const modelsButton = make(form, "button", {id: "as-models", "aria-expanded": "false"});
const modelName = make(modelsButton, "span", {id: "as-model-name"}, "Model");
const mic = make(form, "button", {id: "as-mic", "aria-pressed": "false"});
const sendButton = make(form, "button", {id: "as-send"});
const foot = make(main, "footer", {id: "as-foot"});
const reader = make(root, "aside", {id: "as-reader"});
reader.hidden = true;
const readerBack = make(reader, "button", {id: "as-reader-back"});
readerBack.hidden = true;
make(reader, "h2", {id: "as-reader-title"});
const paneButton = make(reader, "button", {id: "as-reader-pane"});
const closeButton = make(reader, "button", {id: "as-reader-close"});
const readerNote = make(reader, "p", {id: "as-reader-note"});
const readerBody = make(reader, "div", {id: "as-reader-body"});
const SOURCE = {path: "auto-flip/README.md", title: "Auto Flip", kind: "guide", key: "auto-flip",
  fallback: false, pane: true, initialTab: 1,
  tabs: [{title: "What it does", html: "<p>A</p>"}, {title: "Watch out", html: "<p>B</p>"}]};
const replies = {
  "ask": {request: 1},
  "source": SOURCE,
  "open-guide": SOURCE,
};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  calls.push(env);
  if (cb) { cb(replies[env.op] === undefined ? null : replies[env.op]); }
};
function ops() { return calls.map(function (c) { return c.op; }); }
function turns() { return thread.querySelectorAll(".as-turn"); }
function lastAnswer() { const all = thread.querySelectorAll(".as-a"); return all[all.length - 1]; }
function chipLabels() {
  return lastAnswer().querySelectorAll(".as-chip-label").map(function (c) { return c.textContent; });
}
const CITATION = {marker: "S1", number: "1", label: "Auto Flip › Watch out", facts: false,
  ref: {kind: "guide", key: "auto-flip", path: "auto-flip/README.md", section: 1}, language: "en"};
const ANSWER = {kind: "answer", html: "<p>Pause it.</p>", message: "", notes: [],
  citations: [CITATION], suggestions: [], links: [], links_label: "In Anki's manual:",
  footer: "openai · gpt", setup: false};
"""


def _state(**overrides) -> dict:
    state = {
        "conversation": "c0ffee00",
        "thread": [],
        "pending": None,
        "share": True,
        "cards": True,
        "suggestions": ["What does Auto Flip do?", "How do I copy my decks?"],
        "footer": "",
    }
    state.update(overrides)
    return state


def _run(run_in_page, *steps: str, state=None, prelude: str = "") -> list:
    script = with_i18n(AssistantDocument.script(state or _state()))
    return run_in_page(_DOM, prelude, script, *steps)


def _ask(text: str = "How do I pause Auto Flip?") -> str:
    return (
        f"input.value = {json.dumps(text)}; fire(input, 'keydown', {{key: 'Enter'}});"
    )


class TestTheComposer:
    def test_enter_sends_the_question(self, run_in_page):
        sent, box = _run(run_in_page, _ask(), "out.push(calls); out.push(input.value);")

        assert sent == [
            {
                "plugin": "assistant",
                "op": "ask",
                "data": {"text": "How do I pause Auto Flip?"},
            }
        ]
        assert box == ""

    def test_shift_enter_is_a_new_line_not_a_send(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            "input.value = 'q'; fire(input, 'keydown', {key: 'Enter', shiftKey: true});"
            "out.push(ops());",
        )

        assert sent == []

    def test_an_empty_box_sends_nothing(self, run_in_page):
        (sent,) = _run(run_in_page, _ask("   "), "out.push(ops());")

        assert sent == []

    def test_while_an_answer_comes_the_box_is_closed_and_esc_stops(self, run_in_page):
        disabled, label, sent = _run(
            run_in_page,
            _ask(),
            "out.push(input.disabled); out.push(sendButton.textContent);"
            "fire(body, 'keydown', {key: 'Escape'}); out.push(ops());",
        )

        assert disabled is True and label == "Stop"
        assert sent == ["ask", "stop"]

    def test_the_words_follow_the_language(self, run_in_page):
        (label,) = _run(
            run_in_page,
            _ask(),
            "out.push(sendButton.textContent);",
            prelude="",
        )
        (vi,) = run_in_page(
            _DOM,
            with_i18n(AssistantDocument.script(_state())).replace(
                'window.__OMNIA_LANG = "en"', 'window.__OMNIA_LANG = "vi"'
            ),
            _ask(),
            "out.push(sendButton.textContent);",
        )

        assert (label, vi) == ("Stop", "Dừng")


class TestAQuestionNotTaken:
    def test_no_reply_at_all_opens_the_box_again_with_the_question(self, run_in_page):
        disabled, box, turns_left, status = _run(
            run_in_page,
            "replies['ask'] = null;" + _ask(),
            "out.push(input.disabled); out.push(input.value); out.push(turns().length);"
            "out.push(statusLine.textContent);",
        )

        assert disabled is False and box == "How do I pause Auto Flip?"
        assert turns_left == 0 and status.startswith("The question could not be asked")

    def test_an_error_reply_says_why(self, run_in_page):
        (status,) = _run(
            run_in_page,
            "replies['ask'] = {error: 'Wait for the answer, or press Stop.'};" + _ask(),
            "out.push(statusLine.textContent);",
        )

        assert status == "Wait for the answer, or press Stop."


class TestTheThinkingDots:
    """Until the model writes or looks something up, the answer box shows dots, never nothing."""

    def test_a_new_question_shows_the_dots(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            _ask(),
            "const d = lastAnswer().querySelector('.as-typing');"
            "out.push([!!d, d && !d.hidden, d && d.querySelectorAll('.as-typing-dot').length]);",
        )

        assert shown == [True, True, 3]

    def test_the_first_chunk_hides_them(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'Pause it'});"
            "out.push(lastAnswer().querySelector('.as-typing').hidden);",
        )

        assert hidden is True

    def test_a_step_with_a_label_replaces_them(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.step({request: 1, label: 'Searching the guides…',"
            " citations: []});"
            "out.push(lastAnswer().querySelector('.as-typing').hidden);",
        )

        assert hidden is True

    def test_the_final_answer_has_none(self, run_in_page):
        (count,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER, footer: ''});"
            "out.push(lastAnswer().querySelectorAll('.as-typing').length);",
        )

        assert count == 0


class TestTheStream:
    def test_chunks_append_and_chips_appear_as_markers_arrive(self, run_in_page):
        streamed, before, after = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.begin({request: 1, citations: [CITATION], provider: 'openai'});"
            "window.omniaAssistant.chunk({request: 1, text: 'Pause it '});"
            "out.push(lastAnswer().querySelector('.as-a-body').textContent);"
            "out.push(lastAnswer().querySelectorAll('.as-chip').length);"
            "window.omniaAssistant.chunk({request: 1, text: 'with Ctrl+J. [S1]'});"
            "out.push(chipLabels());",
        )

        assert streamed == "Pause it "
        assert before == 0
        assert after == ["Auto Flip › Watch out"]

    def test_the_final_replaces_what_streamed(self, run_in_page):
        body, kind, disabled, footer = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'draft that will go'});"
            "window.omniaAssistant.final({request: 1, reply: ANSWER, footer: 'openai · gpt'});"
            "out.push(lastAnswer().querySelector('.as-a-body').innerHTML);"
            "out.push(lastAnswer().getAttribute('data-kind'));"
            "out.push(input.disabled); out.push(foot.textContent);",
        )

        assert body == "<p>Pause it.</p>" and kind == "answer"
        assert disabled is False and footer == "openai · gpt"

    def test_stop_keeps_what_streamed_and_says_stopped(self, run_in_page):
        kept, message = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'Press Ctrl+J'});"
            "window.omniaAssistant.final({request: 1, reply: Object.assign({}, ANSWER,"
            " {kind: 'cancelled', html: '', citations: [], message: 'Stopped.'})});"
            "out.push(lastAnswer().querySelector('.as-streaming').textContent);"
            "out.push(lastAnswer().querySelector('.as-a-msg').textContent);",
        )

        assert kept == "Press Ctrl+J" and message == "Stopped."

    def test_the_draft_is_marked_as_one_until_the_audited_answer_replaces_it(
        self, run_in_page
    ):
        draft, label, status, after = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'draft that will go'});"
            "out.push(lastAnswer().querySelector('.as-a-body').className);"
            "out.push(lastAnswer().querySelector('.as-draft-label').hidden);"
            "out.push(statusLine.textContent);"
            "window.omniaAssistant.final({request: 1, reply: ANSWER});"
            "out.push(lastAnswer().querySelectorAll('.as-draft, .as-draft-label').length);",
        )

        assert "as-draft" in draft.split() and label is False
        assert status == "Writing a draft… Esc stops."
        assert after == 0

    def test_a_draft_the_audit_removed_is_gone_and_said_so(self, run_in_page):
        body, message = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'an ungrounded draft'});"
            "window.omniaAssistant.final({request: 1, reply: Object.assign({}, ANSWER,"
            " {kind: 'unmatched', html: '', citations: [],"
            " message: 'The answer could not be matched to its sources.'})});"
            "out.push(lastAnswer().textContent.indexOf('ungrounded'));"
            "out.push(lastAnswer().querySelector('.as-a-msg').textContent);",
        )

        assert body == -1
        assert message == "The answer could not be matched to its sources."

    def test_a_stopped_draft_stays_marked_unchecked(self, run_in_page):
        cls, label = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'Press Ctrl+J'});"
            "window.omniaAssistant.final({request: 1, reply: Object.assign({}, ANSWER,"
            " {kind: 'cancelled', html: '', citations: [], message: 'Stopped.'})});"
            "out.push(lastAnswer().querySelector('.as-streaming').className);"
            "out.push(lastAnswer().querySelector('.as-draft-label').textContent);",
        )

        assert "as-draft" in cls.split()
        assert label == "Draft, not checked against its sources: it was stopped first."

    def test_a_stale_reply_is_ignored(self, run_in_page):
        (body,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'mine'});"
            "window.omniaAssistant.chunk({request: 7, text: 'someone else'});"
            "window.omniaAssistant.final({request: 7, reply: ANSWER});"
            "out.push(lastAnswer().querySelector('.as-a-body').textContent);",
        )

        assert body == "mine"


class TestTheAgentsSteps:
    """While the agent looks things up (ADR-070), a dimmed step line holds the draft's place."""

    def test_a_step_replaces_the_draft_with_its_line(self, run_in_page):
        body, step, hidden, status = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'Let me look that up'});"
            "window.omniaAssistant.step({request: 1, label: 'Searching your notes for "
            "resilient…', tool: 'search_notes', citations: [CITATION]});"
            "out.push(lastAnswer().querySelector('.as-a-body').textContent);"
            "out.push(lastAnswer().querySelector('.as-step').textContent);"
            "out.push(lastAnswer().querySelector('.as-step').hidden);"
            "out.push(statusLine.textContent);",
        )

        assert body == ""
        assert step == "Searching your notes for resilient…" and hidden is False
        assert status == "Looking things up… Esc stops."

    def test_the_answer_s_draft_hides_the_step_line(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.step({request: 1, label: 'Listing your decks…'});"
            "window.omniaAssistant.chunk({request: 1, text: 'You have 3 decks. [S2]'});"
            "out.push(lastAnswer().querySelector('.as-step').hidden);",
        )

        assert hidden is True

    def test_the_audited_answer_replaces_the_step_line(self, run_in_page):
        (left,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.step({request: 1, label: 'Listing your decks…'});"
            "window.omniaAssistant.final({request: 1, reply: ANSWER});"
            "out.push(lastAnswer().querySelectorAll('.as-step').length);",
        )

        assert left == 0

    def test_a_step_of_another_request_is_ignored(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.chunk({request: 1, text: 'mine'});"
            "window.omniaAssistant.step({request: 7, label: 'Listing your decks…'});"
            "out.push(lastAnswer().querySelector('.as-step').hidden);",
        )

        assert hidden is True

    def test_a_page_drawn_mid_step_shows_the_step(self, run_in_page):
        pending = {
            "request": 4,
            "question": "How is resilient doing?",
            "streamed": "",
            "citations": [],
            "step": "Reading note 601…",
        }

        (step,) = _run(
            run_in_page,
            "out.push(lastAnswer().querySelector('.as-step').textContent);",
            state=_state(pending=pending),
        )

        assert step == "Reading note 601…"


class TestSources:
    def test_a_chip_opens_its_section_in_the_reader_on_its_tab(self, run_in_page):
        sent, hidden, shown = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER});"
            "calls.length = 0; fire(lastAnswer().querySelector('.as-chip'), 'click');"
            "out.push(calls[0]); out.push(reader.hidden);"
            "out.push(readerBody.querySelectorAll('.omnia-guide-panel').map("
            "function (p) { return !p.hidden; }));",
        )

        assert sent == {
            "plugin": "assistant",
            "op": "source",
            "data": {"ref": CITATION_REF, "language": "en"},
        }
        assert hidden is False and shown == [False, True]

    def test_open_in_its_pane_names_the_guide(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            "fire(guideButton, 'click'); calls.length = 0; fire(paneButton, 'click');"
            "out.push(calls[0]);",
        )

        assert sent["op"] == "open-in-pane"
        assert sent["data"] == {"kind": "guide", "key": "auto-flip"}

    def test_a_link_in_an_answer_asks_python(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            _ask(),
            "const reply = Object.assign({}, ANSWER, {links: [{title: 'FSRS', url: "
            "'https://docs.ankiweb.net/deck-options.html#fsrs'}]});"
            "window.omniaAssistant.final({request: 1, reply: reply}); calls.length = 0;"
            "fire(lastAnswer().querySelector('.as-manual'), 'click'); out.push(calls[0]);",
        )

        assert sent["op"] == "manual-link"
        assert sent["data"] == {
            "href": "https://docs.ankiweb.net/deck-options.html#fsrs"
        }


class TestTheReadersWayBack:
    """A link in the reader opens its page there; the way back returns to the page it was on."""

    _TERMS = (
        "const TERMS = {path: 'glossary/README.md', title: 'Terms', kind: 'guide',"
        " key: 'glossary', fallback: false, pane: true, initialTab: 1, anchor: 'grade',"
        " tabs: [{title: 'Anki', html: '<p>N</p>'}, {title: 'Omnia', html: '<p>G</p>'}]};"
        "const MORE = {path: 'glossary/README.md', title: 'Terms', kind: 'guide',"
        " key: 'glossary', fallback: false, pane: true, initialTab: 0,"
        " tabs: [{title: 'Anki', html: '<p>N</p>'}, {title: 'Omnia', html: '<p>G</p>'}]};"
        "replies['source-link'] = TERMS;"
        "function title() { return document.getElementById('as-reader-title').textContent; }"
        "function onScreen() { return readerBody.querySelectorAll('.omnia-guide-panel')"
        ".map(function (p) { return !p.hidden; }); }"
        "function follow(tab) { const link = make("
        "readerBody.querySelectorAll('.omnia-guide-panel')[tab], 'a',"
        " {class: 'omnia-guide-link', 'data-href': '../glossary/README.md#grade'});"
        " fire(link, 'click'); }"
    )

    def test_a_link_titles_the_reader_with_its_page_and_back_returns(self, run_in_page):
        linked, back_label, back_shown, title, tab, scroll, back_hidden = _run(
            run_in_page,
            self._TERMS,
            "fire(guideButton, 'click'); readerBody.scrollTop = 140; follow(1);"
            "out.push(title()); out.push(readerBack.textContent);"
            "out.push(!readerBack.hidden);"
            "fire(readerBack, 'click');"
            "out.push(title()); out.push(onScreen()); out.push(readerBody.scrollTop);"
            "out.push(readerBack.hidden);",
        )

        assert (linked, back_label, back_shown) == ("Terms", "← Auto Flip", True)
        assert (title, tab, scroll) == ("Auto Flip", [False, True], 140)
        assert back_hidden is True

    def test_two_links_go_back_one_page_at_a_time(self, run_in_page):
        labels, titles, tabs = _run(
            run_in_page,
            self._TERMS,
            "fire(guideButton, 'click'); follow(1);"
            "replies['source-link'] = MORE;"
            "fire(readerBody.querySelectorAll('.omnia-guide-tab')[0], 'click');"
            "readerBody.scrollTop = 60; follow(0);"
            "const labels = [readerBack.textContent]; const titles = [title()];"
            "const tabs = [];"
            "fire(readerBack, 'click'); labels.push(readerBack.textContent);"
            "titles.push(title()); tabs.push(onScreen()); tabs.push(readerBody.scrollTop);"
            "fire(readerBack, 'click'); titles.push(title()); tabs.push(onScreen());"
            "out.push(labels); out.push(titles); out.push(tabs);",
        )

        assert labels == ["← Terms", "← Auto Flip"]
        assert titles == ["Terms", "Terms", "Auto Flip"]
        assert tabs == [[True, False], 60, [False, True]]

    def test_a_fresh_source_starts_without_a_way_back(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            self._TERMS,
            "fire(guideButton, 'click'); follow(1); fire(guideButton, 'click');"
            "out.push(readerBack.hidden);",
        )

        assert hidden is True


class TestTheReaderSurvivesALanguageSwitch:
    """The settings window hands the page drawn anew where the reader was (``omniaPlace``)."""

    #: The pages as Python answers them in the other language, by path; anything else: {}.
    _ANEW = (
        "const ANEW = {"
        " 'auto-flip/README.md': {path: 'auto-flip/README.md', title: 'Lật tự động',"
        "  kind: 'guide', key: 'auto-flip', fallback: false, pane: true, initialTab: 0,"
        "  tabs: [{title: 'Tác dụng', html: '<p>A</p>'}, {title: 'Lưu ý', html: '<p>B</p>'}]},"
        " 'glossary/README.md': {path: 'glossary/README.md', title: 'Thuật ngữ',"
        "  kind: 'guide', key: 'glossary', fallback: false, pane: true, initialTab: 0,"
        "  tabs: [{title: 'Anki', html: '<p>N</p>'}, {title: 'Omnia', html: '<p>G</p>'}]}};"
        "pycmd = function (msg, cb) {"
        " const env = JSON.parse(msg.slice('omnia:'.length)); calls.push(env);"
        " if (cb) { cb(env.op === 'source' ? ANEW[env.data.ref.path] || {} : null); } };"
    )

    def test_the_page_its_tab_its_scroll_and_its_way_back_come_back(self, run_in_page):
        (place,) = _run(
            run_in_page,
            TestTheReadersWayBack._TERMS,
            "fire(guideButton, 'click'); readerBody.scrollTop = 140; follow(1);"
            "fire(readerBody.querySelectorAll('.omnia-guide-tab')[0], 'click');"
            "readerBody.scrollTop = 30; out.push(window.omniaPlace());",
        )
        handed = json.loads(json.dumps(place))

        asked, title, tab, scroll, label, back = _run(
            run_in_page,
            self._ANEW,
            TestTheReadersWayBack._TERMS,
            f"window.omniaRestorePlace({json.dumps(handed)});"
            "out.push(calls.map(function (c) { return [c.op, c.data.ref.path]; }));"
            "out.push(title()); out.push(onScreen()); out.push(readerBody.scrollTop);"
            "out.push(readerBack.textContent);"
            "fire(readerBack, 'click'); out.push([title(), onScreen(), readerBody.scrollTop]);",
        )

        assert place == {
            "conversation": "c0ffee00",
            "conversations": False,
            "bookmarks": False,
            "reader": [
                {
                    "ref": {
                        "kind": "guide",
                        "key": "auto-flip",
                        "path": "auto-flip/README.md",
                    },
                    "tab": 1,
                    "scroll": 140,
                },
                {
                    "ref": {
                        "kind": "guide",
                        "key": "glossary",
                        "path": "glossary/README.md",
                    },
                    "tab": 0,
                    "scroll": 30,
                },
            ],
        }
        assert asked == [
            ["source", "auto-flip/README.md"],
            ["source", "glossary/README.md"],
        ]
        assert (title, tab, scroll) == ("Thuật ngữ", [True, False], 30)
        assert label == "← Lật tự động"
        assert back == ["Lật tự động", [False, True], 140]

    def test_a_closed_reader_stays_closed(self, run_in_page):
        place, hidden, asked = _run(
            run_in_page,
            "out.push(window.omniaPlace());"
            "window.omniaRestorePlace({reader: []});"
            "out.push(reader.hidden); out.push(calls.length);",
        )

        assert place == {
            "reader": [],
            "conversation": "c0ffee00",
            "conversations": False,
            "bookmarks": False,
        }
        assert hidden is True and asked == 0

    def test_a_page_that_cannot_be_asked_for_again_is_left_out(self, run_in_page):
        hidden, title, back_hidden = _run(
            run_in_page,
            self._ANEW,
            TestTheReadersWayBack._TERMS,
            "window.omniaRestorePlace({reader: ["
            " {ref: {kind: 'collection', key: '', path: ''}, tab: 0, scroll: 0},"
            " {ref: {kind: 'guide', key: 'glossary', path: 'glossary/README.md'},"
            "  tab: 1, scroll: 0}]});"
            "out.push(reader.hidden); out.push(title()); out.push(readerBack.hidden);",
        )

        assert hidden is False and title == "Thuật ngữ" and back_hidden is True


class TestTheCollectionSource:
    _C = (
        "const C = {marker: 'C', number: 'C', label: 'Your collection', facts: false,"
        " collection: true, ref: {kind: 'collection', key: '', path: '', section: 0},"
        " language: 'en'};"
        "const PAGE = {title: 'Your collection', kind: 'collection', key: '', path: '',"
        " pane: false, fallback: false, initialTab: 0,"
        " tabs: [{title: 'What was read', html: '<pre>Deck facts</pre>'}],"
        " decks: ['Spanish Verbs']};"
        "const WITH_C = Object.assign({}, ANSWER, {html: '<p>61 due. "
        '<button class=\\"as-cite\\" data-marker=\\"C\\">C</button></p>\','
        " citations: [C], collection: PAGE});"
    )

    def test_the_c_chip_opens_the_facts_with_a_browse_button(self, run_in_page):
        hidden, title, pane, browse, sent = _run(
            run_in_page,
            self._C,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: WITH_C}); calls.length = 0;"
            "fire(lastAnswer().querySelector('.as-chip'), 'click');"
            "out.push(reader.hidden); out.push(document.getElementById('as-reader-title')"
            ".textContent); out.push(paneButton.hidden);"
            "const b = readerBody.querySelectorAll('.as-browse');"
            "out.push(b.map(function (x) { return x.textContent; }));"
            "fire(b[0], 'click'); out.push(calls);",
        )

        assert hidden is False and title == "Your collection" and pane is True
        assert browse == ["Browse Spanish Verbs"]
        assert sent == [
            {
                "plugin": "assistant",
                "op": "browse-deck",
                "data": {"deck": "Spanish Verbs"},
            }
        ]

    def test_the_c_marker_in_the_answer_opens_the_facts_too(self, run_in_page):
        hidden, sent = _run(
            run_in_page,
            self._C,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: WITH_C}); calls.length = 0;"
            "const cite = make(lastAnswer(), 'button', {'data-marker': 'C'});"
            "cite.className = 'as-cite'; fire(cite, 'click');"
            "out.push(reader.hidden); out.push(ops());",
        )

        assert hidden is False and sent == []


class TestSourcesThatAreNotGuides:
    """ADR-069: code, a card template or a note opens what the model read; a note, Browse."""

    _NOTE = (
        "const NOTE = {marker: 'S2', number: '2', label: 'Note: ephemeral (Vocab)',"
        " kind: 'note', facts: false, collection: false,"
        " ref: {kind: 'note', key: 'Vocab', path: '601', section: 0}, language: '',"
        " page: {title: 'Note: ephemeral (Vocab)', kind: 'note', key: 'Vocab', path: '601',"
        " pane: false, fallback: false, initialTab: 0,"
        " tabs: [{title: 'What was read', html: '<pre>Word: ephemeral</pre>'}],"
        " notes: ['601']}};"
        "const WITH_NOTE = Object.assign({}, ANSWER, {citations: [NOTE]});"
    )

    def test_a_note_chip_opens_what_was_read_and_offers_browse(self, run_in_page):
        hidden, title, browse, sent = _run(
            run_in_page,
            self._NOTE,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: WITH_NOTE}); calls.length = 0;"
            "fire(lastAnswer().querySelector('.as-chip'), 'click');"
            "out.push(reader.hidden); out.push(document.getElementById('as-reader-title')"
            ".textContent);"
            "const b = readerBody.querySelectorAll('.as-browse');"
            "out.push(b.map(function (x) { return x.textContent; }));"
            "fire(b[0], 'click'); out.push(calls);",
        )

        assert hidden is False and title == "Note: ephemeral (Vocab)"
        assert browse == ["Open in Browse"]
        assert sent == [
            {"plugin": "assistant", "op": "browse-note", "data": {"note": "601"}}
        ]

    def test_its_marker_in_the_answer_opens_it_without_asking_python(self, run_in_page):
        hidden, sent = _run(
            run_in_page,
            self._NOTE,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: WITH_NOTE}); calls.length = 0;"
            "const cite = make(lastAnswer(), 'button', {'data-marker': 'S2'});"
            "cite.className = 'as-cite'; fire(cite, 'click');"
            "out.push(reader.hidden); out.push(ops());",
        )

        assert hidden is False and sent == []


class TestTheOtherControls:
    def test_a_suggestion_asks_it(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            "fire(suggestions.querySelectorAll('.as-suggestion')[0], 'click');"
            "out.push(calls[0]);",
        )

        assert sent["data"] == {"text": "What does Auto Flip do?"}

    def test_the_share_switch_sends_its_choice_and_greys_read_my_cards(
        self, run_in_page
    ):
        sent, greyed = _run(
            run_in_page,
            "share.checked = false; fire(share, 'change');"
            "out.push(calls.map(function (c) { return [c.op, c.data]; }));"
            "out.push(cards.disabled);",
        )

        assert sent == [["share-setup", {"on": False}]]
        assert greyed is True

    def test_read_my_cards_is_its_own_switch_on_by_default(self, run_in_page):
        first, sent = _run(
            run_in_page,
            "out.push(cards.checked);"
            "cards.checked = false; fire(cards, 'change');"
            "out.push(calls.map(function (c) { return [c.op, c.data]; }));",
        )

        assert first is True
        assert sent == [["include-cards", {"on": False}]]

    def test_read_my_cards_starts_as_stored_and_greyed_while_not_shared(
        self, run_in_page
    ):
        checked, disabled = _run(
            run_in_page,
            "out.push(cards.checked); out.push(cards.disabled);",
            state=_state(share=False, cards=False),
        )

        assert checked is False and disabled is True

    def test_the_page_has_no_what_is_sent(self):
        page = AssistantDocument.document(_state(), dark=False)

        assert "as-sent" not in page and "What is sent" not in page

    def test_model_opens_its_model_section_and_a_choice_is_saved(self, run_in_page):
        models = {
            "heading": "Model",
            "intro": "",
            "saved": "Saved",
            "labels": {
                "inherit": "Omnia’s default",
                "model": "Model",
                "model_default": "(default)",
            },
            "needs": [
                {
                    "kind": "text",
                    "label": "Text",
                    "purpose": "",
                    "value": {"provider": "", "model": ""},
                    "sources": {
                        "providers": [
                            {
                                "id": "gemini",
                                "label": "gemini",
                                "hint": "",
                                "models": [],
                            }
                        ],
                        "inherit": {"label": "Omnia’s default"},
                    },
                }
            ],
        }
        opened, saved = _run(
            run_in_page,
            f"replies.models = {json.dumps(models)};"
            "fire(modelsButton, 'click');"
            "out.push([ops(), modelBox.hidden, modelBox.querySelectorAll('.omnia-fm').length]);"
            "calls.length = 0;" + MENU_STEPS
            # A provider with no model of its own (gemini names none here) is one pick.
            + "menuPick(modelBox, ['gemini']);"
            "out.push(calls.map(function (c) { return [c.op, c.data]; }));",
        )

        # Opening it asks the chip's name afresh too; so does each choice.
        assert opened == [["model-chip", "models"], False, 1]
        assert saved == [
            ["save-ai-choice", {"kind": "text", "provider": "gemini", "model": ""}],
            ["model-chip", {}],
        ]

    def test_the_model_chip_names_the_model_and_a_choice_renames_it(self, run_in_page):
        first, tooltip, renamed = _run(
            run_in_page,
            "out.push(modelName.textContent); out.push(modelsButton.getAttribute('title'));"
            "replies['model-chip'] = {name: 'gpt-5', title: 'Model: openai · gpt-5.'};"
            "fire(modelsButton, 'click'); out.push(modelName.textContent);",
            state=_state(
                model={"name": "qwen3", "title": "Model: omnia-infer · qwen3."}
            ),
        )

        assert (first, tooltip) == ("qwen3", "Model: omnia-infer · qwen3.")
        assert renamed == "gpt-5"

    def test_each_answer_asks_the_chip_its_name_again(self, run_in_page):
        sent, name = _run(
            run_in_page,
            "replies['model-chip'] = {name: 'gpt-5', title: 'Model: openai · gpt-5.'};",
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER, title: 'q'});"
            "out.push(ops()); out.push(modelName.textContent);",
        )

        assert sent == ["ask", "model-chip"] and name == "gpt-5"

    def test_needs_setup_offers_its_model_section_and_ai_settings(self, run_in_page):
        labels, choose, settings = _run(
            run_in_page,
            _ask(),
            "const reply = Object.assign({}, ANSWER, {kind: 'needs_setup', html: '',"
            " citations: [], setup: true, message: 'Set up a model'});"
            "window.omniaAssistant.final({request: 1, reply: reply}); calls.length = 0;"
            "const buttons = lastAnswer().querySelectorAll('.as-setup');"
            "out.push(buttons.map(function (b) { return b.textContent; }));"
            "fire(buttons[0], 'click');"
            "out.push([ops(), modelBox.hidden, modelsButton.getAttribute('aria-expanded')]);"
            "calls.length = 0; fire(buttons[1], 'click'); out.push(ops());",
        )

        assert labels == ["Choose a model", "Open AI settings"]
        # Its own model is chosen in its pane: Choose a model opens Model, read afresh.
        assert choose == [["model-chip", "models"], False, "true"]
        assert settings == ["open-ai-settings"]

    def test_the_mic_fills_the_box_with_what_was_said(self, run_in_page):
        pressed, box, status = _run(
            run_in_page,
            "fire(mic, 'click');"
            "window.omniaAssistant.mic({phase: 'listening', text: '', done: false, error: '',"
            " note: '', label: 'Listening…'});"
            "out.push(mic.getAttribute('aria-pressed'));"
            "window.omniaAssistant.mic({phase: 'idle', text: 'what does auto flip do',"
            " done: true, error: '', note: '', label: ''});"
            "out.push(input.value); out.push(statusLine.textContent);",
        )

        assert pressed == "true" and box == "what does auto flip do" and status == ""


class TestTheHeader:
    """The open conversation's title on the left; Bookmark, History and New on the right."""

    def test_an_empty_conversation_is_a_new_one_that_cannot_be_bookmarked(
        self, run_in_page
    ):
        name, new, disabled = _run(
            run_in_page,
            "out.push(convName.textContent); out.push(convName.getAttribute('data-new'));"
            "out.push(bookmarkButton.disabled);",
        )

        assert (name, new, disabled) == ("New conversation", "true", True)

    def test_a_page_drawn_on_a_saved_one_shows_its_title_and_bookmark(
        self, run_in_page
    ):
        name, pressed, disabled = _run(
            run_in_page,
            "out.push(convName.textContent);"
            "out.push(bookmarkButton.getAttribute('aria-pressed'));"
            "out.push(bookmarkButton.disabled);",
            state=_state(title="How do I pause Auto Flip?", bookmarked=True),
        )

        assert name == "How do I pause Auto Flip?"
        assert (pressed, disabled) == ("true", False)

    def test_the_first_answer_names_it_and_lets_it_be_bookmarked(self, run_in_page):
        name, disabled = _run(
            run_in_page,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER,"
            " title: 'How do I pause Auto Flip?'});"
            "out.push(convName.textContent); out.push(bookmarkButton.disabled);",
        )

        assert (name, disabled) == ("How do I pause Auto Flip?", False)

    def test_new_conversation_says_so_in_vietnamese(self, run_in_page):
        (name,) = run_in_page(
            _DOM,
            with_i18n(AssistantDocument.script(_state())).replace(
                'window.__OMNIA_LANG = "en"', 'window.__OMNIA_LANG = "vi"'
            ),
            "out.push(convName.textContent);",
        )

        assert name == "Cuộc hội thoại mới"


class TestTheBookmark:
    _MARKED = _state(title="How do I pause Auto Flip?")

    def test_pressing_it_bookmarks_the_open_one_and_again_takes_it_off(
        self, run_in_page
    ):
        sent, first, second = _run(
            run_in_page,
            "replies['bookmark'] = {conversation: 'c0ffee00', bookmarked: true};"
            "fire(bookmarkButton, 'click');"
            "const firstPress = bookmarkButton.getAttribute('aria-pressed');"
            "replies['bookmark'] = {conversation: 'c0ffee00', bookmarked: false};"
            "fire(bookmarkButton, 'click');"
            "out.push(calls.map(function (c) { return [c.op, c.data]; }));"
            "out.push(firstPress); out.push(bookmarkButton.getAttribute('aria-pressed'));",
            state=self._MARKED,
        )

        assert sent == [["bookmark", {"on": True}], ["bookmark", {"on": False}]]
        assert (first, second) == ("true", "false")

    def test_a_new_conversation_sends_nothing(self, run_in_page):
        (sent,) = _run(run_in_page, "fire(bookmarkButton, 'click'); out.push(ops());")

        assert sent == []

    def test_a_refusal_is_said_and_changes_nothing(self, run_in_page):
        pressed, status = _run(
            run_in_page,
            "replies['bookmark'] = {error: 'Ask a question first.'};"
            "fire(bookmarkButton, 'click');"
            "out.push(bookmarkButton.getAttribute('aria-pressed'));"
            "out.push(statusLine.textContent);",
            state=self._MARKED,
        )

        assert (pressed, status) == ("false", "Ask a question first.")


class TestNewConversation:
    def test_it_empties_the_thread_and_the_title_and_tells_python(self, run_in_page):
        sent, left, intro_hidden, name, disabled = _run(
            run_in_page,
            TestTheHistory.SAVED,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER, title: 'q'});"
            "fire(newButton, 'click'); out.push(ops()); out.push(turns().length);"
            "out.push(intro.hidden); out.push(convName.textContent);"
            "out.push(bookmarkButton.disabled);",
        )

        assert sent[-1] == "new-conversation" and left == 0 and intro_hidden is False
        assert (name, disabled) == ("New conversation", True)

    def test_it_closes_the_history(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            TestTheHistory.SAVED,
            "fire(convButton, 'click'); fire(newButton, 'click');"
            "out.push(historyBox.hidden);",
        )

        assert hidden is True


class TestTheHistory:
    """The popover: over the page, searchable, the bookmarked ones in their own group."""

    #: Python's answers to the conversation ops.
    SAVED = (
        "replies['conversations'] = {conversations: ["
        " {id: 'c0ffee00', title: 'How do I pause Auto Flip?', ago: 'now',"
        "  when: '2026-12-08 10:00', bookmarked: false},"
        " {id: 'beef0001', title: 'What is Overdue Guard?', ago: '4m',"
        "  when: '2026-12-08 09:56', bookmarked: false},"
        " {id: 'abcd0003', title: 'Nhắc lại thẻ đã quên', ago: '3d',"
        "  when: '2026-12-05 09:00', bookmarked: true}]};"
        "replies['open-conversation'] = {conversation: 'beef0001', footer: 'openai · gpt',"
        " title: 'What is Overdue Guard?', bookmarked: false,"
        " thread: [{question: 'What is Overdue Guard?', reply: ANSWER},"
        "          {question: 'And late cards?', reply: ANSWER}]};"
        "replies['new-conversation'] = {conversation: 'aaaa0002'};"
    )
    #: The rows on screen: [title, ago] of the main list.
    ROWS = (
        "function rows(list) { return (list || convList).querySelectorAll('.as-conv')"
        ".map(function (r) { return [r.querySelector('.as-conv-title').textContent,"
        " r.querySelector('.as-conv-when').textContent]; }); }"
    )

    def test_it_opens_over_the_conversation_with_the_search_focused(self, run_in_page):
        hidden, expanded, focused, sent, left = _run(
            run_in_page,
            self.SAVED,
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER, title: 'q'});"
            "calls.length = 0; fire(convButton, 'click'); out.push(historyBox.hidden);"
            "out.push(convButton.getAttribute('aria-expanded'));"
            "out.push(document.activeElement === historyQuery); out.push(ops());"
            "out.push(turns().length);",
        )

        assert hidden is False and expanded == "true" and focused is True
        assert sent == ["conversations"] and left == 1

    def test_each_row_has_its_title_and_how_long_ago_the_open_one_marked(
        self, run_in_page
    ):
        rows, current = _run(
            run_in_page,
            self.SAVED,
            self.ROWS,
            "fire(convButton, 'click'); out.push(rows());"
            "out.push(convList.querySelectorAll('.as-conv').map(function (r) {"
            "  return r.getAttribute('aria-current'); }));",
        )

        assert rows == [
            ["How do I pause Auto Flip?", "now"],
            ["What is Overdue Guard?", "4m"],
        ]
        assert current == ["true", None]

    def test_the_bookmarked_ones_are_a_folded_group_of_their_own(self, run_in_page):
        shown, count, expanded, folded, opened = _run(
            run_in_page,
            self.SAVED,
            self.ROWS,
            "fire(convButton, 'click'); out.push(!bmGroup.hidden);"
            "out.push(bmCount.textContent); out.push(bmToggle.getAttribute('aria-expanded'));"
            "out.push(bmList.hidden);"
            "fire(bmToggle, 'click'); out.push([bmList.hidden, rows(bmList)]);",
        )

        assert shown is True and count == "1"
        assert (expanded, folded) == ("false", True)
        assert opened == [False, [["Nhắc lại thẻ đã quên", "3d"]]]

    def test_the_group_stays_open_when_the_history_opens_again(self, run_in_page):
        (folded,) = _run(
            run_in_page,
            self.SAVED,
            "fire(convButton, 'click'); fire(bmToggle, 'click');"
            "fire(convButton, 'click'); fire(convButton, 'click');"
            "out.push(bmList.hidden);",
        )

        assert folded is False

    def test_with_none_bookmarked_there_is_no_group(self, run_in_page):
        (hidden,) = _run(
            run_in_page,
            "replies['conversations'] = {conversations: [{id: 'c0ffee00', title: 'q',"
            " ago: 'now', when: 'x', bookmarked: false}]};"
            "fire(convButton, 'click'); out.push(bmGroup.hidden);",
        )

        assert hidden is True

    def test_none_saved_says_so(self, run_in_page):
        (empty,) = _run(
            run_in_page,
            "replies['conversations'] = {conversations: []};"
            "fire(convButton, 'click');"
            "out.push(convList.querySelector('.as-conv-empty').textContent);",
        )

        assert empty == "No saved conversations yet."

    def test_all_bookmarked_and_folded_says_where_they_are(self, run_in_page):
        folded, opened = _run(
            run_in_page,
            "replies['conversations'] = {conversations: [{id: 'c0ffee00', title: 'q',"
            " ago: 'now', when: 'x', bookmarked: true}]};"
            "function empty() { const e = convList.querySelector('.as-conv-empty');"
            " return e ? e.textContent : null; }"
            "fire(convButton, 'click'); out.push(empty());"
            "fire(bmToggle, 'click'); out.push(empty());",
        )

        assert (
            folded == "Every saved conversation is bookmarked: open Bookmarked below."
        )
        # Unfolded, the bookmarked ones are on show: nothing more to say.
        assert opened is None

    def test_the_search_ignores_case_and_accents(self, run_in_page):
        guard, vietnamese, none = _run(
            run_in_page,
            self.SAVED,
            self.ROWS,
            "fire(convButton, 'click');"
            "historyQuery.value = 'OVERDUE'; fire(historyQuery, 'input'); out.push(rows());"
            "historyQuery.value = 'nhac lai the da'; fire(historyQuery, 'input');"
            "out.push([rows(), rows(bmList), bmList.hidden, bmCount.textContent]);"
            "historyQuery.value = 'zzz'; fire(historyQuery, 'input');"
            "out.push(convList.querySelector('.as-conv-empty').textContent);",
        )

        assert guard == [["What is Overdue Guard?", "4m"]]
        # A bookmarked match shows though its group is folded.
        assert vietnamese == [[], [["Nhắc lại thẻ đã quên", "3d"]], False, "1"]
        assert none == "No conversation matches."

    def test_opening_one_draws_its_thread_and_closes_the_history(self, run_in_page):
        sent, asked, hidden, footer, name = _run(
            run_in_page,
            self.SAVED,
            "fire(convButton, 'click');"
            "fire(convList.querySelectorAll('.as-conv-open')[1], 'click');"
            "out.push(calls[calls.length - 1]);"
            "out.push(turns().map(function (t) {"
            "  return t.querySelector('.as-q').textContent; }));"
            "out.push(historyBox.hidden); out.push(foot.textContent);"
            "out.push(convName.textContent);",
        )

        assert sent["op"] == "open-conversation" and sent["data"] == {"id": "beef0001"}
        assert asked == ["What is Overdue Guard?", "And late cards?"]
        assert hidden is True and footer == "openai · gpt"
        assert name == "What is Overdue Guard?"

    def test_enter_in_the_search_opens_the_first_match(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            self.SAVED,
            "fire(convButton, 'click');"
            "historyQuery.value = 'guard'; fire(historyQuery, 'input');"
            "fire(historyQuery, 'keydown', {key: 'Enter'});"
            "out.push(calls[calls.length - 1]);",
        )

        assert sent["op"] == "open-conversation" and sent["data"] == {"id": "beef0001"}

    def test_the_arrow_keys_walk_the_rows(self, run_in_page):
        (titles,) = _run(
            run_in_page,
            self.SAVED,
            "fire(convButton, 'click'); const seen = [];"
            "fire(historyQuery, 'keydown', {key: 'ArrowDown'});"
            "seen.push(document.activeElement.textContent);"
            "fire(document.activeElement, 'keydown', {key: 'ArrowDown'});"
            "seen.push(document.activeElement.textContent);"
            "fire(document.activeElement, 'keydown', {key: 'ArrowUp'});"
            "fire(document.activeElement, 'keydown', {key: 'ArrowUp'});"
            "seen.push(document.activeElement === historyQuery); out.push(seen);",
        )

        assert titles == [
            "How do I pause Auto Flip?now",
            "What is Overdue Guard?4m",
            True,
        ]

    def test_deleting_the_open_one_empties_the_thread(self, run_in_page):
        sent, left, rows, name = _run(
            run_in_page,
            self.SAVED,
            "replies['delete-conversation'] = {conversations: [{id: 'beef0001',"
            " title: 'What is Overdue Guard?', ago: '4m', when: 'x', bookmarked: false}],"
            " conversation: 'aaaa0002', cleared: true};",
            _ask(),
            "window.omniaAssistant.final({request: 1, reply: ANSWER, title: 'q'});"
            "fire(convButton, 'click');"
            "fire(convList.querySelectorAll('.as-conv-delete')[0], 'click');"
            "out.push(calls[calls.length - 1]); out.push(turns().length);"
            "out.push(convList.querySelectorAll('.as-conv').length);"
            "out.push(convName.textContent);",
        )

        assert sent["op"] == "delete-conversation" and sent["data"] == {
            "id": "c0ffee00"
        }
        assert left == 0 and rows == 1 and name == "New conversation"

    def test_esc_closes_it_before_it_stops_an_answer(self, run_in_page):
        first, sent, focused, second = _run(
            run_in_page,
            self.SAVED,
            _ask(),
            "fire(convButton, 'click'); calls.length = 0;"
            "fire(historyQuery, 'keydown', {key: 'Escape'});"
            "out.push(historyBox.hidden); out.push(ops());"
            "out.push(document.activeElement === convButton);"
            "fire(body, 'keydown', {key: 'Escape'}); out.push(ops());",
        )

        assert first is True and sent == [] and focused is True
        assert second == ["stop"]

    def test_a_click_outside_closes_it_and_one_inside_does_not(self, run_in_page):
        inside, outside = _run(
            run_in_page,
            self.SAVED,
            "fire(convButton, 'click'); fire(historyQuery, 'mousedown');"
            "out.push(historyBox.hidden); fire(thread, 'mousedown');"
            "out.push(historyBox.hidden);",
        )

        assert (inside, outside) == (False, True)


class TestTheConversationSurvivesALanguageSwitch:
    """The page drawn anew in the other language opens the conversation it had, and the
    History and its Bookmarked group when they were open (the session keeps the open one too:
    this is the place's half)."""

    def test_the_place_names_the_open_conversation_the_history_and_the_group(
        self, run_in_page
    ):
        (place,) = _run(
            run_in_page,
            TestTheHistory.SAVED,
            "fire(convButton, 'click');"
            "fire(convList.querySelectorAll('.as-conv-open')[1], 'click');"
            "fire(convButton, 'click'); fire(bmToggle, 'click');"
            "out.push(window.omniaPlace());",
        )

        assert place == {
            "reader": [],
            "conversation": "beef0001",
            "conversations": True,
            "bookmarks": True,
        }

    def test_a_page_drawn_on_another_conversation_opens_the_one_it_had(
        self, run_in_page
    ):
        asked, hidden, folded = _run(
            run_in_page,
            TestTheHistory.SAVED,
            "window.omniaRestorePlace({reader: [], conversation: 'beef0001',"
            " conversations: true, bookmarks: true});"
            "out.push(ops()); out.push(historyBox.hidden); out.push(bmList.hidden);",
        )

        assert asked == ["open-conversation", "conversations"]
        assert hidden is False and folded is False

    def test_a_page_drawn_on_the_same_conversation_asks_for_nothing(self, run_in_page):
        (asked,) = _run(
            run_in_page,
            "window.omniaRestorePlace({reader: [], conversation: 'c0ffee00',"
            " conversations: false}); out.push(ops());",
        )

        assert asked == []


class TestTheQuickAsks:
    _ROW = {
        "id": "a",
        "name": "Compare",
        "text": "Why?",
        "shortcut": {"value": "F9", "display": "F9"},
        "where": [{"note_type_id": "17", "name": "Old", "card": "Card 1"}],
    }
    _OPEN = (
        "replies['quick-asks'] = "
        + json.dumps(
            {
                "asks": [_ROW, {**_ROW, "id": "b", "name": "Quiz", "where": []}],
                "noteTypes": [
                    {"id": "17", "name": "V", "fields": ["Word"], "cards": ["Card 1"]}
                ],
                "button": True,
                "shortcut": {"value": "Ctrl+Shift+E", "display": "⇧⌘E"},
            }
        )
        + "; replies['save-quick-asks'] = {};"
        "const rows = () => byIdAll('as-ask');"
        "function byIdAll(cls) {"
        "  return document.querySelectorAll('.' + cls); }"
        "function saves() { return calls.filter(c => c.op === 'save-quick-asks')"
        "  .map(c => c.data.asks); }"
        "fire(asksOpen, 'click');"
    )

    def test_the_list_takes_the_threads_place_with_where_each_is_shown(
        self, run_in_page
    ):
        shown, subs, key = _run(
            run_in_page,
            self._OPEN,
            "out.push([asksBox.hidden, main.getAttribute('data-asks')]);"
            "out.push(byIdAll('as-ask-sub').map(n => n.textContent));"
            "out.push(document.getElementById('as-asks-key').textContent);",
        )

        assert shown == [False, "true"]
        assert subs == ["V › Card 1", "Every card"] and key == "⇧⌘E"

    def test_moving_and_deleting_save_at_once(self, run_in_page):
        moved, left, deleted = _run(
            run_in_page,
            self._OPEN,
            "fire(rows()[0].querySelectorAll('.as-ask-icon')[1], 'click');"
            "out.push(saves()[0].map(a => a.id));"
            "fire(rows()[0].querySelectorAll('.as-ask-icon')[2], 'click');"
            "out.push(saves()[1].map(a => a.id));"
            "out.push(calls.filter(c => c.op === 'save-quick-asks').pop().data.deleted);",
        )

        assert moved == ["b", "a"] and left == ["a"] and deleted == ["b"]

    def test_emptying_a_question_deletes_nothing_and_says_one_is_needed(
        self, run_in_page
    ):
        hidden, posted, deleted = _run(
            run_in_page,
            self._OPEN,
            "fire(rows()[0].querySelector('.as-ask-open'), 'click');"
            "const area = document.querySelector('.as-ask-text');"
            "area.value = ''; fire(area, 'input');"
            "out.push(document.querySelector('.as-ask-needed').hidden);"
            "window.omniaFlush(null);"
            "out.push(saves().pop().map(a => a.id));"
            "out.push(calls.filter(c => c.op === 'save-quick-asks').pop().data.deleted);",
        )

        assert hidden is False and posted == ["a", "b"] and deleted == []

    def test_its_answer_may_be_not_remembered(self, run_in_page):
        before, after = _run(
            run_in_page,
            self._OPEN,
            "fire(rows()[0].querySelector('.as-ask-open'), 'click');"
            "const box = document.querySelector('.as-ask-remember').querySelector('input');"
            "out.push(box.checked); box.checked = false; fire(box, 'change');"
            "out.push(saves()[0].map(a => a.remember));",
        )

        assert before is True and after == [False, True]

    def test_a_new_one_has_an_id_of_its_own_before_it_is_saved(self, run_in_page):
        (ids,) = _run(
            run_in_page,
            self._OPEN,
            "fire(document.getElementById('as-asks-add'), 'click');"
            "const area = document.querySelector('.as-ask-text');"
            "area.value = 'Why?'; fire(area, 'input');"
            "window.omniaFlush(null); window.omniaAssistant.askShortcut("
            "{row: 2, value: 'F8', display: 'F8', takenBy: []});"
            "out.push(saves().map(rows => rows[2].id));",
        )

        assert ids[0] == ids[1] and ids[0].startswith("my-")

    def test_a_field_is_inserted_into_the_open_question(self, run_in_page):
        (text,) = _run(
            run_in_page,
            self._OPEN,
            "fire(rows()[0].querySelector('.as-ask-open'), 'click');"
            "const area = document.querySelector('.as-ask-text');"
            "area.selectionStart = area.selectionEnd = 3;"
            "const insert = rows()[0].querySelectorAll('.as-ask-select')[0];"
            "insert.value = 'Word'; fire(insert, 'change');"
            "out.push(saves()[0][0].text);",
        )

        assert text == "Why{{Word}}?"

    def test_a_recorded_key_goes_to_its_row(self, run_in_page):
        (saved,) = _run(
            run_in_page,
            self._OPEN,
            "window.omniaAssistant.askShortcut("
            "{row: 1, value: 'F8', display: 'F8', takenBy: []});"
            "out.push(saves()[0].map(a => a.shortcut));",
        )

        assert saved == ["F9", "F8"]


class TestAPageDrawnAgain:
    def test_the_thread_and_an_answer_on_its_way_are_drawn(self, run_in_page):
        state = _state(
            thread=[{"question": "q1", "reply": _ANSWER_PY}],
            pending={
                "request": 4,
                "question": "q2",
                "streamed": "half",
                "citations": [],
            },
        )

        count, streamed, disabled = _run(
            run_in_page,
            "out.push(turns().length);"
            "out.push(lastAnswer().querySelector('.as-a-body').textContent);"
            "out.push(input.disabled);",
            state=state,
        )

        assert count == 2 and streamed == "half" and disabled is True


CITATION_REF = {
    "kind": "guide",
    "key": "auto-flip",
    "path": "auto-flip/README.md",
    "section": 1,
}
_ANSWER_PY = {
    "kind": "answer",
    "html": "<p>Done.</p>",
    "message": "",
    "notes": [],
    "citations": [],
    "suggestions": [],
    "links": [],
    "links_label": "",
    "footer": "",
    "setup": False,
}

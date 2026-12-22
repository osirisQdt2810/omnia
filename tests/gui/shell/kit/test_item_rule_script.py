"""The rule editor of a field's items (gui/shell/kit/web/item-rule.js), run in node on the fake DOM.

[Auto | Custom], then [Regex | Python]: a pattern is checked a moment after the typing stops, a
Python rule when Check is pressed, and only a passing check makes it the rule; code the stored
rule names but this computer lacks is said above the editor.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import item_rule

_LABELS = {
    "name": "Items",
    "auto": "Auto",
    "custom": "Custom",
    "how": "Custom rule",
    "regex": "Regex",
    "python": "Python",
    "placeholder": "Each match is an item",
    "check": "Check",
    "checked": "Checked.",
    "missing": "Not on this computer.",
    "input": "Input:",
    "output": "Output:",
    "none": "(nothing)",
    "another": "Another sample",
}

_PAGE = """
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
const checks = [];
const changes = [];
let answer = {ok: true, problems: [], rule: null, samples: []};
function editor(rule, stored) {
  const title = document.createElement("span");
  title.textContent = "Items";
  const built = omniaItemRule({
    kind: "items", rule: rule, stored: stored, skeleton: "class MyItems: pass",
    labels: %(labels)s, title: title,
    check: function (posted, done) { checks.push(posted); done(answer); },
    onChange: function (next, now) { changes.push([next, now]); },
  });
  document.body.appendChild(built.node);
  return built.node;
}
function seg(node, words) {
  return node.querySelectorAll(".omnia-ir-seg-btn").filter(function (b) {
    return b.textContent === words; })[0];
}
function pressed(node) {
  return node.querySelectorAll(".omnia-ir-seg-btn").filter(function (b) {
    return b.getAttribute("aria-pressed") === "true"; }).map(function (b) { return b.textContent; });
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE % {"labels": json.dumps(_LABELS)}, item_rule()[1], *steps)


class TestTheModes:
    def test_auto_shows_only_its_line_with_the_pages_title(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            "const node = editor({mode: 'auto'}, {});"
            "out.push({pressed: pressed(node), custom: !!node.querySelector('.omnia-ir-custom'),"
            " title: node.querySelector('.omnia-ir-line').children[0].textContent});",
        )

        assert drawn == {"pressed": ["Auto"], "custom": False, "title": "Items"}

    def test_custom_starts_as_an_empty_regex_and_python_as_empty_code(
        self, run_in_page
    ):
        regex, python, back = _run(
            run_in_page,
            "const node = editor({mode: 'auto'}, {});"
            "fire(seg(node, 'Custom'), 'click');"
            "out.push([changes.pop(), pressed(node), !!node.querySelector('.omnia-ir-pattern')]);"
            "fire(seg(node, 'Python'), 'click');"
            "out.push([changes.pop(), node.querySelector('.omnia-ir-code').value]);"
            "fire(seg(node, 'Auto'), 'click');"
            "out.push([changes.pop(), !!node.querySelector('.omnia-ir-custom')]);",
        )

        assert regex == [
            [{"mode": "regex", "pattern": ""}, True],
            ["Custom", "Regex"],
            True,
        ]
        assert python == [[{"mode": "python", "code": ""}, True], "class MyItems: pass"]
        assert back == [[{"mode": "auto"}, True], False]

    def test_the_two_choices_have_their_own_names(self, run_in_page):
        (names,) = _run(
            run_in_page,
            "const node = editor({mode: 'regex', pattern: ''}, {});"
            "out.push(node.querySelectorAll('.omnia-ir-seg').map(function (g) {"
            " return g.getAttribute('aria-label'); }));",
        )

        assert names == ["Items", "Custom rule"]

    def test_python_again_after_regex_opens_on_the_skeleton(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const node = editor({mode: 'python', code: 'old'},"
            " {source: 'class Old: pass', missing: false});"
            "const code = node.querySelector('.omnia-ir-code');"
            "code.value = 'class Edited: pass'; fire(code, 'input');"
            "fire(seg(node, 'Regex'), 'click'); fire(seg(node, 'Python'), 'click');"
            "out.push(node.querySelector('.omnia-ir-code').value);",
        )

        assert shown == "class MyItems: pass"

    def test_pressing_the_chosen_one_changes_nothing(self, run_in_page):
        (count,) = _run(
            run_in_page,
            "const node = editor({mode: 'auto'}, {});"
            "fire(seg(node, 'Auto'), 'click'); out.push(changes.length);",
        )

        assert count == 0


class TestTheRegex:
    def test_it_is_checked_once_the_typing_pauses(self, run_in_page):
        typed, before, after, shown = _run(
            run_in_page,
            "answer = {ok: true, problems: ['Two notes matched nothing'],"
            " samples: [{input: 'a; b', output: ['a', 'b']}]};"
            "const node = editor({mode: 'regex', pattern: '', flags: 'i'}, {});"
            "const box = node.querySelector('.omnia-ir-pattern');"
            "box.value = '[^;]'; fire(box, 'input'); box.value = '[^;]+'; fire(box, 'input');"
            "out.push(changes.map(function (c) { return c; }));"
            "out.push(checks.length); tick(); out.push(checks);"
            "out.push([node.querySelectorAll('.omnia-ir-problem').map(function (l) {"
            " return l.textContent; }), node.querySelector('.omnia-ir-output').children"
            ".map(function (l) { return l.textContent; })]);",
        )

        # A keystroke keeps the rest of the stored rule, and is no whole change.
        assert typed == [
            [{"mode": "regex", "pattern": "[^;]", "flags": "i"}, False],
            [{"mode": "regex", "pattern": "[^;]+", "flags": "i"}, False],
        ]
        assert before == 0
        assert after == [{"mode": "regex", "pattern": "[^;]+"}]
        assert shown == [["Two notes matched nothing"], ["a", "b"]]


class TestTheSample:
    """One sample of the check at a time: Input (the field, as text), Output (its items)."""

    _ANSWER = (
        "answer = {ok: true, problems: [], samples: ["
        " {input: '<b>tough</b>; hardy', output: ['tough', 'hardy']},"
        " {input: 'brave', output: []},"
        " {input: 'calm; still', output: ['calm', 'still']}]};"
        "const node = editor({mode: 'regex', pattern: ''}, {});"
        "const box = node.querySelector('.omnia-ir-pattern');"
        "box.value = '[^;]+'; fire(box, 'input'); tick();"
        "const sample = node.querySelector('.omnia-ir-sample');"
        "function shown() { const items = sample.querySelector('.omnia-ir-output');"
        " const none = sample.querySelector('.omnia-ir-none');"
        " return [sample.querySelectorAll('.omnia-ir-sample-label').map(function (l) {"
        "  return l.textContent; }), sample.querySelector('.omnia-ir-input').textContent,"
        " items ? items.children.map(function (l) { return l.textContent; }) : null,"
        " none ? none.textContent : null]; }"
    )

    def test_it_shows_the_first_sample_as_input_then_output(self, run_in_page):
        hidden, first = _run(
            run_in_page,
            self._ANSWER + "out.push(sample.hidden); out.push(shown());",
        )

        # The field's whole text, its markup as text; then an item a line.
        assert hidden is False
        assert first == [
            ["Input:", "Output:"],
            "<b>tough</b>; hardy",
            ["tough", "hardy"],
            None,
        ]

    def test_another_shows_the_next_sample_and_cycles(self, run_in_page):
        named, second, third, again = _run(
            run_in_page,
            self._ANSWER + "const next = sample.querySelector('.omnia-ir-next');"
            "out.push([next.textContent, next.getAttribute('aria-label')]);"
            "fire(next, 'click'); out.push(shown());"
            "fire(sample.querySelector('.omnia-ir-next'), 'click'); out.push(shown()[1]);"
            "fire(sample.querySelector('.omnia-ir-next'), 'click'); out.push(shown()[1]);",
        )

        assert named == ["↻", "Another sample"]
        # A sample the rule found nothing in says so.
        assert second == [["Input:", "Output:"], "brave", None, "(nothing)"]
        assert third == "calm; still"
        assert again == "<b>tough</b>; hardy"

    def test_one_sample_offers_no_other_and_none_hides_it(self, run_in_page):
        one, none = _run(
            run_in_page,
            "answer = {ok: true, problems: [], samples: [{input: 'a', output: ['a']}]};"
            "const node = editor({mode: 'regex', pattern: ''}, {});"
            "const box = node.querySelector('.omnia-ir-pattern');"
            "box.value = 'a'; fire(box, 'input'); tick();"
            "const sample = node.querySelector('.omnia-ir-sample');"
            "out.push([sample.hidden, !!sample.querySelector('.omnia-ir-next')]);"
            "answer = {ok: true, problems: [], samples: []};"
            "box.value = 'b'; fire(box, 'input'); tick();"
            "out.push(sample.hidden);",
        )

        assert one == [False, False]
        assert none is True


class TestThePython:
    def test_it_opens_on_the_stored_code_and_is_stored_once_its_check_passes(
        self, run_in_page
    ):
        opened, posted, stored, said = _run(
            run_in_page,
            "answer = {ok: true, problems: [], rule: {mode: 'python', code: 'my-items'},"
            " samples: [{input: 'x', output: ['x']}]};"
            "const node = editor({mode: 'python', code: 'old'}, {source: 'class Old: pass',"
            " missing: false});"
            "const code = node.querySelector('.omnia-ir-code');"
            "out.push(code.value);"
            "code.value = 'class New: pass'; fire(code, 'input');"
            "fire(node.querySelector('.omnia-ir-check'), 'click');"
            "out.push(checks); out.push(changes);"
            "out.push(node.querySelector('.omnia-ir-said').textContent);",
        )

        assert opened == "class Old: pass"
        assert posted == [{"mode": "python", "source": "class New: pass"}]
        assert stored == [[{"mode": "python", "code": "my-items"}, True]]
        assert said == "Checked."

    def test_a_failing_check_changes_nothing_and_says_why(self, run_in_page):
        changed, problems = _run(
            run_in_page,
            "answer = {ok: false, problems: ['No class found'], rule: null, samples: []};"
            "const node = editor({mode: 'python', code: ''}, {});"
            "fire(node.querySelector('.omnia-ir-check'), 'click');"
            "out.push(changes.length);"
            "out.push(node.querySelectorAll('.omnia-ir-problem').map(function (l) {"
            " return l.textContent; }));",
        )

        assert changed == 0
        assert problems == ["No class found"]

    def test_code_this_computer_lacks_is_said_until_a_check_passes(self, run_in_page):
        before, after = _run(
            run_in_page,
            "answer = {ok: true, problems: [], rule: {mode: 'python', code: 'x'}, samples: []};"
            "const node = editor({mode: 'python', code: 'x'}, {source: '', missing: true});"
            "function notice() { const n = node.querySelector('.omnia-ir-missing');"
            " return n && !n.hidden ? n.textContent : null; }"
            "out.push(notice());"
            "fire(node.querySelector('.omnia-ir-check'), 'click'); out.push(notice());",
        )

        assert before == "Not on this computer."
        assert after is None


class TestWhatIsSaid:
    def test_editing_checked_code_takes_back_checked(self, run_in_page):
        before, after = _run(
            run_in_page,
            "answer = {ok: true, problems: [], rule: {mode: 'python', code: 'x'},"
            " samples: []};"
            "const node = editor({mode: 'python', code: ''}, {});"
            "fire(node.querySelector('.omnia-ir-check'), 'click');"
            "const said = node.querySelector('.omnia-ir-said');"
            "out.push(said.textContent);"
            "const code = node.querySelector('.omnia-ir-code');"
            "code.value = 'class Other: pass'; fire(code, 'input');"
            "out.push(said.textContent);",
        )

        assert (before, after) == ("Checked.", "")


class TestLateAnswers:
    def test_a_regex_check_answered_after_more_typing_is_dropped(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "let later = null;"
            "const built = omniaItemRule({kind: 'items', rule: {mode: 'regex', pattern: ''},"
            " stored: {}, skeleton: '', labels: " + json.dumps(_LABELS) + ","
            " title: document.createElement('span'),"
            " check: function (posted, done) { later = done; },"
            " onChange: function () {}});"
            "const box = built.node.querySelector('.omnia-ir-pattern');"
            "box.value = 'a'; fire(box, 'input'); tick();"
            "box.value = 'ab'; fire(box, 'input');"
            "later({ok: true, problems: ['stale'], samples: []});"
            "out.push(built.node.querySelectorAll('.omnia-ir-problem').length);",
        )

        assert shown == 0

    def test_a_check_answered_after_a_mode_was_picked_is_dropped(self, run_in_page):
        changed, shown = _run(
            run_in_page,
            "let later = null;"
            "const built = omniaItemRule({kind: 'items', rule: {mode: 'python', code: ''},"
            " stored: {}, skeleton: '', labels: " + json.dumps(_LABELS) + ","
            " title: document.createElement('span'),"
            " check: function (posted, done) { later = done; },"
            " onChange: function (next, now) { changes.push([next, now]); }});"
            "const node = built.node;"
            "fire(node.querySelector('.omnia-ir-check'), 'click');"
            "fire(seg(node, 'Auto'), 'click');"
            "later({ok: true, problems: ['late'], rule: {mode: 'python', code: 'x'},"
            " samples: []});"
            "out.push(changes);"
            "out.push(node.querySelectorAll('.omnia-ir-problem').length);",
        )

        assert changed == [[{"mode": "auto"}, True]]
        assert shown == 0

    def test_only_the_latest_check_is_answered(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const waiting = [];"
            "const built = omniaItemRule({kind: 'items', rule: {mode: 'regex', pattern: ''},"
            " stored: {}, skeleton: '', labels: " + json.dumps(_LABELS) + ","
            " title: document.createElement('span'),"
            " check: function (posted, done) { waiting.push(done); },"
            " onChange: function () {}});"
            "const box = built.node.querySelector('.omnia-ir-pattern');"
            "box.value = 'a'; fire(box, 'input'); tick();"
            "box.value = 'ab'; fire(box, 'input'); tick();"
            "waiting[1]({ok: true, problems: ['new'], samples: []});"
            "waiting[0]({ok: true, problems: ['old'], samples: []});"
            "out.push(built.node.querySelectorAll('.omnia-ir-problem').map(function (l) {"
            " return l.textContent; }));",
        )

        assert shown == ["new"]


class TestOtherKeys:
    def test_picking_a_mode_keeps_the_rules_other_keys(self, run_in_page):
        regex, python, auto = _run(
            run_in_page,
            "const node = editor({mode: 'auto', flags: 'i'}, {});"
            "fire(seg(node, 'Custom'), 'click'); out.push(changes.pop()[0]);"
            "fire(seg(node, 'Python'), 'click'); out.push(changes.pop()[0]);"
            "fire(seg(node, 'Auto'), 'click'); out.push(changes.pop()[0]);",
        )

        assert regex == {"mode": "regex", "pattern": "", "flags": "i"}
        assert python == {"mode": "python", "code": "", "flags": "i"}
        assert auto == {"mode": "auto", "flags": "i"}

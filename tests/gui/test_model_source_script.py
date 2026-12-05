"""The shared two-source model picker (gui/web/model-source.js), run in node on the fake DOM.

Builtin or Remote, then a provider wearing its tag, then its model; Omnia's default where the
choice may be left to it, shown with what it resolves to; a stored model the provider does not
list kept on offer; a voice-less engine's note instead of a box; whoever drew it told of each
change, with the plain ``{provider, model}`` pair.
"""

from __future__ import annotations

import json

from omnia.gui.assets import model_source

_SOURCES = {
    "builtin": [
        {
            "id": "faster_whisper",
            "label": "builtin::faster_whisper",
            "models": [
                {"value": "small", "label": "small"},
                {"value": "medium", "label": "medium"},
            ],
        }
    ],
    "remote": [
        {"id": "openai", "label": "remote::openai", "models": []},
        {
            "id": "google_translate",
            "label": "remote::google_translate",
            "models": [],
            "note": "no voice to pick",
        },
    ],
}
_LABELS = {
    "source": "Source",
    "builtin": "Builtin",
    "remote": "Remote",
    "inherit": "Omnia’s default",
    "engine": "Engine",
    "endpoint": "Endpoint",
    "model": "Model",
    "model_default": "(default)",
    "no_endpoint": "No endpoint yet",
    "kept": "{model} (saved)",
}

_PAGE = """
const told = [];
function draw(sources, value) {
  const picker = omniaModelSource(sources, value, LABELS, function (v) { told.push(v); });
  document.body.appendChild(picker.element);
  return picker;
}
function picked(picker) {
  return picker.element.querySelectorAll("select").map(function (sel) {
    return sel.children.filter(function (o) { return o.selected; })
      .map(function (o) { return o.textContent; })[0];
  });
}
function choose(picker, index, value) {
  const sel = picker.element.querySelectorAll("select")[index];
  sel.value = value;
  fire(sel, "change");
}
"""
_PAGE += (
    f"const LABELS = {json.dumps(_LABELS)};\nconst SOURCES = {json.dumps(_SOURCES)};\n"
)


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], *steps)


class TestTheTwoSources:
    def test_it_starts_on_the_stored_builtin_model(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'medium'});"
            "out.push(picked(p));",
        )
        assert shown == ["Builtin", "builtin::faster_whisper", "medium"]

    def test_a_remote_provider_takes_a_typed_model(self, run_in_page):
        (value,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "choose(p, 0, 'remote');"
            "const box = p.element.querySelector('input');"
            "box.value = ' whisper-1 '; fire(box, 'change');"
            "out.push({value: p.value(), told: told, hint: box.placeholder});",
        )
        assert value == {
            "value": {"provider": "openai", "model": "whisper-1"},
            "told": [
                {"provider": "openai", "model": ""},
                {"provider": "openai", "model": "whisper-1"},
            ],
            "hint": "(default)",
        }

    def test_a_stored_model_the_provider_does_not_list_is_kept(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'huge-v9'});"
            "out.push({shown: picked(p), value: p.value()});",
        )
        assert shown == {
            "shown": ["Builtin", "builtin::faster_whisper", "huge-v9 (saved)"],
            "value": {"provider": "faster_whisper", "model": "huge-v9"},
        }

    def test_an_engine_with_nothing_to_pick_shows_its_note(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'google_translate', model: ''});"
            "out.push({note: p.element.querySelector('.omnia-ms-note').textContent,"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {"note": "no voice to pick", "inputs": 0}


class TestOmniasDefault:
    _WITH = "const WITH = Object.assign({}, SOURCES, {inherit: {label: 'Omnia’s default — builtin::kokoro · af_heart'}});"

    def test_it_is_offered_first_and_chosen_by_the_blank_pair(self, run_in_page):
        (state,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''});"
            "out.push({shown: picked(p), value: p.value(),"
            " says: p.element.querySelector('.omnia-ms-inherit').textContent,"
            " sources: p.element.querySelector('select').children"
            "   .map(function (o) { return o.value; })});",
        )
        assert state == {
            "shown": ["Omnia’s default"],
            "value": {"provider": "", "model": ""},
            "says": "Omnia’s default — builtin::kokoro · af_heart",
            "sources": ["inherit", "builtin", "remote"],
        }

    def test_choosing_it_gives_back_the_blank_pair(self, run_in_page):
        (told,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: 'faster_whisper', model: 'small'});"
            "choose(p, 0, 'inherit'); out.push(told);",
        )
        assert told == [{"provider": "", "model": ""}]

    def test_it_says_which_source_is_on_screen(self, run_in_page):
        # A blank pair is Omnia's default only on "inherit"; under Remote with no endpoint it
        # is no choice at all, and whoever saves needs to tell the two apart.
        (sources,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''}); const seen = [p.source()];"
            "choose(p, 0, 'builtin'); seen.push(p.source());"
            "choose(p, 0, 'remote'); seen.push(p.source()); out.push(seen);",
        )
        assert sources == ["inherit", "builtin", "remote"]

    def test_without_it_a_blank_pair_starts_on_an_explicit_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: '', model: ''});"
            "out.push({value: p.value(), sources: p.element.querySelector('select').children"
            "   .map(function (o) { return o.value; })});",
        )
        assert state == {
            "value": {"provider": "faster_whisper", "model": "small"},
            "sources": ["builtin", "remote"],
        }


class TestAProviderNoLongerOffered:
    def test_it_is_kept_and_marked_under_remote_rather_than_swapped(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'custom:gone', model: 'whisper-x'});"
            "out.push({shown: picked(p), value: p.value(),"
            " typed: p.element.querySelector('input').value, told: told});",
        )
        assert state == {
            "shown": ["Remote", "custom:gone (saved)"],
            "value": {"provider": "custom:gone", "model": "whisper-x"},
            "typed": "whisper-x",
            "told": [],
        }


#: A kind with no builtin engine (text, today): only remote providers.
_REMOTE_ONLY = "const REMOTE_ONLY = {builtin: [], remote: [SOURCES.remote[0]]};"


class TestAKindWithNoBuiltinEngine:
    def test_builtin_is_not_offered_and_remote_is_where_it_starts(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _REMOTE_ONLY,
            "const p = draw(REMOTE_ONLY, {provider: '', model: ''});"
            "out.push({sources: p.element.querySelector('select').children"
            "   .map(function (o) { return o.value; }), shown: picked(p),"
            " disabled: p.element.querySelectorAll('select')"
            "   .filter(function (s) { return s.disabled; }).length});",
        )
        assert state == {
            "sources": ["remote"],
            "shown": ["Remote", "remote::openai"],
            "disabled": 0,
        }

    def test_with_omnias_default_it_offers_that_and_remote_only(self, run_in_page):
        (sources,) = _run(
            run_in_page,
            _REMOTE_ONLY,
            "const p = draw(Object.assign({inherit: {label: 'x'}}, REMOTE_ONLY),"
            " {provider: '', model: ''});"
            "out.push(p.element.querySelector('select').children"
            "   .map(function (o) { return o.value; }));",
        )
        assert sources == ["inherit", "remote"]


#: The compact layout's helpers: its one select's options (in optgroups too) and a pick by words.
_COMPACT = """
function compact(sources, value) {
  const picker = omniaModelSource(sources, value, LABELS, function (v) { told.push(v); },
    {compact: true});
  document.body.appendChild(picker.element);
  return picker;
}
function entries(picker) {
  return picker.element.querySelector("select").querySelectorAll("option")
    .map(function (o) { return o.textContent; });
}
function groups(picker) {
  return picker.element.querySelector("select").querySelectorAll("optgroup")
    .map(function (g) { return g.label; });
}
function on(picker) {
  return picker.element.querySelector("select").querySelectorAll("option")
    .filter(function (o) { return o.selected; }).map(function (o) { return o.textContent; });
}
function pickWords(picker, words) {
  const sel = picker.element.querySelector("select");
  sel.value = sel.querySelectorAll("option")
    .filter(function (o) { return o.textContent === words; })[0].value;
  fire(sel, "change");
}
"""


class TestTheCompactLayout:
    _WITH = "const WITH = Object.assign({}, SOURCES, {inherit: {label: 'Omnia’s default — remote::gemini · gemma'}});"

    def test_one_select_lists_the_default_then_each_source_grouped(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            self._WITH,
            "const p = compact(WITH, {provider: '', model: ''});"
            "out.push({selects: p.element.querySelectorAll('select').length,"
            " entries: entries(p), groups: groups(p), on: on(p),"
            " captions: p.element.querySelectorAll('.omnia-ms-caption').length});",
        )
        assert state == {
            "selects": 1,
            "entries": [
                "Omnia’s default — remote::gemini · gemma",
                "builtin::faster_whisper · small",
                "builtin::faster_whisper · medium",
                "remote::openai",
                "remote::google_translate",
            ],
            "groups": ["Builtin", "Remote"],
            "on": ["Omnia’s default — remote::gemini · gemma"],
            "captions": 0,
        }

    def test_a_builtin_model_is_one_pick(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            self._WITH,
            "const p = compact(WITH, {provider: '', model: ''});"
            "pickWords(p, 'builtin::faster_whisper \\u00b7 medium');"
            "out.push({value: p.value(), told: told, on: on(p), source: p.source()});",
        )
        assert state == {
            "value": {"provider": "faster_whisper", "model": "medium"},
            "told": [{"provider": "faster_whisper", "model": "medium"}],
            "on": ["builtin::faster_whisper · medium"],
            "source": "builtin",
        }

    def test_a_remote_provider_names_its_model_beside_it(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            "const p = compact(SOURCES, {provider: 'openai', model: 'whisper-1'});"
            "const box = p.element.querySelector('input');"
            "const before = box.value; box.value = 'gpt-4o-transcribe'; fire(box, 'change');"
            "out.push({before: before, on: on(p), value: p.value()});",
        )
        assert state == {
            "before": "whisper-1",
            "on": ["remote::openai"],
            "value": {"provider": "openai", "model": "gpt-4o-transcribe"},
        }

    def test_a_stored_model_the_engine_does_not_list_is_kept(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            "const p = compact(SOURCES, {provider: 'faster_whisper', model: 'huge-v9'});"
            "out.push({on: on(p), value: p.value()});",
        )
        assert state == {
            "on": ["builtin::faster_whisper · huge-v9 (saved)"],
            "value": {"provider": "faster_whisper", "model": "huge-v9"},
        }

    def test_no_builtin_engine_means_no_builtin_group(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            _REMOTE_ONLY,
            "const p = compact(REMOTE_ONLY, {provider: '', model: ''});"
            "out.push({groups: groups(p), on: on(p), value: p.value()});",
        )
        assert state == {
            "groups": ["Remote"],
            "on": ["remote::openai"],
            "value": {"provider": "openai", "model": ""},
        }

    def test_no_endpoint_is_said_in_the_list_not_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            "const p = compact({builtin: SOURCES.builtin, remote: []},"
            " {provider: 'faster_whisper', model: 'small'});"
            "const none = p.element.querySelectorAll('option')"
            "  .filter(function (o) { return o.textContent === 'No endpoint yet'; });"
            "out.push({count: none.length, disabled: none[0].disabled});",
        )
        assert state == {"count": 1, "disabled": True}

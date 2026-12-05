"""The shared two-source model picker (gui/web/model-source.js), run in node on the fake DOM.

Builtin or Remote, then a provider wearing its tag, then its model; Omnia's default where the
choice may be left to it, shown with what it resolves to; a stored model the provider does not
list kept on offer; a voice-less engine's note instead of a box; never a box to type a model
into: an endpoint (``live``) is asked for its models through the page's loader, with Loading,
an error and Retry, ↻, and the saved model kept; whoever drew it told of each change, with the
plain ``{provider, model}`` pair.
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
    "loading": "Loading models…",
    "retry": "Retry",
    "refresh": "Ask the endpoint again",
    "no_loader": "Listed in AI settings",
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

    def test_a_remote_provider_without_a_list_offers_its_default_never_a_box(
        self, run_in_page
    ):
        (value,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "choose(p, 0, 'remote');"
            "out.push({value: p.value(), shown: picked(p),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert value == {
            "value": {"provider": "openai", "model": ""},
            "shown": ["Remote", "remote::openai", "(default)"],
            "inputs": 0,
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

    def test_a_remote_engines_configured_model_is_kept_not_swapped(self, run_in_page):
        # A server of your own (openai_compatible) lists no models: its stored model stays.
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'openai', model: "
            "'Systran/faster-whisper-small'});"
            "out.push({shown: picked(p), value: p.value(), told: told});",
        )
        assert state == {
            "shown": [
                "Remote",
                "remote::openai",
                "Systran/faster-whisper-small (saved)",
            ],
            "value": {"provider": "openai", "model": "Systran/faster-whisper-small"},
            "told": [],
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
            " inputs: p.element.querySelectorAll('input').length, told: told});",
        )
        assert state == {
            "shown": ["Remote", "custom:gone (saved)", "whisper-x (saved)"],
            "value": {"provider": "custom:gone", "model": "whisper-x"},
            "inputs": 0,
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
            "shown": ["Remote", "remote::openai", "(default)"],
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
                "(default)",
                "no voice to pick",
            ],
            # Each remote provider is a group of its models: nothing is typed beside it.
            "groups": ["Builtin", "remote::openai", "remote::google_translate"],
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

    def test_a_remote_providers_models_are_options_in_its_group(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _COMPACT,
            "const S = JSON.parse(JSON.stringify(SOURCES));"
            "S.remote[0].models = [{value: 'whisper-1', label: 'whisper-1'},"
            " {value: 'gpt-4o-transcribe', label: 'gpt-4o-transcribe'}];"
            "const p = compact(S, {provider: 'openai', model: 'whisper-1'});"
            "const before = on(p);"
            "pickWords(p, 'gpt-4o-transcribe');"
            "out.push({before: before, on: on(p), value: p.value(),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {
            "before": ["whisper-1"],
            "on": ["gpt-4o-transcribe"],
            "value": {"provider": "openai", "model": "gpt-4o-transcribe"},
            "inputs": 0,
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
            "groups": ["remote::openai"],
            "on": ["(default)"],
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


_LIVE = {
    "kind": "stt",
    "builtin": _SOURCES["builtin"],
    "remote": [
        {
            "id": "custom:gpu",
            "label": "remote::gpu",
            "live": True,
            "models": [],
        }
    ],
}

#: A page loader that records each request and answers only when the test says so.
_LOADER = """
const asked = [];
window.omniaModelLoader = function (request) { asked.push(request); };
const LIVE = __LIVE__;
function answer(index, payload) { omniaModelSourceLoaded(asked[index].token, payload); }
function texts(picker) {
  return picker.element.querySelectorAll(".omnia-ms-note").map(function (n) {
    return n.textContent;
  });
}
""".replace("__LIVE__", json.dumps(_LIVE))


class TestAnEndpointsOwnModels:
    def setup_method(self) -> None:
        self.start = "window.__omniaModelLists = {};"

    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(_PAGE, model_source()[1], _LOADER, self.start, *steps)

    def test_choosing_it_asks_the_endpoint_and_says_it_is_loading(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({asked: asked.map(function (r) {"
            " return [r.provider, r.kind, r.refresh]; }), notes: texts(p),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {
            "asked": [["custom:gpu", "stt", False]],
            "notes": ["Loading models…"],
            "inputs": 0,
        }

    def test_its_answer_is_offered_and_kept_for_the_page(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'whisper-small.en', label: "
            "'whisper-small.en · CPU · served'}], error: '', hint: ''});"
            "const again = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({shown: picked(p), value: p.value(), asked: asked.length,"
            " again: picked(again),"
            " refresh: p.element.querySelectorAll('.omnia-ms-refresh').length});",
        )
        assert state == {
            "shown": ["Remote", "remote::gpu", "whisper-small.en · CPU · served"],
            "value": {"provider": "custom:gpu", "model": "whisper-small.en"},
            "asked": 1,
            "again": ["Remote", "remote::gpu", "whisper-small.en · CPU · served"],
            "refresh": 1,
        }

    def test_forgetting_the_lists_makes_the_next_draw_ask_again(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const lists = window.__omniaModelLists;"
            "draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "omniaForgetModelLists();"
            "draw(LIVE, {provider: 'custom:gpu', model: ''});"
            # Cleared in place: a picker already drawn holds this very object.
            "out.push({asked: asked.length, same: lists === window.__omniaModelLists});",
        )
        assert state == {"asked": 2, "same": True}

    def test_two_pickers_of_one_kind_both_fill_in(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const one = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "const two = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push({asked: asked.length, one: picked(one), two: picked(two)});",
        )
        assert state == {
            "asked": 1,
            "one": ["Remote", "remote::gpu", "a"],
            "two": ["Remote", "remote::gpu", "a"],
        }

    def test_an_answer_overtaken_by_a_newer_request_is_dropped(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "omniaForgetModelLists();"  # a key was corrected and saved meanwhile
            "const q = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(1, {models: [{value: 'good', label: 'good'}], error: '', hint: ''});"
            "answer(0, {models: [], error: '401 bad key', hint: ''});"
            "out.push({p: picked(p), q: picked(q), notes: texts(q)});",
        )
        assert state == {
            "p": ["Remote", "remote::gpu", "good"],
            "q": ["Remote", "remote::gpu", "good"],
            "notes": [],
        }

    def test_an_answer_to_a_forgotten_list_makes_the_picker_ask_anew(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "omniaForgetModelLists();"
            "answer(0, {models: [], error: '401 bad key', hint: ''});"
            "out.push({asked: asked.length,"
            " kept: Object.keys(window.__omniaModelLists).length});",
        )
        # Not kept; the waiting picker, drawn again, asked again (and waits on that).
        assert state == {"asked": 2, "kept": 1}

    def test_refresh_asks_again(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "fire(p.element.querySelector('.omnia-ms-refresh'), 'click');"
            "out.push({asked: asked.map(function (r) { return r.refresh; }),"
            " notes: texts(p)});",
        )
        assert state == {"asked": [False, True], "notes": ["Loading models…"]}

    def test_an_endpoint_that_fails_says_why_with_retry_and_no_box(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [], error: 'Could not list: connection refused',"
            " hint: ''});"
            "const notes = texts(p);"
            "fire(p.element.querySelector('.omnia-ms-retry'), 'click');"
            "out.push({notes: notes, selects: p.element.querySelectorAll('select').length,"
            " inputs: p.element.querySelectorAll('input').length, asked: asked.length});",
        )
        assert state["notes"] == ["Could not list: connection refused"]
        assert state["inputs"] == 0
        assert state["asked"] == 2  # Retry asked again

    def test_an_empty_list_says_so_with_where_to_pick_one(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [], error: 'This endpoint lists no "
            "speech-recognition model.', hint: 'Pick one in Keys.'});"
            "out.push(texts(p));",
        )
        assert state == [
            "This endpoint lists no speech-recognition model.",
            "Pick one in Keys.",
        ]

    def test_a_saved_model_it_no_longer_lists_stays_selectable(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [{value: 'whisper-new', label: 'whisper-new'}],"
            " error: '', hint: ''});"
            "const options = p.element.querySelectorAll('select')[2].children.map("
            "function (o) { return o.textContent; });"
            "out.push({shown: picked(p), options: options, value: p.value()});",
        )
        assert state == {
            "shown": ["Remote", "remote::gpu", "whisper-old (saved)"],
            "options": ["whisper-new", "whisper-old (saved)"],
            "value": {"provider": "custom:gpu", "model": "whisper-old"},
        }

    def test_a_saved_model_stays_selectable_even_when_the_endpoint_fails(
        self, run_in_page
    ):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [], error: 'unreachable', hint: ''});"
            "out.push({shown: picked(p), notes: texts(p)});",
        )
        assert state == {
            "shown": ["Remote", "remote::gpu", "whisper-old (saved)"],
            "notes": ["unreachable"],
        }

    def test_a_page_without_a_loader_says_where_the_models_are(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            model_source()[1],
            f"const LIVE = {json.dumps(_LIVE)};",
            "window.__omniaModelLists = {}; window.omniaModelLoader = undefined;"
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({notes: p.element.querySelectorAll('.omnia-ms-note').map("
            "function (n) { return n.textContent; }),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {"notes": ["Listed in AI settings"], "inputs": 0}

    def test_opening_a_stored_endpoint_choice_never_changes_it(self, run_in_page):
        # Its list comes later; merely looking must not draft or save its first model.
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push({told: told.length});",
        )
        assert state == {"told": 0}

    def test_a_learners_pick_is_told_once_its_list_comes(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'faster_whisper', model: 'small'});"
            "choose(p, 0, 'remote');"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push(told);",
        )
        assert state == [
            {"provider": "custom:gpu", "model": ""},
            {"provider": "custom:gpu", "model": "a"},
        ]


class TestAnEndpointInTheCompactLayout:
    """The compact select: an endpoint's models are options in its group, asked lazily."""

    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(
            _PAGE,
            model_source()[1],
            _LOADER,
            _COMPACT,
            "window.__omniaModelLists = {};",
            *steps,
        )

    def test_its_group_says_loading_then_offers_its_models(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = compact(LIVE, {provider: 'custom:gpu', model: ''});"
            "const loading = {on: on(p), entries: entries(p)};"
            "answer(0, {models: [{value: 'whisper-small.en', label:"
            " 'whisper-small.en · CPU · served'}], error: '', hint: ''});"
            "out.push({loading: loading, groups: groups(p), on: on(p),"
            " value: p.value(), told: told});",
        )
        assert state["loading"]["on"] == ["Loading models…"]
        assert state["groups"] == ["Builtin", "remote::gpu"]
        assert state["on"] == ["whisper-small.en · CPU · served"]
        assert state["value"] == {"provider": "custom:gpu", "model": "whisper-small.en"}
        assert state["told"] == []  # merely opened: nothing is drafted

    def test_a_failure_is_said_in_its_group_with_a_retry_entry(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = compact(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [], error: 'unreachable', hint: ''});"
            "const shown = entries(p);"
            "pickWords(p, '↻ Retry');"
            "out.push({shown: shown, on: on(p), asked: asked.map(function (r) {"
            " return r.refresh; }), value: p.value()});",
        )
        assert "whisper-old (saved)" in state["shown"]
        assert "unreachable" in state["shown"] and "↻ Retry" in state["shown"]
        assert state["asked"] == [False, True]
        assert state["value"] == {"provider": "custom:gpu", "model": "whisper-old"}

    def test_picking_one_of_its_models_is_told(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = compact(LIVE, {provider: 'faster_whisper', model: 'small'});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "pickWords(p, 'a');"
            "out.push(told);",
        )
        assert state == [{"provider": "custom:gpu", "model": "a"}]

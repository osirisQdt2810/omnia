"""The shared model picker's two selects (gui/web/model-source.js), run in node on the fake DOM.

Provider (Omnia's default where offered, the builtin engines, then the remote providers, each
wearing its tag) and Model; a stored model the provider does not list kept on offer; a
voice-less engine's note instead of a list; never a box to type a model into and never a reload
button: an endpoint (``live``) is asked for its models through the page's loader when it is
chosen, and the Model list says while it loads, or why it failed, with a Retry entry inside it;
whoever drew it told of each change, with the plain ``{provider, model}`` pair.
"""

from __future__ import annotations

import json

import pytest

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
    "provider": "Provider",
    "builtin": "Builtin",
    "remote": "Remote",
    "inherit": "Omnia’s default",
    "model": "Model",
    "model_default": "(default)",
    "no_endpoint": "No endpoint yet",
    "kept": "{model} (saved)",
    "loading": "Loading models…",
    "retry": "Retry",
    "mode": "Mode",
    "mode_unsupported": "{mode} — not supported: {reason}",
    "mode_empty": "No model for this in {mode} mode",
    "pick_model": "pick a model",
    "no_loader": "Listed in AI settings",
}

_PAGE = """
const told = [];
function draw(sources, value, options) {
  const picker = omniaModelSource(sources, value, LABELS, function (v) { told.push(v); }, options);
  document.body.appendChild(picker.element);
  return picker;
}
function selects(picker) { return picker.element.querySelectorAll("select"); }
function picked(picker) {
  return selects(picker).map(function (sel) {
    return sel.children.filter(function (o) { return o.selected; })
      .map(function (o) { return o.textContent; })[0];
  });
}
function options(picker, index) {
  return selects(picker)[index].children.map(function (o) { return o.textContent; });
}
function pick(picker, index, words) {
  const sel = selects(picker)[index];
  sel.value = sel.children.filter(function (o) { return o.textContent === words; })[0].value;
  fire(sel, "change");
}
"""
_PAGE += (
    f"const LABELS = {json.dumps(_LABELS)};\nconst SOURCES = {json.dumps(_SOURCES)};\n"
)


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], *steps)


class TestTheTwoSelects:
    def test_it_starts_on_the_stored_builtin_model(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'medium'});"
            "out.push({shown: picked(p), selects: selects(p).length,"
            " captions: p.element.querySelectorAll('.omnia-ms-caption')"
            "   .map(function (c) { return c.textContent; })});",
        )
        assert shown == {
            "shown": ["builtin::faster_whisper", "medium"],
            "selects": 2,
            "captions": ["Provider", "Model"],
        }

    def test_the_provider_list_is_builtin_then_remote_in_one_select(self, run_in_page):
        (listed,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "out.push(options(p, 0));",
        )
        assert listed == [
            "builtin::faster_whisper",
            "remote::openai",
            "remote::google_translate",
        ]

    def test_a_remote_provider_without_a_list_offers_its_default_never_a_box(
        self, run_in_page
    ):
        (value,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "pick(p, 0, 'remote::openai');"
            "out.push({value: p.value(), shown: picked(p), told: told,"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert value == {
            "value": {"provider": "openai", "model": ""},
            "shown": ["remote::openai", "(default)"],
            "told": [{"provider": "openai", "model": ""}],
            "inputs": 0,
        }

    def test_choosing_an_engine_starts_on_its_first_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'openai', model: ''});"
            "pick(p, 0, 'builtin::faster_whisper');"
            "pick(p, 1, 'medium');"
            "out.push({told: told, source: p.source()});",
        )
        assert state == {
            "told": [
                {"provider": "faster_whisper", "model": "small"},
                {"provider": "faster_whisper", "model": "medium"},
            ],
            "source": "builtin",
        }

    def test_a_stored_model_the_provider_does_not_list_is_kept(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'huge-v9'});"
            "out.push({shown: picked(p), value: p.value()});",
        )
        assert shown == {
            "shown": ["builtin::faster_whisper", "huge-v9 (saved)"],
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
            "shown": ["remote::openai", "Systran/faster-whisper-small (saved)"],
            "value": {"provider": "openai", "model": "Systran/faster-whisper-small"},
            "told": [],
        }

    def test_an_engine_with_nothing_to_pick_shows_its_note(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'google_translate', model: ''});"
            "out.push({note: p.element.querySelector('.omnia-ms-note').textContent,"
            " selects: selects(p).length,"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {"note": "no voice to pick", "selects": 1, "inputs": 0}


class TestOmniasDefault:
    _WITH = "const WITH = Object.assign({}, SOURCES, {inherit: {label: 'Omnia’s default — builtin::kokoro · af_heart'}});"

    def test_it_is_the_first_provider_and_hides_the_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''});"
            "out.push({shown: picked(p), value: p.value(), first: options(p, 0)[0]});",
        )
        assert state == {
            "shown": ["Omnia’s default — builtin::kokoro · af_heart"],
            "value": {"provider": "", "model": ""},
            "first": "Omnia’s default — builtin::kokoro · af_heart",
        }

    def test_choosing_it_gives_back_the_blank_pair(self, run_in_page):
        (told,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: 'faster_whisper', model: 'small'});"
            "pick(p, 0, 'Omnia’s default — builtin::kokoro · af_heart'); out.push(told);",
        )
        assert told == [{"provider": "", "model": ""}]

    def test_it_says_which_source_is_on_screen(self, run_in_page):
        # A blank pair is Omnia's default only on "inherit"; under Remote with no endpoint it
        # is no choice at all, and whoever saves needs to tell the two apart.
        (sources,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''}); const seen = [p.source()];"
            "pick(p, 0, 'builtin::faster_whisper'); seen.push(p.source());"
            "pick(p, 0, 'remote::openai'); seen.push(p.source()); out.push(seen);",
        )
        assert sources == ["inherit", "builtin", "remote"]

    def test_without_it_a_blank_pair_starts_on_an_explicit_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: '', model: ''});"
            "out.push({value: p.value(), shown: picked(p)});",
        )
        assert state == {
            "value": {"provider": "faster_whisper", "model": "small"},
            "shown": ["builtin::faster_whisper", "small"],
        }


class TestAProviderNoLongerOffered:
    def test_it_is_kept_and_marked_rather_than_swapped(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'custom:gone', model: 'whisper-x'});"
            "out.push({shown: picked(p), value: p.value(), told: told});",
        )
        assert state == {
            "shown": ["custom:gone (saved)", "whisper-x (saved)"],
            "value": {"provider": "custom:gone", "model": "whisper-x"},
            "told": [],
        }


#: A kind with no builtin engine (text, today): only remote providers.
_REMOTE_ONLY = "const REMOTE_ONLY = {builtin: [], remote: [SOURCES.remote[0]]};"


class TestAKindWithNoBuiltinEngine:
    def test_no_builtin_provider_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _REMOTE_ONLY,
            "const p = draw(REMOTE_ONLY, {provider: '', model: ''});"
            "out.push({providers: options(p, 0), shown: picked(p)});",
        )
        assert state == {
            "providers": ["remote::openai"],
            "shown": ["remote::openai", "(default)"],
        }

    def test_no_endpoint_is_said_in_the_list_not_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw({builtin: SOURCES.builtin, remote: []},"
            " {provider: 'faster_whisper', model: 'small'});"
            "const none = selects(p)[0].children"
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
""".replace("__LIVE__", json.dumps(_LIVE))


class TestAnEndpointsOwnModels:
    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(
            _PAGE, model_source()[1], _LOADER, "window.__omniaModelLists = {};", *steps
        )

    def test_choosing_it_asks_the_endpoint_and_says_it_is_loading(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({asked: asked.map(function (r) {"
            " return [r.provider, r.kind, r.refresh]; }), shown: picked(p),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {
            "asked": [["custom:gpu", "stt", False]],
            "shown": ["remote::gpu", "Loading models…"],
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
            " again: picked(again), buttons: p.element.querySelectorAll('button').length});",
        )
        assert state == {
            "shown": ["remote::gpu", "whisper-small.en · CPU · served"],
            "value": {"provider": "custom:gpu", "model": "whisper-small.en"},
            "asked": 1,
            "again": ["remote::gpu", "whisper-small.en · CPU · served"],
            "buttons": 0,  # no reload button: the list loads when the provider is chosen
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
            "one": ["remote::gpu", "a"],
            "two": ["remote::gpu", "a"],
        }

    def test_an_answer_overtaken_by_a_newer_request_is_dropped(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "omniaForgetModelLists();"  # a key was corrected and saved meanwhile
            "const q = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(1, {models: [{value: 'good', label: 'good'}], error: '', hint: ''});"
            "answer(0, {models: [], error: '401 bad key', hint: ''});"
            "out.push({p: picked(p), q: options(q, 1)});",
        )
        assert state == {"p": ["remote::gpu", "good"], "q": ["good"]}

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

    def test_a_failure_is_said_in_the_list_with_a_retry_entry(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [], error: 'Could not list: connection refused',"
            " hint: 'Press Retry to start it.'});"
            "const listed = options(p, 1);"
            "const reason = selects(p)[1].children[0].disabled;"
            "pick(p, 1, 'Retry');"
            "out.push({listed: listed, reason: reason, shown: picked(p),"
            " asked: asked.map(function (r) { return r.refresh; }),"
            " buttons: p.element.querySelectorAll('button').length, told: told});",
        )
        assert state == {
            "listed": [
                "Could not list: connection refused Press Retry to start it.",
                "Retry",
            ],
            "reason": True,
            "shown": ["remote::gpu", "Loading models…"],
            "asked": [False, True],
            "buttons": 0,
            "told": [],
        }

    def test_a_saved_model_it_no_longer_lists_stays_selectable(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [{value: 'whisper-new', label: 'whisper-new'}],"
            " error: '', hint: ''});"
            "out.push({shown: picked(p), options: options(p, 1), value: p.value()});",
        )
        assert state == {
            "shown": ["remote::gpu", "whisper-old (saved)"],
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
            "out.push({shown: picked(p), options: options(p, 1)});",
        )
        assert state == {
            "shown": ["remote::gpu", "whisper-old (saved)"],
            "options": ["whisper-old (saved)", "unreachable", "Retry"],
        }

    def test_a_page_without_a_loader_says_where_the_models_are(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            model_source()[1],
            f"const LIVE = {json.dumps(_LIVE)};",
            "window.__omniaModelLists = {}; window.omniaModelLoader = undefined;"
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({shown: picked(p),"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert state == {
            "shown": ["remote::gpu", "Listed in AI settings"],
            "inputs": 0,
        }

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
            "pick(p, 0, 'remote::gpu');"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push(told);",
        )
        assert state == [
            {"provider": "custom:gpu", "model": ""},
            {"provider": "custom:gpu", "model": "a"},
        ]


class TestAPagesOwnList:
    """A list the page fetches itself (the Sound tab's voices): its status, and Retry."""

    def test_its_loading_and_failure_are_entries_and_retry_calls_the_page(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const S = JSON.parse(JSON.stringify(SOURCES));"
            "S.remote[0].models = [{value: 'nova', label: 'nova'}];"
            "S.remote[0].status = {loading: true};"
            "const retried = [];"
            "let p = draw(S, {provider: 'openai', model: 'nova'},"
            " {retry: function (id) { retried.push(id); }});"
            "const loading = options(p, 1);"
            "S.remote[0].status = {error: 'Could not fetch voices'};"
            "document.body.textContent = '';"
            "p = draw(S, {provider: 'openai', model: 'nova'},"
            " {retry: function (id) { retried.push(id); }});"
            "const failed = options(p, 1);"
            "pick(p, 1, 'Retry');"
            "out.push({loading: loading, failed: failed, retried: retried,"
            " value: p.value()});",
        )
        assert state == {
            "loading": ["nova", "Loading models…"],
            "failed": ["nova", "Could not fetch voices", "Retry"],
            "retried": ["openai"],
            "value": {"provider": "openai", "model": "nova"},
        }


_MODAL = """
function modal(gpu) {
  return {mode: 'cpu', error: '', hint: '',
    modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''},
            {id: 'gpu', label: 'GPU', supported: gpu, reason: gpu ? '' : 'No GPU was found.'}],
    models: [
      {value: 'small.en', label: 'small.en · CPU · served', mode: 'cpu', served: true},
      {value: 'large-v3', label: 'large-v3 · CPU · not downloaded yet', mode: 'cpu'},
      {value: 'large-v3', label: 'large-v3 · GPU · recommended', mode: 'gpu'}]};
}
function captions(p) {
  return p.element.querySelectorAll('.omnia-ms-caption').map(function (c) { return c.textContent; });
}
"""


class TestTheModeColumn:
    """Provider | Model | Mode: Mode only where the provider has modes (ADR-067)."""

    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(
            _PAGE,
            model_source()[1],
            _LOADER,
            _MODAL,
            "window.__omniaModelLists = {};",
            *steps,
        )

    def test_an_endpoint_with_modes_has_three_columns(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, modal(false));"
            "const mode = selects(p)[2];"
            "out.push({captions: captions(p), shown: picked(p), models: options(p, 1),"
            " modes: options(p, 2), disabled: mode.children.map(function (o) { return o.disabled; }),"
            " value: p.value(), told: told});",
        )
        assert state == {
            "captions": ["Provider", "Model", "Mode"],
            "shown": ["remote::gpu", "small.en · CPU · served", "CPU"],
            "models": [
                "small.en · CPU · served",
                "large-v3 · CPU · not downloaded yet",
            ],
            "modes": ["CPU", "GPU — not supported: No GPU was found."],
            "disabled": [False, True],
            # Where the server serves it: shown, but nothing was picked, so nothing is told.
            "value": {"provider": "custom:gpu", "model": "small.en", "mode": "cpu"},
            "told": [],
        }

    def test_each_mode_lists_its_own_models(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, modal(true));"
            "pick(p, 2, 'GPU');"
            "out.push({models: options(p, 1), shown: picked(p), told: told});",
        )
        assert state == {
            "models": ["large-v3 · GPU · recommended"],
            "shown": ["remote::gpu", "large-v3 · GPU · recommended", "GPU"],
            "told": [{"provider": "custom:gpu", "model": "large-v3", "mode": "gpu"}],
        }

    def test_a_stored_choice_opens_on_its_mode(self, run_in_page):
        (shown,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'large-v3', mode: 'gpu'});"
            "answer(0, modal(true));"
            "out.push(picked(p));",
        )
        assert shown == ["remote::gpu", "large-v3 · GPU · recommended", "GPU"]

    def test_a_builtin_engine_shows_its_device_read_only(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const sources = {kind: 'stt', remote: [], builtin: [{id: 'faster_whisper',"
            " label: 'builtin::faster_whisper', models: [{value: 'small.en',"
            " label: 'small.en · CPU', runs_on: 'CPU'}]}]};"
            "const p = draw(sources, {provider: 'faster_whisper', model: 'small.en'});"
            "out.push({captions: captions(p), selects: selects(p).length,"
            " device: p.element.querySelector('.omnia-ms-device').textContent});",
        )
        assert state == {
            "captions": ["Provider", "Model", "Mode"],
            "selects": 2,
            "device": "CPU",
        }

    def test_a_cloud_api_has_no_mode(self, run_in_page):
        (captions,) = self._run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'openai', model: ''});"
            "out.push(captions(p));",
        )
        assert captions == ["Provider", "Model"]

    def test_ensure_asks_the_endpoint_for_the_choice_in_its_mode(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'large-v3', mode: 'gpu'});"
            "answer(0, modal(true));"
            "const said = [];"
            "const sent = p.ensure(function (a) { said.push(a); });"
            "answer(1, {ensured: 'loading', message: 'loading it'});"
            "const cloud = draw(SOURCES, {provider: 'openai', model: 'whisper-1'});"
            "out.push({sent: sent, ensure: asked[1].ensure, said: said,"
            " cloud: cloud.ensure(function () {}), asked: asked.length});",
        )
        assert state == {
            "sent": True,
            "ensure": {"model": "large-v3", "mode": "gpu"},
            "said": [{"ensured": "loading", "message": "loading it"}],
            "cloud": False,
            "asked": 2,
        }

    @pytest.mark.parametrize(
        ("ensured", "kept"), [("loading", False), ("refused", True)]
    )
    def test_a_load_started_drops_the_lists_kept_from_before(
        self, run_in_page, ensured, kept
    ):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'large-v3', mode: 'gpu'});"
            "answer(0, modal(true));"
            "const before = Object.keys(window.__omniaModelLists).length;"
            "p.ensure(function () {});"
            f"answer(1, {{ensured: '{ensured}', message: ''}});"
            "out.push({before: before, after: Object.keys(window.__omniaModelLists).length});",
        )
        assert state["before"] > 0
        assert (state["after"] == state["before"]) is kept

    def test_a_mode_with_nothing_of_the_kind_says_so_in_the_list(self, run_in_page):
        (models,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: '', mode: 'gpu'});"
            "const a = modal(true);"
            "a.models = a.models.filter(function (m) { return m.mode === 'cpu'; });"
            "answer(0, a);"
            "pick(p, 2, 'GPU');"
            "out.push(options(p, 1));",
        )

        assert models == ["No model for this in GPU mode"]

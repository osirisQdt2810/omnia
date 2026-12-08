"""The shared model picker's two selects (gui/shell/kit/web/model-source.js), run in node on the fake DOM.

One ordered list of providers (Omnia's default where offered, then every provider by its own
name, ADR-073) and Model; never a "(saved)" entry: a provider that is no longer one reads as
Omnia's default (else the first provider), a cloud provider's stored model it does not name is
offered under its plain id, an endpoint's model it no longer lists is not offered; a voice-less
engine's note instead of a list; never a box to type a model into and never a reload button or
Retry entry: an endpoint (``live``) is asked for its models through the page's loader when it is
chosen and afresh each time its Model list is opened (one request at a time, none within the
gap), and the Model list says while it loads, or why it failed, in a muted line that cannot be
picked; whoever drew it told of each change, with the plain ``{provider, model}`` pair.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import model_source

_SOURCES = {
    "providers": [
        {
            "id": "faster_whisper",
            "label": "faster_whisper",
            "hint": "",
            "models": [
                {"value": "small", "label": "small"},
                {"value": "medium", "label": "medium"},
            ],
        },
        {"id": "openai", "label": "openai", "hint": "", "models": []},
        {
            "id": "google_translate",
            "label": "google_translate",
            "hint": "",
            "models": [],
            "note": "no voice to pick",
        },
    ],
}
_LABELS = {
    "provider": "Provider",
    "inherit": "Omnia’s default",
    "model": "Model",
    "model_default": "(default)",
    "no_endpoint": "No endpoint yet",
    "loading": "Loading models…",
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
    def test_it_starts_on_the_stored_model(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'medium'});"
            "out.push({shown: picked(p), selects: selects(p).length,"
            " captions: p.element.querySelectorAll('.omnia-ms-caption')"
            "   .map(function (c) { return c.textContent; })});",
        )
        assert shown == {
            "shown": ["faster_whisper", "medium"],
            "selects": 2,
            "captions": ["Provider", "Model"],
        }

    def test_the_provider_list_is_one_ordered_select(self, run_in_page):
        (listed,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "out.push(options(p, 0));",
        )
        assert listed == ["faster_whisper", "openai", "google_translate"]

    def test_a_provider_without_a_list_offers_its_default_never_a_box(
        self, run_in_page
    ):
        (value,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'small'});"
            "pick(p, 0, 'openai');"
            "out.push({value: p.value(), shown: picked(p), told: told,"
            " inputs: p.element.querySelectorAll('input').length});",
        )
        assert value == {
            "value": {"provider": "openai", "model": ""},
            "shown": ["openai", "(default)"],
            "told": [{"provider": "openai", "model": ""}],
            "inputs": 0,
        }

    def test_choosing_an_engine_starts_on_its_first_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'openai', model: ''});"
            "pick(p, 0, 'faster_whisper');"
            "pick(p, 1, 'medium');"
            "out.push({told: told, source: p.source()});",
        )
        assert state == {
            "told": [
                {"provider": "faster_whisper", "model": "small"},
                {"provider": "faster_whisper", "model": "medium"},
            ],
            "source": "chosen",
        }

    def test_a_stored_model_the_provider_does_not_list_is_offered_plainly(
        self, run_in_page
    ):
        (shown,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper', model: 'huge-v9'});"
            "out.push({shown: picked(p), value: p.value()});",
        )
        assert shown == {
            "shown": ["faster_whisper", "huge-v9"],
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
            "shown": ["openai", "Systran/faster-whisper-small"],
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

    def test_a_providers_hint_is_shown_beside_its_label(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const S = JSON.parse(JSON.stringify(SOURCES));"
            "S.providers[1].hint = 'this computer';"
            "const p = draw(S, {provider: 'openai', model: ''});"
            "out.push(options(p, 0));",
        )
        assert state == [
            "faster_whisper",
            "openai · this computer",
            "google_translate",
        ]


class TestOmniasDefault:
    _WITH = "const WITH = Object.assign({}, SOURCES, {inherit: {label: 'Omnia’s default — openai · nova'}});"

    def test_it_is_the_first_provider_and_hides_the_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''});"
            "out.push({shown: picked(p), value: p.value(), first: options(p, 0)[0]});",
        )
        assert state == {
            "shown": ["Omnia’s default — openai · nova"],
            "value": {"provider": "", "model": ""},
            "first": "Omnia’s default — openai · nova",
        }

    def test_choosing_it_gives_back_the_blank_pair(self, run_in_page):
        (told,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: 'faster_whisper', model: 'small'});"
            "pick(p, 0, 'Omnia’s default — openai · nova'); out.push(told);",
        )
        assert told == [{"provider": "", "model": ""}]

    def test_it_says_inherit_or_chosen(self, run_in_page):
        # A blank pair is Omnia's default only on "inherit"; choosing any provider (whether it
        # has a model to show or not) is "chosen", and whoever saves needs to tell the two apart.
        (sources,) = _run(
            run_in_page,
            self._WITH,
            "const p = draw(WITH, {provider: '', model: ''}); const seen = [p.source()];"
            "pick(p, 0, 'faster_whisper'); seen.push(p.source());"
            "pick(p, 0, 'openai'); seen.push(p.source()); out.push(seen);",
        )
        assert sources == ["inherit", "chosen", "chosen"]

    def test_without_it_a_blank_pair_starts_on_an_explicit_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: '', model: ''});"
            "out.push({value: p.value(), shown: picked(p)});",
        )
        assert state == {
            "value": {"provider": "faster_whisper", "model": "small"},
            "shown": ["faster_whisper", "small"],
        }


class TestAProviderNoLongerOffered:
    """A stored provider that is no longer one is never an entry of its own (no "(saved)")."""

    def test_it_reads_as_omnias_default_where_that_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const WITH = Object.assign({}, SOURCES, {inherit: {label: 'Omnia’s default — x'}});"
            "const p = draw(WITH, {provider: 'custom:gone', model: 'whisper-x'});"
            "out.push({shown: picked(p), providers: options(p, 0), value: p.value(),"
            " source: p.source(), told: told});",
        )
        # Shown as Omnia's default; the stored pair is what the page reads until a pick.
        assert state == {
            "shown": ["Omnia’s default — x"],
            "providers": [
                "Omnia’s default — x",
                "faster_whisper",
                "openai",
                "google_translate",
            ],
            "value": {"provider": "custom:gone", "model": "whisper-x"},
            "source": "inherit",
            "told": [],
        }

    def test_without_it_it_reads_as_the_first_provider(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'custom:gone', model: 'whisper-x'});"
            "out.push({shown: picked(p), providers: options(p, 0), told: told});",
        )
        assert state == {
            "shown": ["faster_whisper", "small"],
            "providers": ["faster_whisper", "openai", "google_translate"],
            "told": [],
        }

    def test_drawing_it_never_changes_the_stored_choice(self, run_in_page):
        # A form reads every picker's value on any save: merely showing a stored choice the
        # picker does not list must hand back that very choice (ADR-010), mode included.
        (state,) = _run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'faster_whisper_gone', model: 'small.en',"
            " mode: 'gpu'});"
            "const drawn = p.value();"
            "selects(p)[1].children.forEach(function (o) { o.selected = false; });"
            "pick(p, 1, 'medium');"
            "out.push({drawn: drawn, picked: p.value()});",
        )
        assert state == {
            "drawn": {
                "provider": "faster_whisper_gone",
                "model": "small.en",
                "mode": "gpu",
            },
            "picked": {"provider": "faster_whisper", "model": "medium"},
        }


#: A kind with only one cloud provider (no endpoint of the learner's, no other provider).
_ONLY_OPENAI = (
    "const ONLY_OPENAI = {providers: SOURCES.providers.filter("
    "function (p) { return p.id === 'openai'; })};"
)


class TestAKindWithOnlyACloudProvider:
    def test_only_that_provider_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _ONLY_OPENAI,
            "const p = draw(ONLY_OPENAI, {provider: '', model: ''});"
            "out.push({providers: options(p, 0), shown: picked(p)});",
        )
        assert state == {
            "providers": ["openai"],
            "shown": ["openai", "(default)"],
        }

    def test_no_endpoint_is_said_when_nothing_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = draw({providers: []}, {provider: '', model: ''});"
            "const none = selects(p)[0].children"
            "  .filter(function (o) { return o.textContent === 'No endpoint yet'; });"
            "out.push({count: none.length, disabled: none[0].disabled});",
        )
        assert state == {"count": 1, "disabled": True}


_LIVE = {
    "kind": "stt",
    "providers": [
        _SOURCES["providers"][0],
        {"id": "custom:gpu", "label": "gpu", "hint": "", "live": True, "models": []},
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
            "shown": ["gpu", "Loading models…"],
            "inputs": 0,
        }

    def test_its_answer_is_offered_and_kept_for_the_page(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [{value: 'whisper-small.en', label: "
            "'whisper-small.en · CPU · 480 MB'}], error: '', hint: ''});"
            "const again = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({shown: picked(p), value: p.value(), asked: asked.length,"
            " again: picked(again), buttons: p.element.querySelectorAll('button').length});",
        )
        assert state == {
            "shown": ["gpu", "whisper-small.en · CPU · 480 MB"],
            "value": {"provider": "custom:gpu", "model": "whisper-small.en"},
            "asked": 1,
            "again": ["gpu", "whisper-small.en · CPU · 480 MB"],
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
            "one": ["gpu", "a"],
            "two": ["gpu", "a"],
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
        assert state == {"p": ["gpu", "good"], "q": ["good"]}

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

    def test_a_failure_is_a_muted_line_that_cannot_be_picked(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [], error: 'Could not list: connection refused',"
            " hint: 'Open the list again to start it.'});"
            "const line = selects(p)[1].children[0];"
            "out.push({listed: options(p, 1), disabled: line.disabled, muted: line.className,"
            " select: selects(p)[1].classList.contains('omnia-ms-muted'), shown: picked(p),"
            " buttons: p.element.querySelectorAll('button').length, told: told});",
        )
        assert state == {
            "listed": [
                "Could not list: connection refused Open the list again to start it."
            ],
            "disabled": True,
            "muted": "omnia-ms-muted",
            "select": True,
            "shown": [
                "gpu",
                "Could not list: connection refused Open the list again to start it.",
            ],
            "buttons": 0,
            "told": [],
        }

    def test_a_model_it_no_longer_lists_is_not_offered(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [{value: 'whisper-new', label: 'whisper-new'}],"
            " error: '', hint: ''});"
            "out.push({shown: picked(p), options: options(p, 1), told: told});",
        )
        # Shown on what it lists, never "(saved)"; nothing is told until the learner picks.
        assert state == {
            "shown": ["gpu", "whisper-new"],
            "options": ["whisper-new"],
            "told": [],
        }

    def test_a_failure_leaves_the_stored_model_as_it_is(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'whisper-old'});"
            "answer(0, {models: [], error: 'unreachable', hint: ''});"
            "out.push({shown: picked(p), options: options(p, 1), value: p.value()});",
        )
        assert state == {
            "shown": ["gpu", "unreachable"],
            "options": ["unreachable"],
            "value": {"provider": "custom:gpu", "model": "whisper-old"},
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
            "shown": ["gpu", "Listed in AI settings"],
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
            "pick(p, 0, 'gpu');"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push(told);",
        )
        assert state == [
            {"provider": "custom:gpu", "model": ""},
            {"provider": "custom:gpu", "model": "a"},
        ]


class TestAPagesOwnList:
    """A list the page fetches itself (the Sound tab's voices): its status, asked again on open."""

    def test_its_loading_and_failure_are_muted_and_opening_it_calls_the_page(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const S = JSON.parse(JSON.stringify(SOURCES));"
            "S.providers[1].models = [{value: 'nova', label: 'nova'}];"
            "S.providers[1].status = {loading: true};"
            "const refreshed = [];"
            "const again = function (id) { refreshed.push(id); };"
            "let p = draw(S, {provider: 'openai', model: 'nova'}, {refresh: again});"
            "const loading = options(p, 1);"
            "fire(selects(p)[1], 'mousedown');"  # already on its way: not asked twice
            "const whileLoading = refreshed.length;"
            "S.providers[1].status = {error: 'Could not fetch voices'};"
            "document.body.textContent = '';"
            "p = draw(S, {provider: 'openai', model: 'nova'}, {refresh: again});"
            "const failed = options(p, 1);"
            "const muted = selects(p)[1].children[1].className;"
            "fire(selects(p)[1], 'mousedown');"
            "out.push({loading: loading, whileLoading: whileLoading, failed: failed,"
            " muted: muted, refreshed: refreshed, after: options(p, 1), value: p.value()});",
        )
        assert state == {
            "loading": ["nova", "Loading models…"],
            "whileLoading": 0,
            "failed": ["nova", "Could not fetch voices"],
            "muted": "omnia-ms-muted",
            "refreshed": ["openai"],
            "after": ["nova", "Loading models…"],
            "value": {"provider": "openai", "model": "nova"},
        }


#: A clock the picker reads (ms), set by each step.
_CLOCK = (
    "let clock = 0; OmniaModelChoice.prototype.now = function () { return clock; };"
)


class TestOpeningTheModelList:
    """Each opening of an endpoint's Model list asks it afresh (no Retry entry anywhere)."""

    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(
            _PAGE,
            model_source()[1],
            _LOADER,
            _CLOCK,
            "window.__omniaModelLists = {};",
            *steps,
        )

    def test_an_empty_listing_is_one_muted_disabled_line_and_no_retry(
        self, run_in_page
    ):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "answer(0, {models: [], hint: '',"
            " error: 'This endpoint lists no speech-recognition model.'});"
            "const line = selects(p)[1].children[0];"
            "out.push({listed: options(p, 1), disabled: line.disabled, muted: line.className,"
            " retry: selects(p).some(function (s) {"
            "   return options({element: {querySelectorAll: function () { return [s]; }}}, 0)"
            "     .indexOf('Retry') >= 0; })});",
        )
        assert state == {
            "listed": ["This endpoint lists no speech-recognition model."],
            "disabled": True,
            "muted": "omnia-ms-muted",
            "retry": False,
        }

    def test_opening_asks_once_and_not_again_within_the_gap(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'b'});"
            "answer(0, {models: [{value: 'a', label: 'a'}, {value: 'b', label: 'b'}],"
            " error: '', hint: ''});"
            "const node = selects(p)[1];"
            "clock = 5000;"
            # The pointer and the focus both come with one opening: one request.
            "fire(node, 'mousedown'); fire(node, 'focus');"
            "const opened = asked.length;"
            "const loading = {listed: options(p, 1), shown: picked(p),"
            " muted: node.children[0].className, same: selects(p)[1] === node,"
            " value: p.value()};"
            "answer(1, {models: [{value: 'a', label: 'a'}, {value: 'b', label: 'b'},"
            " {value: 'c', label: 'c'}], error: '', hint: ''});"
            "clock = 6000; fire(node, 'mousedown');"
            "const within = asked.length;"
            "clock = 7500; fire(node, 'keydown', {key: 'ArrowDown'});"
            "out.push({opened: opened, loading: loading, within: within,"
            " after: asked.length, refresh: asked.map(function (r) { return r.refresh; }),"
            " shown: picked(p), same: selects(p)[1] === node, told: told});",
        )
        assert state == {
            "opened": 2,
            # While its list comes again, the same select holds the muted line alone (never
            # the list from before); the choice is kept, and on screen again once it comes.
            "loading": {
                "listed": ["Loading models…"],
                "shown": ["gpu", "Loading models…"],
                "muted": "omnia-ms-muted",
                "same": True,
                "value": {"provider": "custom:gpu", "model": "b"},
            },
            "within": 2,
            "after": 3,  # the keys open it too, once the gap has passed
            "refresh": [False, True, True],
            "shown": ["gpu", "Loading models…"],  # the third request is on its way
            "same": True,
            "told": [],
        }

    def test_no_second_request_while_one_is_on_its_way(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "clock = 9000; fire(selects(p)[1], 'mousedown');"
            "out.push(asked.length);",
        )
        assert state == 1

    def test_a_stale_answer_after_a_provider_change_is_ignored(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'a'});"
            "answer(0, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "clock = 5000; fire(selects(p)[1], 'mousedown');"
            "pick(p, 0, 'faster_whisper');"
            "answer(1, {models: [{value: 'z', label: 'z'}], error: '', hint: ''});"
            "out.push({shown: picked(p), models: options(p, 1), value: p.value(),"
            " told: told});",
        )
        assert state == {
            "shown": ["faster_whisper", "small"],
            "models": ["small", "medium"],
            "value": {"provider": "faster_whisper", "model": "small"},
            "told": [{"provider": "faster_whisper", "model": "small"}],
        }

    def test_a_model_the_fresh_list_dropped_gives_way_to_its_first(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'faster_whisper', model: 'small'});"
            "pick(p, 0, 'gpu');"
            "answer(0, {models: [{value: 'a', label: 'a'}, {value: 'b', label: 'b'}],"
            " error: '', hint: ''});"
            "pick(p, 1, 'b');"
            "clock = 5000; fire(selects(p)[1], 'mousedown');"
            "answer(1, {models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "out.push({shown: picked(p), told: told.slice(-1)});",
        )
        assert state == {
            "shown": ["gpu", "a"],
            "told": [{"provider": "custom:gpu", "model": "a"}],
        }


_MODAL = """
function modal(gpu) {
  return {mode: 'cpu', error: '', hint: '',
    modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''},
            {id: 'gpu', label: 'GPU', supported: gpu, reason: gpu ? '' : 'No GPU was found.'}],
    models: [
      {value: 'small.en', label: 'small.en · CPU · 480 MB · Loaded now', mode: 'cpu', loaded: true},
      {value: 'large-v3', label: 'large-v3 · CPU · 3.1 GB', mode: 'cpu'},
      {value: 'large-v3', label: 'large-v3 · GPU · 3.1 GB · recommended', mode: 'gpu'}]};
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
            "shown": ["gpu", "small.en · CPU · 480 MB · Loaded now", "CPU"],
            "models": [
                "small.en · CPU · 480 MB · Loaded now",
                "large-v3 · CPU · 3.1 GB",
            ],
            "modes": ["CPU", "GPU — not supported: No GPU was found."],
            "disabled": [False, True],
            # Where the server runs it now: shown, but nothing was picked, so nothing is told.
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
            "models": ["large-v3 · GPU · 3.1 GB · recommended"],
            "shown": ["gpu", "large-v3 · GPU · 3.1 GB · recommended", "GPU"],
            "told": [{"provider": "custom:gpu", "model": "large-v3", "mode": "gpu"}],
        }

    def test_a_stored_choice_opens_on_its_mode(self, run_in_page):
        (shown,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: 'large-v3', mode: 'gpu'});"
            "answer(0, modal(true));"
            "out.push(picked(p));",
        )
        assert shown == ["gpu", "large-v3 · GPU · 3.1 GB · recommended", "GPU"]

    def test_an_endpoint_with_no_answer_yet_shows_no_mode_read_only(self, run_in_page):
        # An endpoint's mode level opens once it has answered with its modes (ADR-067); before
        # that it is a plain Provider | Model picker, same as any other.
        (state,) = self._run(
            run_in_page,
            "const p = draw(LIVE, {provider: 'custom:gpu', model: ''});"
            "out.push({captions: captions(p), selects: selects(p).length});",
        )
        assert state == {"captions": ["Provider", "Model"], "selects": 2}

    def test_a_cloud_api_has_no_mode(self, run_in_page):
        (captions,) = self._run(
            run_in_page,
            "const p = draw(SOURCES, {provider: 'openai', model: ''});"
            "out.push(captions(p));",
        )
        assert captions == ["Provider", "Model"]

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


_SOUND = {
    "kind": "tts",
    "providers": [
        {
            "id": "openai",
            "label": "OpenAI",
            "hint": "",
            "models": [{"value": "gpt-4o-mini-tts", "label": "gpt-4o-mini-tts"}],
            "voices": [
                {"value": "nova", "label": "English · Nova", "model": "gpt-4o-mini-tts"}
            ],
        },
        {"id": "custom:box", "label": "box", "hint": "", "live": True, "models": []},
    ],
}


class TestTheVoiceColumn:
    """Sound is Provider | Model | (Mode |) Voice for every provider."""

    def _run(self, run_in_page, *steps: str) -> list:
        return run_in_page(
            _PAGE,
            model_source()[1],
            _LOADER,
            _MODAL,
            "LABELS.voice = 'Voice'; LABELS.voice_default = '(model’s own voice)';"
            "LABELS.loading_voices = 'Loading voices…';"
            f"const SOUND = {json.dumps(_SOUND)};"
            "window.__omniaModelLists = {};",
            *steps,
        )

    def test_a_cloud_provider_has_model_and_voice_columns(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(SOUND, {provider: 'openai', model: 'gpt-4o-mini-tts'});"
            "pick(p, 2, 'English · Nova');"
            "out.push({captions: captions(p), voices: options(p, 2), told: told});",
        )
        assert state == {
            "captions": ["Provider", "Model", "Voice"],
            "voices": ["(model’s own voice)", "English · Nova"],
            "told": [
                {"provider": "openai", "model": "gpt-4o-mini-tts", "voice": "nova"}
            ],
        }

    def test_an_endpoints_voices_are_asked_for_its_model(self, run_in_page):
        (state,) = self._run(
            run_in_page,
            "const p = draw(SOUND, {provider: 'custom:box', model: 'kokoro-82m'});"
            "answer(0, {models: [{value: 'kokoro-82m', label: 'kokoro-82m'}], error: '',"
            " hint: ''});"
            "const loading = options(p, 2);"
            "const request = asked[1];"
            "answer(1, {models: [{value: 'af_heart', label: 'Heart'}], error: '', hint: ''});"
            "out.push({loading: loading, of: request.voices_of, voices: options(p, 2)});",
        )
        assert state == {
            "loading": ["(model’s own voice)", "Loading voices…"],
            "of": "kokoro-82m",
            "voices": ["(model’s own voice)", "Heart"],
        }

    def test_a_new_model_drops_the_voice_of_the_old_one(self, run_in_page):
        (told_,) = self._run(
            run_in_page,
            "const p = draw(SOUND, {provider: 'custom:box', model: 'a', voice: 'x'});"
            "answer(0, {models: [{value: 'a', label: 'a'}, {value: 'b', label: 'b'}],"
            " error: '', hint: ''});"
            "pick(p, 1, 'b');"
            "out.push(told);",
        )
        assert told_ == [{"provider": "custom:box", "model": "b"}]


_AUTO = {"value": "auto_voices", "label": "Auto-detect (en, vi)", "offered": True}


class TestAutoDetectIsAVoice:
    """Auto-detect sits among every model's voices, after the model's own; never a provider."""

    def _run(self, run_in_page, auto: dict, *steps: str) -> list:
        sound = {**_SOUND, "auto_voice": auto}
        return TestTheVoiceColumn()._run(
            run_in_page, f"const AUTO = {json.dumps(sound)};", *steps
        )

    def test_it_follows_the_models_own_voice_and_is_told_as_the_voice(
        self, run_in_page
    ):
        (state,) = self._run(
            run_in_page,
            _AUTO,
            "const p = draw(AUTO, {provider: 'openai', model: 'gpt-4o-mini-tts'});"
            "const providers = options(p, 0);"
            "pick(p, 2, 'Auto-detect (en, vi)');"
            "out.push({providers: providers, voices: options(p, 2), told: told});",
        )
        assert state["providers"] == ["OpenAI", "box"]
        assert state["voices"] == [
            "(model’s own voice)",
            "Auto-detect (en, vi)",
            "English · Nova",
        ]
        assert state["told"] == [
            {"provider": "openai", "model": "gpt-4o-mini-tts", "voice": "auto_voices"}
        ]

    def test_not_offered_until_a_language_has_a_voice_unless_it_is_the_one_kept(
        self, run_in_page
    ):
        hidden = {**_AUTO, "label": "Auto-detect (per language)", "offered": False}
        fresh, kept = self._run(
            run_in_page,
            hidden,
            "out.push(options(draw(AUTO, {provider: 'openai', model: 'gpt-4o-mini-tts'}),"
            " 2));"
            "const k = draw(AUTO, {provider: 'openai', model: 'gpt-4o-mini-tts',"
            " voice: 'auto_voices'});"
            "out.push({voices: options(k, 2), picked: picked(k)[2]});",
        )
        assert fresh == ["(model’s own voice)", "English · Nova"]
        assert kept == {
            "voices": [
                "(model’s own voice)",
                "Auto-detect (per language)",
                "English · Nova",
            ],
            "picked": "Auto-detect (per language)",
        }

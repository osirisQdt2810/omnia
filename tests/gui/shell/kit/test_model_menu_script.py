"""The cascading model menu (gui/shell/kit/web/model-menu.js), run in node on the fake DOM.

One button saying the choice; a menu of Omnia's default / provider (+ its hint) ▸ (CPU | GPU ▸)
model (ADR-073: no more Builtin/Remote level — a provider is a direct entry of the top level,
named by itself), each model with its CPU/GPU badge and its catalog's warning; an endpoint's
models asked for afresh each time its level opens (one request at a time, none within the
gap), a muted "Loading models…" while they come, why they did not in a muted entry that cannot be
picked (no Retry); an endpoint with modes (ADR-067) a level per mode, an
unsupported one disabled with its reason, and a pick in a mode asking the endpoint to serve it
there only once the page saved it; keys and roles of a WAI-ARIA menu button; the value
round-tripped as the plain
``{provider, model}`` pair (``mode`` beside it only when said), told only when a pick changes it.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import model_source

_SOURCES = {
    "kind": "stt",
    "inherit": {"label": "Omnia’s default — faster_whisper · small.en"},
    "providers": [
        {
            "id": "faster_whisper",
            "label": "faster_whisper",
            "hint": "",
            "models": [
                {
                    "value": "small.en",
                    "label": "small.en · CPU",
                    "name": "small.en",
                    "runs_on": "CPU",
                    "note": "",
                },
                {
                    "value": "medium.en",
                    "label": "medium.en · CPU · downloads ~1528 MB",
                    "name": "medium.en",
                    "runs_on": "CPU",
                    "note": "downloads ~1528 MB",
                },
            ],
        },
        {
            "id": "openai",
            "label": "openai",
            "hint": "",
            "models": [{"value": "whisper-1", "label": "whisper-1"}],
        },
        {"id": "custom:gpu", "label": "gpu", "hint": "", "live": True, "models": []},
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
Node.prototype.focus = function () { document.activeElement = this; };
document.activeElement = null;
const told = [];
const asked = [];
window.omniaModelLoader = function (request) { asked.push(request); };
window.__omniaModelLists = {};
function answer(index, payload) { omniaModelSourceLoaded(asked[index].token, payload); }
function menu(value, sources) {
  const picker = omniaModelSource(sources || SOURCES, value, LABELS,
    function (v) { told.push(v); }, {compact: true});
  const row = make(document.body, "div", {class: "omnia-field"});
  row.appendChild(picker.element);
  return picker;
}
function button(p) { return p.element.querySelector(".omnia-mm-button"); }
function shown(p) { return p.element.querySelector(".omnia-mm-value").textContent; }
// The open menu's layer, on <body> (one menu is open at a time), or null.
function layer() {
  return document.body.children.filter(function (n) {
    return n.classList.contains("omnia-mm-layer");
  })[0] || null;
}
function inMenu(selector) { const l = layer(); return l ? l.querySelectorAll(selector) : []; }
function levels(p) { return inMenu(".omnia-mm-menu"); }
function names(level) {
  return level.children.map(function (item) {
    return item.querySelector(".omnia-mm-name").textContent;
  });
}
function last(p) { const all = levels(p); return all[all.length - 1]; }
function entry(p, words) {
  return inMenu(".omnia-mm-item").filter(function (item) {
    return item.querySelector(".omnia-mm-name").textContent === words;
  })[0];
}
function key(name, extra) {
  fire(document.activeElement, "keydown", Object.assign({key: name}, extra || {}));
}
function focused() {
  const item = document.activeElement;
  if (!item || !item.querySelector) { return null; }
  const name = item.querySelector(".omnia-mm-name");
  return name ? name.textContent : item.className;
}
function open(p) { fire(button(p), "click"); }
function walk(p, path) {
  open(p);
  path.forEach(function (words) { fire(entry(p, words), "click"); });
}
"""
_PAGE += (
    f"const LABELS = {json.dumps(_LABELS)};\nconst SOURCES = {json.dumps(_SOURCES)};\n"
)


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], *steps)


class TestTheButton:
    def test_it_says_the_choice_compactly(self, run_in_page):
        (said,) = _run(
            run_in_page,
            "out.push([shown(menu({provider: 'faster_whisper', model: 'small.en'})),"
            " shown(menu({provider: 'openai', model: 'whisper-1'})),"
            " shown(menu({provider: '', model: ''})),"
            " shown(menu({provider: 'custom:gpu', model: 'qwen3'})),"
            " shown(menu({provider: 'custom:gpu', model: ''}))]);",
        )
        assert said == [
            "faster_whisper · small.en",
            "openai · whisper-1",
            "Omnia’s default — faster_whisper · small.en",
            "gpu · qwen3",
            "gpu · pick a model",
        ]

    def test_it_is_a_menu_button_and_nothing_is_asked_until_opened(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'custom:gpu', model: 'qwen3'});"
            "out.push({popup: button(p).getAttribute('aria-haspopup'),"
            " expanded: button(p).getAttribute('aria-expanded'), menus: levels(p).length,"
            " selects: p.element.querySelectorAll('select').length,"
            " inputs: p.element.querySelectorAll('input').length, asked: asked.length});",
        )
        assert state == {
            "popup": "menu",
            "expanded": "false",
            "menus": 0,
            "selects": 0,
            "inputs": 0,
            "asked": 0,
        }


class TestOpeningAndClosing:
    def test_a_click_opens_the_top_level_on_the_path_to_the_choice(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'small.en'});"
            "open(p);"
            "out.push({expanded: button(p).getAttribute('aria-expanded'),"
            " role: levels(p)[0].getAttribute('role'), top: names(levels(p)[0]),"
            " roles: levels(p)[0].children.map(function (i) { return i.getAttribute('role'); }),"
            " focused: focused(), onBody: layer().parentNode === document.body,"
            " inRow: p.element.querySelectorAll('.omnia-mm-menu').length});",
        )
        assert state == {
            "expanded": "true",
            "role": "menu",
            "top": [
                "Omnia’s default — faster_whisper · small.en",
                "faster_whisper",
                "openai",
                "gpu",
            ],
            "roles": ["menuitemradio", "menuitem", "menuitem", "menuitem"],
            "focused": "faster_whisper",
            "onBody": True,
            "inRow": 0,
        }

    def test_a_click_outside_closes_it_and_a_second_click_on_the_button_too(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'small.en'});"
            "open(p); fire(document.body, 'mousedown');"
            "const outside = levels(p).length;"
            "open(p); open(p);"
            "out.push({outside: outside, again: levels(p).length,"
            " expanded: button(p).getAttribute('aria-expanded'), layer: !!layer()});",
        )
        assert state == {"outside": 0, "again": 0, "expanded": "false", "layer": False}

    def test_opening_another_menu_closes_the_open_one(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'small.en'});"
            "const q = menu({provider: 'openai', model: 'whisper-1'});"
            "open(p); open(q);"
            "out.push({layers: document.body.querySelectorAll('.omnia-mm-layer').length,"
            " p: button(p).getAttribute('aria-expanded'),"
            " q: button(q).getAttribute('aria-expanded'), top: names(levels(q)[0]).length});",
        )
        assert state == {"layers": 1, "p": "false", "q": "true", "top": 4}


class TestNestedLevels:
    def test_a_provider_opens_its_models_with_badges(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "walk(p, ['faster_whisper']);"
            "const models = last(p);"
            "out.push({levels: levels(p).length,"
            " expanded: entry(p, 'faster_whisper').getAttribute('aria-expanded'),"
            " models: names(models),"
            " badges: models.querySelectorAll('.omnia-mm-badge').map(function (b) { return b.textContent; }),"
            " notes: models.querySelectorAll('.omnia-mm-note').map(function (n) { return n.textContent; }),"
            " focused: focused()});",
        )
        assert state == {
            "levels": 2,
            "expanded": "true",
            "models": ["small.en", "medium.en"],
            "badges": ["CPU", "CPU"],
            "notes": ["downloads ~1528 MB"],
            "focused": "small.en",
        }

    def test_picking_a_model_closes_the_menu_and_tells_the_pair(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "walk(p, ['faster_whisper', 'medium.en']);"
            "out.push({told: told, value: p.value(), source: p.source(), shown: shown(p),"
            " menus: levels(p).length, focus: document.activeElement === button(p)});",
        )
        assert state == {
            "told": [{"provider": "faster_whisper", "model": "medium.en"}],
            "value": {"provider": "faster_whisper", "model": "medium.en"},
            "source": "chosen",
            "shown": "faster_whisper · medium.en",
            "menus": 0,
            "focus": True,
        }

    def test_omnias_default_is_one_pick_and_gives_back_the_blank_pair(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['Omnia’s default — faster_whisper · small.en']);"
            "out.push({told: told, source: p.source(), shown: shown(p)});",
        )
        assert state == {
            "told": [{"provider": "", "model": ""}],
            "source": "inherit",
            "shown": "Omnia’s default — faster_whisper · small.en",
        }

    def test_the_choice_is_checked_on_its_path(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['openai']);"
            "out.push({openai: entry(p, 'openai').classList.contains('omnia-mm-on'),"
            " faster_whisper: entry(p, 'faster_whisper').classList.contains('omnia-mm-on'),"
            " checked: entry(p, 'whisper-1').getAttribute('aria-checked')});",
        )
        assert state == {"openai": True, "faster_whisper": False, "checked": "true"}

    def test_hovering_a_level_opens_it_and_closes_its_sibling(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "open(p);"
            "fire(entry(p, 'faster_whisper'), 'mouseover');"
            "const first = levels(p).length;"
            "fire(entry(p, 'openai'), 'mouseover');"
            "out.push({first: first, after: levels(p).length,"
            " faster_whisper: entry(p, 'faster_whisper').getAttribute('aria-expanded'),"
            " openai: names(last(p))});",
        )
        assert state == {
            "first": 2,
            "after": 2,
            "faster_whisper": "false",
            "openai": ["whisper-1"],
        }

    def test_no_provider_of_a_kind_means_no_entry_for_it(self, run_in_page):
        (top,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'},"
            " Object.assign({}, SOURCES, {providers: SOURCES.providers.filter("
            " function (p) { return p.id !== 'faster_whisper'; })}));"
            "open(p); out.push(names(levels(p)[0]));",
        )
        assert top == [
            "Omnia’s default — faster_whisper · small.en",
            "openai",
            "gpu",
        ]

    def test_no_endpoint_is_said_when_nothing_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''},"
            " Object.assign({}, SOURCES, {providers: []}));"
            "open(p);"
            "out.push({names: names(levels(p)[0]),"
            " disabled: levels(p)[0].children[1].getAttribute('aria-disabled')});",
        )
        assert state == {
            "names": ["Omnia’s default — faster_whisper · small.en", "No endpoint yet"],
            "disabled": "true",
        }

    def test_a_stored_model_the_engine_does_not_list_is_offered_plainly(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'huge-v9'});"
            "walk(p, ['faster_whisper']);"
            "out.push({shown: shown(p), models: names(last(p)),"
            " checked: entry(p, 'huge-v9').getAttribute('aria-checked')});",
        )
        assert state == {
            "shown": "faster_whisper · huge-v9",
            "models": ["small.en", "medium.en", "huge-v9"],
            "checked": "true",
        }

    def test_a_stored_provider_no_longer_offered_is_never_an_entry(self, run_in_page):
        # A deleted engine Python could not translate (or a removed endpoint): the row reads as
        # Omnia's default, and the top level is Omnia's default then the providers, nothing else.
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'custom:gone', model: 'tiny'});"
            "open(p);"
            "out.push({shown: shown(p), top: names(levels(p)[0]), value: p.value(),"
            " saved: inMenu('.omnia-mm-name').filter(function (n) {"
            "   return n.textContent.indexOf('(saved)') >= 0; }).length, told: told});",
        )
        assert state == {
            "shown": "Omnia’s default — faster_whisper · small.en",
            "top": [
                "Omnia’s default — faster_whisper · small.en",
                "faster_whisper",
                "openai",
                "gpu",
            ],
            # Only shown as Omnia's default: the stored pair stays what the page reads.
            "value": {"provider": "custom:gone", "model": "tiny"},
            "saved": 0,
            "told": [],
        }


class TestAnEndpointsModels:
    def test_they_are_asked_for_afresh_only_when_its_level_opens(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "open(p);"
            "const before = asked.length;"
            "fire(entry(p, 'gpu'), 'click');"
            "out.push({before: before, asked: asked.map(function (r) {"
            " return [r.provider, r.kind, r.refresh]; }), level: names(last(p)),"
            " busy: last(p).children[0].getAttribute('aria-disabled'), told: told});",
        )
        assert state == {
            "before": 0,
            "asked": [["custom:gpu", "stt", True]],
            "level": ["Loading models…"],
            "busy": "true",
            "told": [],
        }

    def test_its_answer_fills_the_open_level_with_badges_and_warnings(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "answer(0, {mode: 'cpu', error: '', hint: '', models: ["
            " {value: 'qwen3-4b', label: 'x', name: 'qwen3-4b', runs_on: 'CPU',"
            "  note: 'served · recommended', warn: ''},"
            " {value: 'qwen3-14b', label: 'y', name: 'qwen3-14b', runs_on: 'CPU',"
            "  note: '', warn: 'not recommended on CPU (slow)'}]});"
            "const level = last(p);"
            "out.push({models: names(level),"
            " badges: level.querySelectorAll('.omnia-mm-badge').map(function (b) { return b.textContent; }),"
            " warn: level.querySelectorAll('.omnia-mm-warn').map(function (w) { return w.textContent; }),"
            " endpointBadge: !!entry(p, 'gpu').querySelector('.omnia-mm-line .omnia-mm-badge'),"
            " focused: focused(), told: told});",
        )
        # No mode on the endpoint's own entry: an endpoint may run models in both (ADR-067).
        assert state == {
            "models": ["qwen3-4b", "qwen3-14b"],
            "badges": ["CPU", "CPU"],
            "warn": ["not recommended on CPU (slow)"],
            "endpointBadge": False,
            "focused": "qwen3-4b",
            "told": [],
        }

    def test_a_failure_is_a_muted_entry_and_no_retry_is_offered(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'custom:gpu', model: 'whisper-old'});"
            "walk(p, ['gpu']);"
            "answer(0, {models: [], error: 'This endpoint lists no speech-recognition model.',"
            " hint: 'Open the list again to start it.'});"
            "const said = entry(p, 'This endpoint lists no speech-recognition model.');"
            "fire(said, 'click');"
            "out.push({failed: names(last(p)), disabled: said.getAttribute('aria-disabled'),"
            " hint: last(p).querySelector('.omnia-mm-note').textContent,"
            " buttons: p.element.querySelectorAll('button').length,"
            " retry: inMenu('.omnia-mm-item').filter(function (i) {"
            "   return i.textContent.indexOf('Retry') >= 0; }).length,"
            " value: p.value(), told: told, open: levels(p).length});",
        )
        assert state == {
            "failed": ["This endpoint lists no speech-recognition model."],
            "disabled": "true",  # drawn muted, and a click on it does nothing
            "hint": "Open the list again to start it.",
            "buttons": 1,  # the menu's own button only
            "retry": 0,
            "value": {"provider": "custom:gpu", "model": "whisper-old"},
            "told": [],
            "open": 2,
        }

    def test_each_opening_asks_afresh_but_not_within_the_gap(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "let clock = 0; OmniaModelChoice.prototype.now = function () { return clock; };"
            "const p = menu({provider: 'custom:gpu', model: 'a'});"
            "function reopen() { open(p); fire(entry(p, 'gpu'), 'click'); }"
            "reopen();"
            "answer(0, {models: [{value: 'a', label: 'a', name: 'a'},"
            " {value: 'b', label: 'b', name: 'b'}], error: '', hint: ''});"
            "fire(document.body, 'mousedown'); clock = 1000; reopen();"
            "const within = asked.length;"
            "fire(document.body, 'mousedown'); clock = 2500; reopen();"
            "const loading = names(last(p));"
            "fire(document.body, 'mousedown'); clock = 9000; reopen();"
            "const waiting = asked.length;"
            "out.push({within: within, loading: loading, waiting: waiting,"
            " refresh: asked.map(function (r) { return r.refresh; }), value: p.value()});",
        )
        assert state == {
            "within": 1,
            # While it comes again, the muted line alone: never the list from before.
            "loading": ["Loading models…"],
            "waiting": 2,  # one request of a picker on its way at a time
            "refresh": [True, True],
            "value": {"provider": "custom:gpu", "model": "a"},
        }

    def test_picking_one_of_its_models_is_told(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'small.en'});"
            "walk(p, ['gpu']);"
            "answer(0, {models: [{value: 'a', label: 'a', name: 'a'}], error: '', hint: ''});"
            "fire(entry(p, 'a'), 'click');"
            "out.push({told: told, shown: shown(p)});",
        )
        assert state == {
            "told": [{"provider": "custom:gpu", "model": "a"}],
            "shown": "gpu · a",
        }

    def test_no_mode_is_shown_on_the_endpoint_once_any_picker_has_heard_it(
        self, run_in_page
    ):
        (badge,) = _run(
            run_in_page,
            "const first = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(first, ['gpu']);"
            "answer(0, {mode: 'gpu', models: [{value: 'a', label: 'a'}], error: '', hint: ''});"
            "const second = menu({provider: 'openai', model: 'whisper-1'});"
            "open(second);"
            "out.push(entry(second, 'gpu').querySelectorAll('.omnia-mm-badge').length);",
        )
        assert badge == 0


#: An omnia-infer's answer: its models per mode, GPU supported or not (ADR-067).
_MODAL = """
function modal(gpu) {
  return {mode: 'cpu', error: '', hint: '', can_setup: true,
    modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''},
            {id: 'gpu', label: 'GPU', supported: gpu, reason: gpu ? '' : 'No GPU was found.'}],
    models: [
      {value: 'qwen3-4b', label: 'qwen3-4b · CPU', name: 'qwen3-4b', runs_on: 'CPU', mode: 'cpu',
       served: true, note: 'served', warn: ''},
      {value: 'qwen3-14b', label: 'qwen3-14b · CPU', name: 'qwen3-14b', runs_on: 'CPU', mode: 'cpu',
       served: false, note: 'not downloaded yet', warn: 'not recommended on CPU (slow)'},
      {value: 'qwen3-4b', label: 'qwen3-4b · GPU', name: 'qwen3-4b', runs_on: 'GPU', mode: 'gpu',
       served: false, note: 'downloaded', warn: ''},
      {value: 'qwen3-14b', label: 'qwen3-14b · GPU', name: 'qwen3-14b', runs_on: 'GPU', mode: 'gpu',
       served: false, note: 'recommended', warn: ''}]};
}
"""


class TestAnEndpointWithModes:
    """A provider with modes: CPU | GPU, each its own list (ADR-067)."""

    def test_its_level_is_cpu_and_gpu_each_with_its_own_models(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "answer(0, modal(true));"
            "const modes = names(last(p));"
            "fire(entry(p, 'GPU'), 'click');"
            "const gpu = last(p);"
            "out.push({modes: modes, gpu: names(gpu),"
            " badges: gpu.querySelectorAll('.omnia-mm-badge').map(function (b) { return b.textContent; }),"
            " warn: gpu.querySelectorAll('.omnia-mm-warn').length, told: told});",
        )
        assert state == {
            "modes": ["CPU", "GPU"],
            "gpu": ["qwen3-4b", "qwen3-14b"],
            "badges": ["GPU", "GPU"],
            "warn": 0,  # the 14b warns on the CPU only
            "told": [],
        }

    def test_a_mode_it_cannot_run_is_disabled_with_its_reason(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "answer(0, modal(false));"
            "const gpu = entry(p, 'GPU');"
            "fire(gpu, 'click');"
            "out.push({disabled: gpu.getAttribute('aria-disabled'),"
            " reason: gpu.querySelector('.omnia-mm-note').textContent,"
            " opened: gpu.querySelectorAll('.omnia-mm-sub').length, told: told});",
        )
        assert state == {
            "disabled": "true",
            "reason": "No GPU was found.",
            "opened": 0,  # never swapped for the CPU: nothing opens
            "told": [],
        }

    def test_a_pick_is_told_with_its_mode_and_the_button_says_it(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "answer(0, modal(true));"
            "fire(entry(p, 'GPU'), 'click');"
            "fire(last(p).children[0], 'click');"
            "const before = asked.length;"
            "p.ensure();"  # the page saved it
            "out.push({told: told, shown: shown(p), value: p.value(), before: before,"
            " ensure: asked[1].ensure, kind: asked[1].kind, provider: asked[1].provider});",
        )
        assert state == {
            "told": [{"provider": "custom:gpu", "model": "qwen3-4b", "mode": "gpu"}],
            "shown": "gpu · qwen3-4b · GPU",
            "value": {"provider": "custom:gpu", "model": "qwen3-4b", "mode": "gpu"},
            "before": 1,  # the pick alone asked the server nothing
            "ensure": {"model": "qwen3-4b", "mode": "gpu"},
            "kind": "stt",
            "provider": "custom:gpu",
        }

    def test_what_the_endpoint_answers_is_said_under_the_button(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            # Each menu opening the endpoint asks for its list afresh: answered first.
            "function pickGpu(p) {"
            " walk(p, ['gpu']);"
            " answer(asked.length - 1, modal(true));"
            " fire(entry(p, 'GPU'), 'click'); fire(last(p).children[0], 'click');"
            " p.ensure(); }"
            "function said(payload) { answer(asked.length - 1, payload); }"
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "pickGpu(p);"
            "const status = p.element.querySelector('.omnia-mm-status');"
            "const before = status.hidden;"
            "said({ensured: 'refused',"
            " message: 'This server runs qwen3-4b on CPU; ask its admin or pick CPU.'});"
            "const refused = [status.hidden, status.textContent,"
            " status.classList.contains('omnia-mm-status-error')];"
            "const q = menu({provider: 'openai', model: 'whisper-1'});"
            "pickGpu(q);"
            "said({ensured: 'loading', message: 'The server is loading qwen3-4b on GPU.'});"
            "const qs = q.element.querySelector('.omnia-mm-status');"
            "const r = menu({provider: 'openai', model: 'whisper-1'});"
            "pickGpu(r);"
            "said({ensured: 'ok', message: ''});"
            "out.push({before: before, refused: refused,"
            " loading: [qs.hidden, qs.textContent, qs.classList.contains('omnia-mm-status-error')],"
            " ok: r.element.querySelector('.omnia-mm-status').hidden});",
        )
        assert state == {
            "before": True,
            "refused": [
                False,
                "This server runs qwen3-4b on CPU; ask its admin or pick CPU.",
                True,
            ],
            "loading": [False, "The server is loading qwen3-4b on GPU.", False],
            "ok": True,
        }

    def test_a_stored_choice_opens_on_its_mode_and_model(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'custom:gpu', model: 'qwen3-14b', mode: 'gpu'});"
            "const before = shown(p);"
            "walk(p, ['gpu']);"
            "answer(0, modal(true));"
            "const gpu = entry(p, 'GPU');"
            "const on = gpu.classList.contains('omnia-mm-on');"
            "fire(gpu, 'click');"
            "const checked = last(p).children.filter(function (i) {"
            " return i.getAttribute('aria-checked') === 'true'; }).map(function (i) {"
            " return i.querySelector('.omnia-mm-name').textContent; });"
            "out.push({before: before, on: on, checked: checked, asked: asked.length});",
        )
        assert state == {
            "before": "gpu · qwen3-14b · GPU",
            "on": True,
            "checked": ["qwen3-14b"],
            "asked": 1,  # opening asks for the list, never for a mode
        }

    def test_an_older_choice_without_a_mode_reads_as_it_did(self, run_in_page):
        (state,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'custom:gpu', model: 'qwen3-4b'});"
            "const before = shown(p);"
            "walk(p, ['gpu']);"
            "answer(0, modal(true));"
            "out.push({before: before, value: p.value(), told: told, asked: asked.length});",
        )
        assert state == {
            "before": "gpu · qwen3-4b",
            "value": {"provider": "custom:gpu", "model": "qwen3-4b"},
            "told": [],
            "asked": 1,
        }

    def test_a_pick_without_a_mode_asks_nothing_of_the_endpoint(self, run_in_page):
        (asked,) = _run(
            run_in_page,
            "const p = menu({provider: 'faster_whisper', model: 'small.en'});"
            "walk(p, ['gpu']);"
            "answer(0, {models: [{value: 'a', label: 'a', name: 'a'}], error: '', hint: ''});"
            "fire(entry(p, 'a'), 'click');"
            "out.push(asked.map(function (r) { return !!r.ensure; }));",
        )
        assert asked == [False]


class TestKeys:
    def test_arrows_walk_into_and_out_of_levels_and_esc_closes(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "button(p).focus(); key('ArrowDown');"
            "const seen = [focused()];"
            "key('ArrowDown'); seen.push(focused());"
            "key('ArrowRight'); seen.push(focused());"
            "key('ArrowDown'); seen.push(focused());"
            "key('ArrowLeft'); seen.push(focused());"
            "const levelsLeft = levels(p).length;"
            "key('Home'); seen.push(focused());"
            "key('ArrowUp'); seen.push(focused());"
            "key('Escape');"
            "out.push({seen: seen, levelsLeft: levelsLeft, menus: levels(p).length,"
            " back: document.activeElement === button(p)});",
        )
        assert state == {
            "seen": [
                "Omnia’s default — faster_whisper · small.en",
                "faster_whisper",
                "small.en",
                "medium.en",
                "faster_whisper",
                "Omnia’s default — faster_whisper · small.en",
                "gpu",
            ],
            "levelsLeft": 1,
            "menus": 0,
            "back": True,
        }

    def test_enter_picks_and_space_opens(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "button(p).focus(); key('ArrowDown'); key('ArrowDown');"
            "key(' '); key('ArrowDown'); key('Enter');"
            "out.push({told: told, menus: levels(p).length});",
        )
        assert state == {
            "told": [{"provider": "faster_whisper", "model": "medium.en"}],
            "menus": 0,
        }

    def test_arrow_up_on_the_button_opens_on_the_last_entry(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "button(p).focus(); key('ArrowUp');"
            "out.push(focused());",
        )
        assert state == "gpu"

    def test_a_typed_letter_jumps_to_the_entry_starting_with_it(self, run_in_page):
        # A fresh menu for the second press: one `this.typed` buffer per button, so pressing
        # a different letter right after the first would otherwise read as one two-letter word.
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "button(p).focus(); key('ArrowDown');"
            "key('f'); const seen = [focused()];"
            "const q = menu({provider: '', model: ''});"
            "button(q).focus(); key('ArrowDown'); key('ArrowDown'); key('ArrowRight');"
            "key('m'); seen.push(focused());"
            "out.push(seen);",
        )
        assert state == ["faster_whisper", "medium.en"]

    def test_tab_closes_the_menu_and_esc_is_not_left_for_the_page(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "let pageSaw = 0;"
            "document.addEventListener('keydown', function () { pageSaw += 1; });"
            "const p = menu({provider: '', model: ''});"
            "button(p).focus(); key('ArrowDown'); key('Escape');"
            "const afterEsc = pageSaw;"
            "key('ArrowDown'); key('Tab');"
            "out.push({afterEsc: afterEsc, menus: levels(p).length});",
        )
        # The ArrowDown on the button reached the page (it is the button's own key); the
        # menu's Esc did not.
        assert state == {"afterEsc": 1, "menus": 0}


class TestEnsuringOnlyWhatWasSaved:
    """The endpoint is asked only by the page, after it saved the choice (ADR-067)."""

    def test_a_pick_alone_asks_the_server_nothing(self, run_in_page):
        (asked_,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "answer(0, modal(true));"
            "fire(entry(p, 'GPU'), 'click'); fire(last(p).children[0], 'click');"
            "out.push(asked.filter(function (r) { return !!r.ensure; }).length);",
        )

        assert asked_ == 0

    def test_an_answer_overtaken_by_a_newer_ask_is_dropped(self, run_in_page):
        (said,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'custom:gpu', model: 'qwen3-4b', mode: 'gpu'});"
            "const heard = [];"
            "p.ensure(function (a) { heard.push(a.message); });"
            "p.ensure(function (a) { heard.push(a.message); });"
            "answer(0, {ensured: 'loading', message: 'first'});"
            "answer(1, {ensured: 'loading', message: 'second'});"
            "out.push(heard);",
        )

        assert said == ["second"]

    def test_a_mode_with_nothing_of_the_kind_says_so(self, run_in_page):
        (level,) = _run(
            run_in_page,
            _MODAL,
            "const p = menu({provider: 'openai', model: 'whisper-1'});"
            "walk(p, ['gpu']);"
            "const answer_ = modal(true);"
            "answer_.models = answer_.models.filter(function (m) { return m.mode === 'cpu'; });"
            "answer(0, answer_);"
            "fire(entry(p, 'GPU'), 'click');"
            "out.push({names: names(last(p)),"
            " disabled: last(p).children[0].getAttribute('aria-disabled')});",
        )

        assert level == {"names": ["No model for this in GPU mode"], "disabled": "true"}


class TestWhileAListIsOnItsWay:
    def test_the_level_holds_one_row_that_cannot_be_picked_then_the_fresh_list(
        self, run_in_page
    ):
        # A list kept from before is never shown under "Loading models…": it may be stale.
        (state,) = _run(
            run_in_page,
            "let clock = 0; OmniaModelChoice.prototype.now = function () { return clock; };"
            "const p = menu({provider: 'custom:gpu', model: 'b'});"
            "walk(p, ['gpu']);"
            "answer(0, {models: [{value: 'stale', label: 'stale', name: 'stale'},"
            " {value: 'b', label: 'b', name: 'b'}], error: '', hint: ''});"
            "fire(document.body, 'mousedown'); clock = 5000; walk(p, ['gpu']);"
            "const pending = last(p).children;"
            "fire(pending[0], 'click');"
            "const whilePending = {rows: pending.length, names: names(last(p)),"
            " disabled: pending[0].getAttribute('aria-disabled'), open: levels(p).length,"
            " told: told.length};"
            "answer(1, {models: [{value: 'b', label: 'b', name: 'b'},"
            " {value: 'c', label: 'c', name: 'c'}], error: '', hint: ''});"
            "out.push({pending: whilePending, after: names(last(p)),"
            " checked: last(p).children.map(function (i) { return i.getAttribute('aria-checked'); })});",
        )
        assert state == {
            "pending": {
                "rows": 1,
                "names": ["Loading models…"],
                "disabled": "true",
                "open": 2,  # a click on it picks nothing and closes nothing
                "told": 0,
            },
            "after": ["b", "c"],
            "checked": ["true", "false"],
        }


class TestTheLayer:
    def test_every_level_is_in_a_layer_on_the_body_never_in_the_row(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "walk(p, ['faster_whisper']);"
            "const l = layer();"
            "out.push({onBody: l.parentNode === document.body,"
            " parents: levels(p).map(function (b) { return b.parentNode === l; }),"
            " sub: last(p).classList.contains('omnia-mm-sub'),"
            " inRow: p.element.querySelectorAll('.omnia-mm-menu').length});",
        )
        # The submenu is the layer's child, not the row's: nothing the row sits in (a sticky
        # header, a hero that isolates, a pane that scrolls) can paint over it or clip it.
        assert state == {
            "onBody": True,
            "parents": [True, True],
            "sub": True,
            "inRow": 0,
        }

    def test_it_closes_with_the_menu(self, run_in_page):
        (closed,) = _run(
            run_in_page,
            "const p = menu({provider: '', model: ''});"
            "walk(p, ['faster_whisper']);"
            "fire(document.body, 'mousedown');"
            "out.push({layer: !!layer(), expanded: button(p).getAttribute('aria-expanded')});",
        )
        assert closed == {"layer": False, "expanded": "false"}

    def test_a_level_is_kept_on_screen_and_placed_again_when_the_window_moves(
        self, run_in_page
    ):
        (state,) = _run(
            run_in_page,
            # The button at the window's right edge (the fake window is 1000 wide).
            "const p = menu({provider: '', model: ''});"
            "button(p)._left = 900; button(p)._width = 100;"
            "open(p);"
            "const top = levels(p)[0]; top._width = 200;"
            "fireWindow('resize');"
            "const kept = top.style.left;"
            "button(p)._left = 500;"
            "fire(document.body, 'scroll');"
            "out.push({kept: kept, moved: top.style.left});",
        )
        # Right edge on the button's, but never past the window's edge (8px kept clear).
        assert state == {"kept": "792px", "moved": "400px"}

    def test_its_height_is_a_token_above_every_sticky_header_and_modal(self):
        # The bug: Smart Notes' field table's sticky header painted over an open submenu.
        import re
        from pathlib import Path

        import omnia

        root = Path(omnia.__file__).resolve().parent / "gui"
        menu_css = (root / "shell/kit/web/model-menu.css").read_text(encoding="utf-8")
        tokens = (root / "shell/kit/web/tokens.css").read_text(encoding="utf-8")
        layer = re.search(r"\.omnia-mm-layer\s*\{([^}]*)\}", menu_css).group(1)
        assert "position: fixed" in layer
        token = re.search(r"z-index:\s*var\((--[\w-]+),\s*(\d+)\)", layer)
        height = int(re.search(rf"{token.group(1)}:\s*(\d+)", tokens).group(1))
        assert height == int(token.group(2))  # one value, with or without the tokens
        smart_notes = (root / "intelligence/smart_notes/web/page.css").read_text(
            encoding="utf-8"
        )
        others = [
            int(z)
            for z in re.findall(r"z-index:\s*(\d+)", smart_notes)
            + re.findall(
                r"z-index:\s*(\d+)",
                (root / "shell/settings/web/page.css").read_text(encoding="utf-8"),
            )
        ]
        assert others and height > max(others)

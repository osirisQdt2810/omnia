"""Model discovery: an endpoint lists its models, and the Keys card offers them.

A self-hosted endpoint's model ids belong to its operator, so the user had to know and type
them. Omnia now asks the endpoint (`GET /models`, the OpenAI shape plus an optional `kind` per
model) and offers the answer as the Text, Image and Speech model lists of its Keys card; a server
that cannot list says why, with a Retry entry in each list.
"""

from __future__ import annotations

import json
import re
import types

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.openai_compatible import (
    ListedModel,
    OpenAICompatibleProvider,
)
from tests.gui.aqt_stubs import install_gui_stubs

# The Account controller's module imports Qt widgets; there is no display here.
install_gui_stubs()


class TestReadingAModelList:
    def test_each_model_keeps_its_kind(self):
        models = ListedModel.from_listing(
            {
                "data": [
                    {"id": "omnia-local", "kind": "text"},
                    {"id": "sdxl-turbo", "kind": "image"},
                ]
            }
        )
        assert models == [
            ListedModel("omnia-local", "text"),
            ListedModel("sdxl-turbo", "image"),
        ]

    def test_a_model_without_a_kind_is_a_text_model(self):
        """What every stock server (vLLM, Ollama, LM Studio) lists — none of them says a kind."""
        assert ListedModel.from_listing({"data": [{"id": "llama3"}]}) == [
            ListedModel("llama3")
        ]

    def test_an_unknown_kind_is_kept_as_text_rather_than_hidden(self):
        assert (
            ListedModel.from_listing({"data": [{"id": "x", "kind": "audio"}]})[0].kind
            == "text"
        )

    def test_blank_and_repeated_ids_are_dropped(self):
        models = ListedModel.from_listing(
            {"data": [{"id": ""}, {"id": "a"}, {"id": "a"}, "junk"]}
        )
        assert [m.id for m in models] == ["a"]

    def test_something_that_is_not_a_list_says_so(self):
        with pytest.raises(ProviderError):
            ListedModel.from_listing({"detail": "Not Found"})


class _Http:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def get_json(self, url, *, params=None, headers=None):
        self.calls.append((url, headers or {}))
        return self.answer


class TestAskingTheEndpoint:
    def test_it_gets_models_under_the_base_url_with_the_key(self):
        http = _Http({"data": [{"id": "m", "kind": "image"}]})
        provider = OpenAICompatibleProvider(
            api_key="tok", base_url="https://h/v1/", http=http
        )

        assert provider.list_models() == [ListedModel("m", "image")]
        url, headers = http.calls[0]
        assert url == "https://h/v1/models"
        assert headers.get("Authorization") == "Bearer tok"


class TestTheKeysCardOp:
    """The controller op, with the background runner made synchronous."""

    def _controller(self, config_dir, monkeypatch, provider_answer):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader
        from omnia.core.system import anki_compat
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        def run_now(
            fn, on_success=None, on_failure=None, label="", uses_collection=True
        ):
            calls.append({"uses_collection": uses_collection})
            try:
                result = fn()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        calls = []
        self.calls = calls
        monkeypatch.setattr(anki_compat, "run_in_background", run_now)
        seen = {}

        def list_models(self):
            seen["base_url"], seen["api_key"] = self._base_url, self._api_key
            seen["http"] = self._http
            seen.setdefault("tried", []).append(self._base_url)
            if isinstance(provider_answer, Exception):
                raise provider_answer
            if callable(provider_answer):
                return provider_answer(self._base_url)
            return provider_answer

        monkeypatch.setattr(OpenAICompatibleProvider, "list_models", list_models)
        evals = []
        ctx = types.SimpleNamespace(
            repo=ConfigRepository(ConfigLoader(config_dir)),
            eval_js=evals.append,
            friendly=lambda exc, prefix: f"{prefix}: {exc}",
        )
        return keys_controllers(ctx), evals, seen

    @staticmethod
    def _pushed(evals):
        match = re.fullmatch(r"window\.__snEndpointModels\((.*?), (.*)\);", evals[-1])
        return json.loads(match.group(1)), json.loads(match.group(2))

    def test_models_come_back_split_by_kind(self, config_dir, monkeypatch):
        answer = [
            ListedModel("omnia-local"),
            ListedModel("sdxl-turbo", "image"),
            ListedModel("whisper-small.en", "stt"),
        ]
        controller, evals, _ = self._controller(config_dir, monkeypatch, answer)

        controller.on_list_endpoint_models(
            {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "tok"}
        )

        assert self._pushed(evals) == (
            "custom:gpu",
            {
                "text": ["omnia-local"],
                "image": ["sdxl-turbo"],
                "stt": ["whisper-small.en"],
                "tts": [],
                "embeddings": [],
                "ocr": [],
                "vad": [],
            },
        )

    def test_a_stock_listing_is_split_by_the_model_names(self, config_dir, monkeypatch):
        """A stock OpenAI-compatible server names no kind: its whisper and tts models are
        guessed from their ids, as the pickers do, instead of all counting as text."""
        answer = [
            ListedModel("llama3"),
            ListedModel("whisper-1"),
            ListedModel("tts-1"),
            ListedModel("sdxl-turbo"),
        ]
        controller, evals, _ = self._controller(config_dir, monkeypatch, answer)

        controller.on_list_endpoint_models(
            {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "tok"}
        )

        assert self._pushed(evals)[1] == {
            "text": ["llama3"],
            "image": ["sdxl-turbo"],
            "stt": ["whisper-1"],
            "tts": ["tts-1"],
            "embeddings": [],
            "ocr": [],
            "vad": [],
        }

    def test_what_is_typed_is_used_before_it_is_saved(self, config_dir, monkeypatch):
        controller, _evals, seen = self._controller(config_dir, monkeypatch, [])
        controller.on_list_endpoint_models(
            {
                "provider": "openai_compatible",
                "base_url": "https://typed/v1",
                "api_key": "typed",
            }
        )
        assert (seen["base_url"], seen["api_key"]) == ("https://typed/v1", "typed")

    def test_it_never_runs_on_the_collection_thread(self, config_dir, monkeypatch):
        """A GET that can hang to a socket timeout must not queue reviewing and syncing behind
        it, nor put Anki's modal progress over the whole app."""
        controller, _evals, _ = self._controller(config_dir, monkeypatch, [])

        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h/v1", "api_key": "k"}
        )

        assert self.calls == [{"uses_collection": False}]

    def test_an_automatic_load_gives_up_fast_and_a_click_is_patient(
        self, config_dir, monkeypatch
    ):
        """Opening a tab must not wait out a dead tunnel; pressing the button may wait for a
        server that is waking up."""
        controller, _evals, seen = self._controller(config_dir, monkeypatch, [])

        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h/v1", "api_key": "k", "auto": True}
        )
        quick = seen["http"]
        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h/v1", "api_key": "k"}
        )
        patient = seen["http"]

        assert quick._timeout <= 10 and quick._retry.max_attempts == 1
        assert patient._timeout > quick._timeout

    def test_a_missing_url_is_said_plainly_and_nothing_is_asked(
        self, config_dir, monkeypatch
    ):
        controller, evals, seen = self._controller(config_dir, monkeypatch, [])

        controller.on_list_endpoint_models(
            {"provider": "custom:gpu", "base_url": "", "api_key": "t"}
        )

        assert "Base URL" in self._pushed(evals)[1]["error"]
        assert seen == {}

    def test_a_failure_carries_the_reason(self, config_dir, monkeypatch):
        controller, evals, _ = self._controller(
            config_dir,
            monkeypatch,
            ProviderError("HTTP 401: invalid or missing API key"),
        )

        controller.on_list_endpoint_models(
            {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "bad"}
        )

        assert "401" in self._pushed(evals)[1]["error"]

    def test_a_bare_server_address_finds_its_models_under_v1(
        self, config_dir, monkeypatch
    ):
        """The address alone is the commonest slip: the listing is tried once more under /v1,
        and the card is handed the address that worked, so it is the one that gets saved.
        """

        def answer(base_url):
            if base_url == "https://h":
                raise ProviderError("HTTP 404 from https://h/models", status_code=404)
            return [ListedModel("qwen"), ListedModel("sdxl-turbo", "image")]

        controller, evals, seen = self._controller(config_dir, monkeypatch, answer)
        controller.on_list_endpoint_models(
            {"provider": "custom:gpu", "base_url": "https://h", "api_key": "t"}
        )

        assert seen["tried"] == ["https://h", "https://h/v1"]
        assert self._pushed(evals)[1] == {
            "text": ["qwen"],
            "image": ["sdxl-turbo"],
            "stt": [],
            "tts": [],
            "embeddings": [],
            "ocr": [],
            "vad": [],
            "base_url": "https://h/v1",
        }

    def test_an_address_with_a_path_is_not_second_guessed(
        self, config_dir, monkeypatch
    ):
        controller, evals, seen = self._controller(
            config_dir,
            monkeypatch,
            ProviderError("HTTP 404 from https://h/api/models", status_code=404),
        )
        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h/api", "api_key": "t"}
        )

        assert seen["tried"] == ["https://h/api"]
        assert "404" in self._pushed(evals)[1]["error"]

    def test_only_a_404_is_tried_again_under_v1(self, config_dir, monkeypatch):
        """A refused token is refused wherever the API lives: asking twice would only double
        the wait and the failed-token count."""
        controller, _evals, seen = self._controller(
            config_dir,
            monkeypatch,
            ProviderError("HTTP 401: invalid or missing API key", status_code=401),
        )
        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h", "api_key": "bad"}
        )

        assert seen["tried"] == ["https://h"]

    def test_when_v1_does_not_help_the_address_typed_is_the_one_explained(
        self, config_dir, monkeypatch
    ):
        def answer(base_url):
            raise ProviderError(f"HTTP 404 from {base_url}/models", status_code=404)

        controller, evals, seen = self._controller(config_dir, monkeypatch, answer)
        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h", "api_key": "t"}
        )

        assert seen["tried"] == ["https://h", "https://h/v1"]
        error = self._pushed(evals)[1]["error"]
        assert "https://h/models" in error and "/v1" not in error

    def test_a_profile_close_during_the_first_ask_skips_the_second(
        self, config_dir, monkeypatch
    ):
        """Anki waits for this op before it finishes closing: one round trip, not two."""
        from omnia.core.system.concurrency import shutdown
        from omnia.gui.intelligence.settings.controllers import endpoints

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(endpoints, "SHUTDOWN", registry)

        def answer(base_url):
            registry.cancel_all()  # the profile closes while the server is asked
            raise ProviderError(f"HTTP 404 from {base_url}/models", status_code=404)

        controller, _evals, seen = self._controller(config_dir, monkeypatch, answer)
        controller.on_list_endpoint_models(
            {"provider": "p", "base_url": "https://h", "api_key": "t"}
        )

        assert seen["tried"] == ["https://h"]


#: An endpoint's card as Python sends it: its address, key and three model fields.
def _endpoint_card(text: str = "", image: str = "", stt: str = "") -> dict:
    return {
        "id": "custom:gpu",
        "label": "gpu",
        "custom": True,
        "fields": [
            {
                "key": "base_url",
                "label": "Base URL",
                "type": "text",
                "value": "https://h",
            },
            {"key": "api_key", "label": "API key", "type": "secret", "value": ""},
            {
                "key": "text_model",
                "label": "Text model",
                "type": "model",
                "value": text,
            },
            {
                "key": "image_model",
                "label": "Image model",
                "type": "model",
                "value": image,
            },
            {
                "key": "stt_model",
                "label": "Speech model",
                "type": "model",
                "value": stt,
            },
        ],
    }


#: The Keys tab drawn by the shipped page script, over the save-bar test's elements; each node
#: gets a dataset that writes its data-* attribute, as a browser's does (the card finds its
#: fields by them).
_KEYS = """
const _plainCreate = document.createElement;
document.createElement = function (tag) {
  const node = _plainCreate(tag);
  node.dataset = new Proxy({}, {set: function (all, key, value) {
    all[key] = value;
    node.setAttribute("data-" + key.replace(/[A-Z]/g, function (c) {
      return "-" + c.toLowerCase(); }), value);
    return true;
  }});
  return node;
};
function drawKeys(card) { reply = {providers: [card]}; tab("keys"); }
function card() { return document.querySelector(".sn-key-card"); }
function field(key) {
  return card().querySelectorAll(".sn-key-input").filter(function (n) {
    return n.dataset.key === key;
  })[0];
}
function listed(key) {
  return field(key).children.map(function (o) { return o.textContent; });
}
function note() { return card().querySelector(".sn-key-models-note"); }
"""


class TestTheCardOffersWhatWasListed:
    """The page half: the shipped Keys tab, its model fields lists of what the endpoint serves."""

    @pytest.fixture(scope="class")
    def script(self) -> str:
        from omnia.gui.intelligence.settings.document import build_ai_settings_html

        page = build_ai_settings_html(dark=False, catalog={}, tab="text", account={})
        scripts = page.split("<script>")[1:]
        return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)

    def _run(self, run_in_page, script, card: dict, *steps: str) -> list:
        from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

        return run_in_page(
            _PAGE, script, _KEYS, f"drawKeys({json.dumps(card)});", *steps
        )

    def test_each_model_field_is_a_list_never_a_box_and_asks_when_drawn(
        self, run_in_page, script
    ):
        (state,) = self._run(
            run_in_page,
            script,
            _endpoint_card(text="my-model"),
            "out.push({tags: ['text_model', 'image_model', 'stt_model'].map(function (k) {"
            " return field(k).tagName; }), loading: listed('text_model'),"
            " asked: sent('list_endpoint_models').length,"
            " buttons: card().querySelectorAll('button').filter(function (b) {"
            "   return b.textContent.indexOf('\u21bb') >= 0; }).length});",
        )
        assert state == {
            "tags": ["SELECT", "SELECT", "SELECT"],
            "loading": ["(not set)", "my-model (saved)", "Loading models…"],
            "asked": 1,
            "buttons": 0,
        }

    def test_each_field_is_offered_the_models_of_its_kind(self, run_in_page, script):
        (state,) = self._run(
            run_in_page,
            script,
            _endpoint_card(),
            "window.__snEndpointModels('custom:gpu', {text: ['omnia-local', 'qwen'],"
            " image: ['sdxl-turbo'], stt: ['whisper-small.en']});"
            "out.push({text: listed('text_model'), image: listed('image_model'),"
            " stt: listed('stt_model'), values: [field('text_model').value,"
            " field('image_model').value, field('stt_model').value]});",
        )
        assert state == {
            "text": ["(not set)", "omnia-local", "qwen"],
            "image": ["(not set)", "sdxl-turbo"],
            "stt": ["(not set)", "whisper-small.en"],
            # An empty text or image field starts on the first listed; speech is never picked.
            "values": ["omnia-local", "sdxl-turbo", ""],
        }

    def test_a_model_the_server_does_not_list_stays_and_is_named(
        self, run_in_page, script
    ):
        (state,) = self._run(
            run_in_page,
            script,
            _endpoint_card(image="gpt-image-1"),
            "window.__snEndpointModels('custom:gpu', {text: ['qwen'], image: ['sdxl-turbo']});"
            "out.push({image: listed('image_model'), value: field('image_model').value,"
            " note: note().textContent});",
        )
        assert state["image"] == ["(not set)", "sdxl-turbo", "gpt-image-1 (saved)"]
        assert state["value"] == "gpt-image-1"
        assert "gpt-image-1 is not on this server" in state["note"]

    def test_a_failure_is_a_muted_line_and_opening_the_list_asks_again(
        self, run_in_page, script
    ):
        (state,) = self._run(
            run_in_page,
            script,
            _endpoint_card(text="my-model"),
            "window.__snEndpointModels('custom:gpu', {error: 'Could not list models: HTTP 404'});"
            "const failed = listed('text_model');"
            "const line = field('text_model').children[2];"
            "const errorNote = [note().textContent, note().className];"
            # Opened at once after the card asked: within the gap, nothing is asked.
            "fire(field('text_model'), 'mousedown');"
            "const within = sent('list_endpoint_models').length;"
            "const later = Date.now() + 5000; Date.now = function () { return later; };"
            "fire(field('text_model'), 'mousedown'); fire(field('text_model'), 'focus');"
            "out.push({failed: failed, muted: [line.disabled, line.className], note: errorNote,"
            " within: within, value: field('text_model').value,"
            " asked: sent('list_endpoint_models').length, again: listed('text_model')});",
        )
        assert state == {
            "failed": ["(not set)", "my-model (saved)", "Could not load the list"],
            "muted": [True, "sn-key-model-note"],
            "note": [
                "Could not list models: HTTP 404",
                "sn-key-models-note sn-key-models-count sn-err",
            ],
            "within": 1,
            "value": "my-model",
            "asked": 2,  # one opening (pointer and focus together) asks once
            "again": ["(not set)", "my-model (saved)", "Loading models…"],
        }

    def test_a_pick_is_what_save_sends(self, run_in_page, script):
        (fields,) = self._run(
            run_in_page,
            script,
            _endpoint_card(),
            "window.__snEndpointModels('custom:gpu', {text: ['a', 'b'], image: []});"
            "field('text_model').value = 'b'; fire(field('text_model'), 'change');"
            "reply = {ok: true};"
            "fire(card().querySelector('.sn-key-save'), 'click');"
            "out.push(sent('set_secrets')[0].data.fields.filter(function (f) {"
            " return f.type === 'model'; }));",
        )
        assert fields == [
            {"key": "text_model", "type": "model", "value": "b"},
            {"key": "image_model", "type": "model", "value": ""},
            {"key": "stt_model", "type": "model", "value": ""},
        ]

    def test_a_corrected_address_is_written_into_the_base_url_box(
        self, run_in_page, script
    ):
        (state,) = self._run(
            run_in_page,
            script,
            _endpoint_card(),
            "window.__snEndpointModels('custom:gpu', {text: ['qwen'], image: [],"
            " base_url: 'https://h/v1'});"
            "out.push({base: field('base_url').value, note: note().textContent});",
        )
        assert state["base"] == "https://h/v1" and "/v1" in state["note"]


class TestACardsRowsSayWhatTheyMean:
    """A Keys row whose name needs explaining carries an ⓘ (gui/shell/kit/web/info-marker.js)."""

    def test_a_field_with_info_gets_a_marker_and_one_without_does_not(
        self, run_in_page
    ):
        from omnia.gui.intelligence.settings.document import build_ai_settings_html
        from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

        page = build_ai_settings_html(dark=False, catalog={}, tab="text", account={})
        script = "\n".join(
            chunk.split("</script>", 1)[0] for chunk in page.split("<script>")[1:]
        )
        card = _endpoint_card()
        card["fields"][0]["info"] = "The address of the server's API."
        (state,) = run_in_page(
            _PAGE,
            script,
            _KEYS,
            f"drawKeys({json.dumps(card)});",
            "const labels = card().querySelectorAll('.sn-key-label');"
            "out.push(labels.map(function (l) {"
            " const b = l.querySelector('.omnia-im-btn');"
            " return b ? b.getAttribute('aria-label') : null; }).slice(0, 2));",
        )
        assert state == ["About “Base URL”", None]

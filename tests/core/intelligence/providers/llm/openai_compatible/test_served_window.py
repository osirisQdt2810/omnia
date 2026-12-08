"""The window an OpenAI-compatible server serves a model with (``served_window.py``), and the
provider's ``context_window`` over it: omnia-infer 0.8.1 and 0.8.2, vLLM, llama.cpp,
OpenRouter, OpenAI, and every way a read fails."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm import ContextWindow
from omnia.core.intelligence.providers.llm.openai_compatible import (
    OpenAICompatibleProvider,
    ServedWindow,
)
from omnia.core.intelligence.providers.llm.window_cache import WindowCache
from tests.conftest import FakeHttpClient

_BASE = "http://server.invalid:8080/v1"


def _server(routes):
    """A fake client answering each URL from ``routes`` (an exception is raised); else 404."""

    def respond(method, url, params, headers):
        answer = routes.get(url, ProviderError("not found", status_code=404))
        if isinstance(answer, Exception):
            raise answer
        return answer

    return FakeHttpClient(responder=respond)


def _listing(**entry):
    return {"object": "list", "data": [{"id": "other"}, {"id": "m", **entry}]}


def _provider(http, *, base_url=_BASE, model="m"):
    provider = OpenAICompatibleProvider(
        api_key="k", base_url=base_url, model=model, http=http
    )
    provider.windows = WindowCache()
    return provider


class TestTheListing:
    def test_omnia_infer_0_8_2_says_its_window(self):
        window = ServedWindow.listed(
            _listing(context_tokens=8192, max_output_tokens=0), "m"
        )

        assert window == ContextWindow(8192, 0)

    def test_omnia_infer_0_8_1_says_nothing(self):
        assert ServedWindow.listed(_listing(kind="text"), "m") == ContextWindow()

    def test_vllm_says_its_max_model_len(self):
        assert ServedWindow.listed(_listing(max_model_len=4096), "m") == ContextWindow(
            4096
        )

    def test_openrouter_says_context_and_completion_limits(self):
        window = ServedWindow.listed(
            _listing(
                context_length=128000,
                top_provider={"context_length": 128000, "max_completion_tokens": 16384},
            ),
            "m",
        )

        assert window == ContextWindow(128000, 16384)

    def test_only_the_named_models_entry_counts(self):
        payload = {"data": [{"id": "other", "context_tokens": 32768}]}

        assert ServedWindow.listed(payload, "m") == ContextWindow()

    def test_a_listing_of_another_shape_is_unknown(self):
        assert ServedWindow.listed({"data": "nope"}, "m") == ContextWindow()


class TestLlamaCppProps:
    def test_one_slots_context_is_the_window(self):
        payload = {"default_generation_settings": {"n_ctx": 8192}, "total_slots": 2}

        assert ServedWindow.props(payload) == ContextWindow(8192)

    def test_a_whole_context_is_shared_by_its_slots(self):
        assert ServedWindow.props({"n_ctx": 16384, "total_slots": 2}) == ContextWindow(
            8192
        )

    def test_props_of_another_shape_are_unknown(self):
        assert ServedWindow.props({"build_info": "b1"}) == ContextWindow()


class TestReading:
    def test_the_listing_answers_first(self):
        http = _server({f"{_BASE}/models": _listing(context_tokens=8192)})

        assert ServedWindow(http, _BASE, {}).read("m") == ContextWindow(8192)
        assert [call[1] for call in http.calls] == [f"{_BASE}/models"]

    def test_a_listing_without_a_window_asks_llama_cpp_beside_v1(self):
        http = _server(
            {
                f"{_BASE}/models": _listing(),
                "http://server.invalid:8080/props": {
                    "default_generation_settings": {"n_ctx": 4096}
                },
            }
        )

        assert ServedWindow(http, _BASE, {}).read("m") == ContextWindow(4096)

    def test_a_server_that_says_nothing_is_unknown(self):
        http = _server({f"{_BASE}/models": _listing()})

        assert ServedWindow(http, _BASE, {}).read("m") == ContextWindow()

    def test_an_unreachable_server_is_none(self):
        http = _server({f"{_BASE}/models": ProviderError("Network error")})

        assert ServedWindow(http, _BASE, {}).read("m") is None

    def test_the_providers_headers_go_with_the_read(self):
        http = _server({f"{_BASE}/models": _listing(context_tokens=8192)})

        ServedWindow(http, _BASE, {"Authorization": "Bearer k"}).read("m")

        assert http.calls[0][3] == {"Authorization": "Bearer k"}


class TestTheProvider:
    def test_it_reads_its_own_model_once(self):
        http = _server({f"{_BASE}/models": _listing(context_tokens=16384)})
        provider = _provider(http)

        assert provider.context_window() == ContextWindow(16384)
        assert provider.context_window("m") == ContextWindow(16384)
        assert len(http.calls) == 1

    def test_another_model_on_the_same_server_is_read_on_its_own(self):
        listing = {
            "data": [
                {"id": "m", "context_tokens": 16384},
                {"id": "n", "context_tokens": 8192},
            ]
        }
        provider = _provider(_server({f"{_BASE}/models": listing}))

        assert provider.context_window("n") == ContextWindow(8192)
        assert provider.context_window("m") == ContextWindow(16384)

    def test_openai_says_nothing_so_the_published_window_answers(self):
        base = "https://api.openai.com/v1"
        http = _server({f"{base}/models": {"data": [{"id": "gpt-4o-mini"}]}})

        window = _provider(http, base_url=base, model="gpt-4o-mini").context_window()

        assert window == ContextWindow(128_000, 16_384)

    def test_a_failed_read_is_unknown_and_never_raises(self):
        http = _server({f"{_BASE}/models": ProviderError("Network error")})

        assert _provider(http).context_window() == ContextWindow()

    def test_a_refused_read_is_unknown(self):
        http = _server({f"{_BASE}/models": ProviderError("no", status_code=401)})

        assert _provider(http).context_window() == ContextWindow()

    def test_no_base_url_reads_nothing(self):
        http = _server({})

        window = _provider(http, base_url="", model="gpt-4o").context_window()

        assert window == ContextWindow(128_000, 16_384) and http.calls == []

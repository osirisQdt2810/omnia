"""Gemini's context window (``gemini/api.py``, ``gemini/vertex.py``): AI Studio asks the model's
limits; Vertex, whose publisher model says none, answers from the published table."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm import ContextWindow
from omnia.core.intelligence.providers.llm.gemini.api import GeminiProvider
from omnia.core.intelligence.providers.llm.gemini.vertex import GeminiVertexProvider
from omnia.core.intelligence.providers.llm.window_cache import WindowCache
from omnia.core.intelligence.providers.token_source import StaticTokenSource
from tests.conftest import FakeHttpClient

_MODEL_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-x"


def _studio(http) -> GeminiProvider:
    provider = GeminiProvider(api_key="k", model="gemini-x", http=http)
    provider.windows = WindowCache()
    return provider


def _failing(error: ProviderError) -> FakeHttpClient:
    def respond(*_args):
        raise error

    return FakeHttpClient(responder=respond)


class TestAIStudio:
    def test_the_models_limits_are_its_window(self):
        http = FakeHttpClient(
            json={"inputTokenLimit": 1_048_576, "outputTokenLimit": 65_536}
        )

        window = _studio(http).context_window()

        assert window == ContextWindow(1_048_576, 65_536)
        [(method, url, _params, headers)] = http.calls
        assert (method, url, headers) == (
            "get_json",
            _MODEL_URL,
            {"x-goog-api-key": "k"},
        )

    def test_it_is_read_once(self):
        http = FakeHttpClient(json={"inputTokenLimit": 1000, "outputTokenLimit": 100})
        provider = _studio(http)

        provider.context_window()
        provider.context_window("gemini-x")

        assert len(http.calls) == 1

    def test_a_failed_read_falls_back_to_the_published_window(self):
        provider = GeminiProvider(
            api_key="k",
            model="gemini-3.6-flash",
            http=_failing(ProviderError("Network error")),
        )
        provider.windows = WindowCache()

        assert provider.context_window() == ContextWindow(1_048_576, 65_536)

    def test_an_unknown_model_that_cannot_be_read_is_unknown(self):
        http = _failing(ProviderError("not found", status_code=404))

        assert _studio(http).context_window("learnlm-x") == ContextWindow()


class TestVertex:
    def test_it_asks_nothing_and_answers_from_the_published_table(self):
        http = FakeHttpClient(json={"inputTokenLimit": 1})
        provider = GeminiVertexProvider(
            "project",
            model="gemini-2.5-flash",
            http=http,
            token_source=StaticTokenSource("token"),
        )
        provider.windows = WindowCache()

        assert provider.context_window() == ContextWindow(1_048_576, 65_536)
        assert http.calls == []

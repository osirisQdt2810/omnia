"""Tests for waking a runtime-served endpoint before each call (``endpoints/waking/``).

omnia-infer's endpoint (ADR-049) is a process on this machine that may not be up yet. The hub wraps
the provider of an endpoint that names its runtime, and every call asks that runtime's waker
first; the waker owns the rule (start when the learner left it running, refuse when they stopped
it). These tests pin the wrapper's forwarding and the hub's choice of what to wrap.
"""

from __future__ import annotations

import pytest

from omnia.core.components.config.models import CustomEndpointLLMSettings, LLMSettings
from omnia.core.intelligence.providers.endpoints.waking import RuntimeWakingLLMProvider
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.hub import ProviderHub
from omnia.core.intelligence.providers.hub.usage import NullUsageRecorder
from omnia.core.intelligence.providers.llm.chat import ChatMessage
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.contract import LLMProvider, PromptParts
from omnia.core.system.native_runtimes import wakers
from tests.core.intelligence.providers.hub.usage.test_recording import _TracingLLM


class _Waker:
    """Counts wakes, and records what the wrapped provider had been asked at each one."""

    def __init__(self, inner: _TracingLLM, error: Exception | None = None) -> None:
        self.inner = inner
        self.error = error
        self.seen: list[int] = []

    def wake(self) -> None:
        self.seen.append(len(self.inner.entered))
        if self.error is not None:
            raise self.error


_CALLS = {
    "context_window": lambda p: p.context_window("m"),
    "generate_text": lambda p: p.generate_text("hi"),
    "generate_text_with_usage": lambda p: p.generate_text_with_usage("hi"),
    "generate_cached_text": lambda p: p.generate_cached_text(PromptParts("a", "b")),
    "generate_json": lambda p: p.generate_json(PromptParts("a", "b"), schema={}),
    "generate_image": lambda p: p.generate_image("hi"),
    "generate_image_with_usage": lambda p: p.generate_image_with_usage("hi"),
    "stream_text": lambda p: list(p.stream_text(PromptParts("a", "b"))),
    "chat_with_tools": lambda p: p.chat_with_tools([ChatMessage.user("a")], []),
    "stream_chat_with_tools": lambda p: list(
        p.stream_chat_with_tools([ChatMessage.user("a")], [])
    ),
}


def _public_methods() -> set[str]:
    return {
        name
        for name in dir(LLMProvider)
        if not name.startswith("_")
        and name != "from_config"
        and callable(getattr(LLMProvider, name, None))
    }


class TestRuntimeWakingLLMProvider:
    def test_every_public_method_of_the_interface_is_covered_here(self):
        assert _public_methods() == set(_CALLS)

    @pytest.mark.parametrize("method", sorted(_CALLS))
    def test_each_call_wakes_first_then_reaches_the_same_method(self, method):
        inner = _TracingLLM()
        waker = _Waker(inner)

        _CALLS[method](RuntimeWakingLLMProvider(inner, waker))

        assert waker.seen == [0]  # woken before the wrapped provider was entered
        assert inner.entered == [method]

    @pytest.mark.parametrize("method", sorted(set(_CALLS) - {"context_window"}))
    def test_a_refused_wake_sends_nothing(self, method):
        inner = _TracingLLM()
        waker = _Waker(inner, ProviderError("omnia-infer is stopped"))

        with pytest.raises(ProviderError, match="stopped"):
            _CALLS[method](RuntimeWakingLLMProvider(inner, waker))

        assert inner.entered == []

    def test_a_refused_wake_reads_the_window_as_unknown_without_asking(self):
        inner = _TracingLLM()
        waker = _Waker(inner, ProviderError("omnia-infer is stopped"))

        window = RuntimeWakingLLMProvider(inner, waker).context_window("m")

        assert window == ContextWindow() and inner.entered == []

    def test_a_stream_wakes_only_when_it_is_read(self):
        inner = _TracingLLM()
        waker = _Waker(inner)

        stream = RuntimeWakingLLMProvider(inner, waker).stream_text(
            PromptParts("a", "b")
        )
        assert waker.seen == []
        list(stream)

        assert waker.seen == [0]

    def test_name_and_requires_api_are_the_wrapped_providers(self):
        inner = _TracingLLM()

        wrapped = RuntimeWakingLLMProvider(inner, _Waker(inner))

        assert (wrapped.name, wrapped.requires_api) == (inner.name, inner.requires_api)

    def test_supports_tools_is_the_wrapped_providers(self):
        inner = _TracingLLM()
        inner.supports_tools = True  # type: ignore[misc]

        assert RuntimeWakingLLMProvider(inner, _Waker(inner)).supports_tools is True


@pytest.fixture
def _registered():
    """Registers a counting waker for ``omnia_infer``, removed again after the test."""
    calls: list[str] = []

    class _Counting:
        def wake(self) -> None:
            calls.append("wake")

    wakers.register_runtime_waker("omnia_infer", _Counting())
    yield calls
    wakers.unregister_runtime_waker("omnia_infer")


def _hub(runtime: str, base_url: str = "http://127.0.0.1:1/v1") -> ProviderHub:
    llm = LLMSettings(
        provider="custom:local",
        custom={
            "local": CustomEndpointLLMSettings(
                base_url=base_url,
                api_key="k",
                text_model="m",
                runtime=runtime,
            )
        },
    )
    return ProviderHub(llm, None, recorder=NullUsageRecorder())


class TestTheHubWrapsOnlyRuntimeEndpoints:
    def test_an_endpoint_of_a_registered_runtime_is_woken(self, _registered):
        provider = _hub("omnia_infer").llm()

        assert isinstance(provider._wrapped, RuntimeWakingLLMProvider)

    def test_an_ordinary_endpoint_is_not_wrapped(self, _registered):
        provider = _hub("").llm()

        assert not isinstance(provider._wrapped, RuntimeWakingLLMProvider)

    def test_a_runtime_without_a_waker_is_used_as_it_is(self):
        provider = _hub("some_other_runtime").llm()

        assert not isinstance(provider._wrapped, RuntimeWakingLLMProvider)


@pytest.fixture
def _serving():
    """A waker for ``omnia_infer`` that serves port 8771 on this computer (ADR-068)."""
    calls: list[str] = []

    class _Serving:
        def wake(self) -> None:
            calls.append("wake")

        def serves(self, base_url: str) -> bool:
            return base_url.startswith("http://127.0.0.1:8771")

    wakers.register_runtime_waker("omnia_infer", _Serving())
    yield calls
    wakers.unregister_runtime_waker("omnia_infer")


class TestTheHubWakesAnEndpointAtTheRuntimesAddress:
    """No endpoint is registered for the runtime: the learner adds one at its address."""

    def test_a_learners_endpoint_at_its_address_wakes_it_before_each_call(
        self, _serving
    ):
        provider = _hub("", "http://127.0.0.1:8771/v1").llm()

        assert isinstance(provider._wrapped, RuntimeWakingLLMProvider)

    def test_an_endpoint_elsewhere_is_used_as_it_is(self, _serving):
        provider = _hub("", "http://127.0.0.1:9999/v1").llm()

        assert not isinstance(provider._wrapped, RuntimeWakingLLMProvider)

    def test_a_waker_that_cannot_say_where_it_serves_wakes_only_its_name(
        self, _registered
    ):
        assert wakers.endpoint_waker("", "http://127.0.0.1:8771/v1") is None
        assert wakers.endpoint_waker("omnia_infer", "") is not None


class TestTheWakerRegistry:
    def test_a_registration_replaces_the_previous_one(self):
        first, second = object(), object()
        try:
            wakers.register_runtime_waker("r", first)  # type: ignore[arg-type]
            wakers.register_runtime_waker("r", second)  # type: ignore[arg-type]

            assert wakers.runtime_waker("r") is second
        finally:
            wakers.unregister_runtime_waker("r")

        assert wakers.runtime_waker("r") is None

    def test_an_empty_name_has_no_waker(self):
        assert wakers.runtime_waker("") is None

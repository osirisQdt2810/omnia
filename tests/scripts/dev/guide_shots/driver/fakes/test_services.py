"""Tests for ``CannedServices``: a shot runs on canned providers, and leaves the real ones behind.

The registries are the real ones: a provider class left swapped, a runtime's waker left away or
the canned name left registered would show in every settings picture taken after the shot.
"""

from __future__ import annotations

import threading
from typing import Any

from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.providers.stt.registry import STT_REGISTRY
from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY
from omnia.core.system.native_runtimes.wakers import RUNTIME_WAKERS, endpoint_waker
from scripts.dev.guide_shots.driver.fakes import CANNED, CannedServices
from scripts.dev.guide_shots.driver.fakes.providers import CannedProvider

_REGISTRIES = (LLM_REGISTRY, TTS_REGISTRY, STT_REGISTRY)


class _Need:
    def __init__(self, kind: str) -> None:
        self.kind = kind


class _Plugin:
    id = "smart_notes"
    ai_needs = (_Need("text"), _Need("tts"))


class _TtsSettings:
    provider = "edge_tts"


class _Repo:
    def __init__(self) -> None:
        self.choices: dict[tuple[str, str], AIChoice] = {}
        self.tts = "edge_tts"

    def set_ai_choice(self, plugin_id: str, kind: str, choice: AIChoice) -> None:
        self.choices[(plugin_id, kind)] = choice

    def tts_settings(self) -> Any:
        return _TtsSettings()

    def set_active_tts(self, provider: str) -> None:
        self.tts = provider


class _Cache:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: dict[str, dict[Any, Any]] = {"llm": {"key": object()}}


class _Hub:
    def __init__(self) -> None:
        self._cache = _Cache()


class _Manager:
    def __init__(self) -> None:
        self.config = _Repo()
        self._providers = _Hub()

    def plugins(self) -> list[Any]:
        return [_Plugin()]

    def is_active(self, plugin_id: str) -> bool:
        return True


def _snapshot() -> list[dict[str, type[Any]]]:
    return [dict(registry._classes) for registry in _REGISTRIES]


class TestAShot:
    def test_every_registered_provider_is_shadowed_then_put_back(self):
        before, wakers = _snapshot(), dict(RUNTIME_WAKERS)
        manager = _Manager()
        canned = CannedServices(manager)

        canned.shadow()
        during = _snapshot()
        canned.withdraw()

        for real, shadowed in zip(before, during, strict=True):
            assert set(real) == set(shadowed)
            for name, cls in shadowed.items():
                assert issubclass(cls, real[name]) and issubclass(cls, CannedProvider)
        assert _snapshot() == before
        assert dict(RUNTIME_WAKERS) == wakers
        assert manager._providers._cache._entries == {}

    def test_a_runtimes_waker_sleeps_but_still_knows_its_address(self):
        started: list[str] = []

        class _Runtime:
            def wake(self) -> None:
                started.append("wake")

            def serves(self, base_url: str) -> bool:
                return base_url == "http://localhost:8765/v1"

        real = _Runtime()
        RUNTIME_WAKERS["guide_shot_runtime"] = real
        canned = CannedServices(_Manager())
        try:
            canned.shadow()
            waker = endpoint_waker("", "http://localhost:8765/v1")
            assert waker is not None and waker is not real
            waker.wake()
            assert endpoint_waker("", "http://localhost:9/v1") is None
            canned.withdraw()

            assert started == []
            assert RUNTIME_WAKERS["guide_shot_runtime"] is real
        finally:
            RUNTIME_WAKERS.pop("guide_shot_runtime", None)

    def test_one_shadow_per_real_class_so_a_family_stays_one_class(self):
        manager = _Manager()
        canned = CannedServices(manager)
        canned.shadow()
        try:
            classes = LLM_REGISTRY._classes
            assert classes["openai"] is classes["openrouter"]
        finally:
            canned.withdraw()

    def test_a_shot_outside_the_settings_window_is_routed_and_unrouted(self):
        manager = _Manager()
        canned = CannedServices(manager)

        canned.shadow()
        canned.route()
        routed = dict(manager.config.choices)
        registered = CANNED in LLM_REGISTRY._classes
        canned.withdraw()

        assert routed == {("smart_notes", "text"): AIChoice(CANNED, "")}
        assert registered and manager.config.tts == "edge_tts"
        assert manager.config.choices == {("smart_notes", "text"): AIChoice()}
        assert all(CANNED not in registry._classes for registry in _REGISTRIES)

    def test_the_assistants_model_choice_is_put_back(self):
        manager = _Manager()
        canned = CannedServices(manager)

        canned.answer_as("openrouter", "openai/gpt-4o-mini", "An answer [S1].")
        chosen = manager.config.choices[("assistant", "text")]
        canned.withdraw()

        assert chosen == AIChoice("openrouter", "openai/gpt-4o-mini")
        assert manager.config.choices[("assistant", "text")] == AIChoice()

    def test_replies_and_speech_last_one_shot(self):
        canned = CannedServices(_Manager())
        canned.add_reply("a meaning", match="definition")
        canned.add_reply("anything else")

        assert CannedProvider.script.reply_to("a definition of x") == "a meaning"
        assert CannedProvider.script.reply_to("x") == "anything else"
        canned.withdraw()
        assert CannedProvider.script.replies == []

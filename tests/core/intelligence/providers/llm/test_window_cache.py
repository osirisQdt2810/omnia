"""Each model's window, read once per process (``providers/llm/window_cache.py``)."""

from __future__ import annotations

from omnia.core.intelligence.providers.llm import ContextWindow
from omnia.core.intelligence.providers.llm.window_cache import (
    WINDOW_READ_TIMEOUT_S,
    WindowCache,
)


class _Reads:
    """Answers each read with the next of ``answers``; counts the reads."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.count = 0

    def __call__(self):
        self.count += 1
        return self.answers.pop(0)


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class TestWindowCache:
    def test_a_window_is_read_once_per_key(self):
        cache = WindowCache()
        reads = _Reads(ContextWindow(8192))

        first = cache.get(("p", "m"), reads)
        second = cache.get(("p", "m"), reads)

        assert first == second == ContextWindow(8192) and reads.count == 1

    def test_each_key_is_read_on_its_own(self):
        cache = WindowCache()
        reads = _Reads(ContextWindow(8192), ContextWindow(16384))

        assert cache.get(("p", "a"), reads) == ContextWindow(8192)
        assert cache.get(("p", "b"), reads) == ContextWindow(16384)

    def test_a_server_that_does_not_say_is_not_asked_again(self):
        cache = WindowCache()
        reads = _Reads(ContextWindow())

        cache.get("k", reads)
        cache.get("k", reads)

        assert reads.count == 1

    def test_an_unreachable_server_is_unknown_and_asked_again_later(self):
        clock = _Clock()
        cache = WindowCache(retry_after_s=300, clock=clock)
        reads = _Reads(None, ContextWindow(8192))

        assert cache.get("k", reads) == ContextWindow()
        clock.now = 299
        assert cache.get("k", reads) == ContextWindow()
        assert reads.count == 1
        clock.now = 300
        assert cache.get("k", reads) == ContextWindow(8192)
        assert reads.count == 2


class TestBounded:
    def test_a_client_that_can_be_bounded_is(self):
        class _Client:
            def with_timeout(self, seconds):
                return ("bounded", seconds)

        assert WindowCache.bounded(_Client()) == ("bounded", WINDOW_READ_TIMEOUT_S)

    def test_a_fake_without_it_is_used_as_it_is(self):
        fake = object()

        assert WindowCache.bounded(fake) is fake

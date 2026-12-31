"""Tests for remembering an answer: exactly the question that produced it, and not for ever."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from omnia.core.intelligence.answers import AnswerCache


class _Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def tick(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def cache(clock):
    store: dict = {}

    def read() -> dict:
        return store

    def write(new: dict) -> None:
        store.clear()
        store.update(new)

    return AnswerCache(read, write, clock=clock, max_entries=3, max_age=100.0)


@dataclass(frozen=True)
class _Question:
    """A feature's key, as small as one can be."""

    text: str

    def digest(self) -> str:
        return f"q:{self.text}"


def _key(text: str = "I have went.") -> _Question:
    return _Question(text)


class TestRememberingAnAnswer:
    def test_what_went_in_comes_back(self, cache):
        cache.put(_key(), {"rewritten": "I have gone."})

        assert cache.get(_key()).payload == {"rewritten": "I have gone."}

    def test_a_question_never_asked_is_absent(self, cache):
        assert cache.get(_key("something else")) is None


class TestItDoesNotGrowForEver:
    def test_the_oldest_go_first(self, cache, clock):
        for name in ("a", "b", "c"):
            cache.put(_key(name), {"rewritten": name})
            clock.tick(1)

        cache.put(_key("d"), {"rewritten": "d"})

        assert cache.get(_key("a")) is None
        assert cache.get(_key("d")).payload == {"rewritten": "d"}
        assert len(cache) == 3

    def test_an_old_answer_is_re_asked_rather_than_shown(self, cache, clock):
        # Advice a month old came from a model and a prompt that may both have changed. A stale
        # correction that still renders is one the user acts on.
        cache.put(_key(), {"rewritten": "old"})

        clock.tick(101)

        assert cache.get(_key()) is None

    def test_an_expired_answer_is_actually_removed_not_just_hidden(self, cache, clock):
        cache.put(_key(), {"rewritten": "old"})
        clock.tick(101)

        cache.get(_key())

        assert len(cache) == 0

    def test_an_entry_with_an_unreadable_timestamp_is_not_trusted(self, clock):
        store = {"whatever": {"at": "the day before", "payload": {"rewritten": "x"}}}
        cache = AnswerCache(
            lambda: store, lambda new: store.clear() or store.update(new), clock=clock
        )

        assert cache.get(_key("x")) is None


class TestWhenTheStoreMisbehaves:
    def test_a_cache_that_cannot_be_read_does_not_stop_a_correction(self, clock):
        def read():
            raise RuntimeError("the config is a directory")

        cache = AnswerCache(read, lambda _: None, clock=clock)

        assert cache.get(_key()) is None  # not an exception

    def test_a_cache_that_cannot_be_written_does_not_either(self, clock):
        def write(_store):
            raise RuntimeError("read-only filesystem")

        cache = AnswerCache(dict, write, clock=clock)

        cache.put(_key(), {"rewritten": "x"})  # must not raise

    def test_a_store_holding_something_that_is_not_a_map_is_ignored(self, clock):
        cache = AnswerCache(lambda: ["not", "a", "map"], lambda _: None, clock=clock)

        assert cache.get(_key()) is None

    def test_an_entry_that_is_not_a_correction_is_ignored(self, clock):
        store = {_key().digest(): "a string, somehow"}
        cache = AnswerCache(lambda: store, lambda _: None, clock=clock)

        assert cache.get(_key()) is None

    def test_an_entry_written_before_this_still_reads(self, clock):
        # Entries stored by an older build have no "text". They fall back to the phrase in hand,
        # which is what they were written under, and age out on their own — nothing migrates.
        store = {_key().digest(): {"at": clock(), "payload": {"rewritten": "x"}}}
        cache = AnswerCache(
            lambda: store, lambda new: store.clear() or store.update(new), clock=clock
        )

        remembered = cache.get(_key())

        assert remembered.payload == {"rewritten": "x"}
        assert remembered.text == ""

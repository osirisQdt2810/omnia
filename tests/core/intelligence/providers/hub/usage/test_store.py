"""Where usage is kept (``core/intelligence/providers/hub/usage/store``)."""

from __future__ import annotations

from omnia.core.intelligence.providers.hub.usage import (
    BufferedUsageRecorder,
    CollectionUsageStore,
    JsonUsageStore,
)


def _inline(cb):
    """A synchronous ``schedule_main`` that runs the flush immediately (main-thread stand-in)."""
    cb()


class TestJsonUsageStore:
    def test_round_trips_rows(self, tmp_path):
        store = JsonUsageStore(tmp_path / "usage.json")
        store.save({"k": {"calls": 3}})
        assert JsonUsageStore(tmp_path / "usage.json").load() == {"k": {"calls": 3}}

    def test_missing_and_corrupt_load_empty(self, tmp_path):
        assert JsonUsageStore(tmp_path / "nope.json").load() == {}
        path = tmp_path / "usage.json"
        path.write_text("not json{", encoding="utf-8")
        assert JsonUsageStore(path).load() == {}


class _FakeCol:
    """A minimal fake collection exposing ``get_config``/``set_config`` over an in-memory dict."""

    def __init__(self) -> None:
        self._config: dict = {}

    def get_config(self, key: str, default: object = None) -> object:
        return self._config.get(key, default)

    def set_config(self, key: str, value: object) -> None:
        self._config[key] = value


def _aggregate_row(**over) -> dict:
    """A full aggregate row with the nine persisted fields, overridable per test."""
    row = {
        "kind": "text",
        "provider": "gemini",
        "model": "m",
        "calls": 3,
        "in_chars": 30,
        "out_chars": 12,
        "in_tokens": 40,
        "out_tokens": 9,
        "last_used_ts": 123.5,
    }
    row.update(over)
    return row


class TestCollectionUsageStore:
    def test_round_trips_the_full_aggregate(self):
        col = _FakeCol()
        store = CollectionUsageStore(col_provider=lambda: col)
        data = {"text|gemini|m": _aggregate_row()}
        assert store.save(data) is True
        # A fresh store over the SAME collection reads back the identical aggregate.
        assert CollectionUsageStore(col_provider=lambda: col).load() == data

    def test_save_replaces_the_whole_map(self):
        # col.set_config stores the FULL aggregate; the buffered recorder always saves the full
        # map (rows are only ever added/updated), so a save is a plain replace.
        col = _FakeCol()
        store = CollectionUsageStore(col_provider=lambda: col)
        store.save({"text|g|a": _aggregate_row(provider="g", model="a")})
        store.save(
            {
                "text|g|a": _aggregate_row(provider="g", model="a"),
                "sound|g|b": _aggregate_row(kind="sound", provider="g", model="b"),
            }
        )
        assert set(store.load().keys()) == {"text|g|a", "sound|g|b"}

    def test_save_updates_an_existing_key_in_place(self):
        col = _FakeCol()
        store = CollectionUsageStore(col_provider=lambda: col)
        store.save({"text|g|m": _aggregate_row(calls=1)})
        store.save({"text|g|m": _aggregate_row(calls=5)})
        loaded = store.load()
        assert list(loaded.keys()) == ["text|g|m"]
        assert loaded["text|g|m"]["calls"] == 5

    def test_preserves_in_and_out_tokens(self):
        col = _FakeCol()
        store = CollectionUsageStore(col_provider=lambda: col)
        store.save({"text|g|m": _aggregate_row(in_tokens=42, out_tokens=8)})
        row = store.load()["text|g|m"]
        assert row["in_tokens"] == 42 and row["out_tokens"] == 8

    def test_malformed_persisted_data_loads_empty(self):
        # A non-dict under the key (or junk entries) is tolerated: load() returns {}.
        col = _FakeCol()
        col.set_config(CollectionUsageStore.KEY, ["not", "a", "dict"])
        assert CollectionUsageStore(col_provider=lambda: col).load() == {}

    def test_degrades_to_empty_and_reports_not_persisted_without_a_collection(self):
        store = CollectionUsageStore(col_provider=lambda: None)
        assert (
            store.save({"text|g|m": _aggregate_row()}) is False
        )  # no-op, reports False
        assert store.load() == {}

    def test_buffered_recorder_round_trips_through_collection_store(self):
        # End-to-end: the buffered recorder folds calls and flushes into the synced col config.
        col = _FakeCol()
        rec = BufferedUsageRecorder(
            CollectionUsageStore(col_provider=lambda: col), schedule_main=_inline
        )
        rec.record(
            kind="text",
            provider="g",
            model="m",
            in_chars=5,
            out_chars=2,
            in_tokens=7,
            out_tokens=1,
        )
        reloaded = CollectionUsageStore(col_provider=lambda: col).load()["text|g|m"]
        assert reloaded["calls"] == 1
        assert reloaded["in_tokens"] == 7 and reloaded["out_tokens"] == 1

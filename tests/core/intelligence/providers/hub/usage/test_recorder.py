"""The usage recorders and the process-wide default (``core/intelligence/providers/hub/usage/recorder``)."""

from __future__ import annotations

import os

import pytest

from omnia.core.intelligence.providers.hub.usage import (
    BufferedUsageRecorder,
    JsonUsageRecorder,
    JsonUsageStore,
    NullUsageRecorder,
    default_recorder,
    flush_default_recorder,
    set_default_recorder,
)
from omnia.core.intelligence.providers.hub.usage.recorder import _fold_call


class TestJsonUsageRecorder:
    """The recorder now DELEGATES persistence to an injected :class:`JsonUsageStore`."""

    def test_round_trip_aggregates_calls_and_chars(self, tmp_path):
        clock = {"t": 100.0}
        recorder = JsonUsageRecorder(
            JsonUsageStore(tmp_path / "usage.json"), time_fn=lambda: clock["t"]
        )
        recorder.record(
            kind="text", provider="gemini", model="m", in_chars=10, out_chars=5
        )
        clock["t"] = 200.0
        recorder.record(
            kind="text", provider="gemini", model="m", in_chars=3, out_chars=7
        )
        rows = recorder.snapshot()
        assert len(rows) == 1
        row = rows[0]
        assert row["calls"] == 2
        assert row["in_chars"] == 13
        assert row["out_chars"] == 12
        assert row["last_used_ts"] == 200.0

    def test_aggregates_in_and_out_tokens(self, tmp_path):
        recorder = JsonUsageRecorder(JsonUsageStore(tmp_path / "usage.json"))
        recorder.record(
            kind="text",
            provider="gemini",
            model="m",
            in_chars=1,
            out_chars=1,
            in_tokens=40,
            out_tokens=9,
        )
        recorder.record(
            kind="text",
            provider="gemini",
            model="m",
            in_chars=1,
            out_chars=1,
            in_tokens=2,
            out_tokens=3,
        )
        row = recorder.snapshot()[0]
        assert row["in_tokens"] == 42 and row["out_tokens"] == 12

    def test_distinct_keys_are_separate_rows(self, tmp_path):
        recorder = JsonUsageRecorder(JsonUsageStore(tmp_path / "usage.json"))
        recorder.record(
            kind="text", provider="gemini", model="a", in_chars=1, out_chars=1
        )
        recorder.record(
            kind="sound", provider="gemini", model="a", in_chars=1, out_chars=1
        )
        recorder.record(
            kind="text", provider="openai", model="a", in_chars=1, out_chars=1
        )
        assert len(recorder.snapshot()) == 3

    def test_snapshot_on_missing_file_is_empty(self, tmp_path):
        recorder = JsonUsageRecorder(JsonUsageStore(tmp_path / "nope.json"))
        assert recorder.snapshot() == []

    def test_snapshot_on_corrupt_file_is_empty(self, tmp_path):
        path = tmp_path / "usage.json"
        path.write_text("not json{", encoding="utf-8")
        assert JsonUsageRecorder(JsonUsageStore(path)).snapshot() == []

    def test_dump_is_atomic_via_temp_then_replace(self, tmp_path, monkeypatch):
        # Regression (L3): the write (now the store's) must go through a temp file + os.replace so
        # a mid-write failure can't truncate the existing usage.json to nothing. Make os.replace
        # raise, then confirm the prior content survives intact (only the temp file was touched).
        path = tmp_path / "usage.json"
        recorder = JsonUsageRecorder(JsonUsageStore(path))
        recorder.record(
            kind="text", provider="gemini", model="m", in_chars=1, out_chars=1
        )
        before = path.read_text(encoding="utf-8")

        def _boom(src, dst):
            raise OSError("disk full")

        monkeypatch.setattr(os, "replace", _boom)
        with pytest.raises(OSError):
            recorder.record(
                kind="text", provider="gemini", model="m", in_chars=1, out_chars=1
            )
        assert path.read_text(encoding="utf-8") == before


class _FakeUsageStore:
    """A UsageStore that records every save and can seed an initial aggregate."""

    def __init__(self, initial: dict | None = None) -> None:
        self.saves: list[dict] = []
        self._data = dict(initial or {})

    def load(self) -> dict:
        return dict(self._data)

    def save(self, data: dict) -> None:
        self.saves.append(data)
        self._data = data


def _inline(cb):
    """A synchronous ``schedule_main`` that runs the flush immediately (main-thread stand-in)."""
    cb()


class TestFoldCall:
    """The shared aggregation helper both recorders call."""

    def test_defaults_then_increments_a_new_row(self):
        rows: dict = {}
        _fold_call(
            rows,
            kind="text",
            provider="g",
            model="m",
            in_chars=10,
            out_chars=4,
            in_tokens=3,
            out_tokens=1,
            now=99.0,
        )
        assert rows == {
            "text|g|m": {
                "kind": "text",
                "provider": "g",
                "model": "m",
                "calls": 1,
                "in_chars": 10,
                "out_chars": 4,
                "in_tokens": 3,
                "out_tokens": 1,
                "last_used_ts": 99.0,
            }
        }

    def _sound(self, rows: dict, voice: str) -> None:
        _fold_call(
            rows,
            kind="sound",
            provider="custom:home-server",
            model="kokoro-82m",
            voice=voice,
            in_chars=1,
            out_chars=2,
            in_tokens=0,
            out_tokens=0,
            now=9.0,
        )

    def test_a_sound_row_has_its_voice_in_the_row_and_in_the_key(self):
        rows: dict = {}
        for voice in ("af_heart", "af_heart", ""):
            self._sound(rows, voice)

        assert {key: (r["voice"], r["calls"]) for key, r in rows.items()} == {
            "sound|custom:home-server|kokoro-82m|af_heart": ("af_heart", 2),
            "sound|custom:home-server|kokoro-82m|": ("", 1),
        }

    def test_rows_already_stored_are_left_as_they_are(self):
        """ADR-010: an older build's row is neither rewritten nor dropped."""
        old = {"kind": "sound", "provider": "infer", "model": "af_heart", "calls": 7}
        rows = {"sound|infer|af_heart": dict(old)}
        self._sound(rows, "af_heart")

        assert rows["sound|infer|af_heart"] == old
        assert len(rows) == 2

    def test_both_recorders_aggregate_identically(self, tmp_path):
        # _fold_call parity: the same sequence yields the same rows through either recorder
        # (last_used_ts aside — Json uses time_fn, Buffered uses time.time()).
        calls = [
            {
                "kind": "text",
                "provider": "g",
                "model": "m",
                "in_chars": 3,
                "out_chars": 1,
                "in_tokens": 5,
                "out_tokens": 2,
            },
            {
                "kind": "text",
                "provider": "g",
                "model": "m",
                "in_chars": 7,
                "out_chars": 4,
                "in_tokens": 6,
                "out_tokens": 3,
            },
            {
                "kind": "sound",
                "provider": "edge",
                "model": "v",
                "in_chars": 2,
                "out_chars": 9,
            },
        ]
        json_rec = JsonUsageRecorder(
            JsonUsageStore(tmp_path / "u.json"), time_fn=lambda: 0.0
        )
        buf_rec = BufferedUsageRecorder(_FakeUsageStore(), schedule_main=_inline)
        for call in calls:
            json_rec.record(**call)
            buf_rec.record(**call)

        def _strip(rows):
            return sorted(
                ({k: v for k, v in r.items() if k != "last_used_ts"} for r in rows),
                key=lambda r: (r["kind"], r["provider"], r["model"]),
            )

        assert _strip(json_rec.snapshot()) == _strip(buf_rec.snapshot())


class TestBufferedUsageRecorder:
    def test_record_then_snapshot_and_flush_persists(self):
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=_inline)
        rec.record(kind="text", provider="gemini", model="m", in_chars=10, out_chars=5)
        rows = rec.snapshot()
        assert len(rows) == 1 and rows[0]["calls"] == 1
        assert rows[0]["in_chars"] == 10 and rows[0]["out_chars"] == 5
        # The inline scheduler flushed the aggregate to the store.
        assert store.saves and store.saves[-1]["text|gemini|m"]["calls"] == 1

    def test_aggregates_repeated_calls_on_one_key(self):
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=_inline)
        rec.record(kind="text", provider="g", model="m", in_chars=3, out_chars=1)
        rec.record(kind="text", provider="g", model="m", in_chars=7, out_chars=2)
        row = rec.snapshot()[0]
        assert row["calls"] == 2 and row["in_chars"] == 10 and row["out_chars"] == 3

    def test_aggregates_in_and_out_tokens(self):
        rec = BufferedUsageRecorder(_FakeUsageStore(), schedule_main=_inline)
        rec.record(
            kind="text",
            provider="g",
            model="m",
            in_chars=1,
            out_chars=1,
            in_tokens=40,
            out_tokens=9,
        )
        rec.record(
            kind="text",
            provider="g",
            model="m",
            in_chars=1,
            out_chars=1,
            in_tokens=2,
            out_tokens=3,
        )
        row = rec.snapshot()[0]
        assert row["in_tokens"] == 42 and row["out_tokens"] == 12

    def test_flush_is_coalesced_across_rapid_records(self):
        # A deferred scheduler queues the flush callback; only ONE should be pending across N
        # records (coalesced), so running the queue saves once with the full aggregate.
        queue: list = []
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=queue.append)
        for _ in range(5):
            rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
        assert len(queue) == 1  # coalesced: not one flush per record
        assert store.saves == []  # nothing saved until the queued flush runs
        queue[0]()  # the main-thread flush
        assert len(store.saves) == 1
        assert store.saves[0]["text|g|m"]["calls"] == 5

    def test_reschedules_after_a_flush_completes(self):
        queue: list = []
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=queue.append)
        rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
        queue.pop()()  # flush clears the pending flag
        rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
        assert len(queue) == 1  # a new flush was scheduled after the first completed

    def test_flush_now_persists_synchronously(self):
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=lambda _cb: None)  # never runs
        rec.record(
            kind="sound", provider="edge_tts", model="v", in_chars=4, out_chars=9
        )
        assert store.saves == []  # the scheduled flush never ran
        rec.flush_now()
        assert store.saves and store.saves[-1]["sound|edge_tts|v|"]["calls"] == 1

    def test_loads_initial_aggregate_from_store(self):
        store = _FakeUsageStore(
            {
                "text|g|m": {
                    "kind": "text",
                    "provider": "g",
                    "model": "m",
                    "calls": 4,
                    "in_chars": 8,
                    "out_chars": 0,
                    "in_tokens": 0,
                    "out_tokens": 0,
                    "last_used_ts": None,
                }
            }
        )
        rec = BufferedUsageRecorder(store, schedule_main=_inline)
        # The seeded row is present and further records fold onto it.
        rec.record(kind="text", provider="g", model="m", in_chars=2, out_chars=0)
        row = next(r for r in rec.snapshot() if r["calls"] == 5)
        assert row["in_chars"] == 10

    def test_schedule_failure_does_not_wedge_future_flushes(self):
        # Regression: if _schedule_main raises (e.g. no main window during teardown), the pending
        # flag must reset so a LATER record() re-schedules — otherwise the recorder wedges and
        # never flushes again. record() itself must not raise (best-effort).
        store = _FakeUsageStore()
        attempts = {"n": 0}

        def flaky(cb):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise RuntimeError("no main window")
            cb()

        rec = BufferedUsageRecorder(store, schedule_main=flaky)
        rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
        assert store.saves == []  # the failed schedule flushed nothing
        rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
        # The second record re-scheduled (flag was reset) and flushed the full aggregate.
        assert store.saves and store.saves[-1]["text|g|m"]["calls"] == 2

    def test_flush_never_raises_on_a_failing_store(self):
        class _Boom(_FakeUsageStore):
            def save(self, data):
                raise RuntimeError("store down")

        rec = BufferedUsageRecorder(_Boom(), schedule_main=_inline)
        rec.record(
            kind="text", provider="g", model="m", in_chars=1, out_chars=1
        )  # no raise


class TestFlushDefaultRecorder:
    def test_flushes_a_buffered_default(self):
        store = _FakeUsageStore()
        rec = BufferedUsageRecorder(store, schedule_main=lambda _cb: None)
        previous = default_recorder()
        set_default_recorder(rec)
        try:
            rec.record(kind="text", provider="g", model="m", in_chars=1, out_chars=1)
            flush_default_recorder()
            assert store.saves  # the teardown flush persisted the buffered rows
        finally:
            set_default_recorder(previous)

    def test_is_a_noop_for_a_non_buffering_default(self):
        previous = default_recorder()
        set_default_recorder(NullUsageRecorder())
        try:
            flush_default_recorder()  # no flush_now attribute → no-op, no raise
        finally:
            set_default_recorder(previous)

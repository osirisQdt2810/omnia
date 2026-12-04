"""Self-tracked usage: the JSON recorder, the recording provider wrappers, and hub wiring."""

from __future__ import annotations

import os

import pytest

from omnia.core.config.models import (
    LLMSettings,
    OpenAICompatibleLLMSettings,
    TTSSettings,
)
from omnia.core.providers import ProviderHub
from omnia.core.providers.llm.base import LLMProvider, PromptParts, StreamChunk
from omnia.core.providers.usage import (
    BufferedUsageRecorder,
    CollectionUsageStore,
    JsonUsageRecorder,
    JsonUsageStore,
    NullUsageRecorder,
    RecordingLLMProvider,
    RecordingTTSProvider,
    _fold_call,
    default_recorder,
    flush_default_recorder,
    set_default_recorder,
)
from tests.conftest import FakeHttpClient, FakeLLMProvider, FakeTTSProvider


class _FakeRecorder:
    """A recorder that captures the kwargs of every record() call."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def record(self, **kwargs) -> None:
        self.calls.append(kwargs)


class _RaisingRecorder:
    """A recorder that always raises — to prove recording errors are swallowed."""

    def record(self, **kwargs) -> None:
        raise RuntimeError("boom")


class _TracingLLM(FakeLLMProvider):
    """Overrides EVERY public generation method and records which ones were entered."""

    def __init__(self) -> None:
        super().__init__(text="out", image=b"PNG")
        self.entered: list[str] = []

    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        self.entered.append("generate_text")
        return self._text

    def generate_text_with_usage(
        self, prompt, *, system=None, temperature=None, max_tokens=None
    ):
        self.entered.append("generate_text_with_usage")
        return self._text, {"in": 1, "out": 1, "total": 2}

    def generate_cached_text(
        self, parts, *, system=None, temperature=None, max_tokens=None
    ):
        self.entered.append("generate_cached_text")
        return self._text, {"in": 1, "out": 1, "total": 2}

    def generate_json(
        self, parts, *, schema, system=None, temperature=None, max_tokens=None
    ):
        self.entered.append("generate_json")
        return self._text, {"in": 1, "out": 1, "total": 2}

    def stream_text(self, parts, *, system=None, temperature=None, max_tokens=None):
        self.entered.append("stream_text")
        yield StreamChunk(text=self._text, usage={"in": 1, "out": 1, "total": 2})

    def generate_image(self, prompt, *, size="1024x1024"):
        self.entered.append("generate_image")
        return self._image

    def generate_image_with_usage(self, prompt, *, size="1024x1024"):
        self.entered.append("generate_image_with_usage")
        return self._image, None


class _UsageLLM(FakeLLMProvider):
    """A fake LLM that reports exact token usage like a real provider response."""

    def __init__(self) -> None:
        super().__init__(text="hi")
        self.last_usage = {"in": 42, "out": 8, "total": 50}


class _ReturnUsageLLM(FakeLLMProvider):
    """Returns per-call usage via the ``*_with_usage`` methods while CORRUPTING the shared
    ``last_usage`` attribute — exactly as an overlapping generation on the same cached instance
    would. A wrapper that read ``last_usage`` would misattribute; one reading the return value
    stays correct.
    """

    def __init__(self, text_usage: dict, image_usage: dict, text: str = "hi") -> None:
        super().__init__(text=text, image=b"PNG")
        self._text_usage = text_usage
        self._image_usage = image_usage

    def generate_text_with_usage(
        self, prompt, *, system=None, temperature=None, max_tokens=None
    ):
        self.last_usage = {"in": 9999, "out": 9999, "total": 19998}  # a racy clobber
        return self._text, self._text_usage

    def generate_image_with_usage(self, prompt, *, size="1024x1024"):
        self.last_usage = {"in": 9999, "out": 9999, "total": 19998}  # a racy clobber
        return self._image, self._image_usage


class TestRecordsRealTokens:
    def test_wrapper_records_provider_reported_tokens(self):
        rec = _FakeRecorder()
        RecordingLLMProvider(_UsageLLM(), rec, model="m").generate_text("prompt")
        call = rec.calls[0]
        assert call["in_tokens"] == 42 and call["out_tokens"] == 8

    def test_wrapper_records_zero_tokens_when_unreported(self):
        rec = _FakeRecorder()
        RecordingLLMProvider(FakeLLMProvider(), rec, model="m").generate_text("p")
        call = rec.calls[0]
        assert call["in_tokens"] == 0 and call["out_tokens"] == 0
        assert call["in_chars"] == 1  # char fallback still recorded

    def test_every_text_method_samples_at_the_recorded_default(self):
        """A caller that names no temperature gets 0.7 — the value the wrapper has always sent.

        The wrapper's literal default overrides the per-provider configured temperature, which
        is a genuine (if narrow) bug: only a user who deliberately set another value is affected,
        because the configured default is 0.7 as well. It is pinned rather than fixed here so
        that no user's model output changes as a side effect of a throughput change; the fix is
        its own change, with a release note. All three text methods must agree, or the same field
        would sample differently depending on whether it was generated alone, from a cacheable
        prompt, or inside a K-note chunk.
        """
        seen: dict = {}

        class _Capturing(FakeLLMProvider):
            def generate_text_with_usage(self, prompt, **kwargs):
                seen.update(kwargs)
                return "out", None

            def generate_cached_text(self, parts, **kwargs):
                seen.update(kwargs)
                return "out", None

            def generate_json(self, parts, *, schema, **kwargs):
                seen.update(kwargs)
                return "out", None

            def stream_text(self, parts, **kwargs):
                seen.update(kwargs)
                yield StreamChunk(text="out")

        wrapper = RecordingLLMProvider(_Capturing(), _FakeRecorder(), model="m")

        wrapper.generate_text("prompt")
        assert seen["temperature"] == 0.7
        seen.clear()
        wrapper.generate_cached_text(PromptParts("head", "tail"))
        assert seen["temperature"] == 0.7
        seen.clear()
        wrapper.generate_json(PromptParts("head", "tail"), schema={})
        assert seen["temperature"] == 0.7
        seen.clear()
        list(wrapper.stream_text(PromptParts("head", "tail")))
        assert seen["temperature"] == 0.7

    def test_an_explicit_temperature_is_still_forwarded(self):
        seen: dict = {}

        class _Capturing(FakeLLMProvider):
            def generate_text_with_usage(self, prompt, **kwargs):
                seen.update(kwargs)
                return "out", None

        RecordingLLMProvider(_Capturing(), _FakeRecorder(), model="m").generate_text(
            "prompt", temperature=0.2
        )

        assert seen["temperature"] == 0.2

    def test_text_records_returned_usage_not_shared_last_usage(self):
        # Regression: recording must attribute THIS call's tokens (the return value), never the
        # wrapped provider's shared last_usage — a concurrent generation would clobber that.
        rec = _FakeRecorder()
        wrapped = _ReturnUsageLLM({"in": 12, "out": 3}, {"in": 5, "out": 1})
        RecordingLLMProvider(wrapped, rec, model="m").generate_text("prompt")
        call = rec.calls[0]
        assert call["in_tokens"] == 12 and call["out_tokens"] == 3

    def test_image_records_returned_usage_not_shared_last_usage(self):
        rec = _FakeRecorder()
        wrapped = _ReturnUsageLLM({"in": 12, "out": 3}, {"in": 5, "out": 1})
        RecordingLLMProvider(wrapped, rec, model="m", image_model="im").generate_image(
            "a cat"
        )
        call = rec.calls[0]
        assert call["kind"] == "image"
        assert call["in_tokens"] == 5 and call["out_tokens"] == 1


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


class TestRecordingLLMProvider:
    def test_records_text_in_and_out_chars(self):
        recorder = _FakeRecorder()
        provider = RecordingLLMProvider(
            FakeLLMProvider(text="hello"), recorder, model="m1"
        )
        result = provider.generate_text("prompt", system="sys")
        assert result == "hello"
        call = recorder.calls[0]
        assert call["kind"] == "text"
        assert call["provider"] == "fake"
        assert call["model"] == "m1"
        assert call["in_chars"] == len("prompt") + len("sys")
        assert call["out_chars"] == len("hello")

    def test_records_image_in_and_out_bytes(self):
        recorder = _FakeRecorder()
        provider = RecordingLLMProvider(
            FakeLLMProvider(image=b"PNGDATA"), recorder, model="img"
        )
        data = provider.generate_image("a cat")
        assert data == b"PNGDATA"
        call = recorder.calls[0]
        assert call["kind"] == "image"
        assert call["in_chars"] == len("a cat")
        assert call["out_chars"] == len(b"PNGDATA")

    def test_image_recorded_under_image_model_not_text_model(self):
        # Regression: an image call must be logged under the IMAGE model, never the text model —
        # otherwise the Account → Image usage table shows a text-model row (e.g. gemini-3.5-flash
        # appearing under Image). Text and image are distinct models on the same provider.
        recorder = _FakeRecorder()
        provider = RecordingLLMProvider(
            FakeLLMProvider(),
            recorder,
            model="gemini-3.5-flash",
            image_model="gemini-2.5-flash-image",
        )
        provider.generate_text("hi")
        provider.generate_image("a cat")
        text_call = next(c for c in recorder.calls if c["kind"] == "text")
        image_call = next(c for c in recorder.calls if c["kind"] == "image")
        assert text_call["model"] == "gemini-3.5-flash"
        assert image_call["model"] == "gemini-2.5-flash-image"

    def test_image_falls_back_to_text_model_when_no_image_model(self):
        recorder = _FakeRecorder()
        provider = RecordingLLMProvider(FakeLLMProvider(), recorder, model="only-model")
        provider.generate_image("a cat")
        assert recorder.calls[0]["model"] == "only-model"

    def test_blank_model_records_default_label(self):
        recorder = _FakeRecorder()
        provider = RecordingLLMProvider(FakeLLMProvider(), recorder, model="")
        provider.generate_text("p")
        assert recorder.calls[0]["model"] == "(default)"

    def test_proxies_name_and_requires_api(self):
        provider = RecordingLLMProvider(
            FakeLLMProvider(), NullUsageRecorder(), model="m"
        )
        assert provider.name == "fake"
        assert provider.requires_api is True

    def test_recording_error_does_not_break_generate(self):
        provider = RecordingLLMProvider(
            FakeLLMProvider(text="ok"), _RaisingRecorder(), model="m"
        )
        assert provider.generate_text("p") == "ok"


class TestRecordingTTSProvider:
    def test_records_sound_with_voice_as_model(self):
        recorder = _FakeRecorder()
        provider = RecordingTTSProvider(FakeTTSProvider(audio=b"audio-bytes"), recorder)
        audio = provider.synthesize("speak this", voice="alloy")
        assert audio == b"audio-bytes"
        call = recorder.calls[0]
        assert call["kind"] == "sound"
        assert call["provider"] == "fake"
        assert call["model"] == "alloy"
        assert call["in_chars"] == len("speak this")
        assert call["out_chars"] == len(b"audio-bytes")

    def test_no_voice_records_default_label(self):
        recorder = _FakeRecorder()
        provider = RecordingTTSProvider(FakeTTSProvider(), recorder)
        provider.synthesize("hi")
        assert recorder.calls[0]["model"] == "(default)"

    def test_proxies_audio_ext_and_name(self):
        provider = RecordingTTSProvider(FakeTTSProvider(), NullUsageRecorder())
        assert provider.audio_ext == "mp3"
        assert provider.name == "fake"

    def test_recording_error_does_not_break_synthesize(self):
        provider = RecordingTTSProvider(
            FakeTTSProvider(audio=b"a" * 10), _RaisingRecorder()
        )
        assert provider.synthesize("hi") == b"a" * 10


class TestProviderHubRecording:
    def _llm_settings(self) -> LLMSettings:
        return LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(
                api_key="k",
                text_model="active-model",
                image_model="active-image-model",
            ),
        )

    def test_image_call_records_under_image_model(self):
        # The hub must wire the configured image_model into the recording wrapper so an image
        # generation is logged under it, not under the text model.
        import base64

        recorder = _FakeRecorder()
        png = b"\x89PNG-bytes"
        hub = ProviderHub(
            self._llm_settings(),
            http=FakeHttpClient(
                json={"data": [{"b64_json": base64.b64encode(png).decode()}]}
            ),
            recorder=recorder,
        )
        hub.llm().generate_image("a cat")
        call = recorder.calls[0]
        assert call["kind"] == "image"
        assert call["model"] == "active-image-model"

    def test_llm_call_records_under_resolved_model(self):
        recorder = _FakeRecorder()
        hub = ProviderHub(
            self._llm_settings(),
            http=FakeHttpClient(
                json={"choices": [{"message": {"content": "hi there"}}]}
            ),
            recorder=recorder,
        )
        result = hub.llm().generate_text("prompt")
        assert result == "hi there"
        call = recorder.calls[0]
        assert call["kind"] == "text"
        assert call["model"] == "active-model"
        assert call["out_chars"] == len("hi there")

    def test_llm_override_records_under_override_model(self):
        recorder = _FakeRecorder()
        hub = ProviderHub(
            self._llm_settings(),
            http=FakeHttpClient(json={"choices": [{"message": {"content": "ok"}}]}),
            recorder=recorder,
        )
        hub.llm(model="rule-model").generate_text("p")
        assert recorder.calls[0]["model"] == "rule-model"

    def test_tts_call_records_sound(self):
        recorder = _FakeRecorder()
        hub = ProviderHub(
            self._llm_settings(),
            TTSSettings(provider="google_translate"),
            http=FakeHttpClient(data=b"ID3" + b"\x00" * 600),
            recorder=recorder,
        )
        hub.tts().synthesize("hello", lang="en")
        call = recorder.calls[0]
        assert call["kind"] == "sound"
        assert call["provider"] == "google_translate"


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
        assert store.saves and store.saves[-1]["sound|edge_tts|v"]["calls"] == 1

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


class TestRecordingProviderForwardsEveryPublicMethod:
    """Every generation method on the interface must reach the WRAPPED provider's own version.

    ``RecordingLLMProvider`` is a hand-written decorator, and a hand-written decorator loses
    things silently: ``fetch_credit`` already vanishes through it (the Account dialog reaches for
    it with ``getattr(..., None)``). The dangerous case is not a crash but a bypass — if a method
    is left to the base's default, that default runs on the WRAPPER and delegates to the
    wrapper's other methods, so a provider's own override of it is never entered. Nothing errors;
    the request simply goes out in the wrong shape (a cache marker dropped, a JSON mode ignored).

    This test enumerates the interface instead of remembering it, so growing ``LLMProvider``
    fails here until the wrapper is taught the new method.
    """

    # One call per public method. A new interface method with no entry here fails the first
    # test below — deliberately: adding a method is the moment to decide how it is forwarded.
    _CALLS = {
        "generate_text": lambda p: p.generate_text("hi"),
        "generate_text_with_usage": lambda p: p.generate_text_with_usage("hi"),
        "generate_cached_text": lambda p: p.generate_cached_text(
            PromptParts("hi ", "there")
        ),
        "generate_json": lambda p: p.generate_json(
            PromptParts("hi ", "there"), schema={"type": "object"}
        ),
        "generate_image": lambda p: p.generate_image("hi"),
        "generate_image_with_usage": lambda p: p.generate_image_with_usage("hi"),
        # A generator: nothing reaches the provider until it is consumed.
        "stream_text": lambda p: list(p.stream_text(PromptParts("hi ", "there"))),
    }

    # Which method of the WRAPPED provider each call must land in. The plain ``generate_*``
    # calls deliberately land in their ``*_with_usage`` twin: that is how the wrapper takes
    # usage from the call's return value instead of the racy shared ``last_usage``. Everything
    # else must land in its own name — anything landing somewhere else is a bypassed override.
    _ENTRY_POINT = {
        "generate_text": "generate_text_with_usage",
        "generate_text_with_usage": "generate_text_with_usage",
        "generate_cached_text": "generate_cached_text",
        "generate_json": "generate_json",
        "generate_image": "generate_image_with_usage",
        "generate_image_with_usage": "generate_image_with_usage",
        "stream_text": "stream_text",
    }

    @staticmethod
    def _public_methods() -> list[str]:
        # ``from_config`` is excluded: it is the registry's construction entry point, not a
        # per-call surface, and the hub calls it on the concrete class before wrapping.
        return sorted(
            name
            for name in dir(LLMProvider)
            if not name.startswith("_")
            and name != "from_config"
            and callable(getattr(LLMProvider, name, None))
        )

    def test_every_public_method_of_the_interface_is_covered_here(self):
        assert set(self._public_methods()) == set(self._CALLS) == set(self._ENTRY_POINT)

    def test_each_one_enters_the_wrapped_provider_exactly_once_at_its_declared_entry(
        self,
    ):
        for name in self._public_methods():
            spy = _TracingLLM()
            wrapper = RecordingLLMProvider(spy, _FakeRecorder(), model="m")
            self._CALLS[name](wrapper)
            assert spy.entered == [self._ENTRY_POINT[name]], (
                f"{name} on the wrapper entered the wrapped provider at {spy.entered} "
                f"instead of {[self._ENTRY_POINT[name]]} — an override is being bypassed "
                "(or the provider is being called twice)"
            )

    def test_each_one_records_exactly_one_usage_row(self):
        for name in self._public_methods():
            rec = _FakeRecorder()
            self._CALLS[name](RecordingLLMProvider(_TracingLLM(), rec, model="m"))
            assert len(rec.calls) == 1, f"{name} recorded {len(rec.calls)} rows"


class TestRecordsCachedPrompts:
    def test_a_cached_text_call_records_the_joined_prompt_and_its_tokens(self):
        rec = _FakeRecorder()
        provider = _ReturnUsageLLM(
            {"in": 90, "out": 4, "total": 94, "cached": 64}, {}, text="out"
        )
        wrapper = RecordingLLMProvider(provider, rec, model="m")
        text, usage = wrapper.generate_cached_text(PromptParts("Define ", "cat"))
        assert text == "out"
        # The usage comes back BY VALUE (the fake clobbers last_usage mid-call to prove it).
        assert usage == {"in": 90, "out": 4, "total": 94, "cached": 64}
        call = rec.calls[0]
        assert call["in_chars"] == len("Define cat")
        assert call["in_tokens"] == 90 and call["out_tokens"] == 4

    def test_the_split_does_not_change_what_is_recorded(self):
        # Recording must not be able to tell whether a prompt arrived split or whole; otherwise
        # the Account dialog's numbers would move for a change that alters nothing on the wire.
        whole, split = _FakeRecorder(), _FakeRecorder()
        RecordingLLMProvider(FakeLLMProvider(), whole, model="m").generate_text(
            "Define cat"
        )
        RecordingLLMProvider(FakeLLMProvider(), split, model="m").generate_cached_text(
            PromptParts("Define ", "cat")
        )
        assert whole.calls == split.calls

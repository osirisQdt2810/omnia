"""The recording provider wrappers and the hub that installs them (``core/intelligence/providers/hub/usage/recording``)."""

from __future__ import annotations

import pytest

from omnia.core.components.config.models import (
    LLMSettings,
    OpenAICompatibleLLMSettings,
    TTSSettings,
)
from omnia.core.intelligence.providers import ProviderHub
from omnia.core.intelligence.providers.hub.usage import (
    NullUsageRecorder,
    RecordingLLMProvider,
    RecordingTTSProvider,
    SoundSource,
)
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.provider import (
    LLMProvider,
    PromptParts,
    StreamChunk,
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

    def context_window(self, model=""):
        self.entered.append("context_window")
        return ContextWindow(16384, 0)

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

    def chat_with_tools(self, messages, tools, *, temperature=None, max_tokens=None):
        self.entered.append("chat_with_tools")
        return ChatTurn(self._text, (), {"in": 1, "out": 1, "total": 2})

    def stream_chat_with_tools(
        self, messages, tools, *, temperature=None, max_tokens=None
    ):
        self.entered.append("stream_chat_with_tools")
        yield StreamChunk(text=self._text)
        yield ChatTurn(self._text, (), {"in": 1, "out": 1, "total": 2})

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
    _SOURCE = SoundSource("custom:home-server", "kokoro-82m", "af_heart")

    def test_records_the_configured_provider_the_model_and_the_voice(self):
        recorder = _FakeRecorder()
        provider = RecordingTTSProvider(
            FakeTTSProvider(audio=b"audio-bytes"), recorder, self._SOURCE
        )
        audio = provider.synthesize("speak this", voice="am_adam")
        assert audio == b"audio-bytes"
        assert recorder.calls == [
            {
                "kind": "sound",
                "provider": "custom:home-server",
                "model": "kokoro-82m",
                "voice": "am_adam",
                "in_chars": len("speak this"),
                "out_chars": len(b"audio-bytes"),
            }
        ]
        assert provider.name == "fake"  # only the count is under the configured id

    def test_a_call_without_a_voice_is_heard_in_the_configured_one(self):
        recorder = _FakeRecorder()
        RecordingTTSProvider(FakeTTSProvider(), recorder, self._SOURCE).synthesize("hi")
        assert recorder.calls[0]["voice"] == "af_heart"

    def test_a_model_of_one_voice_is_heard_in_it_whatever_is_asked(self):
        recorder = _FakeRecorder()
        source = SoundSource("custom:home-server", "piper-x", "default", one_voice=True)
        RecordingTTSProvider(FakeTTSProvider(), recorder, source).synthesize(
            "hi", voice="x"
        )
        assert recorder.calls[0]["voice"] == "default"

    def test_without_a_source_the_wrapped_provider_names_the_call(self):
        recorder = _FakeRecorder()
        RecordingTTSProvider(FakeTTSProvider(), recorder).synthesize("hi")
        call = recorder.calls[0]
        assert (call["provider"], call["model"], call["voice"]) == ("fake", "", "")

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
        assert (call["model"], call["voice"]) == ("", "")


def _speaking(tts: dict, **pin) -> dict:
    """The row one sound call of a hub over ``tts`` records, pinned with ``pin``."""
    llm = LLMSettings.parse_obj(
        {
            "custom": {
                "home-server": {
                    "base_url": "http://127.0.0.1:9/v1",
                    "tts_model": "kokoro-82m",
                },
                "other": {"base_url": "http://127.0.0.1:8/v1"},
            }
        }
    )
    recorder = _FakeRecorder()
    hub = ProviderHub(llm, TTSSettings.parse_obj(tts), recorder=recorder)
    built = hub.tts(**pin)
    built._wrapped = FakeTTSProvider()  # nothing is sent
    built.synthesize("hi", voice=pin.get("voice"))
    call = recorder.calls[0]
    return {key: call[key] for key in ("provider", "model", "voice")}


class TestWhatASoundIsCountedUnder:
    def test_an_endpoint_s_own_model(self):
        said = _speaking({}, provider="custom:home-server", voice="af_heart")

        assert said == {
            "provider": "custom:home-server",
            "model": "kokoro-82m",
            "voice": "af_heart",
        }

    def test_the_model_a_choice_names(self):
        said = _speaking({}, provider="custom:other", model="vieneu", voice="an")

        assert said == {"provider": "custom:other", "model": "vieneu", "voice": "an"}

    def test_omnia_s_default_model_and_voice_of_an_endpoint(self):
        said = _speaking(
            {
                "provider": "custom:home-server",
                "endpoint_model": "vieneu",
                "endpoint_voice": "an",
            }
        )

        assert said == {
            "provider": "custom:home-server",
            "model": "vieneu",
            "voice": "an",
        }

    def test_a_provider_with_no_model_keeps_none_whatever_a_field_still_holds(self):
        said = _speaking(
            {"edge_tts": {"voice": "en-US-AriaNeural"}},
            provider="edge_tts",
            model="kokoro-82m",
        )

        assert said == {
            "provider": "edge_tts",
            "model": "",
            "voice": "en-US-AriaNeural",
        }

    def test_a_cloud_provider_s_configured_model_and_voice(self):
        said = _speaking({"openai": {"api_key": "k"}}, provider="openai")

        assert said == {
            "provider": "openai",
            "model": "gpt-4o-mini-tts",
            "voice": "alloy",
        }


class TestWhatATextIsCountedUnder:
    @pytest.mark.parametrize(
        ("provider", "recorded"),
        [
            ("", "custom:home-server"),
            ("custom:other", "custom:other"),
            ("openrouter", "openrouter"),
            # The retired slot is the endpoint it moved to.
            ("openai_compatible", "custom:home-server"),
        ],
    )
    def test_the_configured_provider(self, provider, recorded):
        endpoint = {
            "base_url": "http://127.0.0.1:9/v1",
            "api_key": "k",
            "text_model": "m",
        }
        llm = LLMSettings.parse_obj(
            {
                "provider": "custom:home-server",
                "custom": {"home-server": endpoint, "other": endpoint},
                "openrouter": {"api_key": "k"},
                "openai_compatible": {"moved_to": "home-server"},
            }
        )
        recorder = _FakeRecorder()
        reply = FakeHttpClient(json={"choices": [{"message": {"content": "ok"}}]})
        built = ProviderHub(llm, http=reply, recorder=recorder).llm(provider=provider)
        built.generate_text("p")

        assert recorder.calls[0]["provider"] == recorded
        assert built.name == "openai_compatible"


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
        "context_window": lambda p: p.context_window("m"),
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
        "chat_with_tools": lambda p: p.chat_with_tools([ChatMessage.user("hi")], []),
        "stream_chat_with_tools": lambda p: list(
            p.stream_chat_with_tools([ChatMessage.user("hi")], [])
        ),
    }

    # Which method of the WRAPPED provider each call must land in. The plain ``generate_*``
    # calls deliberately land in their ``*_with_usage`` twin: that is how the wrapper takes
    # usage from the call's return value instead of the racy shared ``last_usage``. Everything
    # else must land in its own name — anything landing somewhere else is a bypassed override.
    _ENTRY_POINT = {
        "context_window": "context_window",
        "generate_text": "generate_text_with_usage",
        "generate_text_with_usage": "generate_text_with_usage",
        "generate_cached_text": "generate_cached_text",
        "generate_json": "generate_json",
        "generate_image": "generate_image_with_usage",
        "generate_image_with_usage": "generate_image_with_usage",
        "stream_text": "stream_text",
        "chat_with_tools": "chat_with_tools",
        "stream_chat_with_tools": "stream_chat_with_tools",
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

    #: Public methods that read rather than generate: they record nothing.
    _READS = frozenset({"context_window"})

    def test_each_one_records_exactly_one_usage_row(self):
        for name in self._public_methods():
            rec = _FakeRecorder()
            self._CALLS[name](RecordingLLMProvider(_TracingLLM(), rec, model="m"))
            rows = 0 if name in self._READS else 1
            assert len(rec.calls) == rows, f"{name} recorded {len(rec.calls)} rows"

    def test_the_window_is_the_wrapped_providers(self):
        wrapper = RecordingLLMProvider(_TracingLLM(), _FakeRecorder(), model="m")

        assert wrapper.context_window() == ContextWindow(16384, 0)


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

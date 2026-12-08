"""The page op every model picker asks through: answered at once, the list pushed later."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.endpoints.model_listing import ModelList
from omnia.core.intelligence.providers.hub.views import ModelListRequest
from omnia.core.language.i18n import Text


class _Lister:
    def __init__(self, llm) -> None:
        self.llm = llm
        self.calls: list[tuple] = []

    def fetch(self, provider, kind, *, refresh=False):
        _Lister.last = (self.llm, provider, kind, refresh)
        return ModelList(models=(("whisper-small.en", "whisper-small.en · CPU"),))


@pytest.fixture
def now(monkeypatch):
    from omnia.core.system import anki_compat

    def run_now(fn, on_success=None, on_failure=None, label="", uses_collection=True):
        assert uses_collection is False
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_now)


class TestTheOp:
    def test_it_lists_off_the_collection_thread_and_pushes_by_token(self, now):
        pushed: list[str] = []

        answer = ModelListRequest(lambda: "LLM", pushed.append, _Lister)(
            {"token": "t1", "provider": "custom:gpu", "kind": "stt", "refresh": True}
        )

        assert answer == {"ok": True}
        assert _Lister.last == ("LLM", "custom:gpu", "stt", True)
        assert pushed[0].startswith("window.omniaModelSourceLoaded && ")
        args = pushed[0][pushed[0].index("(") + 1 : -2]
        token, payload = json.loads(f"[{args.split('(', 1)[-1]}]")
        assert token == "t1"
        assert payload["models"] == [
            {
                "value": "whisper-small.en",
                "label": "whisper-small.en · CPU",
                "name": "whisper-small.en",
            }
        ]

    def test_a_sentence_embedding_picker_is_answered_like_any_other(self, now):
        pushed: list[str] = []

        answer = ModelListRequest(lambda: "LLM", pushed.append, _Lister)(
            {"token": "t2", "provider": "custom:gpu", "kind": "embeddings"}
        )

        assert answer == {"ok": True}
        assert _Lister.last == ("LLM", "custom:gpu", "embeddings", False)
        assert len(pushed) == 1

    @pytest.mark.parametrize(
        "data",
        [
            {},
            {"token": "", "provider": "custom:gpu", "kind": "stt"},
            "nonsense",
        ],
    )
    def test_a_request_it_cannot_answer_is_refused_at_once(self, now, data):
        pushed: list[str] = []

        assert ModelListRequest(lambda: None, pushed.append, _Lister)(data) == {
            "ok": False
        }
        assert pushed == []

    @pytest.mark.parametrize(
        "data",
        [
            {"token": "t", "provider": "custom:gpu", "kind": "video"},
            {"token": "t", "provider": "", "kind": "stt"},
        ],
    )
    def test_a_picker_asking_wrongly_is_still_answered_with_why(self, now, data):
        pushed: list[str] = []

        assert ModelListRequest(lambda: None, pushed.append, _Lister)(data) == {
            "ok": False
        }
        token, payload = json.loads(f"[{pushed[0].split('(', 1)[-1].rstrip(');')}]")
        assert token == "t" and payload["models"] == []
        assert "cannot ask for this list" in payload["error"]

    def test_a_failure_is_pushed_as_the_pickers_error(self, now):
        class _Broken:
            def __init__(self, _llm) -> None:
                pass

            def fetch(self, *_a, **_k):
                raise RuntimeError("boom")

        pushed: list[str] = []

        ModelListRequest(lambda: None, pushed.append, _Broken)(
            {"token": "t", "provider": "custom:gpu", "kind": "text"}
        )

        assert '"error": "boom"' in pushed[0]

    def test_the_script_carries_the_words_as_given(self):
        script = ModelListRequest.script(
            "t", ModelList(error=Text("why", "vì sao")).payload()
        )

        assert '"error": "why"' in script and '"models": []' in script


class _Voice:
    def __init__(self, voice: str, label: str) -> None:
        self.voice, self.label = voice, label


def _pushed_payload(pushed: list[str]) -> tuple[str, dict]:
    args = pushed[0][pushed[0].index("(") + 1 : -2]
    token, payload = json.loads(f"[{args.split('(', 1)[-1]}]")
    return token, payload


class _Settings:
    """Stands for ``LLMSettings``: one endpoint card."""

    def subsection(self, provider):
        from types import SimpleNamespace

        if provider != "custom:gpu":
            return None
        return SimpleNamespace(base_url="http://gpu/v1", api_key="k", runtime="")


class TestAModelsVoices:
    """Sound is Provider → Model → Voice: the same op lists a TTS model's voices."""

    def test_a_voices_request_lists_that_models_voices_by_token(self, now):
        pushed: list[str] = []
        asked: list[tuple] = []

        def voices(config, model, refresh):
            asked.append((config, model, refresh))
            return [_Voice("af_heart", "English · Heart · Female")]

        answer = ModelListRequest(lambda: _Settings(), pushed.append, _Lister, voices)(
            {
                "token": "v1",
                "provider": "custom:gpu",
                "kind": "tts",
                "voices_of": "kokoro-82m",
                "refresh": True,
            }
        )

        assert answer == {"ok": True}
        assert asked == [
            (
                {"base_url": "http://gpu/v1", "api_key": "k", "runtime": ""},
                "kokoro-82m",
                True,
            )
        ]
        token, payload = _pushed_payload(pushed)
        assert token == "v1"
        assert payload["models"] == [
            {
                "value": "af_heart",
                "label": "English · Heart · Female",
                "name": "af_heart",
            }
        ]

    def test_a_model_with_no_voice_says_so(self, now):
        pushed: list[str] = []

        ModelListRequest(lambda: _Settings(), pushed.append, _Lister, lambda *a: [])(
            {"token": "v2", "provider": "custom:gpu", "kind": "tts", "voices_of": "m"}
        )

        _token, payload = _pushed_payload(pushed)
        assert (
            payload["models"] == [] and payload["error"] == "This model lists no voice."
        )

    def test_voices_are_only_asked_for_sound(self, now):
        pushed: list[str] = []

        def voices(*_a):
            raise AssertionError("a text list is never a voice list")

        ModelListRequest(lambda: "LLM", pushed.append, _Lister, voices)(
            {"token": "t", "provider": "custom:gpu", "kind": "text", "voices_of": "m"}
        )

        assert _Lister.last == ("LLM", "custom:gpu", "text", False)

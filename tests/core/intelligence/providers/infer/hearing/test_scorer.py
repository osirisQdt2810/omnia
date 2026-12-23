"""``InferScorer``: ``POST /v1/audio/score``, HTTP mocked through ``Transport``."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.hearing import InferScorer, ScoreSupport

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "model": "whisper-base",
    "mode": "cpu",
}
_REPLY = {
    "model": "whisper-base",
    "language": "en",
    "duration": 0.55,
    "scores": [
        {"text": "Pounds.", "logprob": -0.9004, "tokens": 3},
        {"text": "Pounce.", "logprob": -1.3648, "tokens": 3},
    ],
}


def _scorer(transport, config=None) -> InferScorer:
    return InferScorer(config or _CONFIG, InferClientFactory(transport=transport))


def test_each_candidate_s_score_comes_back_in_order(fake_transport):
    transport = fake_transport([(200, _REPLY)])

    scores = _scorer(transport).score(b"RIFF", ["Pounds.", "Pounce."], language="en")

    assert scores == [-0.9004, -1.3648]
    method, url, body = transport.calls[0]
    assert (method, url) == ("POST", "http://127.0.0.1:8771/v1/audio/score")
    assert body.count(b'name="candidates"') == 2 and b'name="model"' in body
    assert transport.headers[0]["X-Omnia-Mode"] == "cpu"


def test_no_model_chosen_asks_nothing(fake_transport):
    transport = fake_transport([])
    with pytest.raises(ProviderError, match="No Scoring model"):
        _scorer(transport, {**_CONFIG, "model": ""}).score(b"RIFF", ["a"])
    assert transport.calls == []


@pytest.mark.parametrize(
    ("status", "body", "says"),
    [
        (404, {"detail": "Not Found"}, "1.3 or newer"),
        (
            400,
            {
                "error": {
                    "message": "cannot score",
                    "type": "bad_request",
                    "code": "bad_request",
                }
            },
            "cannot score transcripts",
        ),
        (
            404,
            {
                "error": {
                    "message": "x",
                    "type": "model_not_installed",
                    "code": "model_not_installed",
                }
            },
            "has not installed whisper-base",
        ),
    ],
)
def test_a_refusal_says_what_to_do(fake_transport, status, body, says):
    with pytest.raises(ProviderError, match=says):
        _scorer(fake_transport([(status, body)])).score(b"RIFF", ["a"])


def test_fewer_scores_than_candidates_is_an_error(fake_transport):
    reply = {**_REPLY, "scores": _REPLY["scores"][:1]}
    with pytest.raises(ProviderError, match="fewer scores"):
        _scorer(fake_transport([(200, reply)])).score(b"RIFF", ["a", "b"])


_SOUNDS_REPLY = {
    "model": "wav2vec2-phonemes-large",
    "language": "en",
    "duration": 0.7,
    "phoneme_inventory": "espeak-ipa",
    "heard": "p aʊ n s",
    "scores": [
        {
            "text": "pounce",
            "logprob": -0.81,
            "tokens": 4,
            "phonemes": ["p", "aʊ", "n", "s"],
        },
        {"text": "Xyzzy", "logprob": -23.0, "tokens": 0, "phonemes": []},
    ],
}


def test_a_sounds_model_s_sheet_says_what_it_heard_and_read(fake_transport):
    transport = fake_transport([(200, _SOUNDS_REPLY)])
    config = {**_CONFIG, "model": "wav2vec2-phonemes-large"}

    sheet = _scorer(transport, config).weigh(b"RIFF", ["pounce", "Xyzzy"])

    assert sheet.by_sounds and sheet.inventory == "espeak-ipa"
    assert sheet.heard == ("p", "aʊ", "n", "s")
    assert sheet.phonemes == (("p", "aʊ", "n", "s"), ())
    assert sheet.scores == (-0.81, -23.0)


def test_a_whisper_sheet_has_only_the_numbers(fake_transport):
    sheet = _scorer(fake_transport([(200, _REPLY)])).weigh(b"RIFF", ["a", "b"])

    assert not sheet.by_sounds
    assert (sheet.phonemes, sheet.heard) == ((), ())


def _take() -> bytes:
    """Five seconds at 44.1 kHz, its speech in the second one."""
    import io
    import math
    import wave

    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(44100)
        handle.writeframes(
            b"".join(
                (int(5000 * math.sin(i / 7)) if 44100 <= i < 70000 else 0).to_bytes(
                    2, "little", signed=True
                )
                for i in range(44100 * 5)
            )
        )
    return out.getvalue()


def _refusal(message: str, code: str = "bad_request") -> dict:
    return {"error": {"message": message, "type": code, "code": code}}


def test_a_recorded_take_is_scored_from_the_same_small_flac(fake_transport):
    take = _take()
    transport = fake_transport([(200, _REPLY)])

    _scorer(transport).score(take, ["Pounds.", "Pounce."], language="en")

    _method, _url, body = transport.calls[0]
    assert b'filename="audio.flac"' in body and b"fLaC" in body
    assert len(body) < len(take) / 10


class TestFlacOrWav:
    """The transcription's fallback, shared: WAV where the FLAC itself was refused."""

    @staticmethod
    def _sent(transport) -> list[str]:
        return [
            "flac" if b'filename="audio.flac"' in body else "wav"
            for _method, _url, body in transport.calls
        ]

    def test_a_server_that_cannot_read_the_flac_is_sent_wav_from_then_on(
        self, fake_transport
    ):
        transport = fake_transport(
            [
                (400, _refusal("could not decode the audio file")),
                (200, _REPLY),
                (200, _REPLY),
            ]
        )
        scorer = _scorer(transport)

        assert scorer.score(_take(), ["Pounds.", "Pounce."]) == [-0.9004, -1.3648]
        scorer.score(_take(), ["Pounds.", "Pounce."])

        assert self._sent(transport) == ["flac", "wav", "wav"]

    def test_a_model_that_cannot_score_is_not_sent_again_as_wav(self, fake_transport):
        transport = fake_transport([(400, _refusal("whisper-base cannot score"))])

        with pytest.raises(ProviderError, match="cannot score transcripts"):
            _scorer(transport).score(_take(), ["a"])

        assert self._sent(transport) == ["flac"]


class TestARefusalIsRemembered:
    """A server that refused to score is remembered for the session (``ScoreSupport``), so a
    Scoring model Omnia only guessed is not tried on it again."""

    @pytest.mark.parametrize(
        ("status", "body"),
        [(404, {"detail": "Not Found"}), (400, _refusal("cannot score"))],
    )
    def test_no_route_or_a_model_that_cannot_score(self, fake_transport, status, body):
        with pytest.raises(ProviderError):
            _scorer(fake_transport([(status, body)])).score(b"RIFF", ["a"])

        assert ScoreSupport.refused(_CONFIG["base_url"], "whisper-base")
        assert not ScoreSupport.refused(_CONFIG["base_url"], "whisper-small")

    @pytest.mark.parametrize(
        ("status", "body"),
        [
            (502, _refusal("engine crashed", "engine_error")),
            (404, _refusal("x", "model_not_installed")),
        ],
    )
    def test_a_failure_that_is_no_refusal_is_not_remembered(
        self, fake_transport, status, body
    ):
        with pytest.raises(ProviderError):
            _scorer(fake_transport([(status, body)])).score(b"RIFF", ["a"])

        assert not ScoreSupport.refused(_CONFIG["base_url"], "whisper-base")

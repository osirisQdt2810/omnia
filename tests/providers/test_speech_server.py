"""The local speech server's pure parts: multipart parsing, the pinned-model store, routing.

The server runs inside the managed venv, where faster-whisper and onnxruntime live; here every
engine is a fake and the download writes a file, so the logic that decides what is trusted and
what is said back is tested without any of it.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from omnia.core.network.http import MultipartFile, encode_multipart
from omnia.core.providers.stt import speech_server
from omnia.core.providers.stt.speech_server import (
    VERIFIED_MARKER,
    ModelStore,
    RequestError,
    SpeechApp,
    mean_confidence,
    parse_multipart,
    snapshot_dir,
)

_WEIGHTS = b"pretend weights"
_SHA = hashlib.sha256(_WEIGHTS).hexdigest()


def _pin(tmp_path: Path, sha: str = _SHA) -> dict[str, str]:
    return {
        "repo": "org/model",
        "revision": "a" * 40,
        "weights": "model.bin",
        "sha256": sha,
        "cache_dir": str(tmp_path),
    }


class _Download:
    """Writes the weight file where huggingface_hub would, and counts calls."""

    def __init__(self, data: bytes = _WEIGHTS) -> None:
        self.data = data
        self.calls: list[dict] = []

    def __call__(self, **kwargs) -> str:
        self.calls.append(kwargs)
        root = snapshot_dir(
            Path(kwargs["cache_dir"]), kwargs["repo_id"], kwargs["revision"]
        )
        root.mkdir(parents=True, exist_ok=True)
        (root / "model.bin").write_bytes(self.data)
        return str(root)


class TestParseMultipart:
    def test_reads_back_what_the_client_encodes(self):
        body, content_type = encode_multipart(
            {"model": "small.en", "language": "en"},
            {"file": MultipartFile("audio.wav", b"RIFF\x00\r\n\xff", "audio/wav")},
        )
        fields, files = parse_multipart(content_type, body)
        assert fields == {"model": "small.en", "language": "en"}
        assert files == {"file": b"RIFF\x00\r\n\xff"}

    def test_refuses_a_non_multipart_body(self):
        with pytest.raises(RequestError):
            parse_multipart("application/json", b"{}")


class TestModelStore:
    def test_downloads_verifies_and_marks_on_first_use(self, tmp_path):
        download = _Download()
        root = ModelStore(download).ensure(_pin(tmp_path), ["config.json"])

        assert (root / VERIFIED_MARKER).read_text() == _SHA
        assert download.calls[0]["revision"] == "a" * 40
        assert download.calls[0]["allow_patterns"] == ["config.json", "model.bin"]

    def test_a_verified_model_is_not_fetched_again(self, tmp_path):
        download = _Download()
        store = ModelStore(download)
        store.ensure(_pin(tmp_path), [])
        store.ensure(_pin(tmp_path), [])
        assert len(download.calls) == 1

    def test_a_digest_mismatch_deletes_the_download_and_fails(self, tmp_path):
        download = _Download(b"tampered")
        with pytest.raises(RequestError, match="does not match its pinned digest"):
            ModelStore(download).ensure(_pin(tmp_path), [])
        assert not snapshot_dir(tmp_path, "org/model", "a" * 40).exists()

    def test_an_incomplete_pin_is_refused(self, tmp_path):
        pin = _pin(tmp_path)
        del pin["sha256"]
        with pytest.raises(RequestError, match="sha256"):
            ModelStore(_Download()).ensure(pin, [])


class _Transcriber:
    def __init__(self) -> None:
        self.seen: list = []

    def transcribe(self, fields, audio):
        self.seen.append((fields, audio))
        return {"text": "hi", "language": "en", "confidence": 0.9}


class _Embedder:
    def embed(self, request):
        return {"data": [{"index": 0, "embedding": [1.0]}]}


class TestSpeechApp:
    def test_routes_a_transcription_to_the_engine(self):
        transcriber = _Transcriber()
        app = SpeechApp(transcriber, _Embedder())
        body, content_type = encode_multipart(
            {"model": "tiny"}, {"file": MultipartFile("a.wav", b"RIFF")}
        )

        status, payload = app.handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )

        assert (status, payload["text"]) == (200, "hi")
        assert transcriber.seen == [({"model": "tiny"}, b"RIFF")]

    def test_routes_embeddings(self):
        app = SpeechApp(_Transcriber(), _Embedder())
        status, payload = app.handle(
            "POST", "/v1/embeddings", "application/json", json.dumps({}).encode()
        )
        assert status == 200 and payload["data"][0]["embedding"] == [1.0]

    def test_a_refused_request_is_a_400_with_the_reason(self):
        app = SpeechApp(speech_server.Transcriber(ModelStore(_Download())), _Embedder())
        body, content_type = encode_multipart({"model": "tiny"}, {})
        status, payload = app.handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert status == 400
        assert payload["error"]["message"] == "no audio file in the request"

    def test_an_engine_crash_is_a_500_never_an_exception(self):
        class Broken(_Transcriber):
            def transcribe(self, fields, audio):
                raise RuntimeError("boom")

        body, content_type = encode_multipart({}, {"file": MultipartFile("a", b"x")})
        status, payload = SpeechApp(Broken(), _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert status == 500 and "boom" in payload["error"]["message"]

    def test_unknown_routes_are_404_and_health_is_ok(self):
        app = SpeechApp(_Transcriber(), _Embedder())
        assert app.handle("GET", "/nope", "", b"")[0] == 404
        assert app.handle("GET", "/health", "", b"") == (200, {"ok": True})


class TestEmbedderInput:
    def test_refuses_a_non_text_input(self):
        embedder = speech_server.Embedder(ModelStore(_Download()))
        with pytest.raises(RequestError):
            embedder.embed({"input": [1, 2]})

    def test_an_empty_list_needs_no_model(self):
        embedder = speech_server.Embedder(ModelStore(_Download()))
        assert embedder.embed({"input": []}) == {"data": []}


class TestMeanConfidence:
    def test_averages_segment_probabilities(self):
        assert mean_confidence([0.0, 0.0]) == 1.0
        assert mean_confidence([-0.6931471805599453]) == 0.5

    def test_no_segments_is_none(self):
        assert mean_confidence([]) is None


class TestHttpHandler:
    """One real loopback round trip: the guard lives in the socket handler, not the app."""

    @pytest.fixture
    def base(self):
        import threading
        from http.server import HTTPServer

        app = SpeechApp(_Transcriber(), _Embedder())
        server = HTTPServer(("127.0.0.1", 0), speech_server._handler(app))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_address[1]}"
        server.shutdown()
        server.server_close()

    def test_omnias_client_is_served(self, base):
        import urllib.request

        with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
            assert json.loads(response.read()) == {"ok": True}

    def test_a_browser_request_is_refused(self, base):
        import urllib.error
        import urllib.request

        request = urllib.request.Request(
            f"{base}/v1/embeddings",
            data=b"{}",
            headers={"Origin": "https://example.com"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        assert caught.value.code == 403

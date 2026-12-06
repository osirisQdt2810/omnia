"""The local speech server: pins, verification, request guards, watchdogs, and a real process.

The engines are fakes and the download writes files in ``huggingface_hub``'s own layout (a blob
under ``blobs/<sha>`` and a snapshot symlink to it), so the logic that decides what is trusted
and what is said back runs here without faster-whisper. One test starts the real script as a
subprocess with ``-I``, exactly as the runtime manager does.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import types
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

import pytest

from omnia.core.network.http import MultipartFile, encode_multipart
from omnia.core.runtime.speech.server import speech_server
from omnia.core.runtime.speech.server.speech_server import (
    EMBEDDING_MODEL,
    VERIFIED_DIR,
    WHISPER_MODELS,
    Activity,
    AssetError,
    ModelStore,
    Pinned,
    RequestError,
    SpeechApp,
    body_length,
    exit_when_idle,
    exit_with_stdin,
    mean_confidence,
    parse_multipart,
    snapshot_dir,
)
from omnia.core.runtime.speech.sidecar import SERVER_SCRIPT

_GOOD = b"pretend weights"
_CONFIG = b"{}"
_PIN = Pinned(
    "org/model",
    "a" * 40,
    {
        "config.json": (len(_CONFIG), hashlib.sha256(_CONFIG).hexdigest()),
        "model.bin": (len(_GOOD), hashlib.sha256(_GOOD).hexdigest()),
    },
)


class _HubLayout:
    """Writes each file the way huggingface_hub does: blobs/<sha256> + a snapshot symlink."""

    def __init__(self, content: dict[str, bytes]) -> None:
        self.content = content
        self.calls: list[tuple[str, str, str]] = []

    def __call__(self, repo: str, filename: str, revision: str, cache_dir: str) -> str:
        self.calls.append((repo, filename, revision))
        data = self.content[filename]
        repo_dir = Path(cache_dir) / f"models--{repo.replace('/', '--')}"
        blob = repo_dir / "blobs" / hashlib.sha256(data).hexdigest()
        blob.parent.mkdir(parents=True, exist_ok=True)
        if (
            not blob.exists()
        ):  # huggingface_hub re-links an existing blob, never refetches
            blob.write_bytes(data)
        link = repo_dir / "snapshots" / revision / filename
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.exists():
            try:
                link.symlink_to(blob)
            except OSError:
                # Windows without symlink rights: huggingface_hub moves the blob into place.
                blob.replace(link)
        return str(link)


def _files_holding(root: Path, data: bytes) -> list[Path]:
    """Every regular file (blob or copy) under ``root`` whose bytes are ``data``."""
    return [
        path
        for path in root.rglob("*")
        if path.is_file() and not path.is_symlink() and path.read_bytes() == data
    ]


class TestPinTable:
    def test_every_file_of_every_model_is_pinned_to_size_and_sha256(self):
        for name, pinned in {**WHISPER_MODELS, "embedding": EMBEDDING_MODEL}.items():
            assert len(pinned.revision) == 40 and int(pinned.revision, 16) >= 0, name
            assert pinned.files, name
            for filename, (size, digest) in pinned.files.items():
                assert size > 0, (name, filename)
                assert len(digest) == 64 and int(digest, 16) >= 0, (name, filename)

    def test_whisper_models_carry_every_file_the_engine_reads(self):
        for name, pinned in WHISPER_MODELS.items():
            assert {"config.json", "model.bin", "tokenizer.json"} <= set(pinned.files)
            assert any(f.startswith("vocabulary.") for f in pinned.files), name
        # large-v3 reads 128 mel bins from its preprocessor config; without it, garbage.
        assert "preprocessor_config.json" in WHISPER_MODELS["large-v3"].files

    def test_the_embedding_model_is_the_onnx_export_and_its_tokenizer(self):
        assert set(EMBEDDING_MODEL.files) == {"tokenizer.json", "onnx/model.onnx"}


class TestModelStore:
    def test_downloads_every_file_at_the_pinned_revision_and_marks_it(self, tmp_path):
        layout = _HubLayout({"config.json": _CONFIG, "model.bin": _GOOD})
        store = ModelStore(tmp_path, layout)

        root = store.ensure("demo", _PIN)

        assert root == snapshot_dir(tmp_path, _PIN)
        assert [c[1:] for c in layout.calls] == [
            ("config.json", "a" * 40),
            ("model.bin", "a" * 40),
        ]
        assert (tmp_path / VERIFIED_DIR / "demo").is_file()

    def test_a_verified_model_is_not_fetched_or_hashed_again(self, tmp_path):
        layout = _HubLayout({"config.json": _CONFIG, "model.bin": _GOOD})
        ModelStore(tmp_path, layout).ensure("demo", _PIN)
        hashed: list[Path] = []
        store = ModelStore(tmp_path, layout, digest=lambda p: hashed.append(p) or "")

        store.ensure("demo", _PIN)

        assert len(layout.calls) == 2 and hashed == []

    def test_a_mismatch_deletes_the_blob_too_so_a_retry_refetches(self, tmp_path):
        layout = _HubLayout({"config.json": _CONFIG, "model.bin": b"tampered"})
        store = ModelStore(tmp_path, layout)

        with pytest.raises(AssetError) as caught:
            store.ensure("demo", _PIN)

        assert str(caught.value).startswith("model.bin of the demo model did not match")
        # The bad bytes are gone everywhere — the blob too, so huggingface_hub cannot re-link
        # them — and so is the snapshot entry; the good file stays.
        assert _files_holding(tmp_path, b"tampered") == []
        assert not os.path.lexists(snapshot_dir(tmp_path, _PIN) / "model.bin")
        assert _files_holding(tmp_path, _CONFIG)
        assert not (tmp_path / VERIFIED_DIR / "demo").exists()

        layout.content["model.bin"] = _GOOD
        store.ensure("demo", _PIN)
        assert (tmp_path / VERIFIED_DIR / "demo").is_file()

    def test_a_small_file_is_pinned_too(self, tmp_path):
        layout = _HubLayout({"config.json": b'{"x": 1}', "model.bin": _GOOD})
        with pytest.raises(AssetError, match=r"config\.json of the demo model"):
            ModelStore(tmp_path, layout).ensure("demo", _PIN)

    def test_a_failed_download_is_one_message_naming_the_file(self, tmp_path):
        def offline(*_args):
            raise OSError("no route to host")

        with pytest.raises(AssetError) as caught:
            ModelStore(tmp_path, offline).ensure("demo", _PIN)
        assert str(caught.value).startswith(
            "could not download config.json of the demo model (no route to host)"
        )

    def test_a_marker_whose_files_went_missing_is_ignored(self, tmp_path):
        layout = _HubLayout({"config.json": _CONFIG, "model.bin": _GOOD})
        store = ModelStore(tmp_path, layout)
        store.ensure("demo", _PIN)
        (snapshot_dir(tmp_path, _PIN) / "model.bin").unlink()

        store.ensure("demo", _PIN)

        assert len(layout.calls) == 4

    def test_a_marker_whose_files_went_missing_is_dropped_before_fetching(
        self, tmp_path
    ):
        # Otherwise the add-on keeps reading "cached" and hides the re-download's progress.
        layout = _HubLayout({"config.json": _CONFIG, "model.bin": _GOOD})
        ModelStore(tmp_path, layout).ensure("demo", _PIN)
        (snapshot_dir(tmp_path, _PIN) / "model.bin").unlink()

        def offline(*_args):
            raise OSError("no route to host")

        store = ModelStore(tmp_path, offline)
        with pytest.raises(AssetError):
            store.ensure("demo", _PIN)
        assert not store.marker("demo").exists()


class _Transcriber:
    def __init__(self) -> None:
        self.seen: list = []

    def transcribe(self, fields, audio):
        self.seen.append((fields, audio))
        return {"text": "hi", "language": "en", "confidence": 0.9}


class _Embedder:
    def embed(self, request):
        return {"data": [{"index": 0, "embedding": [1.0]}]}


def _store_that_must_not_fetch(tmp_path: Path) -> ModelStore:
    def refuse(*_args):
        raise AssertionError("nothing may be fetched for this request")

    return ModelStore(tmp_path, refuse)


class TestRequests:
    def test_parse_multipart_reads_back_what_the_client_encodes(self):
        body, content_type = encode_multipart(
            {"model": "small.en", "language": "vi"},
            {"file": MultipartFile("audio.wav", b"RIFF\x00\r\n\xff", "audio/wav")},
        )
        fields, files = parse_multipart(content_type, body)
        assert fields == {"model": "small.en", "language": "vi"}
        assert files == {"file": b"RIFF\x00\r\n\xff"}

    def test_parse_multipart_refuses_another_type(self):
        with pytest.raises(RequestError):
            parse_multipart("application/json", b"{}")

    def test_routes_a_transcription(self):
        transcriber = _Transcriber()
        body, content_type = encode_multipart(
            {"model": "tiny"}, {"file": MultipartFile("a.wav", b"RIFF")}
        )
        status, payload = SpeechApp(transcriber, _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert (status, payload["text"]) == (200, "hi")
        assert transcriber.seen == [({"model": "tiny"}, b"RIFF")]

    @pytest.mark.parametrize(
        ("fields", "message"),
        [
            ({"model": "huge"}, "unknown model 'huge'"),
            ({"model": "../../etc"}, "unknown model '../../etc'"),
            ({"model": "tiny", "device": "tpu"}, "unsupported device/precision"),
        ],
    )
    def test_only_pinned_models_and_known_devices_are_accepted(
        self, tmp_path, fields, message
    ):
        transcriber = speech_server.Transcriber(_store_that_must_not_fetch(tmp_path))
        body, content_type = encode_multipart(
            fields, {"file": MultipartFile("a", b"x")}
        )
        status, payload = SpeechApp(transcriber, _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert status == 400
        assert payload["error"]["message"].startswith(message)

    def test_no_audio_is_a_400(self, tmp_path):
        transcriber = speech_server.Transcriber(_store_that_must_not_fetch(tmp_path))
        body, content_type = encode_multipart({"model": "tiny"}, {})
        status, payload = SpeechApp(transcriber, _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert (status, payload["error"]["message"]) == (
            400,
            "no audio file in the request",
        )

    def test_an_asset_failure_is_a_502_naming_it(self):
        class Failing(_Transcriber):
            def transcribe(self, fields, audio):
                raise AssetError("model.bin of the tiny model did not match")

        body, content_type = encode_multipart({}, {"file": MultipartFile("a", b"x")})
        status, payload = SpeechApp(Failing(), _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert status == 502 and "model.bin of the tiny model" in str(payload)

    def test_an_engine_crash_is_a_500_never_an_exception(self):
        class Broken(_Transcriber):
            def transcribe(self, fields, audio):
                raise RuntimeError("boom")

        body, content_type = encode_multipart({}, {"file": MultipartFile("a", b"x")})
        status, payload = SpeechApp(Broken(), _Embedder()).handle(
            "POST", "/v1/audio/transcriptions", content_type, body
        )
        assert status == 500 and "boom" in payload["error"]["message"]

    def test_embedding_input_is_validated_before_any_model(self, tmp_path):
        embedder = speech_server.Embedder(_store_that_must_not_fetch(tmp_path))
        with pytest.raises(RequestError):
            embedder.embed({"input": [1, 2]})
        with pytest.raises(RequestError):
            embedder.embed({"input": ["x"] * (speech_server.MAX_EMBED_TEXTS + 1)})
        assert embedder.embed({"input": []}) == {"data": []}

    def test_a_non_object_json_body_is_a_400(self):
        status, _ = SpeechApp(_Transcriber(), _Embedder()).handle(
            "POST", "/v1/embeddings", "application/json", b"[1]"
        )
        assert status == 400

    @pytest.mark.parametrize("header", [None, "", "abc", "-1", str(10**12)])
    def test_body_length_refuses_absent_negative_and_huge(self, header):
        with pytest.raises(RequestError):
            body_length(header)

    def test_body_length_accepts_a_sane_value(self):
        assert body_length("42") == 42

    def test_mean_confidence(self):
        assert mean_confidence([0.0, 0.0]) == 1.0
        assert mean_confidence([-0.6931471805599453]) == 0.5
        assert mean_confidence([]) is None


def _fake_av(accepts_metadata_errors: bool) -> types.ModuleType:
    """A stand-in ``av`` whose ``open`` records each call, as PyAV 18 or PyAV 19 behaves."""
    av = types.ModuleType("av")
    calls: list[tuple[tuple, dict]] = []

    def open(*args, **kwargs):
        calls.append((args, dict(kwargs)))
        if "metadata_errors" in kwargs and not accepts_metadata_errors:
            raise TypeError(
                "open() got an unexpected keyword argument 'metadata_errors'"
            )
        return "container"

    av.open = open
    av.calls = calls
    return av


def _fake_faster_whisper(av: types.ModuleType) -> types.ModuleType:
    """A stand-in ``faster_whisper`` that decodes the way 1.1/1.2 do: through ``av.open``."""
    module = types.ModuleType("faster_whisper")

    class WhisperModel:
        def __init__(self, root, device, compute_type):
            pass

        def transcribe(self, audio, **_kwargs):
            av.open(audio, mode="r", metadata_errors="ignore")
            segment = types.SimpleNamespace(text=" hello ", avg_logprob=0.0)
            return [segment], types.SimpleNamespace(language="en")

    module.WhisperModel = WhisperModel
    return module


class _VerifiedStore:
    """A store whose every model is already on disk."""

    def ensure(self, name, pinned):
        return Path("/models") / name


class TestPyAVCompat:
    """PyAV 19 dropped ``av.open(metadata_errors=)``, which faster-whisper still passes."""

    def _transcribe_with(self, monkeypatch, av):
        monkeypatch.setitem(sys.modules, "av", av)
        monkeypatch.setitem(sys.modules, "faster_whisper", _fake_faster_whisper(av))
        return speech_server.Transcriber(_VerifiedStore()).transcribe(
            {"model": "tiny"}, b"RIFF"
        )

    def test_decode_works_on_a_pyav_that_rejects_the_keyword(self, monkeypatch):
        av = _fake_av(accepts_metadata_errors=False)
        assert self._transcribe_with(monkeypatch, av)["text"] == "hello"
        # The refused call, then the same call without the keyword.
        assert [kwargs for _args, kwargs in av.calls] == [
            {"mode": "r", "metadata_errors": "ignore"},
            {"mode": "r"},
        ]

    def test_the_keyword_passes_through_on_a_pyav_that_accepts_it(self, monkeypatch):
        av = _fake_av(accepts_metadata_errors=True)
        assert self._transcribe_with(monkeypatch, av)["text"] == "hello"
        assert [kwargs for _args, kwargs in av.calls] == [
            {"mode": "r", "metadata_errors": "ignore"}
        ]

    def test_the_wrapper_is_installed_once(self, monkeypatch):
        av = _fake_av(accepts_metadata_errors=False)
        speech_server.patch_av_open(av)
        wrapper = av.open
        speech_server.patch_av_open(av)
        assert av.open is wrapper
        # Loading a model patches again; one decode still costs exactly two raw calls, not
        # two per layer of wrapping.
        self._transcribe_with(monkeypatch, av)
        assert av.open is wrapper
        av.calls.clear()
        av.open("audio", mode="r", metadata_errors="ignore")
        assert len(av.calls) == 2

    def test_another_type_error_is_not_swallowed(self):
        av = types.ModuleType("av")

        def open(*_args, **_kwargs):
            raise TypeError("expected str, bytes or os.PathLike object")

        av.open = open
        speech_server.patch_av_open(av)
        with pytest.raises(TypeError, match="PathLike"):
            av.open(None, mode="r", metadata_errors="ignore")


class TestWatchdogs:
    def test_exit_with_stdin_exits_at_eof(self):
        import io

        exited: list[int] = []
        exit_with_stdin(io.BytesIO(b"ignored"), exited.append).join(2)
        assert exited == [0]

    def test_idle_exit_waits_while_a_request_runs(self):
        now = [0.0]
        activity = Activity(clock=lambda: now[0])
        exited: list[int] = []
        sleeps: list[float] = []

        def sleep(seconds: float) -> None:
            sleeps.append(seconds)
            now[0] += 100
            if len(sleeps) == 3:
                activity.__exit__()  # the long request finishes at t=300

        activity.__enter__()  # a long download is running
        exit_when_idle(activity, 250, exited.append, interval=1, sleep=sleep).join(2)

        assert exited == [0]
        assert (
            now[0] >= 550
        )  # 250 idle seconds AFTER the request ended, not after start


class TestHttpHandler:
    """One real loopback round trip: the guards live in the socket handler, not the app."""

    @pytest.fixture
    def base(self):
        app = SpeechApp(_Transcriber(), _Embedder())
        server = HTTPServer(
            ("127.0.0.1", 0), speech_server.make_handler(app, Activity())
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_address[1]}"
        server.shutdown()
        server.server_close()

    def test_a_stalled_client_cannot_wedge_the_single_threaded_server(self):
        handler = speech_server.make_handler(
            SpeechApp(_Transcriber(), _Embedder()), Activity()
        )
        assert handler.timeout == 60

    def test_omnias_client_is_served(self, base):
        with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
            assert json.loads(response.read()) == {"ok": True}

    def test_a_browser_request_is_refused(self, base):
        request = urllib.request.Request(
            f"{base}/v1/embeddings",
            data=b"{}",
            headers={"Origin": "https://example.com"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        assert caught.value.code == 403


class TestIsolation:
    """The script runs with ``python -I`` from a folder holding nothing that could shadow."""

    _SHADOWS = (
        "faster_whisper",
        "onnxruntime",
        "tokenizers",
        "numpy",
        "huggingface_hub",
    )

    def test_nothing_beside_the_script_shadows_a_package_it_imports(self):
        beside = {path.stem for path in SERVER_SCRIPT.parent.iterdir()}
        assert beside <= {"speech_server", "__init__", "__pycache__"}
        assert not beside & set(self._SHADOWS)

    def test_loading_the_script_pulls_in_no_add_on_module(self):
        probe = (
            "import runpy, sys\n"
            f"runpy.run_path({str(SERVER_SCRIPT)!r}, run_name='probe')\n"
            "print(sorted(m for m in sys.modules if m.split('.')[0] in "
            "('omnia', 'aqt', 'anki')))\n"
        )
        out = subprocess.run(
            [sys.executable, "-I", "-c", probe],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        assert out.stdout.strip() == "[]"

    def test_the_real_process_serves_health_and_exits_with_its_stdin(self):
        import socket

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
        proc = subprocess.Popen(
            [
                sys.executable,
                "-I",
                str(SERVER_SCRIPT),
                "--port",
                str(port),
                "--exit-with-stdin",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        # No proxies: macOS's urllib consults the system proxy settings, which on a CI runner can
        # stall a loopback request. Slow runners need the generous deadline to start Python.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            deadline = time.monotonic() + 60
            while True:
                try:
                    url = f"http://127.0.0.1:{port}/health"
                    with opener.open(url, timeout=5) as response:
                        assert json.loads(response.read()) == {"ok": True}
                    break
                except OSError:
                    if time.monotonic() > deadline or proc.poll() is not None:
                        raise
                    time.sleep(0.1)
            assert proc.stdin is not None
            proc.stdin.close()  # what Anki's death looks like to the server
            assert proc.wait(timeout=10) == 0
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def _fake_whisper_with_words(seen: list) -> types.ModuleType:
    """A stand-in ``faster_whisper`` whose segments carry words when asked for them."""
    module = types.ModuleType("faster_whisper")

    class WhisperModel:
        def __init__(self, root, device, compute_type):
            pass

        def transcribe(self, audio, **kwargs):
            seen.append(kwargs)
            words = [
                types.SimpleNamespace(word=" I", start=0.1, end=0.2, probability=0.981),
                types.SimpleNamespace(
                    word=" taught", start=0.2, end=0.61, probability=0.4123
                ),
            ]
            segment = types.SimpleNamespace(
                text=" I taught ",
                avg_logprob=-0.2,
                start=0.1,
                end=0.61,
                no_speech_prob=0.01,
                words=words if kwargs.get("word_timestamps") else None,
            )
            return [segment], types.SimpleNamespace(language="en", duration=1.234)

    module.WhisperModel = WhisperModel
    return module


class TestWordTimestamps:
    """``verbose_json`` with word timestamps adds words; otherwise the reply is as it was."""

    def _transcribe(self, monkeypatch, fields):
        seen: list = []
        monkeypatch.setitem(sys.modules, "av", _fake_av(accepts_metadata_errors=True))
        monkeypatch.setitem(
            sys.modules, "faster_whisper", _fake_whisper_with_words(seen)
        )
        reply = speech_server.Transcriber(_VerifiedStore()).transcribe(fields, b"RIFF")
        return reply, seen[0]

    def test_a_plain_request_is_decoded_as_before_with_the_model_named(
        self, monkeypatch
    ):
        reply, options = self._transcribe(monkeypatch, {"model": "tiny"})
        assert options == {"language": None, "beam_size": 5, "vad_filter": True}
        assert reply == {
            "text": "I taught",
            "language": "en",
            "confidence": speech_server.mean_confidence([-0.2]),
            "model": "tiny",
        }

    def test_a_detailed_request_carries_words_segments_and_duration(self, monkeypatch):
        reply, options = self._transcribe(
            monkeypatch,
            {
                "model": "small.en",
                "response_format": "verbose_json",
                "timestamp_granularities[]": "word",
            },
        )
        assert options["word_timestamps"] is True
        # Each word as decoded: its leading space says where a word starts, so the add-on can
        # put "end-to-end" back together from " end", "-to", "-end".
        assert reply["words"] == [
            {"word": " I", "start": 0.1, "end": 0.2, "probability": 0.981},
            {"word": " taught", "start": 0.2, "end": 0.61, "probability": 0.412},
        ]
        assert reply["segments"][0]["text"] == "I taught"
        assert reply["duration"] == 1.23
        # The keys an older add-on reads are all still there.
        assert {"text", "language", "confidence", "model"} <= set(reply)

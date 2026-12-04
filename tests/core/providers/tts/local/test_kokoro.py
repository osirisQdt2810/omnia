"""Kokoro-82M TTS provider + its sidecar server — fully offline.

No torch, no kokoro, no model download, no subprocess: the native runtime manager is a fake,
the HTTP layer is :class:`FakeHttpClient` (or, for the wire-level tests, a REAL localhost
:class:`ThreadingHTTPServer` running the shipped handler around a fake synthesizer), and
``huggingface_hub`` is a stand-in module that writes bytes into ``tmp_path``.
"""

from __future__ import annotations

import hashlib
import io
import os
import sys
import threading
import types
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from omnia.core.network.http import RetryPolicy, UrllibHttpClient
from omnia.core.providers import create_tts_provider
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.tts import TTS_PROVIDERS
from omnia.core.providers.tts.local import kokoro_server as server
from omnia.core.providers.tts import voices_for
from omnia.core.providers.tts.local.kokoro import (
    _CODEC_SCRIPT,
    _SERVER_SCRIPT,
    SPEC,
    KokoroTTS,
    kokoro_lang_code,
)
from omnia.core.providers.tts.registry import TTS_REGISTRY
from omnia.core.providers.tts.local.voice_models import DownloadFeedback
from omnia.core.providers.views.catalog import voice_options_for_language
from omnia.core.runtime.native_runtime import NATIVE_RUNTIMES
from tests.conftest import FakeHttpClient

_REQUIRED_VOICES = {
    "af_heart",
    "af_bella",
    "af_sarah",
    "af_nicole",
    "am_michael",
    "am_fenrir",
    "am_puck",
    "am_adam",
    "bf_emma",
    "bf_isabella",
    "bm_george",
    "bm_fable",
    "bm_lewis",
}


class _FakeManager:
    """Scripts ``ensure_running``; refuses like the real one when not installed."""

    def __init__(
        self, host_port: tuple[str, int] = ("127.0.0.1", 5555), installed=True
    ):
        self._host_port = host_port
        self._installed = installed
        self.specs: list = []

    def ensure_running(self, spec):
        self.specs.append(spec)
        if not self._installed:
            raise ProviderError(
                f"{spec.label} isn't installed — enable it in Advanced."
            )
        return self._host_port


class _UntouchableManager:
    def ensure_running(self, spec):
        raise AssertionError("remote mode must not start the local runtime")


class _Feedback(DownloadFeedback):
    def __init__(self, cancel: bool = False) -> None:
        self.messages: list[str] = []
        self._cancel = cancel

    def report(self, message: str) -> None:
        self.messages.append(message)

    def cancelled(self) -> bool:
        return self._cancel


def _health_then_audio(*states: dict):
    """A responder: ``/health`` walks through ``states`` (the last repeats); speech → MP3."""
    remaining = list(states)

    def respond(method, url, body, headers):
        if url.endswith("/health"):
            return remaining.pop(0) if len(remaining) > 1 else remaining[0]
        assert url.endswith("/v1/audio/speech"), url
        return b"ID3-MP3"

    return respond


_READY = {"state": "ready"}


def _local(http, **kwargs) -> KokoroTTS:
    kwargs.setdefault("manager", _FakeManager())
    kwargs.setdefault("feedback", _Feedback())
    kwargs.setdefault("sleep", lambda seconds: None)
    return KokoroTTS(server_http=http, **kwargs)


def _posts(http) -> list:
    return [call for call in http.calls if call[0] == "post_json_for_bytes"]


class TestKokoroRegistration:
    def test_registered_under_its_own_name(self):
        assert TTS_REGISTRY["kokoro"] is KokoroTTS

    def test_from_config_is_defined_on_the_class_itself(self):
        # ADR-014: inheriting OpenAICompatibleTTS.from_config would demand an api_key.
        assert "from_config" in KokoroTTS.__dict__

    def test_builds_from_a_bare_config_without_io(self):
        provider = create_tts_provider({"provider": "kokoro"})

        assert isinstance(provider, KokoroTTS)
        assert provider.audio_ext == "mp3"
        assert provider.requires_api is False

    def test_from_config_carries_every_setting(self):
        http = FakeHttpClient(responder=_health_then_audio(_READY))
        provider = KokoroTTS.from_config(
            {"provider": "kokoro", "voice": "bm_george", "device": "cpu"}, http=http
        )
        provider._manager = _FakeManager()
        provider._fixed_server_http = http

        provider.synthesize("hello")

        payload = _posts(http)[0][2]
        assert payload["voice"] == "bm_george"
        assert payload["device"] == "cpu"

    def test_offered_in_the_sound_provider_picker(self):
        assert "kokoro" in TTS_PROVIDERS


class TestKokoroVoices:
    def test_the_requested_english_voices_are_curated(self):
        curated = {v.voice for v in KokoroTTS.CURATED_VOICES}

        assert curated >= _REQUIRED_VOICES

    def test_every_voice_is_english_with_full_metadata(self):
        for voice in KokoroTTS.CURATED_VOICES:
            assert voice.provider == "kokoro"
            assert voice.lang_code == "en"
            assert voice.name and voice.gender in ("Female", "Male")
            accent = "American" if voice.voice[0] == "a" else "British"
            assert voice.language == f"English ({accent})"
            assert voice.gender == ("Female" if voice.voice[1] == "f" else "Male")

    def test_every_curated_voice_is_pinned_by_the_server(self):
        # A curated voice the server does not pin would be refused at synthesis time.
        assert {v.voice for v in KokoroTTS.CURATED_VOICES} <= set(server.VOICE_FILES)

    def test_listed_by_the_catalog(self):
        assert {v.voice for v in voices_for("kokoro")} == {
            v.voice for v in KokoroTTS.CURATED_VOICES
        }

    def test_offered_in_the_english_auto_detect_row(self):
        values = {o["value"] for o in voice_options_for_language("en")}

        assert "kokoro:af_heart" in values
        assert "kokoro:bm_george" in values

    def test_not_offered_for_another_language(self):
        values = {o["value"] for o in voice_options_for_language("vi")}

        assert not any(value.startswith("kokoro:") for value in values)


class TestKokoroLangCode:
    @pytest.mark.parametrize(
        ("voice", "code"),
        [("af_heart", "a"), ("am_adam", "a"), ("bf_emma", "b"), ("bm_lewis", "b")],
    )
    def test_the_prefix_names_the_accent(self, voice, code):
        assert kokoro_lang_code(voice) == code

    @pytest.mark.parametrize("voice", ["jf_alpha", "zf_xiaobei", "ef_dora", ""])
    def test_a_non_english_voice_is_refused(self, voice):
        with pytest.raises(ProviderError, match="not an English voice"):
            kokoro_lang_code(voice)


class TestKokoroLocalRequest:
    def test_starts_the_managed_server_and_posts_to_it(self):
        manager = _FakeManager(("127.0.0.1", 6123))
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        audio = _local(http, manager=manager).synthesize("Tell me about yourself.")

        assert audio == b"ID3-MP3"
        assert manager.specs == [SPEC]
        (call,) = _posts(http)
        assert call[1] == "http://127.0.0.1:6123/v1/audio/speech"
        assert call[2] == {
            "model": "kokoro",
            "input": "Tell me about yourself.",
            "voice": "af_heart",
            "response_format": "mp3",
            "lang_code": "a",
            "device": "auto",
        }

    def test_a_british_voice_asks_for_the_british_pipeline(self):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        _local(http).synthesize("Cheers.", voice="bf_isabella")

        payload = _posts(http)[0][2]
        assert payload["voice"] == "bf_isabella"
        assert payload["lang_code"] == "b"

    @pytest.mark.parametrize(
        ("speed", "sent"), [(0.8, 0.8), (1.25, 1.25), (5.0, 2.0), (0.1, 0.5)]
    )
    def test_speed_is_sent_as_the_clamped_multiplier(self, speed, sent):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        _local(http).synthesize("hi", speed=speed)

        assert _posts(http)[0][2]["speed"] == sent

    def test_the_natural_pace_sends_no_speed(self):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        _local(http).synthesize("hi", speed=1.0)

        assert "speed" not in _posts(http)[0][2]

    @pytest.mark.parametrize("device", ["cpu", "cuda", "mps"])
    def test_a_known_device_is_sent(self, device):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        _local(http, device=device).synthesize("hi")

        assert _posts(http)[0][2]["device"] == device

    def test_an_unknown_device_is_sent_as_auto(self):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        _local(http, device="tpu").synthesize("hi")

        assert _posts(http)[0][2]["device"] == "auto"


class TestKokoroReadiness:
    def test_reports_the_first_use_download_then_speaks(self):
        fetching = {
            "state": "fetching",
            "done_bytes": 50_000_000,
            "total_bytes": 327_214_577,
        }
        http = FakeHttpClient(responder=_health_then_audio(fetching, fetching, _READY))
        feedback, sleeps = _Feedback(), []

        audio = _local(http, feedback=feedback, sleep=sleeps.append).synthesize("hi")

        assert audio == b"ID3-MP3"
        assert len(sleeps) == 2
        assert feedback.messages[0] == (
            "Kokoro: downloading its voice model, 50 of 327 MB (first use only)…"
        )

    def test_a_failed_fetch_is_one_provider_error_naming_the_file(self):
        failed = {"state": "failed", "message": "could not download kokoro-v1_0.pth"}
        http = FakeHttpClient(responder=_health_then_audio(failed))

        with pytest.raises(ProviderError, match=r"kokoro-v1_0\.pth"):
            _local(http).synthesize("hi")
        assert _posts(http) == []

    def test_cancel_stops_waiting(self):
        http = FakeHttpClient(responder=_health_then_audio({"state": "fetching"}))

        with pytest.raises(ProviderError, match="cancelled"):
            _local(http, feedback=_Feedback(cancel=True)).synthesize("hi")
        assert _posts(http) == []

    def test_gives_up_after_the_deadline(self):
        http = FakeHttpClient(responder=_health_then_audio({"state": "fetching"}))
        ticks = iter([0.0, 10.0, 99_999.0])

        provider = _local(http, clock=lambda: next(ticks))
        with pytest.raises(ProviderError, match="still downloading"):
            provider.synthesize("hi")


class TestKokoroErrors:
    def test_runtime_not_installed_fails_before_any_request(self):
        http = FakeHttpClient(responder=_health_then_audio(_READY))

        with pytest.raises(ProviderError, match="isn't installed"):
            _local(http, manager=_FakeManager(installed=False)).synthesize("hi")
        assert http.calls == []  # nothing fetched, nothing posted (ADR-015 ordering)

    @pytest.mark.parametrize(
        ("voice", "message"),
        [("jf_alpha", "not an English voice"), ("af_nobody", "not a Kokoro voice")],
    )
    def test_an_unservable_voice_fails_before_the_runtime_starts(self, voice, message):
        http = FakeHttpClient(responder=_health_then_audio(_READY))
        manager = _FakeManager()

        with pytest.raises(ProviderError, match=message):
            _local(http, manager=manager).synthesize("hi", voice=voice)
        assert manager.specs == []  # nothing started, nothing downloaded
        assert http.calls == []

    def test_a_remote_server_may_offer_voices_the_local_one_does_not(self):
        http = FakeHttpClient(data=b"ID3")
        provider = KokoroTTS(base_url="http://kokoro.example/v1", http=http)

        provider.synthesize("hola", voice="ef_dora")

        assert http.calls[0][2]["voice"] == "ef_dora"

    def test_a_remote_failure_names_the_server(self):
        def refuse(method, url, body, headers):
            raise ProviderError("HTTP 503 from x", status_code=503)

        provider = KokoroTTS(
            base_url="http://kokoro.invalid/v1", http=FakeHttpClient(responder=refuse)
        )

        with pytest.raises(ProviderError, match=r"kokoro\.invalid") as exc:
            provider.synthesize("hi")
        assert exc.value.status_code == 503


class TestKokoroRemote:
    def test_a_base_url_posts_there_without_starting_anything(self):
        http = FakeHttpClient(data=b"ID3-REMOTE")
        provider = KokoroTTS(
            base_url="http://kokoro.example/v1/",
            voice="am_puck",
            http=http,
            manager=_UntouchableManager(),
        )

        audio = provider.synthesize("hi", speed=0.9)

        assert audio == b"ID3-REMOTE"
        (call,) = http.calls  # no /health poll either
        assert call[1] == "http://kokoro.example/v1/audio/speech"
        # Exactly the OpenAI shape: no private field reaches somebody else's server.
        assert call[2] == {
            "model": "kokoro",
            "input": "hi",
            "voice": "am_puck",
            "response_format": "mp3",
            "speed": 0.9,
        }


class TestKokoroRuntimeSpec:
    def test_registered_as_a_tts_server_runtime(self):
        assert NATIVE_RUNTIMES["kokoro"] is SPEC
        assert (SPEC.section, SPEC.mode) == ("tts", "server")

    def test_python_bounds_match_the_kokoro_package(self):
        # kokoro 0.9.4 declares requires-python >=3.10,<3.13.
        assert SPEC.min_python == (3, 10)
        assert SPEC.max_python == (3, 13)

    def test_installs_kokoro_its_english_g2p_and_the_codec(self):
        packages = " ".join(SPEC.pip_packages)

        assert "kokoro==" in packages
        assert "misaki[en]" in packages
        assert "en_core_web_sm" in packages  # else misaki pip-installs it at first use
        assert "av" in SPEC.pip_packages

    def test_the_server_runs_isolated_and_exits_with_anki(self):
        assert SPEC.server_argv[:3] == ("{python}", "-I", str(_SERVER_SCRIPT))
        assert "--exit-with-stdin" in SPEC.server_argv

    def test_pins_the_hub_major_and_numpy_for_intel_macs(self):
        assert "huggingface_hub<3" in SPEC.pip_packages
        assert (
            "numpy<2; sys_platform == 'darwin' and platform_machine == 'x86_64'"
            in SPEC.pip_packages
        )

    @pytest.mark.parametrize(
        ("platform", "hint"),
        [("darwin", "~1.5 GB"), ("win32", "~1.5 GB"), ("linux", "~6 GB")],
    )
    def test_the_size_hint_follows_the_platform(self, platform, hint):
        from omnia.core.providers.tts.local.kokoro import _size_hint

        assert _size_hint(platform).startswith(hint)

    def test_the_server_and_codec_scripts_ship_with_the_add_on(self):
        assert _SERVER_SCRIPT.is_file()
        assert _CODEC_SCRIPT.is_file()
        assert str(_SERVER_SCRIPT) in SPEC.server_argv
        assert str(_CODEC_SCRIPT) in SPEC.server_argv

    def test_the_codec_loads_the_shared_mp3_encoder(self):
        encode = server._load_encoder(_CODEC_SCRIPT)

        assert callable(encode)
        assert encode.__name__ == "encode"


# --- the server script (runs in the venv; stdlib at module top, so importable here) --------


class TestResolveDevice:
    @pytest.mark.parametrize(
        ("requested", "cuda", "mps", "expected"),
        [
            ("auto", True, True, "cuda"),
            ("auto", False, True, "cpu"),  # MPS measured slower than the CPU for Kokoro
            ("auto", False, False, "cpu"),
            ("cpu", True, True, "cpu"),
            ("cuda", True, False, "cuda"),
            ("cuda", False, True, "cpu"),
            ("mps", False, True, "mps"),
            ("mps", True, False, "cpu"),
            ("tpu", True, False, "cuda"),
        ],
    )
    def test_device_choice(self, requested, cuda, mps, expected):
        assert server.resolve_device(requested, cuda=cuda, mps=mps) == expected


class TestExitWithStdin:
    def test_end_of_stdin_exits_the_process(self):
        exited = threading.Event()
        codes: list[int] = []

        def exit_now(code: int) -> None:
            codes.append(code)
            exited.set()

        server.exit_with_stdin(io.BytesIO(b"ignored bytes"), exit_now)

        assert exited.wait(5)
        assert codes == [0]


class TestConfigureEnvironment:
    def test_espeak_gets_a_short_relative_data_path(self, monkeypatch, tmp_path):
        data_dir = tmp_path / ("x" * 150) / "espeak-ng-data"
        data_dir.mkdir(parents=True)
        stub = types.ModuleType("espeakng_loader")
        stub.get_data_path = lambda: str(data_dir)  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "espeakng_loader", stub)
        monkeypatch.chdir(tmp_path)  # restored after the test
        for name in (
            "ESPEAK_DATA_PATH",
            "PYTORCH_ENABLE_MPS_FALLBACK",
            "HF_HUB_DISABLE_TELEMETRY",
        ):
            monkeypatch.delenv(name, raising=False)

        server.configure_environment()

        assert Path.cwd().resolve() == data_dir.parent.resolve()
        assert os.environ["ESPEAK_DATA_PATH"] == "espeak-ng-data"
        assert os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] == "1"
        assert os.environ["HF_HUB_DISABLE_TELEMETRY"] == "1"


class TestSpeechRequest:
    def test_a_full_request(self):
        body = {
            "input": "hi",
            "voice": "bf_emma",
            "response_format": "mp3",
            "speed": 0.8,
            "lang_code": "b",
            "device": "cpu",
        }

        assert server._speech_request(body) == ("hi", "bf_emma", "b", 0.8, "cpu")

    def test_an_openai_shaped_request_gets_defaults(self):
        assert server._speech_request({"input": "hi", "voice": "am_adam"}) == (
            "hi",
            "am_adam",
            "a",
            1.0,
            "auto",
        )

    @pytest.mark.parametrize(("sent", "used"), [(0.1, 0.5), (9, 2.0), (1.25, 1.25)])
    def test_speed_is_clamped_to_the_offered_range(self, sent, used):
        body = {"input": "hi", "voice": "af_heart", "speed": sent}

        assert server._speech_request(body)[3] == used

    @pytest.mark.parametrize(
        "body",
        [
            {"voice": "af_heart"},
            {"input": "  ", "voice": "af_heart"},
            {"input": "hi"},
            {"input": "hi", "voice": "af_heart", "response_format": "wav"},
            {"input": "hi", "voice": "af_heart", "speed": "fast"},
            {"input": "hi", "voice": "jf_alpha"},
        ],
    )
    def test_a_bad_request_is_refused(self, body):
        with pytest.raises(server.RequestError):
            server._speech_request(body)


def _fake_hub(monkeypatch, tmp_path: Path, files: dict[str, bytes]) -> list[str]:
    """Install a ``huggingface_hub`` whose download writes ``files`` under the cache."""
    calls: list[str] = []

    def hf_hub_download(repo_id, filename, *, revision, cache_dir):
        assert (repo_id, revision) == (server.REPO_ID, server.REVISION)
        calls.append(filename)
        if filename not in files:
            raise OSError("offline")
        path = Path(cache_dir) / "snapshots" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[filename])
        return str(path)

    module = types.ModuleType("huggingface_hub")
    module.hf_hub_download = hf_hub_download  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    return calls


def _pin(data: bytes) -> tuple[int, str]:
    return len(data), hashlib.sha256(data).hexdigest()


class TestAssetStore:
    def test_a_matching_file_is_returned(self, monkeypatch, tmp_path):
        _fake_hub(monkeypatch, tmp_path, {"config.json": b"{}"})
        store = server.AssetStore(tmp_path)

        path = store.fetch("config.json", _pin(b"{}"))

        assert path.read_bytes() == b"{}"
        assert store.bytes_on_disk() == 2

    def test_a_file_off_its_pin_is_deleted_and_refused(self, monkeypatch, tmp_path):
        _fake_hub(monkeypatch, tmp_path, {"config.json": b"tampered"})
        store = server.AssetStore(tmp_path)

        with pytest.raises(server.AssetError, match=r"config\.json"):
            store.fetch("config.json", _pin(b"{}"))
        assert store.bytes_on_disk() == 0

    def test_a_failed_download_names_the_file(self, monkeypatch, tmp_path):
        _fake_hub(monkeypatch, tmp_path, {})

        with pytest.raises(server.AssetError, match=r"kokoro-v1_0\.pth"):
            server.AssetStore(tmp_path).fetch("kokoro-v1_0.pth", _pin(b"x"))


class TestPreparer:
    def _files(self, monkeypatch) -> dict[str, bytes]:
        files = {"config.json": b"{}", "kokoro-v1_0.pth": b"weights"}
        monkeypatch.setattr(
            server, "MODEL_FILES", {name: _pin(data) for name, data in files.items()}
        )
        return files

    def _settle(self, preparer: server.Preparer) -> dict:
        for _ in range(500):
            status = preparer.status()
            if status["state"] != "fetching":
                return status
            threading.Event().wait(0.01)
        raise AssertionError("the fetch never settled")

    def test_becomes_ready_with_verified_paths(self, monkeypatch, tmp_path):
        _fake_hub(monkeypatch, tmp_path, self._files(monkeypatch))
        preparer = server.Preparer(server.AssetStore(tmp_path))

        preparer.start()
        status = self._settle(preparer)

        assert status["state"] == "ready"
        assert status["total_bytes"] == len(b"{}") + len(b"weights")
        assert set(preparer.paths() or {}) == {"config.json", "kokoro-v1_0.pth"}

    def test_an_unexpected_error_still_ends_the_wait(self, monkeypatch, tmp_path):
        self._files(monkeypatch)

        class _BrokenStore(server.AssetStore):
            def fetch(self, filename, pin):
                raise PermissionError("cache dir is read-only")

        preparer = server.Preparer(_BrokenStore(tmp_path))

        preparer.start()
        status = self._settle(preparer)

        assert status["state"] == "failed"
        assert status["message"] == "PermissionError: cache dir is read-only"

    def test_a_failure_is_reported_once_then_retried(self, monkeypatch, tmp_path):
        files = self._files(monkeypatch)
        _fake_hub(monkeypatch, tmp_path, {})
        preparer = server.Preparer(server.AssetStore(tmp_path))

        preparer.start()
        status = self._settle(preparer)
        assert status["state"] == "failed"
        assert "config.json" in status["message"]
        assert preparer.paths() is None

        _fake_hub(monkeypatch, tmp_path, files)  # the network is back
        # Each failed report starts the next attempt, so asking again is what retries it.
        for _ in range(500):
            if preparer.status()["state"] == "ready":
                break
            threading.Event().wait(0.01)
        assert set(preparer.paths() or {}) == {"config.json", "kokoro-v1_0.pth"}


class _FakeSynth:
    #: A pinned voice the fake server refuses, to exercise the server-side error path.
    REFUSED = "af_sky"

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def speak(self, text, voice, lang_code, speed, device):
        self.calls.append((text, voice, lang_code, speed, device))
        if voice == self.REFUSED:
            raise server.RequestError(f"the server refused {voice!r}")
        return b"ID3-WIRE"


class _ReadyPreparer:
    def status(self):
        return {"state": "ready", "message": "", "done_bytes": 1, "total_bytes": 1}


@pytest.fixture
def live_server() -> Iterator[tuple[int, _FakeSynth]]:
    synth = _FakeSynth()
    httpd = ThreadingHTTPServer(
        ("127.0.0.1", 0), server.make_handler(_ReadyPreparer(), synth)
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd.server_address[1], synth
    finally:
        httpd.shutdown()
        httpd.server_close()


class TestServerOverTheWire:
    """The real client against the real handler: the request shape both sides agree on."""

    def _client(self) -> UrllibHttpClient:
        return UrllibHttpClient(timeout=5, retry=RetryPolicy(max_attempts=1))

    def test_the_provider_speaks_through_the_shipped_handler(self, live_server):
        port, synth = live_server
        provider = KokoroTTS(
            voice="bm_fable",
            device="cpu",
            server_http=self._client(),
            manager=_FakeManager(("127.0.0.1", port)),
            feedback=_Feedback(),
        )

        audio = provider.synthesize("Why this company?", speed=0.8)

        assert audio == b"ID3-WIRE"
        assert synth.calls == [("Why this company?", "bm_fable", "b", 0.8, "cpu")]

    def test_a_refused_voice_comes_back_as_a_provider_error(self, live_server):
        port, _synth = live_server
        provider = KokoroTTS(
            voice=_FakeSynth.REFUSED,
            server_http=self._client(),
            manager=_FakeManager(("127.0.0.1", port)),
            feedback=_Feedback(),
        )

        with pytest.raises(ProviderError, match="the server refused") as exc:
            provider.synthesize("hi")
        assert exc.value.status_code == 400

    def _raw_post(self, port: int, body: bytes, content_type: str, length=None):
        import http.client

        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        headers = {"Content-Type": content_type}
        if length is not None:
            headers["Content-Length"] = str(length)
        conn.request("POST", "/v1/audio/speech", body=body, headers=headers)
        status = conn.getresponse().status
        conn.close()
        return status

    def test_a_non_json_body_is_415(self, live_server):
        port, synth = live_server

        assert self._raw_post(port, b"input=hi", "text/plain") == 415
        assert synth.calls == []

    def test_an_oversized_body_is_413(self, live_server):
        port, synth = live_server

        status = self._raw_post(
            port, b"{}", "application/json", server.MAX_BODY_BYTES + 1
        )

        assert status == 413
        assert synth.calls == []

    def test_an_unknown_path_is_404(self, live_server):
        port, _synth = live_server

        with pytest.raises(ProviderError) as exc:
            self._client().get_json(f"http://127.0.0.1:{port}/nope")
        assert exc.value.status_code == 404


class _OverlapRecorder(FakeHttpClient):
    """Speech POSTs take a moment; records the most that were ever in flight at once."""

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._in_flight = 0
        self.peak = 0
        self.posts = 0

    def get_json(self, url, *, params=None, headers=None):
        return {"state": "ready"}

    def post_json_for_bytes(self, url, payload, *, headers=None):
        with self._lock:
            self._in_flight += 1
            self.peak = max(self.peak, self._in_flight)
            self.posts += 1
        threading.Event().wait(0.02)
        with self._lock:
            self._in_flight -= 1
        return b"ID3"


class TestOneRequestAtATime:
    def test_eight_concurrent_syntheses_never_overlap(self):
        recorder = _OverlapRecorder()
        provider = _local(recorder)
        start = threading.Barrier(8)
        errors: list[BaseException] = []

        def speak() -> None:
            start.wait()
            try:
                provider.synthesize("a long interview answer " * 50)
            except BaseException as exc:  # surfaced by the assert below
                errors.append(exc)

        threads = [threading.Thread(target=speak) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert errors == []
        assert recorder.posts == 8
        assert recorder.peak == 1

    def test_separate_instances_share_the_gate(self):
        assert KokoroTTS.REQUEST_GATE is KokoroTTS(voice="bm_george").REQUEST_GATE

    def test_a_remote_server_is_not_gated(self):
        recorder = _OverlapRecorder()
        provider = KokoroTTS(base_url="http://kokoro.example/v1", http=recorder)
        start = threading.Barrier(4)

        def speak() -> None:
            start.wait()
            provider.synthesize("hi")

        threads = [threading.Thread(target=speak) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert recorder.peak > 1


class TestLocalTransport:
    def test_the_timeout_grows_with_the_text_and_nothing_is_retried(self):
        provider = KokoroTTS()

        short, long = provider._server_http("hi"), provider._server_http("x" * 4000)

        assert isinstance(long, UrllibHttpClient)
        assert short._timeout == 120
        assert long._timeout == 120 + 1000
        assert long._retry.max_attempts == 1

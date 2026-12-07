"""Provider sweep: EVERY registered LLM + TTS config builds, runs, and yields non-empty output.

Goal: no provider config has a syntax/wiring gap, and each produces output. HTTP providers
are driven through a single routing :class:`FakeHttpClient` (real provider code + factories
run; only the socket is faked). Non-HTTP providers (edge_tts websocket, piper native runner)
have their transport injected as a fake. Real-credential checks live in the ``integration``
tests and skip unless creds are present.
"""

from __future__ import annotations

import base64
import os

import pytest

from omnia.core.providers import (
    available_llm_providers,
    available_tts_providers,
    create_llm_provider,
    create_tts_provider,
)
from omnia.core.providers.llm.registry import LLM_REGISTRY
from omnia.core.providers.tts.local.piper import PiperTTS
from omnia.core.providers.tts.registry import TTS_REGISTRY
from omnia.core.providers.tts.remote.edge_tts import EdgeTTS
from tests.conftest import FakeHttpClient

_MP3_B64 = base64.b64encode(b"MP3").decode()


def _route(method, url, body, headers):
    if "chat/completions" in url:
        return {"choices": [{"message": {"content": "TEXT"}}]}
    if "images/generations" in url:
        return {"data": [{"b64_json": base64.b64encode(b"IMG").decode()}]}
    if "audio/speech" in url:
        return b"AUDIO"
    if "texttospeech.googleapis.com" in url:
        return {"audioContent": _MP3_B64}
    if "generativelanguage" in url or "aiplatform" in url:
        return {"candidates": [{"content": {"parts": [{"text": "TEXT"}]}}]}
    if "translate_tts" in url:
        return b"MP3"
    if "oauth2.googleapis.com" in url or url.endswith("/token"):
        return {"access_token": "tok", "expires_in": 3600}
    raise AssertionError(f"unexpected URL in sweep: {url}")


@pytest.fixture
def routed_http():
    return FakeHttpClient(responder=_route)


# --- LLM: every provider builds + generates text --------------------------------------
_LLM_CONFIGS = {
    "openai": {"provider": "openai", "api_key": "k"},
    "openrouter": {"provider": "openrouter", "api_key": "k"},
    # A base_url, because this name means "a server you run" and no longer borrows OpenAI's
    # address — a self-hosted endpoint with no address is not a configuration, and the sweep
    # is about exercising each provider as it would really be set up.
    "openai_compatible": {
        "provider": "openai_compatible",
        "api_key": "k",
        "base_url": "http://127.0.0.1:9/v1",
    },
    "gemini": {"provider": "gemini", "api_key": "k"},
    "gemini_vertex": {"provider": "gemini_vertex", "project": "p", "access_token": "t"},
}


class TestLLMSweep:
    def test_every_llm_provider_is_swept(self):
        assert set(_LLM_CONFIGS) == set(LLM_REGISTRY) == set(available_llm_providers())

    @pytest.mark.parametrize("name", sorted(_LLM_CONFIGS))
    def test_llm_provider_builds_and_generates(self, name, routed_http):
        provider = create_llm_provider(_LLM_CONFIGS[name], http=routed_http)
        out = provider.generate_text("hi", system="be brief", max_tokens=8)
        assert out == "TEXT"


# --- TTS: every provider builds; output is non-empty ----------------------------------
# Minimal config to construct each provider without error (no I/O at construction).
_TTS_BUILD_CONFIGS = {
    "google_translate": {"provider": "google_translate"},
    "openai": {"provider": "openai", "api_key": "k"},
    "openrouter": {"provider": "openrouter", "api_key": "k"},
    "openai_compatible": {
        "provider": "openai_compatible",
        "api_key": "k",
        "base_url": "http://127.0.0.1:9/v1",
    },
    "google_cloud": {"provider": "google_cloud", "access_token": "t"},
    "edge_tts": {"provider": "edge_tts"},
    "viettts": {"provider": "viettts", "autostart": False},
    "piper": {"provider": "piper", "model": "voice.onnx"},
    # A base_url so the sweep posts to "a server elsewhere" instead of starting the runtime.
    "kokoro": {"provider": "kokoro", "base_url": "http://127.0.0.1:9/v1"},
    # An omnia-infer-compatible endpoint (ADR-071): the same /v1/audio/speech shape, reached
    # through the vendored client rather than the HTTP client directly.
    "infer": {
        "provider": "infer",
        "base_url": "http://127.0.0.1:9/v1",
        "api_key": "k",
        "model": "kokoro-82m",
    },
}
# The subset whose transport is HTTP (driven through the routing fake). viettts POSTs the same
# OpenAI-compatible /audio/speech as the openai family, so it sweeps through the routing fake
# too — with autostart off so the sweep makes no subprocess/network call.
_TTS_HTTP = (
    "google_translate",
    "openai",
    "openrouter",
    "openai_compatible",
    "google_cloud",
    "viettts",
    "kokoro",
    "infer",
)


class TestTTSSweep:
    def test_every_tts_provider_is_swept(self):
        assert (
            set(_TTS_BUILD_CONFIGS)
            == set(TTS_REGISTRY)
            == set(available_tts_providers())
        )

    @pytest.mark.parametrize("name", sorted(_TTS_BUILD_CONFIGS))
    def test_tts_provider_builds(self, name):
        # Construction must not raise or do I/O for any provider (covers syntax/wiring).
        from omnia.core.providers.tts.base import TTSProvider

        provider = create_tts_provider(_TTS_BUILD_CONFIGS[name])
        assert isinstance(provider, TTSProvider)

    @pytest.mark.parametrize("name", _TTS_HTTP)
    def test_http_tts_synthesizes(self, name, routed_http):
        provider = create_tts_provider(_TTS_BUILD_CONFIGS[name], http=routed_http)
        audio = provider.synthesize("hello world", lang="en")
        assert isinstance(audio, bytes) and len(audio) > 0

    def test_edge_tts_synthesizes_with_injected_transport(self):
        class _FakeSynth:
            def synthesize(self, text, voice, rate="+0%"):
                return b"EDGE-MP3"

        audio = EdgeTTS(synthesizer=_FakeSynth()).synthesize("hi", lang="vi")
        assert audio == b"EDGE-MP3"

    def test_piper_synthesizes_with_injected_runner(self):
        from omnia.core.providers.tts.local.piper import PiperRunner

        class _FakeRunner(PiperRunner):
            # Subclasses the seam so it inherits the no-op ``ensure_ready`` the provider now
            # calls before resolving a voice; a duck-typed stand-in would miss that contract.
            def run(self, text, model_path, **kw):
                # A bare ".onnx" name is looked up in the voice dirs, never downloaded.
                assert model_path.endswith("voice.onnx")
                return b"RIFFwav"

        audio = PiperTTS(model="voice.onnx", runner=_FakeRunner()).synthesize("hi")
        assert audio == b"RIFFwav"

    def test_piper_default_runner_requires_installed_native_runtime(self, tmp_path):
        # The default runner (SidecarPiperRunner) runs piper in the add-on-managed venv
        # (ADR-005). With no runtime installed and no auto-install, it raises the clear
        # "enable it in Advanced" ProviderError from the manager rather than shelling out.
        from omnia.core.providers.errors import ProviderError
        from omnia.core.providers.tts.local.piper import SidecarPiperRunner
        from omnia.core.runtime.native_runtime import NativeRuntimeManager

        # Point the provider at an absolute .onnx this test owns, so the guard being exercised
        # is the manager's — not voice resolution, and never a 60 MB fetch. (This used to lean
        # on the repo's LFS voice, which on CI is a pointer file and would now be re-fetched.)
        model = tmp_path / "voice.onnx"
        model.write_bytes(b"onnx")
        runner = SidecarPiperRunner(manager=NativeRuntimeManager(tmp_path))
        with pytest.raises(ProviderError, match="isn't installed"):
            PiperTTS(model=str(model), runner=runner).synthesize("hi")


# --------------------------------------------------------------------------------------
# Integration: real providers. Skipped unless creds/env present (CI stays green/offline).
# --------------------------------------------------------------------------------------
class TestRealProviderIntegration:
    @pytest.mark.integration
    def test_integration_gemini_vertex_real(self):
        project = os.environ.get("OMNIA_IT_VERTEX_PROJECT")
        if not project:
            pytest.skip(
                "set OMNIA_IT_VERTEX_PROJECT (+ creds) to run the Vertex integration"
                " test"
            )
        config = {
            "provider": "gemini_vertex",
            "project": project,
            "location": os.environ.get("OMNIA_IT_VERTEX_LOCATION", "global"),
            "model": os.environ.get("OMNIA_IT_VERTEX_MODEL", "gemini-2.5-flash"),
            "credentials_path": os.environ.get("OMNIA_IT_VERTEX_CREDS"),
            "use_gcloud": os.environ.get("OMNIA_IT_GCLOUD") == "1",
        }
        out = create_llm_provider(config).generate_text(
            "Reply with the single word: pong"
        )
        assert isinstance(out, str) and out.strip()

    @pytest.mark.integration
    def test_integration_google_translate_tts_real(self):
        if os.environ.get("OMNIA_IT_NETWORK") != "1":
            pytest.skip(
                "set OMNIA_IT_NETWORK=1 to run the free gTTS integration test"
                " (hits network)"
            )
        audio = create_tts_provider(
            {"provider": "google_translate", "lang": "en"}
        ).synthesize("hello")
        assert audio[:3] == b"ID3" or len(audio) > 100  # mp3-ish

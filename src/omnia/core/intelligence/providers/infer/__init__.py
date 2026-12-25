"""omnia-infer endpoints: Omnia's one provider family for every model that used to run inside
the add-on (§5.1-§5.2, ADR-071). Every model-running algorithm now lives in omnia-infer, local or
remote; Omnia only calls providers over HTTP, through the vendored ``omnia_infer.client``.

- ``transport``: :class:`OmniaHttpTransport`, adapting :class:`~omnia.core.system.network.transport.
  HttpClient` to the client's ``Transport`` protocol.
- ``client_factory``: :class:`InferClientFactory`, one endpoint's config → a built
  ``InferClient``/``AdminClient``, woken first (ADR-068).
- ``tts``: :class:`InferTTSProvider`, TTS over ``/v1/audio/speech`` for any endpoint of the
  user's own.
- ``embedder``: :class:`InferEmbedder`, sentence embeddings over ``/v1/embeddings``.
- ``voices``: :class:`InferVoiceCatalog`, one endpoint's voices for pickers and Auto-detect.
- ``admin``: :class:`InferAdmin`, typed ``/admin`` calls (0.8 or newer: an older server is
  said plainly, :class:`ServerTooOldError`).
- ``hearing``: :class:`InferScorer` (candidate transcripts scored against a clip) and
  :class:`InferSoundAlikes` (the words that sound like a word), omnia-infer 1.3.
- ``streaming``: :class:`InferStreamingSTT`, an endpoint's live speech model (omnia-infer 1.5's
  ``WebSocket /v1/audio/stream``, ADR-120).
- ``ocr``: :class:`InferPageReader`, the text on a picture or a PDF page (omnia-infer 1.6's
  ``/v1/ocr``, ADR-148).
- ``voice_activity``: :class:`InferSpeechDetector`, whether a live recording is speech
  (omnia-infer 1.7's ``WebSocket /v1/audio/activity``, ADR-149).
- ``client``: the vendored client's classes, imported from one place (the client's package
  is named nowhere else, so a move of it is one edit).
- ``legacy_choices``: :class:`LegacyChoiceTranslator`, a stored choice naming a deleted 0.5
  local engine, read as the local endpoint's 0.6 model (§5.4).
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.admin import (
    InferAdmin,
    InferRefusedError,
    NotInferServerError,
    ServerTooOldError,
)
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.embedder import InferEmbedder
from omnia.core.intelligence.providers.infer.hearing import (
    InferScorer,
    InferSoundAlikes,
)
from omnia.core.intelligence.providers.infer.legacy_choices import (
    LegacyChoiceTranslator,
)
from omnia.core.intelligence.providers.infer.ocr import InferPageReader
from omnia.core.intelligence.providers.infer.streaming import InferStreamingSTT
from omnia.core.intelligence.providers.infer.transport import OmniaHttpTransport
from omnia.core.intelligence.providers.infer.tts import InferTTSProvider
from omnia.core.intelligence.providers.infer.voice_activity import InferSpeechDetector
from omnia.core.intelligence.providers.infer.voices import InferVoiceCatalog

__all__ = [
    "InferAdmin",
    "InferClientFactory",
    "InferEmbedder",
    "InferPageReader",
    "InferRefusedError",
    "InferScorer",
    "InferSoundAlikes",
    "InferSpeechDetector",
    "InferStreamingSTT",
    "InferTTSProvider",
    "InferVoiceCatalog",
    "LegacyChoiceTranslator",
    "NotInferServerError",
    "OmniaHttpTransport",
    "ServerTooOldError",
]

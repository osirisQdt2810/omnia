"""Live transcription on an omnia-infer endpoint (omnia-infer 1.5's ``WebSocket
/v1/audio/stream``; ADR-120).

- ``transcriber``: :class:`InferStreamingSTT`, the endpoint's live speech model, the
  ``StreamingSTTProvider`` ``ProviderHub.streaming_stt`` builds.
- ``utterance``: :class:`LiveUtterance`, one utterance's sender and reader threads.
- ``support``: :class:`StreamSupport`, which languages a model follows live, asked once.

Pure, apart from the client each opens: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.streaming.support import StreamSupport
from omnia.core.intelligence.providers.infer.streaming.transcriber import (
    InferStreamingSTT,
)
from omnia.core.intelligence.providers.infer.streaming.utterance import LiveUtterance

__all__ = ["InferStreamingSTT", "LiveUtterance", "StreamSupport"]

"""``GET /v1/models[/{id}]``: every model a request may name right now (installed in a mode
this server supports) — listing never starts anything.

Holds ``ModelObject``, ``ModelList``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class ModelObject:
    id: str
    kind: str = ""
    #: The modes a request may name it in (``X-Omnia-Mode``): ``cpu``, ``gpu`` or both.
    modes: tuple[str, ...] = ()
    #: The modes it is running in right now (a request in one of them answers without a load).
    loaded_modes: tuple[str, ...] = ()
    #: The tokens one request may hold, prompt and output together, as the model is served
    #: (the largest of its modes'); 0 for a kind with no such window (stt, tts, image,
    #: embeddings), and from a server older than 0.8.2. Informational: a request past it is
    #: still sent to the engine, which refuses it.
    context_tokens: int = 0
    #: The most tokens one request may generate; 0 for no limit beyond ``context_tokens``.
    max_output_tokens: int = 0
    #: What a request to it can use (1.2): ``prompt`` (a transcription's ``prompt`` biases what
    #: it hears), ``word_timestamps``, ``phonemes`` (it hears sounds and takes a
    #: ``reference_text``), ``score`` (1.3: ``POST /v1/audio/score`` scores candidate
    #: transcripts against a clip; a phoneme model by their phonemes, 1.4), ``stream`` (1.5:
    #: ``WebSocket /v1/audio/stream`` transcribes it live). Empty for a hand-configured model,
    #: and from a server older than 1.2.
    capabilities: tuple[str, ...] = ()
    #: The spoken languages a ``stream`` model transcribes live (1.5; ISO 639-1); empty for a
    #: model without the capability.
    stream_languages: tuple[str, ...] = ()
    object: str = "model"
    owned_by: str = "omnia-infer"


@dataclasses.dataclass(frozen=True)
class ModelList:
    data: tuple[ModelObject, ...] = ()
    object: str = "list"

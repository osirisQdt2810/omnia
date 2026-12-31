"""One model an OpenAI-compatible endpoint says it serves (``GET /models``), and its kind."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from omnia.core.intelligence.providers.errors import ProviderError

#: The kinds a listed model can be for. A model with no ``kind`` is a text model: that is what
#: every stock OpenAI-compatible server (vLLM, Ollama, LM Studio, llama.cpp) lists, and none of
#: them says so. ``stt``: a speech-recognition model (omnia-infer's Whisper), for the speech
#: picker rather than the text one; ``tts``: a voice model, for the voice picker; ``translate``: a
#: model made only for translation.
MODEL_KINDS = ("text", "image", "stt", "tts", "translate")


@dataclass(frozen=True)
class ListedModel:
    """One model an endpoint says it serves, and what it is for."""

    id: str
    kind: str = "text"
    #: Whether the server named a kind Omnia knows (False: a stock server, read as text).
    #: Not part of equality: the same model is the same model however it was listed.
    labelled: bool = field(default=False, compare=False)

    @classmethod
    def from_listing(cls, payload: Any) -> list[ListedModel]:
        """Read ``GET /models`` — the OpenAI shape, plus Omnia's optional ``kind`` per entry.

        ``{"object": "list", "data": [{"id": "...", "kind": "text" | "image" | "stt" | "tts"}, ...]}``. An entry
        without a usable id is skipped; an unknown ``kind`` falls back to text rather than
        hiding the model, since a server from the future should not lose its models here.

        Raises:
            ProviderError: when the answer is not a model list at all.
        """
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Not a model list: {str(payload)[:200]}"
            )
        models: list[ListedModel] = []
        seen: set[str] = set()
        for entry in data:
            model_id = (
                str(entry.get("id") or "").strip() if isinstance(entry, dict) else ""
            )
            if not model_id or model_id in seen:
                continue
            seen.add(model_id)
            named = str(entry.get("kind") or "").strip().lower()
            known = named in MODEL_KINDS
            models.append(cls(model_id, named if known else "text", labelled=known))
        return models

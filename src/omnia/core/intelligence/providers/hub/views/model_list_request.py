"""The page op every model picker asks through: list an endpoint's models, answer by push.

The shared model picker (``gui/shell/kit/web/model-source.js``) asks a page's ``window.omniaModelLoader``
for the models of the endpoint just chosen; each page sends that to Python under its own op
name (``endpoint_models`` or ``endpoint-models``) and hands the op to :class:`ModelListRequest`.
It answers at once, lists the models off the Qt thread
(:class:`~omnia.core.intelligence.providers.endpoints.model_listing.EndpointModelLister`), and pushes the
answer back as ``omniaModelSourceLoaded(token, payload)``, which the picker matches to the
request by its token.

The same op carries a Sound picker's third level (Provider → Model → Voice): a request with
``voices_of: <model>`` lists the voices of that TTS model on the endpoint
(:class:`~omnia.core.intelligence.providers.infer.voices.InferVoiceCatalog`), each voice id as a
model entry's ``value``.

One class for the AI settings page, the settings window's forms and Model sections, Smart
Notes, the Assistant and the reviewer's Pronunciation check: a page differs only in how it
pushes a script into its own webview. No ``aqt`` at import; background work goes through
``anki_compat``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.endpoints.model_listing import (
    EndpointModelLister,
    ModelList,
)
from omnia.core.language.i18n import Text

_logger = get_logger("providers")

#: The kinds a picker may ask for (``phonemes``: an endpoint's sounds models, ADR-101; ``vad``:
#: its voice-activity models, ADR-109; ``score``: its models that score transcripts, 1.3;
#: ``translate``: its text models, those made for translation first, ADR-176).
KINDS = (
    "text",
    "image",
    "stt",
    "tts",
    "embeddings",
    "ocr",
    "phonemes",
    "vad",
    "score",
    "translate",
)

_CANNOT_ASK = Text(
    "Omnia cannot ask for this list (no endpoint or kind of model was named).",
    "Omnia không hỏi được danh sách này (chưa nêu endpoint hay loại model).",
)
_NO_VOICES = Text(
    "This model lists no voice.",
    "Model này không có giọng nào.",
)


class ModelListRequest:
    """Answers one page's ``endpoint_models`` op.

    Args:
        llm: Returns the current LLM settings (where the endpoints live), read per request.
        push: Runs a script in the page's own webview.
        lister: Builds the lister for those settings; injected by tests.
        voices: Lists one endpoint model's voices, ``(config, model, refresh)``; injected by
            tests.
    """

    def __init__(
        self,
        llm: Callable[[], Any],
        push: Callable[[str], None],
        lister: Callable[[Any], EndpointModelLister] = EndpointModelLister,
        voices: Callable[[dict[str, str], str, bool], list[Any]] | None = None,
    ) -> None:
        self._llm = llm
        self._push = push
        self._lister = lister
        self._voices = voices or _endpoint_voices

    def __call__(self, data: Any) -> dict[str, Any]:
        """Start listing; the answer arrives later in ``omniaModelSourceLoaded``."""
        from omnia.core.system import anki_compat

        data = data if isinstance(data, dict) else {}
        token = str(data.get("token", ""))
        provider = str(data.get("provider", ""))
        kind = str(data.get("kind", ""))
        refresh = bool(data.get("refresh"))
        if not token:
            return {"ok": False}
        if not provider or kind not in KINDS:
            # Answered still: the picker waiting on ``token`` says why.
            self._push(self.script(token, ModelList(error=_CANNOT_ASK).payload()))
            return {"ok": False}

        def answer(found: ModelList) -> None:
            self._push(self.script(token, found.payload()))

        voices_of = data.get("voices_of")
        if kind == "tts" and isinstance(voices_of, str) and voices_of:

            def work() -> ModelList:
                return self._list_voices(provider, voices_of, refresh)

        else:

            def work() -> ModelList:
                return self._lister(self._llm()).fetch(provider, kind, refresh=refresh)

        anki_compat.run_in_background(
            work,
            on_success=answer,
            on_failure=lambda exc: answer(self._failed(exc)),
            uses_collection=False,
        )
        return {"ok": True}

    def _list_voices(self, provider: str, model: str, refresh: bool) -> ModelList:
        """The voices of ``model`` on endpoint ``provider`` (off the Qt thread)."""
        settings = self._llm()
        sub = settings.subsection(provider) if settings is not None else None
        config = {
            "base_url": str(getattr(sub, "base_url", "") or ""),
            "api_key": str(getattr(sub, "api_key", "") or "none"),
            "runtime": str(getattr(sub, "runtime", "") or ""),
        }
        found = self._voices(config, model, refresh)
        if not found:
            return ModelList(error=_NO_VOICES)
        return ModelList(models=tuple((voice.voice, voice.label) for voice in found))

    @staticmethod
    def script(token: str, payload: dict[str, Any]) -> str:
        """The script that hands ``payload`` to the picker waiting on ``token``."""
        return (
            "window.omniaModelSourceLoaded && window.omniaModelSourceLoaded("
            f"{json.dumps(token)}, {json.dumps(payload)});"
        )

    @staticmethod
    def _failed(exc: Exception) -> ModelList:
        from omnia.core.language.i18n import Text, text_of

        _logger.exception(
            "providers: listing an endpoint's models failed", exc_info=exc
        )
        reason = text_of(exc)
        if isinstance(reason, Text):
            return ModelList(error=reason)
        words = str(reason)
        # The failure's own words, the same in both languages.
        return ModelList(error=Text(words, words))  # i18n: keep


def _endpoint_voices(config: dict[str, str], model: str, refresh: bool) -> list[Any]:
    """``model``'s voices on the endpoint ``config`` names; opening the list (``refresh``) may
    start this computer's runtime, merely drawing a picker never does."""
    from omnia.core.intelligence.providers.infer import (
        InferClientFactory,
        InferVoiceCatalog,
    )

    catalog = InferVoiceCatalog(InferClientFactory(wake=refresh))
    return catalog.voices(config, model, refresh=refresh)

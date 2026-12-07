"""The page op every model picker asks through: list an endpoint's models, answer by push.

The shared model picker (``gui/shell/kit/web/model-source.js``) asks a page's ``window.omniaModelLoader``
for the models of the endpoint just chosen; each page sends that to Python under its own op
name (``endpoint_models`` or ``endpoint-models``) and hands the op to :class:`ModelListRequest`.
It answers at once, lists the models off the Qt thread
(:class:`~omnia.core.intelligence.providers.endpoints.model_listing.EndpointModelLister`), and pushes the
answer back as ``omniaModelSourceLoaded(token, payload)``, which the picker matches to the
request by its token.

The same op carries a picker's other question to an endpoint: a request with ``ensure:
{model, mode}`` (a model just chosen in a mode, ADR-067) asks
:class:`~omnia.core.intelligence.providers.endpoints.mode_switch.EndpointModeSwitch` to have the server run
it there, and answers ``{ensured, message}`` the same way, by its token.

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
from omnia.core.intelligence.providers.endpoints.mode_switch import (
    EndpointModeSwitch,
    ModeAnswer,
)
from omnia.core.intelligence.providers.endpoints.model_listing import (
    EndpointModelLister,
    ModelList,
)
from omnia.core.language.i18n import Text

_logger = get_logger("providers")

#: The kinds a picker may ask for.
KINDS = ("text", "image", "stt", "tts")

_CANNOT_ASK = Text(
    "Omnia cannot ask for this list (no endpoint or kind of model was named).",
    "Omnia không hỏi được danh sách này (chưa nêu endpoint hay loại model).",
)


class ModelListRequest:
    """Answers one page's ``endpoint_models`` op.

    Args:
        llm: Returns the current LLM settings (where the endpoints live), read per request.
        push: Runs a script in the page's own webview.
        lister: Builds the lister for those settings; injected by tests.
        switch: Builds the mode switch for those settings; injected by tests.
    """

    def __init__(
        self,
        llm: Callable[[], Any],
        push: Callable[[str], None],
        lister: Callable[[Any], EndpointModelLister] = EndpointModelLister,
        switch: Callable[[Any], EndpointModeSwitch] = EndpointModeSwitch,
    ) -> None:
        self._llm = llm
        self._push = push
        self._lister = lister
        self._switch = switch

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
            # Answered still: the picker waiting on ``token`` says why, with its Retry.
            self._push(self.script(token, ModelList(error=_CANNOT_ASK).payload()))
            return {"ok": False}

        ensure = data.get("ensure")
        if isinstance(ensure, dict):
            self._ensure(token, provider, kind, ensure)
            return {"ok": True}

        def answer(found: ModelList) -> None:
            self._push(self.script(token, found.payload()))

        anki_compat.run_in_background(
            lambda: self._lister(self._llm()).fetch(provider, kind, refresh=refresh),
            on_success=answer,
            on_failure=lambda exc: answer(self._failed(exc)),
            uses_collection=False,
        )
        return {"ok": True}

    def _ensure(
        self, token: str, provider: str, kind: str, ensure: dict[str, Any]
    ) -> None:
        """Have ``provider`` serve ``ensure``'s model in its mode (off the Qt thread)."""
        from omnia.core.system import anki_compat

        model = str(ensure.get("model", ""))
        mode = str(ensure.get("mode", ""))

        def failed(exc: Exception) -> ModeAnswer:
            _logger.exception(
                "providers: asking for a model's mode failed", exc_info=exc
            )
            words = str(exc)
            return ModeAnswer("refused", Text(words, words))  # i18n: keep

        anki_compat.run_in_background(
            lambda: self._switch(self._llm()).ensure(provider, kind, model, mode),
            on_success=lambda done: self._push(self.script(token, done.payload())),
            on_failure=lambda exc: self._push(
                self.script(token, failed(exc).payload())
            ),
            uses_collection=False,
        )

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

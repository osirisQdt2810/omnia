"""The test panel of Phrase Check's pane: one sentence checked, the answer pushed back (:class:`Playground`).

It calls the SAME service the clippers call (``CHECK_SERVICE``, looked up by name like Word Lookup
does), so what the panel shows is what a clipper would show for that sentence: the fixes,
each with its reason, and the rewrite with its changed words marked, from the same payload.

The check runs OFF the Qt main thread (a model call takes seconds); the op that starts it answers
at once, and the answer is pushed into the page when it comes, tagged with the run it answers so
a slow answer to an earlier run is never drawn over a later one.

No ``aqt``/``anki`` at load: the background runner and the service lookup are handed in.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.phrase_check import CHECK_SERVICE

logger = get_logger("phrase_check")


class Playground:
    """Checks the panel's sentence through the clippers' service, off the main thread.

    Args:
        push: Runs a script in the page (its frame's ``eval_js``).
        model: The model a check uses now, and Omnia's default ``{provider, model}`` for the
            text kind (read per call: the Model row above may have changed it).
        lookup: Finds a published service by name (``core.components.services.lookup``).
        runner: Runs work off the main thread (``anki_compat.run_in_background``).
        parent: The window a background op belongs to.
    """

    def __init__(
        self,
        push: Callable[[str], None],
        model: Callable[[], tuple[AIChoice, Mapping[str, Any]]],
        *,
        lookup: Callable[[str], Optional[object]] = services.lookup,
        runner: Callable[..., None] = anki_compat.run_in_background,
        parent: Callable[[], Any] = lambda: None,
    ) -> None:
        self._push = push
        self._model = model
        self._lookup = lookup
        self._runner = runner
        self._parent = parent

    def run(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Start checking ``data["text"]``; the answer is pushed with ``data["token"]``.

        Returns:
            ``{"started": True, "model": …}``, or ``{"error": …}`` when nothing was started.
        """
        text = str(data.get("text") or "").strip()
        token = data.get("token")
        if not text:
            return {
                "error": t(
                    "Type a sentence or phrase to check.",
                    "Hãy gõ một câu hoặc cụm từ để kiểm tra.",
                )
            }
        check = self._lookup(CHECK_SERVICE)
        if not callable(check):
            return {
                "error": t(
                    "Phrase Check is off — turn it on to check a sentence.",
                    "Phrase Check đang tắt — hãy bật để kiểm tra một câu.",
                )
            }
        self._runner(
            lambda: check(text),
            on_success=lambda payload: self._answer(token, {"result": payload}),
            on_failure=lambda exc: self._answer(token, {"error": self._said(exc)}),
            parent=self._parent(),
            uses_collection=False,
        )
        return {"started": True, "model": self.model_label()}

    def model_label(self) -> str:
        """The model a check uses now, as the panel names it."""
        try:
            choice, default = self._model()
        # Advice beside a button: a broken provider config must not stop the panel drawing.
        except Exception:
            logger.debug("phrase_check: could not read the model", exc_info=True)
            return ""
        if not choice.inherits:
            return _pair(choice.provider, choice.model)
        named = _pair(
            str(default.get("provider", "") or ""), str(default.get("model", "") or "")
        )
        if not named:
            return t("Omnia’s default", "Mặc định của Omnia")
        return t(
            "Omnia’s default — {model}", "Mặc định của Omnia — {model}", model=named
        )

    def _answer(self, token: Any, answer: dict[str, Any]) -> None:
        self._push(
            "window.phraseCheckPage && window.phraseCheckPage.checked("
            f"{json.dumps(token)}, {json.dumps(answer)});"
        )

    @staticmethod
    def _said(exc: BaseException) -> str:
        """What a failed check says: its own words when they were written for a person
        (``user_facing``, read by name as Word Lookup reads it), else where to look."""
        if getattr(exc, "user_facing", False):
            return message_of(exc)
        logger.error("phrase_check: the test check failed", exc_info=exc)
        return t(
            "Something went wrong checking that — see the Omnia log.",
            "Có lỗi khi kiểm tra câu đó — xem log của Omnia.",
        )


def _pair(provider: str, model: str) -> str:
    """``provider · model`` as the Model row names them, either half alone when the other is
    blank."""
    if provider:
        from omnia.core.intelligence.providers.hub.views.accounts import usage_label

        provider = usage_label("text", provider)
    return " · ".join(part for part in (provider, model) if part)

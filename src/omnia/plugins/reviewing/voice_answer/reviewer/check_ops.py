"""The Pronunciation check panel's ``pycmd`` ops (:class:`CheckOps`), diagnostic only.

Each op acts on the check only when it comes from the reviewer on screen (or its bottom bar),
never from a preview; none of them touches a grade. The plugin registers them with the web
injector under its own id.

Pure: no ``aqt``/``anki`` imports (the check and the reviewer test are handed in).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.plugins.reviewing.voice_answer.feedback.pronunciation import (
        PronunciationCheck,
    )

#: One ``pycmd`` handler: ``(data, context) -> reply``.
Handler = Callable[[dict[str, Any], Any], dict[str, Any]]


class CheckOps:
    """The check panel's ops, by name, each guarded by where it came from.

    Args:
        check: The Pronunciation check while Voice Answer is on (None: off, every op refuses).
        from_reviewer: Whether a message's context is the reviewer on screen or its bottom bar.
    """

    def __init__(
        self,
        check: Callable[[], Optional[PronunciationCheck]],
        from_reviewer: Callable[[Any], bool],
    ) -> None:
        self._check = check
        self._from_reviewer = from_reviewer

    def handlers(self) -> dict[str, Handler]:
        """``{op: handler}`` of every op the panel sends."""
        guarded = self._guarded
        return {
            "pron_open": guarded(lambda check, _data: check.open()),
            # The 🗣 in the bottom bar: opens (and brings into view) or closes the panel.
            "pron_toggle": guarded(lambda check, _data: check.toggle()),
            "pron_close": guarded(lambda check, _data: check.close()),
            "pron_width": guarded(lambda check, data: check.resize(data.get("width"))),
            "pron_play": guarded(lambda check, _data: check.replay()),
            "pron_say": guarded(
                lambda check, data: check.say(str(data.get("text", "")))
            ),
            "pron_recheck": guarded(
                lambda check, data: check.recheck(
                    *(str(data.get(key, "")) for key in ("provider", "model", "mode"))
                )
            ),
            "pron_probe": guarded(lambda check, _data: check.probe()),
            # ↻ Try again: a new take recorded in the panel (press again to stop).
            "pron_retake": guarded(lambda check, _data: check.retake()),
            # The window's own picks: hint, listen to, sounds model.
            "pron_options": guarded(lambda check, data: check.options(data)),
            "pron_models": guarded(lambda check, data: check.list_models(data)),
            # The Sounds section's link: AI settings on 🔑 Keys.
            "pron_keys": guarded(lambda check, _data: check.open_keys()),
            # ↺ Re-run on this audio: the same take heard and weighed again.
            "pron_rerun": guarded(lambda check, _data: check.rerun()),
            # Fit to the answer's level picker, and its "Which models?" link.
            "pron_fit_level": guarded(
                lambda check, data: check.fit_level(str(data.get("level", "")))
            ),
            "pron_guide": guarded(lambda check, _data: check.open_guide()),
        }

    def _guarded(
        self, act: Callable[[PronunciationCheck, dict[str, Any]], None]
    ) -> Handler:
        """``act`` on the check, only from the reviewer on screen and while there is one."""

        def handler(data: dict[str, Any], context: Any) -> dict[str, Any]:
            check = self._check()
            if check is None or not self._from_reviewer(context):
                return {"ok": False}
            act(check, data if isinstance(data, dict) else {})
            return {"ok": True}

        return handler

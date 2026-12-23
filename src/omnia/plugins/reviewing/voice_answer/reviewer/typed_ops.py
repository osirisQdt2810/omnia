"""The ``pycmd`` ops of the items typed on the back of a card (:class:`TypedOps`, TODO 78).

The typing bar sends Enter (``typed``) and its focus (``typed_focus``); the bar's ⌨ switch sends
``answer_by``. Each acts only when it comes from the reviewer on screen (or its bottom bar),
never from a preview. The plugin registers them with the web injector under its own id.

Pure: no ``aqt``/``anki`` imports (the listener, the switch and the reviewer test are handed in).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.reviewing.voice_answer.panel.answer_by import CLICK_OP, AnswerBy

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.plugins.reviewing.voice_answer.listening.moving_on import BackListener

#: One ``pycmd`` handler: ``(data, context) -> reply``.
Handler = Callable[[dict[str, Any], Any], dict[str, Any]]
_REFUSED = {"ok": False}


class TypedOps:
    """The typed items' ops, by name, each guarded by where it came from.

    Args:
        back: The back's listener while Voice Answer is on (None: off, every op refuses).
        answer_by: This computer's Voice | Keyboard for the items.
        from_reviewer: Whether a message's context is the reviewer on screen or its bottom bar.
    """

    def __init__(
        self,
        back: Callable[[], Optional[BackListener]],
        answer_by: AnswerBy,
        from_reviewer: Callable[[Any], bool],
    ) -> None:
        self._back = back
        self._answer_by = answer_by
        self._from_reviewer = from_reviewer

    def handlers(self) -> dict[str, Handler]:
        """``{op: handler}`` of every op the bar and the switch send."""
        return {
            "typed": self._typed,
            "typed_focus": self._focus,
            CLICK_OP: self._switch,
        }

    def _typed(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        back = self._back()
        if back is None or not self._from_reviewer(context):
            return _REFUSED
        return back.typed(str(data.get("text") or ""))

    def _focus(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        back = self._back()
        if back is None or not self._from_reviewer(context):
            return _REFUSED
        back.typing_focus(data.get("focused") is True)
        return {"ok": True}

    def _switch(self, _data: dict[str, Any], context: Any) -> dict[str, Any]:
        if self._back() is None or not self._from_reviewer(context):
            return _REFUSED
        self._answer_by.flip()
        return {"ok": True}

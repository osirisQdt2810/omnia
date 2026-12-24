"""What the panel's page sends (:class:`PanelOps`).

Each op acts only when it comes from the reviewer on screen or its bottom bar, never from a
preview. ``omnia:assistant_panel:<op>``:

``toggle`` (the 💬) · ``close`` · ``width {width}`` · ``focus {inside}`` · ``ask {id, selection,
again}`` · ``send {text, selection, again}`` · ``stop`` · ``mic`` · ``save {turn, field, mode}``
(``append`` or ``replace``) · ``source {ref}`` (a guide section an answer cites, in a guide window)
· ``settings {ai}`` (the quick asks' editor, or the AI settings).

No ``aqt``/``anki`` import: what opens a window is handed in.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.intelligence.assistant import AssistantSettings
from omnia.core.language.i18n import t
from omnia.core.reviewer.web_injector import PycmdHandler
from omnia.plugins.intelligence.assistant_panel.asking import CardConversation
from omnia.plugins.intelligence.assistant_panel.page.view import PanelView
from omnia.plugins.intelligence.assistant_panel.page.windows import PanelWindows
from omnia.plugins.intelligence.assistant_panel.saving import AnswerWriter, FieldHtml


class PanelOps:
    """The page's ops, by name (see the module docstring).

    Args:
        conversation: What they act on.
        settings: The Assistant's settings (the panel's width).
        writer: Saves an answer in a field.
        note: The id of the note on screen (0: none).
        view: Where a save says how it went.
        from_reviewer: Whether a message's context is the reviewer on screen or its bar.
        windows: Opens a guide, the quick asks' editor and the AI settings.
    """

    def __init__(
        self,
        conversation: CardConversation,
        settings: AssistantSettings,
        *,
        writer: AnswerWriter,
        note: Callable[[], int],
        view: PanelView,
        from_reviewer: Callable[[Any], bool],
        windows: PanelWindows,
    ) -> None:
        self._conversation = conversation
        self._settings = settings
        self._writer = writer
        self._note = note
        self._view = view
        self._from_reviewer = from_reviewer
        self._windows = windows

    def handlers(self) -> dict[str, PycmdHandler]:
        """``{op: handler}`` of every op the page sends."""
        talk = self._conversation
        return {
            op: self._guarded(act)
            for op, act in {
                "toggle": lambda _data: talk.toggle(),
                "close": lambda _data: talk.close(),
                "width": self._resize,
                "focus": lambda data: talk.focus(data.get("inside") is True),
                "ask": lambda data: talk.ask(
                    str(data.get("id", "")),
                    str(data.get("selection", "")),
                    data.get("again") is True,
                ),
                "send": lambda data: talk.send(
                    str(data.get("text", "")),
                    str(data.get("selection", "")),
                    data.get("again") is True,
                ),
                "stop": lambda _data: talk.stop(),
                "mic": lambda _data: talk.press_mic(),
                "save": self._save,
                "source": self._source,
                "settings": lambda data: self._windows.settings(data.get("ai") is True),
            }.items()
        }

    def _guarded(self, act: Callable[[dict[str, Any]], Any]) -> PycmdHandler:
        def handler(data: dict[str, Any], context: Any) -> dict[str, Any]:
            if not self._from_reviewer(context):
                return {"ok": False}
            return act(data if isinstance(data, dict) else {}) or {"ok": True}

        return handler

    def _resize(self, data: dict[str, Any]) -> None:
        self._settings.set_panel_width(PanelView.clamp(data.get("width")))

    def _save(self, data: dict[str, Any]) -> dict[str, Any]:
        reply = self._conversation.reply(data.get("turn"))
        field, note_id = str(data.get("field", "")), self._note()
        if reply is None or not reply.markdown or not field or not note_id:
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}

        def done(error: str) -> None:
            said = error or t("Saved to {field}.", "Đã lưu vào {field}.", field=field)
            self._view.call("status", {"text": said, "error": bool(error)})

        self._writer.save(
            note_id,
            field,
            FieldHtml.of(reply.markdown),
            data.get("mode") == "replace",
            done,
        )
        return {"ok": True}

    def _source(self, data: dict[str, Any]) -> None:
        ref = data.get("ref")
        if not isinstance(ref, dict):
            return
        path, section = str(ref.get("path", "")), ref.get("section")
        # Only a section an answer cites: the page cannot make Omnia open anything else.
        if isinstance(section, int) and self._conversation.cites(path, section):
            self._windows.guide(path, section)

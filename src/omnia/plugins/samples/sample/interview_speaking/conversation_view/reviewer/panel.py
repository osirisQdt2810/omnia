"""Conversation View in the reviewer: the button per card and the panel's ``load`` handler.

Drawn through the web injector: the CSS and the script library
(``gui/samples/sample/interview_speaking/conversation_view/web``, after the card-slot library of
``core/reviewer/placement/card_slot``) as static assets on both sides, the button as per-card JS
— only a check of the card's note type, its note's tags and whether it lists follow-ups. The
conversation is read on click, through the pycmd router (``omnia:thread_view:load:<note
id>:<side>``): the source that owns the note (:class:`~..sources.SourcePicker`) names the thread
to gather by tag (or the note alone), never by deck; each note is read with the fields of its own
note type's entry, since a conversation may span note types. A mock interview's card gets its
scenario, rubric and pushbacks (:class:`~..transcript.MockView`). Each step carries its progress
(:class:`.progress.ProgressReader`), and the practice run and the topic chips have their own
handlers (:class:`.practice.PracticeRun`, :class:`.links.TopicLinks`).
"""

from __future__ import annotations

import json
from typing import Any, Optional, cast

import omnia.gui.samples.sample.interview_speaking.conversation_view as _tv_gui
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.placement.card_slot import SLOT_JS
from omnia.core.reviewer.placement.corner import corner_css
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.core.reviewer.web_injector import WebAsset, WebInjector
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    LABELS,
    ThreadButton,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.links import (
    TopicLinks,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.practice import (
    PracticeRun,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.progress import (
    ProgressReader,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    SourcePicker,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    LoadRequest,
    ThreadNote,
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    MockView,
    PanelOptions,
    PanelView,
)
from omnia.plugins.samples.sample.scope import FeatureScope

_CSS = corner_css("#omnia-thread-view", "omnia-tv--") + read_asset(
    _tv_gui.__file__, "web", "thread.css"
)
#: Defines ``window.omniaSlot`` and ``window.omniaThreadView`` once per page; injected on both
#: sides before the per-card JS.
_LIB_JS = SLOT_JS + "\n" + read_asset(_tv_gui.__file__, "web", "thread.js")
#: The card on screen has no conversation, or is of a note type the feature is off for.
_CLEAR_JS = "window.omniaThreadView && window.omniaThreadView.clear();"
#: The feature was switched off: the button, its stylesheet, its listeners and the library go.
_REMOVE_JS = "window.omniaThreadView && window.omniaThreadView.remove();"

#: Load replies that are not a conversation (shown in the panel in place of one).
_NOTE_GONE = Text("This note no longer exists.", "Note này không còn nữa.")
_NO_CONVERSATION = Text(
    "This note is no longer in a conversation.",
    "Note này không còn thuộc cuộc hội thoại nào.",
)


class ThreadReviewer:
    """Draws the 💬 button on conversation cards and answers the panel's requests.

    Built per start from that start's scope (the settings and the note types it is on):
    :meth:`attach` registers it with the web injector, :meth:`detach` takes everything off
    again.
    """

    def __init__(self, scope: FeatureScope) -> None:
        self._scope = scope
        self._settings = cast(ConversationViewSettings, scope.settings)
        self._spec = ThreadSpec.from_settings(scope.settings)
        self._sources = SourcePicker()
        self._progress = ProgressReader()
        self._practice = PracticeRun(self._note)
        self._links = TopicLinks()

    def attach(self, web: WebInjector, plugin_id: str) -> None:
        """Register the assets, the per-card button and the panel's handlers."""
        web.add_asset(
            plugin_id, WebAsset(css=_CSS, question_js=_LIB_JS, answer_js=_LIB_JS)
        )
        web.add_dynamic(
            plugin_id,
            on_question=lambda card: self.button_js(card, QUESTION),
            on_answer=lambda card: self.button_js(card, ANSWER),
        )
        web.add_handler(plugin_id, "load", self.on_load)
        for handlers in (self._practice.handlers(), self._links.handlers()):
            for op, handler in handlers.items():
                web.add_handler(plugin_id, op, handler)

    @staticmethod
    def detach(web: WebInjector, plugin_id: str) -> None:
        """Remove what :meth:`attach` registered and take the button off the page.

        Static and idempotent: the plugin may be disabled without having been enabled. A
        practice answer in progress is dropped.
        """
        web.remove(plugin_id)
        PracticeRun.cancel_any()
        anki_compat.reviewer_eval(_REMOVE_JS)

    def button_js(self, card: Any, side: str) -> Optional[str]:
        """The JS drawing ``card``'s button on ``side``, or clearing it off any other card.

        Only the card's note type, its note's tags and whether it lists follow-ups are read
        here: the conversation waits for a click. A note type the feature is off for gets no
        button, whatever its tags.
        """
        if card is None:
            return None
        if not self._scope.applies_to(anki_compat.card_note_type_name(card)):
            return _CLEAR_JS
        note = card.note()
        if self._spec.thread_of(note.tags) is None and not self._spec_of(
            note
        ).lists_follow_ups(dict(note.items())):
            return _CLEAR_JS
        button = ThreadButton(note.id, side, self._settings.position)
        return (
            "window.omniaThreadView && window.omniaThreadView.render("
            f"{json.dumps(button.payload())});"
        )

    def on_load(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Pycmd handler: the conversation of the note in ``data``, as the panel draws it.

        ``{"ok": True, "kind": "conversation" | "mock", "steps": [...], "practice": bool}``
        (a mock adds its ``scenario`` and ``rubric``), or ``{"ok": False, "error": <the words
        to show>}``.
        """
        request = LoadRequest.parse(data)
        if request is None:
            return self._failed(LABELS["error"])
        # Broad at this boundary: a click must get an answer the panel can show, never a
        # panel stuck on "Loading…"; the cause is logged.
        try:
            return self._load(request)
        except Exception:
            get_logger().exception("thread_view: could not load the conversation")
            return self._failed(LABELS["error"])

    def _load(self, request: LoadRequest) -> dict[str, Any]:
        note = anki_compat.get_note_or_none(request.note_id)
        if note is None:
            return self._failed(_NOTE_GONE)
        current = self._read(note)
        source = self._sources.for_note(current)
        if source is None:
            return self._failed(_NO_CONVERSATION)
        thread = source.thread(current)
        notes = [current] if thread is None else self._gather(note, thread)
        mock = MockView(current) if current.mock else None
        if mock is not None:
            notes = mock.notes(notes)
        conversation = source.conversation(current, notes)
        if mock is not None:
            conversation = conversation.without(current.note_id)
        progress = self._progress.read(
            nid for step in conversation.steps for nid in step.note_ids
        )
        options = PanelOptions(
            show_later=self._settings.show_later_turns,
            hide_unreached=self._settings.hide_unreached_answers,
        )
        steps = PanelView(
            conversation, current, request.side, progress, options
        ).steps()
        reply: dict[str, Any] = {
            "ok": True,
            "kind": "mock" if mock is not None else "conversation",
            "steps": steps,
            "practice": self._practice.available(),
        }
        if mock is not None:
            reply.update(mock.payload())
        return reply

    def _gather(self, note: Any, thread: str) -> list[ThreadNote]:
        """The notes of ``thread`` (the note on screen read once)."""
        found = []
        for nid in anki_compat.find_note_ids(self._search(thread)):
            other = note if nid == note.id else anki_compat.get_note_or_none(nid)
            if other is not None:
                found.append(self._read(other))
        return found

    def _note(self, note_id: int) -> Optional[ThreadNote]:
        """Note ``note_id`` read for a practice check, or None when it is gone."""
        note = anki_compat.get_note_or_none(note_id)
        return self._read(note) if note is not None else None

    def _spec_of(self, note: Any) -> ThreadSpec:
        """The spec reading ``note``: the fields of its note type's entry (or the fallback)."""
        entry = self._scope.entry_for(anki_compat.note_note_type_name(note))
        return self._spec.with_fields(entry)

    def _read(self, note: Any) -> ThreadNote:
        """``note`` read with the fields of its own note type's entry (or the fallback)."""
        return self._spec_of(note).read(note.id, note.tags, dict(note.items()))

    def _search(self, thread: str) -> str:
        """The Anki search for ``thread``'s notes.

        A SUPERSET, trimmed by ``ThreadNote.in_thread``: ``tag:`` also matches child tags
        (``thread::a::b``), and ``_``/``*`` in an id are wildcards there. Only what would end the
        quoted term early is escaped; Anki refuses an escape it does not recognise.
        """
        tag = anki_compat.escape_search_term(self._spec.thread_tag(thread))
        return f'"tag:{tag}"'

    @staticmethod
    def _failed(message: Text) -> dict[str, Any]:
        """The reply the panel shows in place of a conversation: ``message``, resolved."""
        return {"ok": False, "error": tr(message)}

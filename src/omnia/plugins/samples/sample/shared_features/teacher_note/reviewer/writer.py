"""Who writes the teacher's notes: :class:`NoteWriter`.

Published by name (:data:`WRITER`), so the feature that asks a card's questions finds it without
importing it (ADR-019), and finds nothing while this one is off. One request for each answer, off
the main thread, to the model of that card; the answer's asker is told once, on the main thread,
whatever happened. Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import language, message_of, tr
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.teacher_note.asking import (
    NoteReply,
    NoteRequest,
)
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    ModelChoice,
    NoteStyle,
    TeacherNoteNoteType,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")

#: The name it is published under: ``writes(card)`` and ``ask(card, request, done)``.
WRITER = "teacher_note.writer"
#: Room for a model that thinks inside the same allowance; the note itself is far shorter.
MAX_TOKENS = 3000


class NoteWriter:
    """Writes a teacher's note on an answer given on a card.

    Args:
        ctx: Where the text models come from.
        scope: Where the feature is on, with each note type's model and wording.
    """

    def __init__(self, ctx: PluginContext, scope: FeatureScope) -> None:
        self._ctx = ctx
        self._scope = scope

    def publish(self) -> None:
        """Write notes from now on."""
        services.provide(WRITER, self)

    @staticmethod
    def withdraw() -> None:
        """Write no more; harmless when nobody does."""
        services.revoke(WRITER)

    # --- what the asker calls ---------------------------------------------------------------
    def writes(self, card: Any) -> bool:
        """Whether an answer on ``card`` gets a note: it is on there, and its model is set up."""
        try:
            return self._model(card) is not None
        # Broad at this boundary: a model that cannot be built (no key, a deleted endpoint) is
        # no model, and the learner ticks their own answer.
        except Exception as exc:
            logger.info("teacher_note: no model to ask: %s", exc)
            return False

    def ask(
        self,
        card: Any,
        asked: Mapping[str, Any],
        done: Callable[[Mapping[str, Any]], None],
    ) -> None:
        """Have the note on ``asked`` written; ``done`` gets it, or ``{"error": why}``."""
        request = NoteRequest.of(asked, self._style(card))
        model = self._model(card)
        if model is None:
            done({"error": ""})
            return

        def write() -> NoteReply:
            reply = model.generate_text(
                request.prompt(),
                system=request.system(),
                temperature=0,
                max_tokens=MAX_TOKENS,
            )
            return NoteReply.parse(reply, request)

        def written(reply: NoteReply) -> None:
            if reply.error:
                logger.info("teacher_note: a tick with nothing said for it: left out")
            done({**reply.payload(), "error": tr(reply.error)})

        def failed(exc: Exception) -> None:
            logger.warning("teacher_note: no note: %s", exc)
            done({"error": message_of(exc) or type(exc).__name__})

        # No label: the card says that the note is on its way, and a progress window would
        # cover it.
        anki_compat.run_in_background(
            write, on_success=written, on_failure=failed, uses_collection=False
        )

    # --- helpers --------------------------------------------------------------------------
    def _model(self, card: Any) -> Optional[Any]:
        """The text provider for ``card``; None where no note is written."""
        choice = self._choice(card)
        if choice is None:
            return None
        return self._ctx.providers.llm(
            provider=choice.provider, model=choice.model, mode=choice.mode
        )

    def _choice(self, card: Any) -> Optional[ModelChoice]:
        entry = self._entry(card)
        if entry is None:
            return None
        return entry.choice_for(anki_compat.card_template_name(card))

    def _style(self, card: Any) -> NoteStyle:
        entry = self._entry(card)
        if entry is None:
            return NoteStyle()
        return entry.style_for(anki_compat.card_template_name(card), language())

    def _entry(self, card: Any) -> Optional[TeacherNoteNoteType]:
        """The settings of ``card``'s note type; None where the feature is off."""
        note_type = anki_compat.card_note_type_name(card)
        if not self._scope.applies_to(note_type):
            return None
        entry = self._scope.entry_for(note_type)
        return entry if isinstance(entry, TeacherNoteNoteType) else None

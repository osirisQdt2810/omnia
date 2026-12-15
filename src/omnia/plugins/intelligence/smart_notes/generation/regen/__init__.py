"""The regeneration capability Smart Notes publishes for other plugins to call.

Smart Notes' generation machinery is built for callers that live inside it: the batch runner,
the editor button, the review-time evaluator. Each of them already holds a
:class:`~omnia.plugins.intelligence.smart_notes.engine.service.GenerationService`, already knows
which of ``(results, blocked, failed)`` it cares about, and already runs on a thread where
touching the collection is legal. A *stranger* — a clipper reaching Omnia over loopback HTTP — has
none of that, and must not acquire it by importing Smart Notes (see :mod:`omnia.core.components.services` for
why an import is exactly the wrong handle to hold on a feature that can be switched off).

So this package is the translation layer, and the whole of it:

* **one status per field, always.** Not an exception, not a silent omission. A field the user
  clicked always comes back saying what happened to it, in a vocabulary
  (:data:`STATUS_GENERATED` … :data:`STATUS_NOT_GENERATABLE`) small enough to render as a
  button state plus a tooltip. Those strings cross an HTTP boundary, so they are constants here
  and a test pins them.
* **one field's problem is that field's problem.** "Generate all" runs to the end and reports
  what failed; nothing aborts the rest. The engine already isolates a failing tool chain
  (:class:`~omnia.plugins.intelligence.smart_notes.engine.note_run.FailedField`); this adds the same
  promise for the gates *around* it, and for the fields the engine drops without a word.
* **the collection is main-thread-only.** Every read and every write is marshalled onto the Qt
  main thread and awaited (:meth:`NoteAccess.on_main`), because
  :meth:`RegenerationService.regenerate` is called from an HTTP worker. Provider calls stay on
  the calling thread — they are the slow part, and the main thread must never wait for them.

The one place this deliberately DIFFERS from an existing entry point is the per-field
``enabled`` checkbox.
:func:`~omnia.plugins.intelligence.smart_notes.generation.field_menu.single_field_config` forces
``enabled=True``, because the editor's right-click menu means "generate this, now,
whatever the batch settings say" and the user is looking straight at the field. A clipper is not
that: it renders a button per field from a config it cannot see, so an unticked Generate box
must come back as :data:`STATUS_RULE_OFF` with an instruction, never as a generation the user
never asked for.

- ``service``: :class:`RegenerationService`, published under :data:`REGENERATION_SERVICE`.
- ``outcome``: :class:`FieldOutcome` and the ``STATUS_*`` vocabulary.
- ``classifier``: :class:`FieldClassifier`, what a request attempts, refuses or holds back.
- ``wording``: why a field was refused or skipped, as a sentence.
- ``note_access``: :class:`NoteAccess`, the note read and written on the main thread.

Callers import from this package. A test that patches something the package uses internally
patches the defining submodule.
"""

from omnia.plugins.intelligence.smart_notes.generation.regen.classifier import (
    FieldClassifier,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.note_access import (
    CollectionClosedError,
    NoteAccess,
    NoteSnapshot,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.outcome import (
    REGENERATION_SERVICE,
    STATUS_BLOCKED,
    STATUS_ERROR,
    STATUS_GENERATED,
    STATUS_NO_RULE,
    STATUS_NOT_GENERATABLE,
    STATUS_READY,
    STATUS_RULE_OFF,
    STATUS_SKIPPED,
    FieldOutcome,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.service import (
    RegenerationService,
)

__all__ = [
    "REGENERATION_SERVICE",
    "STATUS_BLOCKED",
    "STATUS_ERROR",
    "STATUS_GENERATED",
    "STATUS_NOT_GENERATABLE",
    "STATUS_NO_RULE",
    "STATUS_READY",
    "STATUS_RULE_OFF",
    "STATUS_SKIPPED",
    "CollectionClosedError",
    "FieldClassifier",
    "FieldOutcome",
    "NoteAccess",
    "NoteSnapshot",
    "RegenerationService",
]

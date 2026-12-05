"""The per-field vocabulary a regeneration answers in, which crosses the loopback (:class:`FieldOutcome`).

The STATUS_* strings render as a clipper's button state plus a tooltip, so they are
constants here and a test pins them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


# The name Smart Notes publishes this capability under. A consumer uses the literal string
# (importing this module would defeat the point of the registry), so the value is frozen by a
# test on this side of the boundary and mirrored on the other.
REGENERATION_SERVICE = "smart_notes.regeneration"


# --- the status vocabulary --------------------------------------------------------------
# Exactly these strings, and only these. They are the wire format between Omnia and the
# clippers: renaming one is a breaking protocol change, not a refactor.
STATUS_GENERATED = "generated"  # produced and written to the note


# The engine's skip gate dropped it (nothing to work from). The review-edit refresh ALSO uses
# it for "kept, because the user edited it while it was being regenerated" — the message says
# which; the clipper path never produces that one (it does not compare-and-set).
STATUS_SKIPPED = "skipped"


STATUS_BLOCKED = "blocked"  # a precondition outside the field itself refused it


STATUS_ERROR = "error"  # it was attempted and the tool chain produced nothing


# No generation row targets this field (or it IS the base field, which is never generated).
STATUS_NO_RULE = "no_rule"


STATUS_RULE_OFF = "rule_off"  # a row exists but its Generate checkbox is unticked


STATUS_NOT_GENERATABLE = "not_generatable"  # this build cannot generate the row's type


# Only :meth:`RegenerationService.field_states` returns this one: it is the "would be
# attempted" preview state, and by definition no finished run ever ends in it.
STATUS_READY = "ready"


@dataclass(frozen=True)
class FieldOutcome:
    """What happened to ONE field in a regeneration request.

    ``status`` is one of this module's ``STATUS_*`` constants. ``message`` is the reason a human
    should be shown — empty only when the field generated, since success explains itself.
    ``text`` carries the field's new HTML (or its ``<img>``/``[sound:…]`` reference) when
    ``status`` is :data:`STATUS_GENERATED`, so a caller can repaint without re-reading the note.
    """

    field: str
    status: str
    message: str = ""
    text: str = ""

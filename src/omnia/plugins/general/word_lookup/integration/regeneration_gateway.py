"""word_lookup's view of smart_notes' regeneration, through the core service seam (ADR-019)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.general.word_lookup.services.errors import (
    RegenerationDisabledError,
    RegenerationUnavailableError,
)
from omnia.plugins.general.word_lookup.services.payloads import (
    STATE_NO_RULE,
    STATE_UNAVAILABLE,
)

logger = get_logger("word_lookup")

# The service seam smart_notes publishes its regeneration on (see ``core/components/services``).
REGENERATION_SERVICE = "smart_notes.regeneration"


# The top-level ``regenerate_reason`` vocabulary: WHY a client may not ask for a regeneration.
# Two different problems used to reach the user as one message ("turn on Regenerate from
# clippers"), and only one of them names a box they can actually reach — the other is Smart
# Notes being off, where that box does not exist. Wire format, like the field states above.
# Nothing publishes regeneration at all (Smart Notes is off, or this build has no seam).
REASON_UNAVAILABLE = "unavailable"

REASON_OFF = "off"  # it is there, and the user unticked its clipper switch


class RegenerationGateway:
    """word_lookup's view of smart_notes' regeneration, taken through the core service seam.

    The read path is TOTAL: smart_notes may be disabled, absent from this build, or raising,
    and a lookup must still answer exactly as it did before regeneration existed — so
    :meth:`can_regenerate` and :meth:`field_states` degrade to "unavailable" instead of failing.

    The write path is not: :meth:`regenerate` raises, because a client that asked to spend the
    user's LLM credits is owed a reason it can show them.
    """

    def __init__(self, service: Optional[Any]) -> None:
        self._service = service

    @classmethod
    def resolve(cls) -> RegenerationGateway:
        """Build a gateway around the published regeneration service (``None`` when absent)."""
        try:
            from omnia.core.components import services
        except ImportError:
            # The seam is not in this build at all. A lookup must not care.
            return cls(None)
        try:
            return cls(services.lookup(REGENERATION_SERVICE))
        except Exception:
            # Never let a broken seam take the lookup down with it.
            logger.exception("word_lookup: could not resolve %s", REGENERATION_SERVICE)
            return cls(None)

    @property
    def available(self) -> bool:
        """Whether a regeneration service is published at all."""
        return self._service is not None

    def can_regenerate(self) -> bool:
        """Whether a client may ask for a regeneration right now (the user's own switch)."""
        return not self.regenerate_reason()

    def regenerate_reason(self) -> str:
        """Why a client may not ask for a regeneration — ``""`` when it may.

        :meth:`can_regenerate` is derived from this rather than the other way round, so the flag
        and the reason a client shows for it can never disagree.

        Returns:
            :data:`REASON_UNAVAILABLE` (nobody publishes regeneration, or asking failed — either
            way there is no box to tick), :data:`REASON_OFF` (it is published and the user
            unticked "Regenerate from clippers"), or ``""``.
        """
        if self._service is None:
            return REASON_UNAVAILABLE
        try:
            enabled = bool(self._service.can_regenerate())
        except Exception:
            # A broken provider is not the user's setting: telling them to tick a box would be
            # a positive claim about a switch we never managed to read.
            logger.exception("word_lookup: can_regenerate failed")
            return REASON_UNAVAILABLE
        return "" if enabled else REASON_OFF

    def field_states(self, note_id: int, field_names: Sequence[str]) -> dict[str, str]:
        """Return one generation state per name in ``field_names``.

        Total by construction: every requested name gets a state, so a client never has to
        interpret a missing key. A name smart_notes reported on gets its state; the rest fall
        back to :data:`STATE_NO_RULE` when smart_notes ANSWERED and :data:`STATE_UNAVAILABLE`
        when it did not — because ``no_rule`` is a positive claim about the user's config ("add
        a rule in Anki"), and making it about a field whose rule exists sends them to fix
        something that is not broken.
        """
        if self._service is None:
            return dict.fromkeys(field_names, STATE_UNAVAILABLE)
        reported: dict[str, str] = {}
        try:
            reported = dict(self._service.field_states(int(note_id)) or {})
        except Exception:
            logger.exception("word_lookup: field_states failed for note %s", note_id)
        # An EMPTY map is smart_notes' own failure value, not an answer: its ``field_states``
        # catches everything and degrades to ``{}`` rather than raising, while a successful call
        # reports one state per field of the note — and a note type with no fields does not
        # exist. So "it said nothing" and "it broke" are the same case, and neither is a rule.
        fallback = STATE_NO_RULE if reported else STATE_UNAVAILABLE
        return {name: str(reported.get(name) or fallback) for name in field_names}

    def regenerate(self, note_id: int, fields: Optional[Sequence[str]]) -> list[Any]:
        """Regenerate ``fields`` (``None`` = all) and return smart_notes' per-field outcomes.

        Raises:
            RegenerationUnavailableError: smart_notes publishes no regeneration service.
            RegenerationDisabledError: the user switched clipper regeneration off.
        """
        if self._service is None:
            raise RegenerationUnavailableError(
                "Smart Notes is off, so there is nothing to regenerate with"
            )
        # Deliberately NOT self.can_regenerate(): on the write path an unexpected failure must
        # surface as a 500, not be reported to the user as "you turned this off".
        if not bool(self._service.can_regenerate()):
            raise RegenerationDisabledError(
                "Regenerating from a clipper is off — turn on "
                "“Regenerate from clippers” in Smart Notes → General."
            )
        return list(self._service.regenerate(int(note_id), fields))

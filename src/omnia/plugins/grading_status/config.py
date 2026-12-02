"""Grading-status settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from it via
:func:`omnia.core.config.schema.schema_from_model`.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.plugins.grading_status.logic import DEFAULT_POSITION, POSITIONS


class GradingStatusSettings(PersistedModel):
    """Settings for the reviewer's grading-status label."""

    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a corner added by a
    # newer build must not make this one refuse the section; an unknown value is drawn in the
    # default corner (``logic.normalize_position``).
    position: str = Field(
        DEFAULT_POSITION,
        choices=POSITIONS,
        description=(
            "Which corner of the card area the label sits in.\n"
            "• top_right (default), top_left, bottom_right or bottom_left.\n"
            "• It floats over the card without moving it, and never covers Anki's "
            "answer buttons; the top corners sit below Anki's flag and mark star.\n"
            "• bottom_right leaves room for Auto Flip's countdown ring."
        ),
    )
    compact: bool = Field(
        False,
        title="Icon only",
        description=(
            "Hide the label's text and keep only its ⚖ icon.\n"
            "• Hover over the icon, or click it, to see which features grade the card.\n"
            "• To remove the label completely, switch Grading Status off."
        ),
    )

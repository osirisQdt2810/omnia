"""One row that shows and leads: :class:`Lead` (pure)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any, Optional

from omnia.core.language.i18n import tr
from omnia.gui.shell.settings.categories import FeatureStyle


@dataclass(frozen=True)
class LeadTarget:
    """Where **Open** goes.

    Attributes:
        pane: The pane's id.
        tab: The tab of it, or ``""``.
        key: The setting to mark there, or ``""``.
        note_type: What to put on screen there: a note type's id in a feature's own Note types,
            its name on a sample feature's form; ``""``: nothing.
        card: The card of it, or ``""``.
    """

    pane: str
    tab: str = ""
    key: str = ""
    note_type: str = ""
    card: str = ""


@dataclass(frozen=True)
class LeadValue:
    """What a setting is now.

    Attributes:
        text: The value, as its own form says it.
        cards: The cards it holds for (``""``: all that matter).
    """

    text: str
    cards: str = ""


@dataclass(frozen=True)
class Lead:
    """One row.

    Attributes:
        name: The setting, or the feature.
        line: What it does here, in a few words.
        target: Where it is changed.
        owner: Whose setting it is; ``""`` where the row is the owner itself.
        look: The owner's icon and hue.
        values: What it is now.
        on: Whether the feature acts on the note type; None where that is not asked.
        note: What else matters about the owner now ("off").
    """

    name: str
    line: str
    target: LeadTarget
    owner: str = ""
    look: Optional[FeatureStyle] = None
    values: tuple[LeadValue, ...] = ()
    on: Optional[bool] = None
    note: str = ""

    def payload(self) -> Mapping[str, Any]:
        """The row as the page draws it."""
        look = self.look
        return {
            "name": tr(self.name),
            "line": tr(self.line),
            "owner": tr(self.owner),
            "icon": look.icon if look is not None else "",
            "hue": look.hue if look is not None else "",
            "values": [asdict(value) for value in self.values],
            "on": self.on,
            "note": tr(self.note),
            "target": asdict(self.target),
        }

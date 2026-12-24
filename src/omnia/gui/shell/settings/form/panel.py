"""A feature's settings panel over its stored values."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.fields import (
    ShortcutDescriber,
    field_payloads,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository
    from omnia.core.components.config.fields import ConfigField
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices


logger = get_logger()

#: What a scoped-only row says on the feature's own page, in place of its control.
_PICK_A_SCOPE = Text(
    "Pick a note type / card under Note types / cards to choose its fields.",
    "Chọn một note type / thẻ ở Note type / thẻ để chọn field của nó.",
)


def stored_values(repo: ConfigRepository, plugin_id: str) -> dict[str, Any]:
    """What a plugin's settings form starts from: its typed settings, or the raw section.

    An unparseable section — written by an older build, hand-edited, or carried in by sync —
    makes ``feature_settings`` raise for the WHOLE section. Refusing to open the form then is
    what turns that into a dead button with no message and no way back, so the stored values
    are shown raw instead, and the offending field can be corrected in the form that will then
    refuse to save it wrong again.
    """
    try:
        settings = repo.feature_settings(plugin_id)
    except Exception:
        logger.exception("settings: %s has an unreadable section", plugin_id)
        return repo.raw_section(plugin_id)
    return settings.dict() if settings is not None else {}


def panel_payload(
    *,
    plugin_id: str,
    name: str,
    fields: list[ConfigField],
    values: dict[str, Any],
    describe_shortcut: ShortcutDescriber = str,
    choices: Optional[CollectionChoices] = None,
    models: Optional[ModelChoices] = None,
    note_fields: Sequence[str] = (),
    for_scope: bool = False,
) -> dict[str, Any]:
    """Everything the page needs to draw one plugin's settings.

    Args:
        plugin_id: The plugin's id, echoed back with the save so the page cannot save into the
            wrong namespace.
        name: The heading.
        fields: The plugin's declared options, in order.
        values: Its current settings. A key the settings do not carry falls back to the field's
            own default rather than to an empty control.
        describe_shortcut: How a stored shortcut reads on this platform. Supplied by the
            host, which has Qt; the default shows it as stored.
        choices: The collection's decks and note types, for the pickers. Supplied by the
            host, which has the collection; without it a picker offers only its stored name.
        models: This computer's endpoints and Omnia's defaults, for the model fields.
            Supplied by the host, which has the settings; without it a model field offers
            the shipped providers only.
        note_fields: The fields a field picker offers: the note type's, on a form edited for
            one note type or card; every note type's, on a feature's own page.
        for_scope: Whether the form is edited for one note type or card. On a feature's own
            page (False) a ``scoped_only`` field, which has no feature-wide value, is drawn as
            a line pointing to the Note types / cards editor (``scope_note``), saving nothing;
            (with no tick box on its row: ``companion``); one that stands in for a
            feature-wide row (``stands_in_for``) is not drawn; and a
            row under such a field (``requires``) is shown, with its ``shared_note``.

    Returns:
        A JSON-serializable dict.
    """
    rows = field_payloads(
        fields, values, describe_shortcut, choices, note_fields, models=models
    )
    if not for_scope:
        scoped_only = {field.key for field in fields if field.scoped_only}
        # A stand-in's feature-wide row is on this page already: it is not drawn twice.
        stand_ins = {field.key for field in fields if field.stands_in_for}
        notes = {field.key: field.shared_note for field in fields}
        # What only such a field's tick box shows has nothing to stand under either.
        ticks = {
            row["companion"]["key"]
            for row in rows
            if row.get("companion") and row.get("key") in scoped_only
        }
        # A scope note draws no control, so no tick box on its row either (``companion``).
        rows = [
            (
                {
                    **{k: v for k, v in row.items() if k != "companion"},
                    "control": "scope_note",
                    "note": tr(_PICK_A_SCOPE),
                }
                if row.get("key") in scoped_only
                else _unswitched(row, scoped_only, notes)
            )
            for row in rows
            if row.get("key") not in stand_ins and row.get("requires") not in ticks
        ]
    return {"id": plugin_id, "name": name, "fields": rows}


#: What a row says of the switch it is shown under (``form.fields.field_payloads``).
_REQUIRES_KEYS = (
    "requires",
    "requiresLabel",
    "requiresValue",
    "requiresChoice",
    "requiresNot",
)


def _unswitched(
    row: dict[str, Any], scoped_only: set[str], notes: dict[str, str]
) -> dict[str, Any]:
    """``row`` on the feature's own page: under a scoped-only field, which has no value there
    to switch it, it is shown, with its ``shared_note``; so is a number on its line."""
    if row.get("requires") in scoped_only:
        row = {k: v for k, v in row.items() if k not in _REQUIRES_KEYS}
        if notes.get(row.get("key", "")):
            row["sharedNote"] = tr(notes[row["key"]])
    if isinstance(row.get("inline"), dict):
        row = {**row, "inline": _unswitched(row["inline"], scoped_only, notes)}
    return row

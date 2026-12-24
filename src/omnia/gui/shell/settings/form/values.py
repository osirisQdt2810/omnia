"""A stored setting made safe for the page, and the default shown when it cannot be read."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from omnia.gui.shell.settings.form.kinds import step

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField


def on_value(field: ConfigField) -> Any:
    """What a number whose 0 means "never" becomes when its switch is turned on from 0.

    The field's declared ``on_value`` when it has one; else its default when that is not 0
    (the value a learner who never touched it had), else the smallest step above 0 the field
    allows.
    """
    if field.on_value is not None:
        return as_json(field.on_value, field)
    default = as_json(field.default, field)
    if default:
        return default
    low = float(field.minimum or 0)
    return as_json(max(low, step(field)), field)


def as_json(value: Any, field: ConfigField) -> Any:
    """``value`` in a shape ``json.dumps`` accepts and the page can compare against.

    A stored value that will not coerce falls back to the field's DEFAULT rather than raising.
    It is reached with a raw, unvalidated section — that is the point of the caller's fallback,
    which exists so a section the settings model refuses can still be opened and corrected —
    and a number box has no way to hold ``"soon"``. Raising here would put the panel back
    exactly where it could not be opened, one layer down.

    ``_choices_with`` keeps an unrecognised value instead, and the difference is what the
    control can represent: a dropdown can carry one more option, a number input cannot carry a
    word. Neither DESTROYS anything on its own — nothing is written until the reader saves.

    A list of item sources stays a list of tables: an entry that is not one is dropped (it has
    nothing the control could show), a value that is not a list reads as none, and anything in
    a table JSON cannot carry (a TOML date) is carried as its text. The blocks of each field
    stay a table of lists of names, anything else in it dropped.
    """
    if field.kind == "item_sources":
        entries = value if isinstance(value, (list, tuple)) else []
        return [_json_safe(entry) for entry in entries if isinstance(entry, Mapping)]
    if field.kind == "template_blocks":
        chosen = value if isinstance(value, Mapping) else {}
        return {
            str(name): [key for key in keys if isinstance(key, str)]
            for name, keys in chosen.items()
            if isinstance(keys, (list, tuple))
        }
    try:
        if field.kind == "bool":
            return bool(value)
        if field.kind == "int":
            return int(value or 0)
        if field.kind == "float":
            return float(value or 0.0)
    except (TypeError, ValueError):
        return _fallback(field)
    return "" if value is None else str(value)


def _json_safe(value: Any) -> Any:
    """``value`` with everything ``json.dumps`` cannot write turned into its text, at any depth
    (a hand-edited synced table may hold a TOML date); tables and lists kept as they are.
    """
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _fallback(field: ConfigField) -> Any:
    """Something of the field's own kind, for when the stored value is not.

    The declared default first, since that is what the plugin considers reasonable; a blank of
    the right type if even that will not coerce (a hand-written ``ConfigField``, not a shape
    this add-on ships). Deliberately not recursive into :func:`as_json` — a bad default would
    then bounce between the two.
    """
    try:
        if field.kind == "bool":
            return bool(field.default)
        if field.kind == "int":
            return int(field.default or 0)
        if field.kind == "float":
            return float(field.default or 0.0)
    except (TypeError, ValueError):
        pass
    return {"bool": False, "int": 0, "float": 0.0}.get(field.kind, "")

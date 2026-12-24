"""Which control a settings field is drawn with, and the step its slider moves by."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField


#: Up to this many options, a ``choice`` is drawn as a segmented control rather than a dropdown.
#: Three fits one row at the dialog's width; four starts wrapping, and a wrapped segmented
#: control reads as two groups of unrelated buttons.
SEGMENTED_MAX = 3


#: The most steps a slider may span before it stops being a control and becomes a lottery.
#:
#: Bounds alone are not the question — the GRID is. The dialog is 720px wide, so a slider's track
#: is roughly 500; ``overdue_guard.force_again_after_days`` is 0–3650 in steps of one, which is
#: about seven days per pixel. Its default of 7 sits inside the first two pixels with 0 and 13,
#: so nudging it off 7 means never getting back. ``word_lookup.port`` is worse: 64,511 steps.
#:
#: At this ceiling a step is about four pixels, which is a target a hand can actually hit.
#: Anything wider is a number field, where the value is typed and exact.
MAX_SLIDER_STEPS = 120


#: The control names the page knows how to draw. Kept here so a typo is a failing test rather
#: than a field that silently renders as nothing.
CONTROLS = (
    "switch",
    "segmented",
    "dropdown",
    "slider",
    "number",
    "bands",
    "text",
    "secret",
    "color",
    "shortcut",
    "picker",
    # A deck (or a sub-deck's own name), picked from the collection's, with "Add deck…"
    # (``gui/shell/kit/web/deck-picker.js``): never typed as free text.
    "deck_picker",
    "field_picker",
    "fields_picker",
    "note_type_map",
    "model_source",
    # Fields of the note type whose items count, each with its rules (Auto, Regex, Python),
    # checked and previewed on the note type's notes (``note_types/item_sources``).
    "item_sources",
    # The card template's blocks that go with each field such a list names.
    "template_blocks",
    # A feature's own model for one kind of AI work, placed among its rows by
    # ``FeatureModels.place`` (never from a field: it is stored in ``[ai_presets]``).
    "ai_model",
    # A field only a note type or card has a value of (``scoped_only``), on the feature's own
    # page: a line saying where to set it (``panel_payload``), never from ``control_for``.
    "scope_note",
)


def control_for(field: ConfigField) -> str:
    """Which control the page should draw for ``field``.

    Args:
        field: The declared option.

    Returns:
        One of :data:`CONTROLS`.
    """
    kind = field.kind
    if kind == "bool":
        return "switch"
    if kind == "choice":
        # Options read from the machine (its microphones) vary in number: always a list. An
        # ordered scale asks to be read left to right, however many steps it has.
        if field.listed or (len(field.choices) > SEGMENTED_MAX and not field.segmented):
            return "dropdown"
        return "segmented"
    if kind in ("int", "float"):
        # A number whose 0 means "off" (``off_label``) is drawn with its switch, which only the
        # number control has.
        if not is_draggable(field) or field.off_label:
            return "number"
        # Several cutoffs on one axis are one decision. Drawn as one track, the bands between
        # them — which is the whole content of the setting — are visible without reading any
        # number.
        return "bands" if field.bands else "slider"
    if kind == "color":
        return "color"
    if kind == "secret":
        return "secret"
    if kind == "shortcut":
        return "shortcut"
    if kind in ("deck", "subdeck"):
        return "deck_picker"
    if kind == "note_type":
        return "picker"
    # A field is picked from ONE note type's fields, so these are drawn inside a note-type map's
    # entry, which says whose fields they are.
    if kind == "note_field":
        return "field_picker"
    if kind == "note_fields":
        return "fields_picker"
    if kind == "note_type_map":
        return "note_type_map"
    if kind == "model_source":
        return "model_source"
    if kind in ("item_sources", "template_blocks"):
        return kind
    # ``field_map`` is drawn by Note Maintenance's page, whose form builds its payload itself.
    return "text"


def is_draggable(field: ConfigField) -> bool:
    """Whether a number is better dragged than typed.

    Two conditions, and the second is the one that was missing. A slider needs somewhere to stop
    (both bounds), AND few enough stops between them that a particular value can be reached —
    see :data:`MAX_SLIDER_STEPS`.
    """
    if field.minimum is None or field.maximum is None:
        return False
    span = float(field.maximum) - float(field.minimum)
    if span <= 0:
        return False
    return span / step(field) <= MAX_SLIDER_STEPS


#: A float bounded to 0..1 is a FRACTION — an accuracy ratio, a share of a card — and reads as
#: a percentage. Tenths are too coarse for one: "95% correct" is a setting people actually want
#: and 0.1 cannot express it. Twenty steps is still a comfortable drag.
_FRACTION_STEP = 0.05


def step(field: ConfigField) -> float:
    """How far one nudge of a slider moves.

    A step the field declares wins: it is there because the kind's own grid cannot reach a
    value the setting needs. Otherwise an int steps by one, because half a card is not a thing.
    A float is a rate or a delay, where tenths are what people set — unless it is bounded to
    0..1, which makes it a fraction and tenths too blunt to place a threshold with.
    """
    if field.step is not None:
        return field.step
    if field.kind == "int":
        return 1
    if field.minimum == 0.0 and field.maximum == 1.0:
        return _FRACTION_STEP
    return 0.1

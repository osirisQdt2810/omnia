"""What the settings page draws for one plugin's options — decided here, in plain Python.

The settings grid is a webview, and until now pressing *Configure…* on a plugin opened a second
window built out of raw Qt widgets: a ``QFormLayout`` of spin boxes and combos, next to a page
made of gradients and animated switches. Two different products, one button apart.

So the form moved into the page. This module is the half of that worth testing: given a
plugin's declared :class:`~omnia.core.config.fields.ConfigField` list and its current values, it
produces the JSON the page renders — including **which control** each field gets, which is a
judgement rather than a lookup:

* a ``choice`` of two or three options is a segmented control, not a dropdown. Both registers of
  Phrase Check are visible at once that way, and picking one is a single click instead of a
  click, a scan and a second click;
* a ``choice`` of more is a dropdown, because a segmented control of eight model ids is a wall;
* a number with BOTH bounds is a slider with a live readout — the bounds are the useful part of
  such a setting and a spin box hides them;
* a number with an open end is a stepper, because a slider needs somewhere to end;
* a number says what it counts and how it reads, inside its control (``unit``, ``format``:
  "3.0 s", "70%", "0.8×"), and one whose 0 means "never" is a switch with the number beside it
  (``off_label``);
* a choice whose options each carry a sentence (``choice_help``) is drawn as cards, each
  option with what picking it does;
* several cutoffs a model declares as one :class:`~omnia.core.config.fields.Bands` track are one
  control: handles on a single track, with each band between them a toggle;
* a key combination is recorded by pressing it, never typed: the page shows it the way this
  platform writes it and asks the Qt side to record a new one (ADR-042);
* a deck or a note type is picked from the collection's own names, which the host reads and
  hands in (:class:`~omnia.gui.settings.controls.collection_choices.CollectionChoices`);
* a setting kept per note type is a master–detail list of note types, each with its own form
  (:class:`~omnia.gui.settings.controls.note_type_map.NoteTypeMap`), where a field is picked
  from that note type's fields, one (``field_picker``) or several in order (``fields_picker``);
* a model is chosen in the shared two-source control (``model_source``): Builtin or Remote,
  then a provider, then its model, from what the host hands in
  (:class:`~omnia.gui.settings.controls.model_choices.ModelChoices`); the provider and the
  model are one choice, saved under two keys.

No Qt and no ``aqt`` import: the rules above are decided without a QApplication and are checked
without one. The page only draws what it is told — in the current language: every label, help
text, band label and choice label is resolved here with ``tr()``, so the page receives words,
never pairs.

The pages that keep settings of their own (Note Maintenance's tasks) draw each option from
:func:`field_payload` too, so a declared ``ConfigField`` reads the same wherever it is drawn.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.i18n import tr
from omnia.core.logging import get_logger
from omnia.gui.settings.controls.field_choices import FieldChoice, FieldChoices
from omnia.gui.settings.controls.model_choices import ModelChoices
from omnia.gui.settings.controls.note_type_map import NoteTypeMap

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.config import ConfigRepository
    from omnia.core.config.fields import ConfigField
    from omnia.gui.settings.controls.collection_choices import CollectionChoices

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
    "field_picker",
    "fields_picker",
    "note_type_map",
    "model_source",
    # A feature's own model for one kind of AI work, placed among its rows by
    # ``FeatureModels.place`` (never from a field: it is stored in ``[ai_presets]``).
    "ai_model",
)

logger = get_logger()

#: How a stored shortcut reads on screen, when the host has no better way (and in tests): as
#: stored. The settings dialog passes Qt's, which writes ⇧⌘R on macOS.
ShortcutDescriber = Callable[[str], str]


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
        return "segmented" if len(field.choices) <= SEGMENTED_MAX else "dropdown"
    if kind in ("int", "float"):
        if not _is_draggable(field):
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
    if kind in ("deck", "note_type"):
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
    # ``field_map`` is drawn by Note Maintenance's page, whose form builds its payload itself.
    return "text"


def _is_draggable(field: ConfigField) -> bool:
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
    return span / _step(field) <= MAX_SLIDER_STEPS


#: A float bounded to 0..1 is a FRACTION — an accuracy ratio, a share of a card — and reads as
#: a percentage. Tenths are too coarse for one: "95% correct" is a setting people actually want
#: and 0.1 cannot express it. Twenty steps is still a comfortable drag.
_FRACTION_STEP = 0.05


def _step(field: ConfigField) -> float:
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


def field_payload(
    field: ConfigField,
    value: Any,
    *,
    describe_shortcut: ShortcutDescriber = str,
    choices: Optional[CollectionChoices] = None,
    note_fields: Sequence[str] = (),
    fresh: Optional[Callable[[Sequence[str]], Mapping[str, Any]]] = None,
    provider: Any = "",
    models: Optional[ModelChoices] = None,
) -> dict[str, Any]:
    """One field, as the page needs it.

    ``value`` is normalised through ``getattr(value, "value", value)`` because pydantic v1
    without ``use_enum_values`` hands back an Enum MEMBER rather than its string, and a page
    comparing that against its stringy choices would match nothing and silently show the first
    option as selected.

    A shortcut also carries ``display``: the stored value as ``describe_shortcut`` writes it.
    The value itself is what is saved back, untouched until the learner records a new one.

    A deck or note type picker carries ``options``, the collection's names from ``choices``
    (none without it), and ``allowNew``. A stored name that is not among them is still the
    value: the page keeps it and says so, rather than swapping in the first name it can offer.

    A field picker offers ``note_fields``, the fields of the note type it is drawn for, through
    :class:`~omnia.gui.settings.controls.field_choices.FieldChoices`: ``options`` (one field)
    or ``chosen`` plus ``options`` (several, in order). A field the note type no longer has is
    kept and marked. A note-type map carries its rows (:class:`NoteTypeMap`), each entry's form
    built here with that note type's fields; ``fresh`` is the entry a note type added to it
    starts with (``NoteTypeMap.payload``).

    A model field carries the other half of its choice: ``provider`` (the stored value under its
    ``provider_key``, which it names as ``providerKey`` so the page saves both), plus
    ``sources`` and ``labels``, what the shared two-source control offers and says, from
    ``models`` (the shipped providers alone without it).
    """
    control = control_for(field)
    current = getattr(value, "value", value)
    payload: dict[str, Any] = {
        "key": field.key,
        "label": tr(field.label),
        "kind": field.kind,
        "control": control,
        "help": tr(field.help),
        "value": _as_json(current, field),
        "section": tr(field.section),
    }
    if control in ("segmented", "dropdown"):
        payload["choices"] = _choices_with(field, current)
        payload["choiceLabels"] = _choice_labels(field, payload["choices"])
        if field.choice_help:
            payload["choiceHelp"] = _choice_help(field, payload["choices"])
    if control in ("slider", "number", "bands"):
        payload["min"] = field.minimum
        payload["max"] = field.maximum
        payload["step"] = _step(field)
        payload["unit"] = tr(field.unit)
        payload["format"] = field.format
    if control == "number" and field.off_label:
        payload["offLabel"] = tr(field.off_label)
        payload["onValue"] = _on_value(field)
    if control == "shortcut":
        payload["display"] = (
            describe_shortcut(payload["value"]) if payload["value"] else ""
        )
    if control == "picker":
        payload["options"] = list(choices.names_for(field.kind)) if choices else []
        payload["allowNew"] = field.allow_new
    if control == "field_picker":
        picker = FieldChoices(note_fields, blank_label=tr(field.blank_label))
        payload["options"] = _field_choices(picker.entries(payload["value"]))
    if control == "fields_picker":
        picker = FieldChoices(note_fields)
        payload["chosen"] = _field_choices(
            picker.chosen(FieldChoices.split(payload["value"]))
        )
        payload["options"] = list(picker.fields)
        payload["blankLabel"] = tr(field.blank_label)
    if control == "model_source":
        sources = (models or ModelChoices()).sources(
            field.model_kind, offers_default=field.offers_default
        )
        payload["provider"] = "" if provider is None else str(provider)
        payload["providerKey"] = field.provider_key
        payload["sources"] = sources.payload()
        payload["labels"] = sources.labels()
    if control == "note_type_map":
        # The table travels as its rows; the page reads back an edit, never the whole table.
        payload["value"] = None

        def entry_form(
            values: Mapping[str, Any], fields_of_note_type: Sequence[str]
        ) -> list[dict[str, Any]]:
            return _field_payloads(
                list(field.entry_fields),
                dict(values),
                describe_shortcut,
                choices,
                fields_of_note_type,
                models,
            )

        payload.update(
            NoteTypeMap(field).payload(current, choices, entry_form, fresh=fresh)
        )
    return payload


def _field_choices(entries: Sequence[FieldChoice]) -> list[dict[str, Any]]:
    """Field picker entries as the page reads them: the stored value, its words, stale or not."""
    return [
        {"value": entry.value, "label": entry.label, "stale": entry.is_stale}
        for entry in entries
    ]


def bands_payload(
    lead: ConfigField, members: dict[str, ConfigField], values: dict[str, Any]
) -> dict[str, Any]:
    """One track for ``lead``'s :class:`~omnia.core.config.fields.Bands` and every field it names.

    Built from every member's descriptor rather than from the lead alone, because the page has
    to label each handle and segment, explain each one, and write back every key. The scale
    comes from the lead: :func:`_bands_members` has already refused a cutoff that disagreed.

    Args:
        lead: The field declaring ``bands``; its row is the one the track takes.
        members: Every field the declaration names, by key, as resolved by
            :func:`_bands_members`.
        values: Current settings. A key they do not carry shows its field's default.

    Returns:
        The lead's payload, relabelled with the track's title, plus ``cutoffs`` (one per
        handle, low to high) and ``bands`` (one per segment, low to high). A toggle whose stored
        value is neither ``on`` nor ``off`` is passed through as it is: the page shows it on
        and saves it untouched until it is clicked.
    """
    spec = lead.bands
    if spec is None:
        raise ValueError(f"{lead.key} declares no bands track")
    payload = field_payload(lead, values.get(lead.key, lead.default))
    payload["label"] = tr(spec.title)
    payload["offLabel"] = tr(spec.off_label)
    payload["topClosedValue"] = spec.top_closed

    def current(field: ConfigField) -> Any:
        value = values.get(field.key, field.default)
        return _as_json(getattr(value, "value", value), field)

    payload["cutoffs"] = [
        {
            "key": key,
            "label": tr(members[key].label),
            "help": tr(members[key].help),
            "value": current(members[key]),
        }
        for key in spec.cutoffs
    ]
    payload["bands"] = [
        {
            "key": band.key,
            "label": tr(band.label),
            "on": band.on,
            "off": band.off,
            "tone": band.tone,
            "help": tr(members[band.key].help),
            "value": current(members[band.key]),
        }
        for band in spec.bands
    ]
    return payload


def _choices_with(field: ConfigField, current: Any) -> list[str]:
    """The declared choices, plus the stored value when it is not among them.

    A value the list does not know about is kept and shown rather than dropped: the alternative
    is a form that silently rewrites a setting to the first option the moment it is opened,
    which is how a hand-edited config or a model id from a newer build gets destroyed by
    somebody merely looking at it.
    """
    choices = [str(choice) for choice in field.choices]
    text = "" if current is None else str(current)
    if text and text not in choices:
        choices.append(text)
    return choices


def _choice_labels(field: ConfigField, choices: list[str]) -> list[str]:
    """What each of ``choices`` reads as, index for index: its declared label, else itself.

    A value the field does not declare (kept by :func:`_choices_with`) reads as itself, and the
    empty choice stays ``""`` so the page can say "Omnia's default" in its own language.
    """
    labels = field.choice_labels or {}
    return [tr(labels[choice]) if choice in labels else choice for choice in choices]


def _choice_help(field: ConfigField, choices: list[str]) -> list[str]:
    """The line each of ``choices`` carries as a card, index for index; ``""`` for none."""
    help_of = field.choice_help or {}
    return [tr(help_of[choice]) if choice in help_of else "" for choice in choices]


def _on_value(field: ConfigField) -> Any:
    """What a number whose 0 means "never" becomes when its switch is turned on from 0.

    Its default when that is not 0 (the value a learner who never touched it had), else the
    smallest step above 0 the field allows.
    """
    default = _as_json(field.default, field)
    if default:
        return default
    low = float(field.minimum or 0)
    return _as_json(max(low, _step(field)), field)


def _as_json(value: Any, field: ConfigField) -> Any:
    """``value`` in a shape ``json.dumps`` accepts and the page can compare against.

    A stored value that will not coerce falls back to the field's DEFAULT rather than raising.
    It is reached with a raw, unvalidated section — that is the point of the caller's fallback,
    which exists so a section the settings model refuses can still be opened and corrected —
    and a number box has no way to hold ``"soon"``. Raising here would put the panel back
    exactly where it could not be opened, one layer down.

    ``_choices_with`` keeps an unrecognised value instead, and the difference is what the
    control can represent: a dropdown can carry one more option, a number input cannot carry a
    word. Neither DESTROYS anything on its own — nothing is written until the reader saves.
    """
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


def _fallback(field: ConfigField) -> Any:
    """Something of the field's own kind, for when the stored value is not.

    The declared default first, since that is what the plugin considers reasonable; a blank of
    the right type if even that will not coerce (a hand-written ``ConfigField``, not a shape
    this add-on ships). Deliberately not recursive into :func:`_as_json` — a bad default would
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

    Returns:
        A JSON-serializable dict.
    """
    return {
        "id": plugin_id,
        "name": name,
        "fields": _field_payloads(
            fields, values, describe_shortcut, choices, models=models
        ),
    }


def _bands_members(
    field: ConfigField, by_key: dict[str, ConfigField]
) -> Optional[dict[str, ConfigField]]:
    """Every field ``field``'s track names, by key — or ``None`` when they cannot share one.

    ``None`` unless ALL of these hold, and every failure ends the same way: each field keeps a
    row of its own.

    * ``field`` declares a track and is one of its cutoffs (the row the track takes must be a
      handle on it, or its own value would have no control);
    * ``field`` would be a slider at all — a track needs both ends and a reachable step grid;
    * every cutoff exists and is a number on the SAME scale as ``field``. One track has one set
      of ends, and the payload carries the lead's, so a cutoff declaring a wider range would be
      silently clamped on save — a setting rewritten by a control that never offered the rest;
    * every band's toggle exists, is a choice, and offers both of the values the segment
      writes. A toggle that cannot store ``off`` would be a segment whose click is refused on
      save.

    Not resolving rather than raising keeps a mistake in a settings model from reaching the
    user as a dialog that will not open: every option is still on screen and still settable.
    """
    spec = field.bands
    if spec is None or field.key not in spec.cutoffs or not _is_draggable(field):
        return None
    members: dict[str, ConfigField] = {}
    for key in spec.cutoffs:
        cutoff = by_key.get(key)
        if cutoff is None or cutoff.kind not in ("int", "float"):
            return None
        if (cutoff.minimum, cutoff.maximum) != (field.minimum, field.maximum):
            return None
        members[key] = cutoff
    for band in spec.bands:
        toggle = by_key.get(band.key)
        if toggle is None or toggle.kind != "choice":
            return None
        if not {band.on, band.off} <= set(toggle.choices):
            return None
        members[band.key] = toggle
    return members


def _field_payloads(
    fields: list[ConfigField],
    values: dict[str, Any],
    describe_shortcut: ShortcutDescriber = str,
    choices: Optional[CollectionChoices] = None,
    note_fields: Sequence[str] = (),
    models: Optional[ModelChoices] = None,
) -> list[dict[str, Any]]:
    """Every field as the page needs it, with each declared track folded into one control.

    A field a track owns is NOT emitted on its own: it is a handle or a segment of that track,
    and drawing it twice would give the user two ways to set one value that could disagree on
    screen.

    A declaration that does not resolve — a field renamed, removed, spelt wrong, or on another
    scale — falls back to one ordinary row per field rather than dropping a setting. A settings
    page that silently stops showing an option is a worse failure than one that shows it
    plainly.
    """
    by_key = {field.key: field for field in fields}
    # Resolved ONCE and reused, so "this field belongs to a track" and "this field leads one"
    # can never disagree. Asking the question twice is how a field gets skipped as owned by a
    # track that was then not drawn at all.
    members = {field.key: _bands_members(field, by_key) for field in fields}
    owned: set[str] = set()
    for key, group in members.items():
        if group is not None:
            owned |= set(group) - {key}
    payloads: list[dict[str, Any]] = []
    for field in fields:
        if field.key in owned:
            continue
        group = members[field.key]
        if group is None:
            # Strip a declaration that did not resolve before building: `control_for` reads
            # `bands` and would say "bands" for a payload with no track in it, which the page
            # cannot draw. A track whose members do not resolve is simply not a track.
            solo = dataclasses.replace(field, bands=None) if field.bands else field
            payload = field_payload(
                solo,
                values.get(solo.key, solo.default),
                describe_shortcut=describe_shortcut,
                choices=choices,
                note_fields=note_fields,
                provider=values.get(solo.provider_key, "") if solo.provider_key else "",
                models=models,
            )
        else:
            payload = bands_payload(field, group, values)
        required = _required_switch(field, by_key, owned)
        if required is not None:
            switch, wanted = required
            payload["requires"] = switch.key
            payload["requiresLabel"] = tr(switch.label)
            if wanted:
                # A choice: the page frees the field while this value is chosen, and names it.
                payload["requiresValue"] = wanted
                payload["requiresChoice"] = _choice_labels(switch, [wanted])[0]
        payloads.append(payload)
    return payloads


def _required_switch(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[tuple[ConfigField, str]]:
    """The switch ``field`` only acts under and the value it wants (``""`` for a ``bool``).

    ``None`` when it names none the page draws. The page greys ``field`` while that switch is
    off, so the switch has to be a ``bool`` row of the SAME form, or (``"<key>=<value>"``) a
    ``choice`` row of it offering that value: a key spelt wrong, a value the choice does not
    offer, a field the plugin hides, one a track owns, or the field itself would leave the page
    looking for a control that is not there. Not resolving costs the greying, never the field.
    """
    key, _, wanted = field.requires.partition("=")
    switch = by_key.get(key) if key else None
    if switch is None or switch.key == field.key or switch.key in owned:
        return None
    if wanted:
        return (switch, wanted) if wanted in switch.choices else None
    return (switch, "") if switch.kind == "bool" else None

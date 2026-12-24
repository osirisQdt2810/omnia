"""Derive a settings GUI schema from a Pydantic v1 model.

Each plugin owns a Pydantic settings model (in ``plugins/<plugin>/config.py``); the generic
settings form should not duplicate that as a hand-written :class:`ConfigField` list. This
module introspects a model's ``__fields__`` and emits the equivalent :class:`ConfigField`s:

* field type -> kind (``bool``/``int``/``float``/``text``; ``str`` named like a credential ->
  ``secret``; ``str`` named like a colour -> ``color`` (rendered as a colour picker);
  ``Literal[...]`` / ``Enum`` -> ``choice`` with its values),
* ``Field(..., renders_as="shortcut" | "deck" | "subdeck" | "note_type")`` -> that kind, for a
  value whose type does not say what it means (a key combination, a deck, a sub-deck's own name
  or a note type is a ``str``; ADR-042), and ``Field(..., allow_new=True)`` -> a note type that
  may not exist yet (a deck picker always offers **Add deck…**),
* ``Field(..., renders_as="model_source", model_kind="stt", provider_key="<str key>",
  offers_default=False)`` -> a model choice (a provider and its model) whose provider is
  stored under ``provider_key``; that provider field is the control's other half, so it is
  not a row,
* ``Field(..., description=)`` -> the field's ``help`` (the GUI tooltip),
* ``Field(..., title=)`` -> the label; both stay the ``Text`` pairs they were declared as,
* ``Field(..., choice_labels={value: Text(...)})`` -> what each stored choice reads as,
* ``Field(..., step=, section=Text(...), requires="<bool key>")`` -> how far a numeric control
  moves, the heading the field is grouped under, and the switch it depends on
  (``section=Group(Text(...), collapsible=True)``: a group folded behind its header),
* ``Field(..., blank_label=Text(...))`` -> what an empty value means, for a field picker,
* ``Field(..., unit=Text(...), format="percent" | "multiplier", off_label=Text(...),
  on_value=7)`` -> what a number counts, how it reads, what its 0 reads as when 0 means
  "never", and what it becomes when switched on from 0,
* ``Field(..., choice_help={value: Text(...)})`` -> one line per choice saying what it does,
* ``Field(..., guide="<guide>/README.md#<anchor>")`` -> a "See how →" link in the field's ⓘ
  (``guide_label=Text(...)``: the link's own words),
* ``Field(..., requires=…)`` -> hidden while its switch is off (shown again with it), and drawn
  one level deeper than that switch's row,
* ``Field(..., per_note_type=True)`` -> a value a note type may have its own of (ADR-090),
  (``scoped_only=True``: only a note type or card has one; no feature-wide value;
  ``stands_in_for="<key>"``: on a note type's form, in place of that feature-wide row),
* ``Field(..., per_machine=True)`` -> this computer's own value (``machine.toml``), the same on
  every note type and settable from a note type's page,
* ``Field(..., inline_with="<number key>", inline_joiner=Text(...))`` on a number or a switch
  -> that number drawn on this field's row, after the joiner, instead of on a row of its own,
* ``Field(..., companion="<bool key>")`` on a switch -> that ``bool`` drawn as a tick box on this
  row, just before the switch, only while it is on,
* ``Field(..., views=Views({...}))`` -> a view switch on this field's row (nothing stored), and
  ``Field(..., view="<lead key>=<view>")`` -> a field drawn only in that view
  (``subtab="<name>"``: on that sub-tab of it, ``Views(..., subtabs=...)``),
* ``Field(..., choices_from=<callable>)`` on a ``str`` -> a choice whose options are read each
  time the form is drawn (``{value: label}``, e.g. this computer's microphones); a callable that
  fails offers the stored value alone,
* ``Field(..., choice_unavailable=<callable>)`` -> ``{value: why}`` of the options that cannot be
  picked here now, read when the form is drawn and shown greyed with that line,
* ``Field(..., segmented=True)`` on a choice of more than three -> one segmented control all the
  same (an ordered scale), not a dropdown,
* ``Field(..., action_label=Text(...))`` -> a button under the control that asks the feature's
  ``field_action`` with the value on screen (a microphone's level check),
* ``Field(..., shared_note=Text(...))`` -> what a row under a note type's own switch says on the
  feature's own page, where it is shown,
* ``Field(..., status_from=<callable>)`` -> a muted line under the row saying what is true on
  this computer now, read from the form's values each time it is drawn,
* ``Field(..., renders_as="note_type_map", entry_model=<model>)`` on a ``dict`` -> a
  ``{note type: entry}`` table, each entry drawn from ``entry_model``'s own schema
  (``required=True`` on an entry field: a blank leaves the entry incomplete),
* ``Field(..., renders_as="item_sources", rules_folder="<folder>")`` on a ``list`` -> fields of
  the note type whose items count, each with its rules, its Python rules kept in that
  ``user_files`` folder,
* ``Field(..., renders_as="template_blocks", blocks_of="<key>")`` on a ``dict`` -> for each field
  the ``item_sources`` setting ``<key>`` lists, the card template's blocks that go with it,
* ``ge``/``le`` -> ``minimum``/``maximum``,
* the field's default -> ``default``.

Complex fields (typed lists/dicts and nested models, e.g. ``per_deck`` / ``note_types`` /
``fields``) are SKIPPED — they are edited by bespoke dialogs, not the generic form — unless the
field declares itself a note-type map, a list of item sources or their blocks, which the generic form
draws. Pure
module: no ``aqt``/``anki`` imports, so it unit-tests headless.
"""

from __future__ import annotations

import enum
import typing
from collections.abc import Mapping
from typing import TYPE_CHECKING

from pydantic import BaseModel
from pydantic.fields import SHAPE_SINGLETON

from omnia.core.components.config.fields import (
    FIELD_KINDS,
    NUMBER_FORMATS,
    Bands,
    ConfigField,
    Group,
    Views,
)

if TYPE_CHECKING:
    from pydantic.fields import ModelField

# A ``str`` field whose name contains one of these substrings is rendered as a masked
# ``secret`` input rather than a plain text box.
_SECRET_HINTS = ("api_key", "access_token", "secret", "password", "token")


def schema_from_model(model_cls: type[BaseModel]) -> list[ConfigField]:
    """Return the generic-form :class:`ConfigField` list for a Pydantic v1 settings model.

    Args:
        model_cls: A Pydantic v1 ``BaseModel`` subclass (a plugin's settings model).

    Returns:
        One :class:`ConfigField` per scalar field, in declaration order. Complex fields
        (typed lists/dicts, nested models) are omitted — they need a bespoke dialog.
    """
    fields: list[ConfigField] = []
    for name, model_field in model_cls.__fields__.items():
        config_field = _field_to_config(name, model_field)
        if config_field is not None:
            fields.append(config_field)
    # A model choice's provider is the other half of ONE control: drawn as a row of its own, it
    # could be set to a provider the model beside it does not belong to.
    halves = {
        key
        for field in fields
        if field.kind == "model_source"
        for key in (field.provider_key, field.mode_key)
        if key
    }
    return [field for field in fields if field.key not in halves]


def _field_to_config(name: str, model_field: ModelField) -> ConfigField | None:
    """Map one Pydantic field to a :class:`ConfigField`, or None to skip it."""
    field_info = model_field.field_info
    rendered = _rendered_kind(field_info.extra.get("renders_as"))
    if _is_complex(model_field) and rendered not in _DRAWN_COMPLEX:
        return None

    kind, choices = _kind_and_choices(name, model_field)
    if rendered is not None:
        kind, choices = rendered, ()
    bands = field_info.extra.get("bands")
    labels = field_info.extra.get("choice_labels")
    offered = _read(field_info.extra.get("choices_from"))
    if offered is not None:
        kind = "choice"
        choices = tuple(str(value) for value in offered)
        labels = {**offered, **(labels if isinstance(labels, Mapping) else {})}
    unavailable = _read(field_info.extra.get("choice_unavailable"))
    step = field_info.extra.get("step")
    section = field_info.extra.get("section")
    group = section if isinstance(section, Group) else None
    if group is not None:
        section = group.title
    requires = field_info.extra.get("requires")
    allow_new = field_info.extra.get("allow_new")
    blank_label = field_info.extra.get("blank_label")
    unit = field_info.extra.get("unit")
    number_format = field_info.extra.get("format")
    choice_help = field_info.extra.get("choice_help")
    off_label = field_info.extra.get("off_label")
    on_value = field_info.extra.get("on_value")
    model_kind = field_info.extra.get("model_kind")
    provider_key = field_info.extra.get("provider_key")
    mode_key = field_info.extra.get("mode_key")
    return ConfigField(
        key=name,
        # A Field(title=…) overrides the humanised field name (e.g. "ratio" → "Overdue Ratio").
        label=field_info.title or _label(name),
        kind=kind,
        default=model_field.default,
        help=field_info.description or "",
        choices=choices,
        minimum=field_info.ge,
        maximum=field_info.le,
        # ``Field(..., bands=Bands(...))`` on the field that leads a track of cutoffs. Pydantic
        # v1 parks unknown Field kwargs in ``extra``, which is what lets a settings model say
        # this without the schema module knowing any plugin's field names. Anything else under
        # that name is ignored: a wrong declaration costs the track, never the field.
        bands=bands if isinstance(bands, Bands) else None,
        # Parked in ``extra`` like ``bands``: the stored values stay what they are, and only
        # the words a control shows for them are declared here.
        choice_labels=dict(labels) if isinstance(labels, Mapping) else None,
        # Presentation only, parked in ``extra`` like the two above, and dropped when it is not
        # the declared shape: a wrong one costs the finer step, the heading or the greying,
        # never the field.
        step=float(step) if _is_positive_number(step) else None,
        section=section if isinstance(section, str) else "",
        collapsible=group is not None and group.collapsible,
        within=group.within if group is not None else "",
        section_help=group.description if group is not None else "",
        section_info=group.info if group is not None else "",
        section_requires=group.requires if group is not None else "",
        requires=requires if isinstance(requires, str) else "",
        allow_new=allow_new is True,
        blank_label=blank_label if isinstance(blank_label, str) else "",
        entry_fields=_entry_fields(field_info.extra.get("entry_model"), rendered),
        # Presentation only, like the extras above: a wrong shape costs the unit, the format,
        # the cards or the switch, never the field.
        unit=unit if isinstance(unit, str) else "",
        format=number_format if number_format in NUMBER_FORMATS else "",
        choice_help=dict(choice_help) if isinstance(choice_help, Mapping) else None,
        off_label=off_label if isinstance(off_label, str) else "",
        on_value=float(on_value) if _is_positive_number(on_value) else None,
        # Not presentation: a model choice without them cannot be drawn or saved, which
        # ConfigField refuses, so a wrong declaration fails loudly here.
        model_kind=model_kind if isinstance(model_kind, str) else "",
        provider_key=provider_key if isinstance(provider_key, str) else "",
        mode_key=mode_key if isinstance(mode_key, str) else "",
        offers_default=field_info.extra.get("offers_default") is True,
        # Metadata, like the extras above: only a literal True offers the field per note type.
        per_note_type=field_info.extra.get("per_note_type") is True,
        scoped_only=field_info.extra.get("scoped_only") is True,
        per_machine=field_info.extra.get("per_machine") is True,
        # What marks a map's entry incomplete: only a literal True turns it on.
        required=field_info.extra.get("required") is True,
        guide=guide if isinstance(guide := field_info.extra.get("guide"), str) else "",
        guide_label=(
            words
            if isinstance(words := field_info.extra.get("guide_label"), str)
            else ""
        ),
        stands_in_for=(
            stand_in
            if isinstance(stand_in := field_info.extra.get("stands_in_for"), str)
            else ""
        ),
        # Presentation only: a wrong shape costs the shared row, never either field.
        inline_with=(
            inline
            if isinstance(inline := field_info.extra.get("inline_with"), str)
            else ""
        ),
        inline_joiner=(
            joiner
            if isinstance(joiner := field_info.extra.get("inline_joiner"), str)
            else ""
        ),
        # Presentation only: a wrong shape costs the tick box's place, never either field.
        companion=(
            tick if isinstance(tick := field_info.extra.get("companion"), str) else ""
        ),
        # Presentation only: a wrong shape costs the view switch, never a field.
        views=(
            views if isinstance(views := field_info.extra.get("views"), Views) else None
        ),
        view=view if isinstance(view := field_info.extra.get("view"), str) else "",
        subtab=tab if isinstance(tab := field_info.extra.get("subtab"), str) else "",
        # Presentation only: a failing reader costs the greying, never the choice.
        choice_unavailable=dict(unavailable) if unavailable else None,
        listed=offered is not None,
        # Presentation only: only a literal True draws a long choice as one segmented control.
        segmented=field_info.extra.get("segmented") is True,
        # Presentation only: a wrong shape costs the button, never the field.
        action_label=(
            action
            if isinstance(action := field_info.extra.get("action_label"), str)
            else ""
        ),
        # Presentation only: a wrong shape costs the line, never the field.
        shared_note=(
            note if isinstance(note := field_info.extra.get("shared_note"), str) else ""
        ),
        # Not presentation: an item_sources field without it has nowhere to keep its Python
        # rules, which ConfigField refuses, so a wrong declaration fails loudly here.
        rules_folder=(
            folder
            if isinstance(folder := field_info.extra.get("rules_folder"), str)
            else ""
        ),
        # As above: a template_blocks field without it is refused.
        blocks_of=(
            listed
            if isinstance(listed := field_info.extra.get("blocks_of"), str)
            else ""
        ),
        # Presentation only: anything but a callable costs the line, never the field.
        status_from=(
            reader if callable(reader := field_info.extra.get("status_from")) else None
        ),
    )


def _read(reader: object) -> Mapping[str, str] | None:
    """What a ``choices_from`` / ``choice_unavailable`` callable gives now (None: none given).

    Called each time the form is drawn, so it says what is true now (a microphone plugged in
    since). One that raises reads as empty: the form still opens.
    """
    if not callable(reader):
        return None
    try:
        found = reader()
    # Boundary: whatever a reader of the machine raises (no audio backend) costs its options.
    except Exception:
        return {}
    return (
        {str(k): str(v) for k, v in found.items()} if isinstance(found, Mapping) else {}
    )


#: The ``renders_as`` value that names no kind on purpose: "a plain value", the type decides.
_SCALAR = "scalar"
#: A complex kind the generic form draws: a ``{note type: entry}`` table.
_NOTE_TYPE_MAP = "note_type_map"
#: The complex kinds the generic form draws: that table, a list of item sources, their blocks.
_DRAWN_COMPLEX = (_NOTE_TYPE_MAP, "item_sources", "template_blocks")


def _entry_fields(entry_model: object, rendered: str | None) -> tuple[ConfigField, ...]:
    """The schema of one entry of a note-type map (``()`` for any other field).

    Only a ``BaseModel`` subclass is read; anything else leaves the map without entries, which
    :class:`ConfigField` refuses — a map declared without its entry is our own source's mistake.
    """
    if rendered != _NOTE_TYPE_MAP:
        return ()
    if isinstance(entry_model, type) and issubclass(entry_model, BaseModel):
        return tuple(schema_from_model(entry_model))
    return ()


def _rendered_kind(declared: object) -> str | None:
    """The kind a ``Field(renders_as=…)`` names, or ``None`` to keep the one the type gives.

    It takes a kind's name or an ``Enum`` whose value is one (Note Maintenance's ``OptionKind``).
    ``"scalar"`` keeps the inferred kind. Anything else raises: it is this add-on's own source
    that is wrong, and a field silently drawn as a text box is how a typo would hide.
    """
    if declared is None:
        return None
    value = getattr(declared, "value", declared)
    if value == _SCALAR:
        return None
    if isinstance(value, str) and value in FIELD_KINDS:
        return value
    raise ValueError(f"renders_as names no config field kind: {declared!r}")


def _is_positive_number(value: object) -> bool:
    """A step a control can move by: a number above zero, and not a ``bool``."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _is_complex(model_field: ModelField) -> bool:
    """True for fields the generic form can't render (lists, dicts, nested models)."""
    if model_field.shape != SHAPE_SINGLETON:  # typed list/dict (e.g. dict[str, X])
        return True
    field_type = model_field.type_
    if isinstance(field_type, type) and issubclass(field_type, BaseModel):
        return True
    # Bare ``list`` / ``dict`` annotations keep SHAPE_SINGLETON but aren't scalars.
    return field_type in (list, dict)


def _kind_and_choices(
    name: str, model_field: ModelField
) -> tuple[str, tuple[str, ...]]:
    """Return the GUI ``kind`` and choice tuple for a scalar field."""
    outer = model_field.outer_type_
    if typing.get_origin(outer) is typing.Literal:
        return "choice", tuple(str(value) for value in typing.get_args(outer))

    field_type = model_field.type_
    if isinstance(field_type, type) and issubclass(field_type, enum.Enum):
        return "choice", tuple(str(member.value) for member in field_type)
    # ``Field(..., choices=(...))`` on a plain ``str``: a dropdown in the form while the stored
    # value stays free text. ADR-010 keeps ``Literal`` off persisted fields read per request, so
    # this is how such a field gets a picker without refusing a value another build saved.
    offered = model_field.field_info.extra.get("choices")
    if isinstance(field_type, type) and issubclass(field_type, str) and offered:
        return "choice", tuple(str(value) for value in offered)
    # bool must be checked before int: ``bool`` is a subclass of ``int``.
    if isinstance(field_type, type) and issubclass(field_type, bool):
        return "bool", ()
    if isinstance(field_type, type) and issubclass(field_type, int):
        return "int", ()
    if isinstance(field_type, type) and issubclass(field_type, float):
        return "float", ()
    if _looks_secret(name):
        return "secret", ()
    if _looks_color(name):
        return "color", ()
    return "text", ()


def _looks_secret(name: str) -> bool:
    lowered = name.lower()
    return any(hint in lowered for hint in _SECRET_HINTS)


def _looks_color(name: str) -> bool:
    return "color" in name.lower()


def _label(name: str) -> str:
    """Humanise a snake_case field name into a Title Case label."""
    return name.replace("_", " ").strip().capitalize()

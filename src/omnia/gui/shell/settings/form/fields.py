"""The payload of one settings field, of a group of bands, and of a whole form's fields."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.settings.form.choices.field import FieldChoice, FieldChoices
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.note_type_map import NoteTypeMap
from omnia.gui.shell.settings.form.help_text import HelpText
from omnia.gui.shell.settings.form.kinds import (
    control_for,
    is_draggable,
    step,
)
from omnia.gui.shell.settings.form.values import as_json, on_value

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField, Views
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices


logger = get_logger()

#: The link at the foot of a field's ⓘ to the guide heading it names.
_SEE_HOW = Text("See how →", "Xem cách hoạt động →")

#: How a stored shortcut reads on screen, when the host has no better way (and in tests): as
#: stored. The settings dialog passes Qt's, which writes ⇧⌘R on macOS.
ShortcutDescriber = Callable[[str], str]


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
    mode: Any = "",
    voice: Any = "",
    note_type: str = "",
) -> dict[str, Any]:
    """One field, as the page needs it.

    ``value`` is normalised through ``getattr(value, "value", value)`` because pydantic v1
    without ``use_enum_values`` hands back an Enum MEMBER rather than its string, and a page
    comparing that against its stringy choices would match nothing and silently show the first
    option as selected.

    A shortcut also carries ``display``: the stored value as ``describe_shortcut`` writes it.
    The value itself is what is saved back, untouched until the learner records a new one.

    A note type picker carries ``options``, the collection's names from ``choices`` (none
    without it), and ``allowNew``; a deck picker its ``options`` (the full names, or a sub-deck
    picker's own names), ``leaf`` (a sub-deck's own name, which may not hold ``::``) and
    ``blankLabel`` (what no deck means, offered first; ``""``: a deck must be picked). A
    stored name that is not among them is still the value: the page keeps it and says so,
    rather than swapping in the first name it can offer.

    A field picker offers ``note_fields``, the fields of the note type it is drawn for, through
    :class:`~omnia.gui.shell.settings.form.choices.field.FieldChoices`: ``options`` (one field)
    or ``chosen`` plus ``options`` (several, in order). A field the note type no longer has is
    kept and marked. A note-type map carries its rows (:class:`NoteTypeMap`), each entry's form
    built here with that note type's fields; ``fresh`` is the entry a note type added to it
    starts with (``NoteTypeMap.payload``). A card map inside such an entry carries the rows of
    ``note_type``'s cards.

    A model field carries the other half of its choice: ``provider`` (the stored value under its
    ``provider_key``, which it names as ``providerKey`` so the page saves both), plus
    ``sources`` and ``labels``, what the shared two-source control offers and says, from
    ``models`` (the shipped providers alone without it).

    A list of item sources carries its tables as ``value`` and ``options``, the fields of the
    note type it is drawn for (``note_fields``, as a field picker gets them); the note-type
    form adds what its rules need (``note_types/item_sources.ItemSourceOps.decorate``).

    ``help`` is the line under the label and ``info`` the whole explanation behind the label's
    ⓘ, ``""`` when the help is one sentence (:class:`HelpText`).
    """
    control = control_for(field)
    current = getattr(value, "value", value)
    tabs = bool(field.segmented and field.choice_help)
    if tabs and str(current) not in map(str, field.choices):
        # A tab says how the feature acts, and one it does not know acts as the default does.
        current = field.default
    payload: dict[str, Any] = {
        "key": field.key,
        "label": tr(field.label),
        "kind": field.kind,
        "control": control,
        # The row's line, and the whole explanation behind its ⓘ when it says more.
        **HelpText(tr(field.help)).payload(),
        "value": as_json(current, field),
        "section": tr(field.section),
    }
    if field.collapsible:
        payload["collapsible"] = True
    if field.within:
        payload["within"] = tr(field.within)
    if field.section_help:
        payload["sectionHelp"] = tr(field.section_help)
    if field.section_info:
        payload["sectionInfo"] = tr(field.section_info)
    if field.required:
        payload["required"] = True
    if field.per_machine:
        # This computer's own: a note type's page lets it be set too, for this computer.
        payload["perMachine"] = True
    if field.action_label:
        # A button under the control: the page sends ``field-action`` with the value on screen.
        payload["action"] = tr(field.action_label)
    if field.guide and payload["info"]:
        path, _, anchor = field.guide.partition("#")
        payload["guideLink"] = {
            "label": tr(field.guide_label or _SEE_HOW),
            "path": path,
            "href": f"{path.rsplit('/', 1)[-1]}#{anchor}" if anchor else path,
        }
    if control in ("segmented", "dropdown"):
        payload["choices"] = _choices_with(field, current)
        payload["choiceLabels"] = _choice_labels(field, payload["choices"])
        if field.choice_help:
            payload["choiceHelp"] = _choice_help(field, payload["choices"])
            if tabs:
                payload["tabs"] = True
        if field.choice_unavailable:
            why = field.choice_unavailable
            payload["choiceUnavailable"] = [
                tr(why.get(choice, "")) for choice in payload["choices"]
            ]
    if control in ("slider", "number", "bands"):
        payload["min"] = field.minimum
        payload["max"] = field.maximum
        payload["step"] = step(field)
        payload["unit"] = tr(field.unit)
        payload["format"] = field.format
    if control == "number" and field.off_label:
        payload["offLabel"] = tr(field.off_label)
        payload["onValue"] = on_value(field)
    if control == "shortcut":
        payload["display"] = (
            describe_shortcut(payload["value"]) if payload["value"] else ""
        )
        if field.off_label:  # a key of Anki's own stands where none is set
            payload["offLabel"] = tr(field.off_label)
    if control == "picker":
        payload["options"] = list(choices.names_for(field.kind)) if choices else []
        payload["allowNew"] = field.allow_new
    if control == "deck_picker":
        payload["options"] = list(choices.names_for(field.kind)) if choices else []
        payload["leaf"] = field.kind == "subdeck"
        payload["blankLabel"] = tr(field.blank_label)
    if control == "field_picker":
        picker = FieldChoices(
            note_fields,
            blank_label=tr(field.blank_label),
            # A field picker's ``choice_labels``: fixed entries no field is named ("None").
            named={k: tr(v) for k, v in (field.choice_labels or {}).items()},
        )
        payload["options"] = _field_choices(picker.entries(payload["value"]))
    if control == "fields_picker":
        picker = FieldChoices(note_fields)
        payload["chosen"] = _field_choices(
            picker.chosen(FieldChoices.split(payload["value"]))
        )
        payload["options"] = list(picker.fields)
        payload["blankLabel"] = tr(field.blank_label)
    if control == "model_source":
        offered = models or ModelChoices()
        sources = offered.sources(
            field.model_kind,
            offers_default=field.offers_default,
            auto_voices=offered.auto_voices if field.voice_key else (),
        )
        shown = {
            "provider": "" if provider is None else str(provider),
            "model": str(payload["value"] or ""),
            "mode": "" if mode is None else str(mode),
            "voice": "" if voice is None else str(voice),
        }
        if models is not None:
            # As the hub reads it: a deleted engine's choice as what runs it now, else blank.
            shown = models.shown(field.model_kind, shown)
        payload["value"] = shown["model"]
        payload["provider"] = shown["provider"]
        payload["providerKey"] = field.provider_key
        if field.mode_key:
            payload["mode"] = shown.get("mode", "")
            payload["modeKey"] = field.mode_key
        if field.voice_key:
            payload["voice"] = shown.get("voice", "")
            payload["voiceKey"] = field.voice_key
        payload["sources"] = sources.payload()
        payload["labels"] = sources.labels()
    if control == "item_sources":
        payload["options"] = list(note_fields)
    if control in ("note_type_map", "card_map"):
        # The table travels as its rows; the page reads back an edit, never the whole table.
        payload["value"] = None

        def entry_form(
            values: Mapping[str, Any],
            fields_of_note_type: Sequence[str],
            name: str,
        ) -> list[dict[str, Any]]:
            return field_payloads(
                list(field.entry_fields),
                dict(values),
                describe_shortcut,
                choices,
                fields_of_note_type,
                models,
                name,
            )

        rows = NoteTypeMap(field)
        payload.update(
            rows.cards_payload(current, choices, entry_form, note_type)
            if control == "card_map"
            else rows.payload(current, choices, entry_form, fresh=fresh)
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
    """One track for ``lead``'s :class:`~omnia.core.components.config.fields.Bands` and every field it names.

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
        and saves it untouched until it is clicked. A fixed band carries ``fixed`` and no
        field: the page draws it without a switch and saves nothing for it.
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
        return as_json(getattr(value, "value", value), field)

    payload["cutoffs"] = [
        {
            "key": key,
            "label": tr(members[key].label),
            # A handle's tooltip is plain text: the explanation's one line, not its sections.
            "help": HelpText(tr(members[key].help)).line,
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
            # A fixed band has no field: nothing to explain, read or write.
            "fixed": band.fixed,
            "help": "" if band.fixed else tr(members[band.key].help),
            "value": band.on if band.fixed else current(members[band.key]),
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
    * every band's toggle (a fixed band has none) exists, is a choice, and offers both of the
      values the segment writes. A toggle that cannot store ``off`` would be a segment whose click is refused on
      save.

    Not resolving rather than raising keeps a mistake in a settings model from reaching the
    user as a dialog that will not open: every option is still on screen and still settable.
    """
    spec = field.bands
    if spec is None or field.key not in spec.cutoffs or not is_draggable(field):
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
        if band.fixed:
            continue
        toggle = by_key.get(band.key)
        if toggle is None or toggle.kind != "choice":
            return None
        if not {band.on, band.off} <= set(toggle.choices):
            return None
        members[band.key] = toggle
    return members


def field_payloads(
    fields: list[ConfigField],
    values: dict[str, Any],
    describe_shortcut: ShortcutDescriber = str,
    choices: Optional[CollectionChoices] = None,
    note_fields: Sequence[str] = (),
    models: Optional[ModelChoices] = None,
    note_type: str = "",
) -> list[dict[str, Any]]:
    """Every field as the page needs it, with each declared track folded into one control.

    A field a track owns is NOT emitted on its own: it is a handle or a segment of that track,
    and drawing it twice would give the user two ways to set one value that could disagree on
    screen.

    A declaration that does not resolve — a field renamed, removed, spelt wrong, or on another
    scale — falls back to one ordinary row per field rather than dropping a setting. A settings
    page that silently stops showing an option is a worse failure than one that shows it
    plainly.

    A field that reads a line about this computer from ``values`` (``status_from``) carries it
    as ``status``.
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
    # A number drawn on another number's or a switch's row (``inline_with``), resolved once.
    inline = {
        field.key: joined
        for field in fields
        if (joined := _inline_member(field, by_key, owned)) is not None
    }
    owned |= {joined.key for joined in inline.values()}
    # A tick box drawn on a switch's row (``companion``), resolved once.
    companions = {
        field.key: tick
        for field in fields
        if (tick := _companion_of(field, by_key, owned)) is not None
    }
    owned |= {tick.key for tick in companions.values()}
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
                mode=values.get(solo.mode_key, "") if solo.mode_key else "",
                voice=values.get(solo.voice_key, "") if solo.voice_key else "",
                note_type=note_type,
            )
        else:
            payload = bands_payload(field, group, values)
        inlined = _inline_payload(field, inline, values, by_key, owned)
        if inlined is not None:
            # A number leading the row is typed like the ones it carries; a switch stays one.
            if field.kind != "bool":
                payload["control"] = "number"
            payload["inline"] = inlined
        tick = companions.get(field.key)
        if tick is not None:
            payload["companion"] = _companion_payload(
                field, tick, values, inline, by_key, owned
            )
        payload.update(_requires_payload(field, by_key, owned))
        group_switch = _group_switch(field, by_key, owned)
        if group_switch is not None:
            # The row's whole group is that switch's child (``Group.requires``).
            payload["sectionRequires"] = group_switch
        if field.views is not None:
            # A way of looking at the rows below, drawn on this row; nothing is saved for it.
            payload["views"] = {
                "options": list(field.views.options),
                "labels": [tr(label) for label in field.views.options.values()],
                **_subtabs_payload(field.views, by_key, owned),
            }
        shown_in = _view_of(field, by_key, owned)
        if shown_in is not None:
            payload["view"], payload["viewValue"] = shown_in
            subtab = _subtab_of(field, by_key[shown_in[0]], shown_in[1])
            if subtab:
                payload["subtab"] = subtab
        status = _status(field, values)
        if status:
            # What is true on this computer now, in a muted line under the row.
            payload["status"] = status
        payloads.append(payload)
    return children_under_parents(payloads)


#: What places a row on the page: its section (and the one it is drawn inside), and the view and
#: sub-tab it shows in. A child moves under its parent only when they share all of these.
_PLACE = ("section", "within", "view", "viewValue", "subtab")


def children_under_parents(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``rows`` with each child (a row whose ``requires`` names another row) drawn right under
    its parent, after that parent's earlier children, at every depth, whatever the order the
    fields were declared in.

    Only a child placed like its parent moves (:data:`_PLACE`): one in another section or
    sub-tab stays where it was declared. Rows keep their declared order otherwise.
    """
    by_key = {row["key"]: row for row in rows}

    def parent_of(row: dict[str, Any]) -> str:
        parent = by_key.get(row.get("requires", ""))
        if parent is None or parent is row:
            return ""
        same = all(row.get(key) == parent.get(key) for key in _PLACE)
        return parent["key"] if same else ""

    children: dict[str, list[dict[str, Any]]] = {}
    roots: list[dict[str, Any]] = []
    for row in rows:
        parent = parent_of(row)
        if parent:
            children.setdefault(parent, []).append(row)
        else:
            roots.append(row)
    ordered: list[dict[str, Any]] = []
    placed: set[str] = set()

    def place(row: dict[str, Any]) -> None:
        if row["key"] in placed:
            return
        placed.add(row["key"])
        ordered.append(row)
        for child in children.get(row["key"], ()):
            place(child)

    for row in roots:
        place(row)
    # A loop of rows requiring one another has no root: kept where declared.
    ordered += [row for row in rows if row["key"] not in placed]
    return ordered


def _status(field: ConfigField, values: dict[str, Any]) -> str:
    """The line ``field``'s ``status_from`` reads from the form's ``values`` now (``""``: it
    has none, or its reader failed: the line goes, never the form)."""
    if field.status_from is None:
        return ""
    try:
        return tr(field.status_from(values))
    # Boundary: whatever a reader of this computer raises (an audio backend) costs the line.
    except Exception:
        logger.exception("settings: the line under %s could not be read", field.key)
        return ""


def _requires_payload(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> dict[str, Any]:
    """What the page needs to show ``field`` only under its switch (``{}``: always shown)."""
    required = _required_switch(field, by_key, owned)
    if required is None:
        return {}
    switch, wanted = required
    payload: dict[str, Any] = {
        "requires": switch.key,
        "requiresLabel": tr(switch.label),
    }
    if wanted:
        # A choice: the page frees the field while this value (or one of these, "a|b") is
        # chosen, and names it.
        payload["requiresValue"] = wanted
        payload["requiresChoice"] = " / ".join(
            _choice_labels(switch, wanted.split("|"))
        )
        if "!=" in field.requires:
            # Freed by every value BUT this one.
            payload["requiresNot"] = True
    # A child of its switch: hidden while the switch is off (its value kept), never greyed.
    return payload


def _group_switch(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[str]:
    """The switch ``field``'s group acts under, when it is a ``bool`` row of this form (or a
    number, off at 0, as :attr:`ConfigField.requires` reads one)."""
    if not field.section_requires:
        return None
    switch = by_key.get(field.section_requires)
    if (
        switch is None
        or switch.key in owned
        or switch.kind not in ("bool", "int", "float")
    ):
        return None
    return switch.key


def _view_of(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[tuple[str, str]]:
    """The view switch ``field`` is drawn under and the view it is drawn in, or None.

    The switch must be another field of the same form that declares :attr:`ConfigField.views`
    offering that view, and is drawn as a row. Not resolving costs the switching: the field
    is then drawn in every view, never lost.
    """
    key, _, wanted = field.view.partition("=")
    lead = by_key.get(key) if key else None
    if (
        lead is None
        or lead.key == field.key
        or lead.key in owned
        or lead.views is None
        or wanted not in lead.views.options
    ):
        return None
    return lead.key, wanted


def _subtabs_payload(
    views: Views, by_key: dict[str, ConfigField], owned: set[str]
) -> dict[str, Any]:
    """The sub-tabs of each view of a switch, as the page draws them (``{}``: none).

    ``{"subtabs": {view: [{name, label, switch, hides}]}}``; a tab's ``switch`` is kept only when it
    names a ``bool`` row of this form (else ``""``: the tab is never dimmed).
    """
    if not views.subtabs:
        return {}

    def switch(key: str) -> str:
        field = by_key.get(key)
        return key if field and field.kind == "bool" and key not in owned else ""

    return {
        "subtabs": {
            view: [
                {
                    "name": name,
                    "label": tr(tab.label),
                    "switch": switch(tab.switch),
                    "hides": tab.hides,
                }
                for name, tab in tabs.items()
            ]
            for view, tabs in views.subtabs.items()
        }
    }


def _subtab_of(field: ConfigField, lead: ConfigField, view: str) -> str:
    """The sub-tab of ``lead``'s ``view`` that ``field`` is drawn on: the one it names, else
    the view's first; ``""`` when that view has no sub-tabs."""
    tabs = (lead.views.subtabs or {}).get(view) if lead.views else None
    if not tabs:
        return ""
    return field.subtab if field.subtab in tabs else next(iter(tabs))


def _inline_payload(
    field: ConfigField,
    inline: dict[str, ConfigField],
    values: dict[str, Any],
    by_key: dict[str, ConfigField],
    owned: set[str],
    seen: Optional[set[str]] = None,
) -> Optional[dict[str, Any]]:
    """The payload of the number ``field`` draws after its own input (its joiner with it), and
    of the one that number draws after its own, and so on; None when it draws none. A chain
    that comes back to a number already on the row stops there. A joined number with a switch
    of its own (``requires``) is hidden on the row while that switch is off."""
    seen = (seen or set()) | {field.key}
    joined = inline.get(field.key)
    if joined is None or joined.key in seen:
        return None
    payload = {
        **field_payload(joined, values.get(joined.key, joined.default)),
        "control": "number",
        "joiner": tr(field.inline_joiner),
        **_requires_payload(joined, by_key, owned),
    }
    further = _inline_payload(joined, inline, values, by_key, owned, seen)
    if further is not None:
        payload["inline"] = further
    return payload


def _companion_payload(
    field: ConfigField,
    tick: ConfigField,
    values: dict[str, Any],
    inline: dict[str, ConfigField],
    by_key: dict[str, ConfigField],
    owned: set[str],
) -> dict[str, Any]:
    """The payload of the tick box ``field``'s row draws before its switch: shown only while
    that switch is on (a list row: while the row is shown), whatever ``tick`` declares, and
    greyed with its ``status_from`` line (``unavailable``) when it has one. A number of its own
    (``inline_with``) is drawn after its words as a small spinner (``spin``), hidden while the
    number's switch, the tick, is off."""
    payload = {
        **field_payload(tick, values.get(tick.key, tick.default)),
        "control": "tick",
        "requires": field.key,
        "requiresLabel": tr(field.label),
    }
    number = _inline_payload(tick, inline, values, by_key, owned - {tick.key})
    if number is not None:
        payload["inline"] = {**number, "spin": True}
    why = _status(tick, values)
    if why:
        payload["unavailable"] = why
    return payload


def _companion_of(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[ConfigField]:
    """The ``bool`` ``field`` draws as a tick box on its row (``companion``), or None.

    Both must be of the same form, ``field`` a switch or a list of a note type's fields
    (``item_sources``) and the tick a switch, not the same field and not drawn elsewhere (a
    track's, another row's); anything else does not resolve and each keeps its own row.
    """
    tick = by_key.get(field.companion) if field.companion else None
    if (
        tick is None
        or tick.key == field.key
        or field.kind not in ("bool", "item_sources")
        or tick.kind != "bool"
        or {field.key, tick.key} & owned
    ):
        return None
    return tick


def _inline_member(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[ConfigField]:
    """The number ``field`` draws on its own row (``inline_with``), or None.

    ``field`` must be a plain number or a switch, the joined field a plain number of the same
    form, neither on a track, and not the same field; anything else does not resolve and each
    keeps its own row. The joined number may join a third the same way (one row of numbers,
    :func:`_inline_payload`).
    """
    joined = by_key.get(field.inline_with) if field.inline_with else None
    numbers = ("int", "float")
    if (
        joined is None
        or joined.key == field.key
        or field.kind not in (*numbers, "bool")
        or joined.kind not in numbers
        or field.bands is not None
        or joined.bands is not None
        or {field.key, joined.key} & owned
    ):
        return None
    return joined


def _required_switch(
    field: ConfigField, by_key: dict[str, ConfigField], owned: set[str]
) -> Optional[tuple[ConfigField, str]]:
    """The switch ``field`` only acts under and the value it wants (``""`` for a ``bool``).

    ``None`` when it names none the page draws. The page hides ``field`` while that switch is
    off, so the switch has to be a ``bool`` row of the SAME form (or a number, off at 0), or (``"<key>=<value>"``) a
    ``choice`` row of it offering that value (every one of ``"a|b"``), or a field picker
    offering it as a fixed entry (``"<key>!=<value>"``: any other value): a key
    spelt wrong, a value the choice does not
    offer, a field the plugin hides, one a track owns, or the field itself would leave the page
    looking for a control that is not there. Not resolving costs the hiding, never the field.
    """
    key, _, wanted = field.requires.replace("!=", "=", 1).partition("=")
    switch = by_key.get(key) if key else None
    if switch is None or switch.key == field.key or switch.key in owned:
        return None
    if wanted:
        # A choice offers it, or a field picker as one of its fixed entries ("None").
        offered = (*switch.choices, *(switch.choice_labels or {}))
        known = all(value in offered for value in wanted.split("|"))
        return (switch, wanted) if known else None
    # A number is a switch too: 0 is off (a penalty of 0% has nothing to pay per try).
    return (switch, "") if switch.kind in ("bool", "int", "float") else None

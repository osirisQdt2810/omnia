"""One feature's settings form: what the page draws for it, its live preview, and its undo.

What the settings page draws for one plugin's options is decided here, in plain Python.

The settings grid is a webview, and until now pressing *Configure…* on a plugin opened a second
window built out of raw Qt widgets: a ``QFormLayout`` of spin boxes and combos, next to a page
made of gradients and animated switches. Two different products, one button apart.

So the form moved into the page. This package is the half of that worth testing: given a
plugin's declared :class:`~omnia.core.components.config.fields.ConfigField` list and its current values, it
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
* several cutoffs a model declares as one :class:`~omnia.core.components.config.fields.Bands` track are one
  control: handles on a single track, with each band between them a toggle;
* a key combination is recorded by pressing it, never typed: the page shows it the way this
  platform writes it and asks the Qt side to record a new one (ADR-042);
* a deck or a note type is picked from the collection's own names, which the host reads and
  hands in (:class:`~omnia.gui.shell.settings.form.choices.collection.CollectionChoices`);
* a setting kept per note type is a master–detail list of note types, each with its own form
  (:class:`~omnia.gui.shell.settings.form.controls.note_type_map.NoteTypeMap`), where a field is picked
  from that note type's fields, one (``field_picker``) or several in order (``fields_picker``);
* a model is chosen in the shared two-source control (``model_source``): Builtin or Remote,
  then a provider, then its model, from what the host hands in
  (:class:`~omnia.gui.shell.settings.form.choices.model.ModelChoices`); the provider and the
  model are one choice, saved under two keys.

No Qt and no ``aqt`` import: the rules above are decided without a QApplication and are checked
without one. The page only draws what it is told — in the current language: every label, help
text, band label and choice label is resolved here with ``tr()``, so the page receives words,
never pairs.

The pages that keep settings of their own (Note Maintenance's tasks) draw each option from
:func:`field_payload` too, so a declared ``ConfigField`` reads the same wherever it is drawn.

Modules:

- ``kinds``: which control a field gets (:data:`CONTROLS`, :func:`control_for`) and its step.
- ``values``: a stored value made safe for the page, and the fallback when it is unreadable.
- ``fields``: one field's payload (:func:`field_payload`), a group of bands
  (:func:`bands_payload`), and the payloads of a whole form.
- ``help_text``: a setting's help as its row shows it (:class:`HelpText`): one line under the
  label, the whole explanation behind its ⓘ when it says more.
- ``panel``: a feature's panel (:func:`panel_payload`) over its stored values
  (:func:`stored_values`).
- ``previews``: the features with a live preview, and the stylesheet and script that draw them.
- ``undo``: the settings page's undo stack.

``choices/`` holds what a picker offers (the collection's decks and note types, a note's fields,
the models); ``controls/`` the controls that need the host or a Qt dialog.
"""

from __future__ import annotations

from omnia.gui.shell.settings.form.fields import (
    ShortcutDescriber,
    bands_payload,
    field_payload,
)
from omnia.gui.shell.settings.form.help_text import HelpText
from omnia.gui.shell.settings.form.kinds import (
    CONTROLS,
    MAX_SLIDER_STEPS,
    SEGMENTED_MAX,
    control_for,
)
from omnia.gui.shell.settings.form.panel import (
    panel_payload,
    stored_values,
)

__all__ = [
    "CONTROLS",
    "MAX_SLIDER_STEPS",
    "SEGMENTED_MAX",
    "HelpText",
    "ShortcutDescriber",
    "bands_payload",
    "control_for",
    "field_payload",
    "panel_payload",
    "stored_values",
]

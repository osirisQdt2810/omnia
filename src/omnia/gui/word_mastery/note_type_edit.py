"""One opened note type, as the Memory Stages page reports it (:class:`NoteTypeEdit`)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.config import (
    OverlayEdit,
    TemplateRole,
)
from omnia.plugins.reviewing.word_mastery.domain.formats import SupportedFormats
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import (
    ANSWER_FIELD,
    ANSWER_MODE,
    CHOICES_FIELD,
    CUE_FIELD,
    CUE_PHRASES_FIELD,
    DISTINCT_FIELD,
    GROUP_FIELD,
    MODE_SAY,
    MODE_TYPE,
    OVERLAY,
    OverlaySpec,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles

#: The overlay's field pickers, in the order drawn, each with the ui key of its blank entry's
#: words ("(none)", "(none: first letters, g___ u_)" …).
PICKERS = (
    (ANSWER_FIELD, "field_none"),
    (CUE_FIELD, "cue_auto"),
    (CUE_PHRASES_FIELD, "cue_phrases_auto"),
    (CHOICES_FIELD, "choices_auto"),
    (GROUP_FIELD, "group_none"),
    (DISTINCT_FIELD, "distinct_none"),
)


class NoteTypeEdit:
    """What the page reports of one opened note type, read against what is stored.

    The page's state: ``{"roles": {template: role key}, "overlayTemplates": {template: on},
    "clicked": [template], "formats": [format], "overlay": {"switch", "mode", <picker key>:
    field}}``. Anything missing or unreadable reads as unchanged.
    """

    def __init__(
        self,
        state: Mapping[str, Any],
        *,
        initial: Mapping[str, TemplateRole],
        spec: OverlaySpec,
        formats: Sequence[str],
    ) -> None:
        """Hold the page's state beside what is stored.

        Args:
            state: The page's state of the note type.
            initial: Every template's role as stored (or offered), in order.
            spec: Its stored overlay settings.
            formats: Its stored question formats.
        """
        self._state = state
        self._initial = dict(initial)
        self._spec = spec
        self._initial_formats = list(formats)

    # --- roles and formats ---------------------------------------------------------------
    def assigned(self) -> dict[str, TemplateRole]:
        """Every template's role as the page shows it (as stored where it says nothing)."""
        posted = self._state.get("roles")
        roles = posted if isinstance(posted, Mapping) else {}
        return {
            template: template_role(roles.get(template), initial)
            for template, initial in self._initial.items()
        }

    def formats_to_store(self) -> Optional[list[str]]:
        """The formats to store, or None when they were not changed (stored as they were).

        A note type's cards must be askable somehow: an edit that leaves none reads as none.
        """
        posted = self._state.get("formats")
        known = SupportedFormats().values()
        if not isinstance(posted, list):
            return None
        checked = [value for value in known if value in posted]
        if not checked or checked == self._initial_formats:
            return None
        return checked

    @property
    def touched(self) -> bool:
        """A role or a format was changed."""
        return self.assigned() != self._initial or self.formats_to_store() is not None

    def roles(self) -> NoteTypeRoles:
        """The roles the page shows, as the setup check reads them."""
        lists = TemplateRole.to_lists(self.assigned())
        return NoteTypeRoles.of(lists["core"], lists["relation"], lists["truth"])

    # --- the answer overlay --------------------------------------------------------------
    def _clicked(self) -> set[str]:
        clicked = self._state.get("clicked")
        return {
            t
            for t in (clicked if isinstance(clicked, list) else [])
            if t in self._initial
        }

    def _switch_states(self) -> dict[str, bool]:
        posted = self._state.get("overlayTemplates")
        states = posted if isinstance(posted, Mapping) else {}
        return {
            t: v
            for t, v in states.items()
            if t in self._initial and isinstance(v, bool)
        }

    def switches(self) -> dict[str, bool]:
        """The card types with their own overlay switch (stored or clicked), as shown now."""
        own = set(self._spec.templates) | self._clicked()
        shown = self._switch_states()
        return {
            t: shown.get(t, self._spec.templates.get(t, False))
            for t in self._initial
            if t in own
        }

    def _values(self) -> dict[str, str]:
        """Every overlay picker's value, and the answer mode, as the page shows them."""
        posted = self._state.get("overlay")
        overlay = posted if isinstance(posted, Mapping) else {}
        values = {
            key: (
                str(overlay[key])
                if isinstance(overlay.get(key), str)
                else getattr(self._spec, key)
            )
            for key, _blank in PICKERS
        }
        mode = overlay.get("mode")
        values[ANSWER_MODE] = (
            mode if mode in (MODE_TYPE, MODE_SAY) else self._spec.answer_mode
        )
        return values

    def _switch(self) -> bool:
        posted = self._state.get("overlay")
        switch = posted.get("switch") if isinstance(posted, Mapping) else None
        return (
            switch if isinstance(switch, bool) else self._spec.switched_on is not False
        )

    def overlay_edit(self) -> OverlayEdit:
        """Only what the learner changed of the overlay, to merge onto the stored entry.

        An answer mode this version does not know shows as Type and is written back only if
        the learner picks a mode: untouched, the stored value stays as it is (ADR-010).
        """
        initial = {
            **{key: getattr(self._spec, key) for key, _blank in PICKERS},
            ANSWER_MODE: self._spec.answer_mode,
        }
        values: dict[str, Any] = {
            key: value for key, value in self._values().items() if value != initial[key]
        }
        if self._switch() != (self._spec.switched_on is not False):
            values[OVERLAY] = self._switch()
        shown = self._switch_states()
        switches = {
            t: shown.get(t, False) for t in sorted(self._clicked()) if t in shown
        }
        return OverlayEdit(values, switches)

    def spec(self) -> OverlaySpec:
        """The overlay settings as the page shows them now, for the setup check."""
        values = self._values()
        changed = self._switch() != (self._spec.switched_on is not False)
        return OverlaySpec(
            answer_field=values[ANSWER_FIELD],
            cue_field=values[CUE_FIELD],
            choices_field=values[CHOICES_FIELD],
            cue_phrases_field=values[CUE_PHRASES_FIELD],
            group_field=values[GROUP_FIELD],
            distinct_field=values[DISTINCT_FIELD],
            answer_mode=values[ANSWER_MODE],
            switched_on=self._switch() if changed else self._spec.switched_on,
            templates=self.switches(),
        )

    @property
    def is_untouched(self) -> bool:
        """Nothing about the note type was changed: roles, formats and overlay as stored."""
        return not self.touched and self.overlay_edit().is_empty


def template_role(posted: Any, initial: TemplateRole) -> TemplateRole:
    """The role ``posted`` names by its key, else ``initial``."""
    return next((role for role in TemplateRole if role.key == posted), initial)

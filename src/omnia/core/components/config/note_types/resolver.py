"""A feature's settings as they read on each note type or card: its section with their own.

A feature reads most of its settings once, when it is enabled. The ones it reads per card — a
delay, a pass mark, a speed — may differ per note type, and per card template of a note type
(ADR-090, ADR-098): the field says so with ``Field(..., per_note_type=True)``, and the feature
asks :class:`NoteTypeSettings` for the card in front of it. The answer is the feature's own
model, parsed from its stored section with the note type's own values on top and the card's on
top of those (card > note type > feature), so the model's validators run on the result exactly
as on the section. A stored scope is a full copy, so a later edit of the feature's own setting
does not reach it; the lower levels only fill a key a newer build added since it was saved.
A field declared ``scoped_only=True`` has no feature-wide value: its section value is never
read, so a scope without one of its own reads the field's default.

Cheap where nothing differs: with no scope stored, every answer is the settings the feature was
enabled with, without reading the card; a card's template is read only when its note type has
card scopes. Each scope's settings are parsed once; what a feature builds from them (a grader, a
rule) is built once per scope too.

A scope may be switched off (:meth:`enabled_on`): the feature keeps its settings but does not
run on its cards. So may every note type the feature stores nothing for (the section's
``run_unlisted``, read here, so no feature reads it). Equally cheap: with no switch stored and
``run_unlisted`` on, every card is on without being read.

Pure: no ``aqt``/``anki`` import (``anki_compat`` is imported, lazily, only to read a card's note
type and template).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from omnia.core.components.config.note_types.overrides import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
)
from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

M = TypeVar("M", bound=BaseModel)
T = TypeVar("T")


class NoteTypeSettings(Generic[M]):
    """A component's settings on each note type or card: its section ⊕ their own values.

    Args:
        model: The component's settings model (it parses every note type's settings).
        section: Its section as stored, raw (the override map included).
        base: The settings it was enabled with; parsed from ``section`` when None (the model's
            defaults when even that fails).
        plugin_id: Named in the log line of an override that does not parse.
    """

    def __init__(
        self,
        model: type[M],
        section: Mapping[str, Any],
        *,
        base: Optional[M] = None,
        plugin_id: str = "",
    ) -> None:
        self._model = model
        scoped_only = self.scoped_only_keys(model)
        own = {key: value for key, value in section.items() if key not in scoped_only}
        self._plugin_id = plugin_id
        self._base = (
            self._parsed(own) if base is None else self._unscoped(base, scoped_only)
        )
        self._known = self.overridable_keys(model)
        self._read(own)

    def _read(self, section: dict[str, Any]) -> None:
        """Read the scopes ``section`` stores; what was built from the ones before is dropped."""
        self._section = section
        self._overrides = NoteTypeOverrides.of_section(self._section)
        # The stored scopes (note type id, card) with at least one value this build reads.
        self._scopes = frozenset(
            (entry.note_type_id, entry.card)
            for entry in self._overrides.entries()
            if self._known & entry.values.keys()
        )
        # The note types with at least one card scope: only their cards' templates are read.
        self._carded = frozenset(ntid for ntid, card in self._scopes if card)
        # The stored scopes with a switch of their own, whatever their values hold.
        self._switched = frozenset(
            (entry.note_type_id, entry.card)
            for entry in self._overrides.entries()
            if entry.enabled is not None
        )
        self._switched_cards = frozenset(ntid for ntid, card in self._switched if card)
        # Off where nothing is stored: a card's template is read wherever a card is stored.
        self._run_unlisted = self._overrides.run_unlisted
        self._held_cards = frozenset(
            entry.note_type_id for entry in self._overrides.entries() if entry.card
        )
        self._cache: dict[str, M] = {}
        # Keyed by the settings object's identity: every one is held by this object (``_base``,
        # ``_cache``), so an id is never reused while the memo lives.
        self._built: dict[tuple[int, Callable[[M], Any]], Any] = {}

    @classmethod
    def of(cls, ctx: PluginContext, model: type[M]) -> NoteTypeSettings[M]:
        """The settings of the component ``ctx`` was handed to (its stored section, raw).

        Tolerates a context without a config or an id (a test's): every note type then reads
        the settings the component was enabled with.
        """
        plugin_id = str(getattr(ctx, "plugin_id", "") or "")
        reader = getattr(getattr(ctx, "config", None), "raw_section", None)
        section = reader(plugin_id) if callable(reader) and plugin_id else {}
        base = getattr(ctx, "settings", None)
        return cls(
            model,
            section if isinstance(section, Mapping) else {},
            base=base if isinstance(base, model) else None,
            plugin_id=plugin_id,
        )

    @staticmethod
    def overridable_keys(model: type[BaseModel]) -> frozenset[str]:
        """The fields of ``model`` a note type may have its own of (``per_note_type=True``)."""
        return frozenset(
            name
            for name, field in model.__fields__.items()
            if field.field_info.extra.get("per_note_type") is True
        )

    @staticmethod
    def scoped_only_keys(model: type[BaseModel]) -> frozenset[str]:
        """The fields of ``model`` only a note type or card has a value of (``scoped_only``)."""
        return frozenset(
            name
            for name, field in model.__fields__.items()
            if field.field_info.extra.get("scoped_only") is True
        )

    @property
    def base(self) -> M:
        """The settings every scope without values of its own reads."""
        return self._base

    def own(self, note_type_id: int | str | None, card: str = "") -> dict[str, Any]:
        """The scope's own values (the note type's, the card's on top), known keys only."""
        if note_type_id is None:
            return {}
        key = str(note_type_id)
        values: dict[str, Any] = {}
        if (key, "") in self._scopes:
            values.update(self._overrides.values_for(key))
        if card and (key, card) in self._scopes:
            values.update(self._overrides.values_for(key, card))
        return {name: value for name, value in values.items() if name in self._known}

    def for_note_type(self, note_type_id: int | str | None, card: str = "") -> M:
        """The settings on note type ``note_type_id``, or on its card ``card``.

        :attr:`base` when the scope has nothing of its own. An override that no longer parses
        (a value another build wrote) is said once in the log, and the scope reads
        :attr:`base`: a review never breaks on it.
        """
        own = self.own(note_type_id, card)
        if not own:
            return self._base
        key = self.scope_key(note_type_id, card)
        if key not in self._cache:
            try:
                self._cache[key] = self._model.parse_obj({**self._section, **own})
            except (ValidationError, TypeError, ValueError):
                get_logger().warning(
                    "%s: note type %s's own settings do not parse; using the feature's",
                    self._plugin_id or self._model.__name__,
                    key,
                )
                self._cache[key] = self._base
        return self._cache[key]

    @staticmethod
    def scope_key(note_type_id: int | str | None, card: str = "") -> str:
        """One string per scope: ``"<ntid>"``, or ``"<ntid>/<card>"`` for a card's."""
        if note_type_id is None:
            return ""
        return f"{note_type_id}/{card}" if card else str(note_type_id)

    def scope_of(self, card: Any) -> tuple[Optional[int], str]:
        """``card``'s scope: its note type id, and its template's name when that card has a
        scope of its own (else ``""``: the note type's settings apply).

        Nothing is read when no scope is stored (``(None, "")``); the template only for a note
        type with card scopes. A template that cannot be read gives ``""``.
        """
        if not self._scopes:
            return None, ""
        from omnia.core.system import anki_compat

        note_type_id = anki_compat.card_note_type_id(card)
        if note_type_id is None or str(note_type_id) not in self._carded:
            return note_type_id, ""
        try:
            template = anki_compat.card_template_name(card)
        except (AttributeError, KeyError, TypeError, ValueError, IndexError):
            return note_type_id, ""
        stored = (str(note_type_id), template) in self._scopes
        return note_type_id, template if stored else ""

    def enabled_for(self, note_type_id: int | str | None, card: str = "") -> bool:
        """Whether the feature runs on the note type, or its card ``card`` (None: on).

        A note type with nothing stored reads the section's ``run_unlisted``.
        """
        if note_type_id is None or (not self._switched and self._run_unlisted):
            return True
        return self._overrides.enabled(note_type_id, card)

    def enabled_on(self, card: Any) -> bool:
        """Whether the feature runs on ``card``: its card's switch, else its note type's.

        Nothing is read when no switch is stored and ``run_unlisted`` is on; the template only
        for a note type with a card switch (or, ``run_unlisted`` off, with a stored card). A
        card whose note type cannot be read is on; one whose template cannot be read follows
        its note type.
        """
        if not self._switched and self._run_unlisted:
            return True
        from omnia.core.system import anki_compat

        note_type_id = anki_compat.card_note_type_id(card)
        if note_type_id is None:
            return True
        carded = self._switched_cards if self._run_unlisted else self._held_cards
        if str(note_type_id) not in carded:
            return self.enabled_for(note_type_id)
        try:
            template = anki_compat.card_template_name(card)
        except (AttributeError, KeyError, TypeError, ValueError, IndexError):
            template = ""
        return self.enabled_for(note_type_id, template)

    def for_card(self, card: Any) -> M:
        """The settings on ``card``: its card scope, else its note type's, else the base."""
        return self.for_note_type(*self.scope_of(card))

    def derived(self, card: Any, build: Callable[[M], T]) -> T:
        """``build`` of the settings on ``card``, built once per scope."""
        settings = self.for_card(card)
        key = (id(settings), build)
        if key not in self._built:
            self._built[key] = build(settings)
        result: T = self._built[key]
        return result

    def every(self) -> list[M]:
        """The settings every scope reads: :attr:`base`, then each stored scope's."""
        return [
            self._base,
            *(self.for_note_type(ntid, card) for ntid, card in sorted(self._scopes)),
        ]

    # --- one card's switch, changed while the feature runs ---------------------------------
    def switched(self, card: Any, on: bool) -> Optional[dict[str, Any]]:
        """The override map with ``card``'s own template switched ``on`` or off, to store under
        :data:`~.overrides.OVERRIDES_KEY`; None when it is so already.

        A template with no settings of its own gets a full copy of what it reads, as saving its
        form would (a switch belongs to a stored scope). Nothing is applied: :meth:`adopt`.
        """
        if self.enabled_on(card) == on:
            return None
        from omnia.core.system import anki_compat

        note_type_id = anki_compat.card_note_type_id(card)
        try:
            template = anki_compat.card_template_name(card)
        except (AttributeError, KeyError, TypeError, ValueError, IndexError):
            return None
        if note_type_id is None or not template:
            return None
        overrides = self._overrides
        if not overrides.has(note_type_id, template):
            read = self.for_card(card)
            # The attribute, not ``.dict()``: a model may leave never-set keys out of that.
            values = {key: getattr(read, key) for key in sorted(self._known)}
            overrides = NoteTypeOverrides(
                overrides.with_entry(
                    note_type_id,
                    anki_compat.card_note_type_name(card),
                    values,
                    known=self._known,
                    card=template,
                ),
                run_unlisted=self._run_unlisted,
            )
        return overrides.with_enabled(note_type_id, on, card=template)

    def with_values(
        self, card: Any, values: Mapping[str, Any]
    ) -> Optional[dict[str, Any]]:
        """The override map with ``values`` changed in the scope ``card`` reads (its card's, else
        its note type's), to store and :meth:`adopt`; None when nothing is stored for it: it
        reads the feature's own settings."""
        note_type_id, template = self.scope_of(card)
        if note_type_id is None or not self._overrides.has(note_type_id, template):
            return None
        own = self._overrides.values_for(note_type_id, template)
        name = next(
            (
                entry.name
                for entry in self._overrides.entries()
                if entry.note_type_id == str(note_type_id)
            ),
            "",
        )
        return self._overrides.with_entry(
            note_type_id, name, {**own, **values}, known=self._known, card=template
        )

    def adopt(self, overrides: Mapping[str, Any]) -> None:
        """Read ``overrides`` (:meth:`switched`'s, once stored) from now on, in place: whoever
        holds this object sees them without the feature being restarted."""
        self._read({**self._section, OVERRIDES_KEY: dict(overrides)})

    def rebase(self, values: Mapping[str, Any]) -> None:
        """Read ``values`` as the feature's own settings from now on, in place, once stored."""
        section = {**self._section, **values}
        self._base = self._base.copy(update=dict(values))
        self._read(section)

    def _unscoped(self, base: M, scoped_only: frozenset[str]) -> M:
        """``base`` with each scoped-only field at its default."""
        if not scoped_only:
            return base
        fields = self._model.__fields__
        unscoped: M = base.copy(
            update={key: fields[key].get_default() for key in scoped_only}
        )
        return unscoped

    def _parsed(self, section: dict[str, Any]) -> M:
        try:
            parsed: M = self._model.parse_obj(section)
        except (ValidationError, TypeError, ValueError):
            parsed = self._model()
        return parsed

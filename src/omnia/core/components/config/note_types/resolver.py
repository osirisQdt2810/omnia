"""A feature's settings as they read on each note type: its section with that note type's own.

A feature reads most of its settings once, when it is enabled. The ones it reads per card — a
delay, a pass mark, a speed — may differ per note type (ADR-090): the field says so with
``Field(..., per_note_type=True)``, and the feature asks :class:`NoteTypeSettings` for the card in
front of it. The answer is the feature's own model, parsed from its stored section with the note
type's own values on top, so the model's validators run on the result exactly as on the section.

Cheap where nothing differs: with no note type overridden, every answer is the settings the
feature was enabled with, without reading the card. Each note type's settings are parsed once;
what a feature builds from them (a grader, a rule) is built once per note type too.

Pure: no ``aqt``/``anki`` import (``anki_compat`` is imported, lazily, only to read a card's note
type).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from omnia.core.components.config.note_types.overrides import NoteTypeOverrides
from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

M = TypeVar("M", bound=BaseModel)
T = TypeVar("T")


class NoteTypeSettings(Generic[M]):
    """A component's settings as they read on each note type: its section ⊕ that note type's own.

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
        self._section = dict(section)
        self._plugin_id = plugin_id
        self._base = base if base is not None else self._parsed(self._section)
        self._known = self.overridable_keys(model)
        self._overrides = NoteTypeOverrides.of_section(self._section)
        # The note types with at least one value this build reads per note type.
        self._overridden = frozenset(
            entry.note_type_id
            for entry in self._overrides.entries()
            if self._known & entry.values.keys()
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

    @property
    def base(self) -> M:
        """The settings every note type without values of its own reads."""
        return self._base

    def own(self, note_type_id: int | str | None) -> dict[str, Any]:
        """The values the note type has of its own, the ones this build reads only."""
        if note_type_id is None or str(note_type_id) not in self._overridden:
            return {}
        values = self._overrides.values_for(note_type_id)
        return {key: value for key, value in values.items() if key in self._known}

    def for_note_type(self, note_type_id: int | str | None) -> M:
        """The settings on note type ``note_type_id`` (:attr:`base` when it has none).

        An override that no longer parses (a value another build wrote) is said once in the
        log, and the note type reads :attr:`base`: a review never breaks on it.
        """
        own = self.own(note_type_id)
        if not own:
            return self._base
        key = str(note_type_id)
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

    def note_type_of(self, card: Any) -> Optional[int]:
        """``card``'s note type id, or None when no note type has values of its own.

        Only then is the card read: with nothing overridden, it never is.
        """
        if not self._overridden:
            return None
        from omnia.core.system import anki_compat

        return anki_compat.card_note_type_id(card)

    def for_card(self, card: Any) -> M:
        """The settings on ``card``'s note type."""
        return self.for_note_type(self.note_type_of(card))

    def derived(self, card: Any, build: Callable[[M], T]) -> T:
        """``build`` of the settings on ``card``'s note type, built once per note type."""
        settings = self.for_card(card)
        key = (id(settings), build)
        if key not in self._built:
            self._built[key] = build(settings)
        result: T = self._built[key]
        return result

    def every(self) -> list[M]:
        """The settings every note type reads: :attr:`base`, then each overridden one's."""
        return [
            self._base,
            *(self.for_note_type(note_type) for note_type in sorted(self._overridden)),
        ]

    def _parsed(self, section: dict[str, Any]) -> M:
        try:
            parsed: M = self._model.parse_obj(section)
        except (ValidationError, TypeError, ValueError):
            parsed = self._model()
        return parsed

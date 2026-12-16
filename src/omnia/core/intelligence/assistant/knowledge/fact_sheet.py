"""The facts sheet: what Omnia has, read from the registry, and (when shared) how it is set up.

The guides say how each feature works; they do not say which features this build has, which
are switched on here, or in what order the graders decide a grade. The model is told those as
FACTS, cited ``[F]``, always in its context.

* **Static, from the registry**: each registered plugin's id, name, category, what it does
  (English), its guide, the AI work it does, and whether it is always on or a setting rather
  than a feature. Read from the classes alone (``core`` never imports a plugin).
* **Live, only when the learner shares their collection**: which features are switched on, and the
  graders registered right now in the order they decide (``PluginManager.grader_order()``).

The sheet is trimmed to the features a question is about (``only``) when any is found, for
every model alike (ADR-058): a short context reads better than a long one, and leaves room for
the learner's collection.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from omnia.core.components.sections import SectionSetting

if TYPE_CHECKING:
    from omnia.core.reviewer.ease_pipeline import GraderSlot

#: What every sheet starts with: where Omnia's own surfaces are (not features, no registry).
_OMNIA = (
    "Omnia is an all-in-one add-on for Anki. Its window opens from Tools → Omnia: a sidebar "
    "lists every feature by category, each with its own page, switch and guide.",
    "Next to the name Omnia at the top of the sidebar are Sync (copy decks and settings "
    "from another computer) and the Assistant (this helper). The EN | VI switch at the foot "
    "of the sidebar sets Omnia's language.",
    "The AI category's settings (the gear next to AI) hold the AI settings: providers and "
    "keys, the default model per kind of AI work, usage, and Local models (local engines, "
    "omnia-infer included). A feature that uses AI chooses its own model on its own page, "
    "beside the setting that uses it (Smart Notes: under Models these fields use); the "
    "Assistant's is the Model chip under its question box.",
    "A feature that changes a card's grade does it in Anki's reviewer when an answer button "
    "is pressed; several such features run in a fixed order.",
)


@dataclass(frozen=True)
class LiveFacts:
    """How this profile is set up right now (sent only when the learner shares their setup).

    Attributes:
        enabled: Each feature's switch, by plugin id.
        graders: The graders registered now, in the order they decide.
    """

    enabled: Mapping[str, bool] = field(default_factory=dict)
    graders: Sequence[GraderSlot] = ()


class FactSheet:
    """Writes the facts sheet (see the module docstring).

    Args:
        registry: The registered plugins by id (``core.registry.get_registered()``).
    """

    def __init__(self, registry: Mapping[str, type[Any]]) -> None:
        self._registry = registry

    def ids(self) -> list[str]:
        """Every registered plugin id, sorted."""
        return sorted(self._registry)

    def names(self) -> dict[str, str]:
        """Each plugin's name by id (English): the words a question may name it by."""
        return {
            plugin_id: str(getattr(cls, "name", "") or plugin_id)
            for plugin_id, cls in self._registry.items()
        }

    def guide_of(self, plugin_id: str) -> str:
        """The guide folder ``plugin_id`` names, or ``""``."""
        cls = self._registry.get(plugin_id)
        return str(getattr(cls, "guide", "") or "") if cls is not None else ""

    def text(self, *, live: LiveFacts | None, only: Collection[str] = ()) -> str:
        """The sheet, in English (it is read by a model, never shown).

        Args:
            live: How the profile is set up, or None when the learner does not share it.
            only: Plugin ids to keep (``()``: every plugin).
        """
        lines = list(_OMNIA)
        lines.append("Features (id | name | category | what it does | guide | notes):")
        for plugin_id in self.ids():
            if only and plugin_id not in only:
                continue
            lines.append(self._plugin_line(plugin_id, self._registry[plugin_id]))
        if live is not None:
            lines.append(self.live_text(live, only))
        return "\n".join(lines)

    def live_text(self, live: LiveFacts, only: Collection[str] = ()) -> str:
        """The live part alone: the switches and the graders."""
        return "\n".join(self._live_lines(live, only))

    @staticmethod
    def _plugin_line(plugin_id: str, cls: type[Any]) -> str:
        notes = []
        kinds = sorted({str(need.kind) for need in getattr(cls, "ai_needs", ())})
        if kinds:
            notes.append(f"uses AI: {', '.join(kinds)}")
        if issubclass(cls, SectionSetting):
            notes.append(
                "a setting of its category (no switch), in the category's settings"
            )
        elif not getattr(cls, "switchable", True):
            notes.append("always on (no switch)")
        description = " ".join(str(getattr(cls, "description", "") or "").split())
        return (
            f"- {plugin_id} | {getattr(cls, 'name', '') or plugin_id} | "
            f"{getattr(cls, 'group', '')} | {description} | "
            f"{getattr(cls, 'guide', '') or '-'} | {'; '.join(notes) or '-'}"
        )

    def _live_lines(self, live: LiveFacts, only: Collection[str]) -> list[str]:
        on = [pid for pid in self.ids() if live.enabled.get(pid)]
        off = [
            pid for pid in self.ids() if pid in live.enabled and not live.enabled[pid]
        ]
        lines = [
            "This learner's setup (live):",
            f"Switched on: {', '.join(on) or 'none'}.",
            f"Switched off: {', '.join(off) or 'none'}.",
        ]
        graders = [slot for slot in live.graders if not only or slot.plugin_id in only]
        if graders:
            described = []
            for slot in graders:
                if slot.rule:
                    what = "a rule over the grade"
                elif slot.transforms:
                    measures = ", ".join(sorted(s.value for s in slot.measures))
                    what = f"measures {measures or 'the answer'}"
                else:
                    what = "only describes"
                described.append(f"{slot.plugin_id} ({what})")
            lines.append(
                "Graders running now, in the order the grade is decided (top to bottom: a "
                "grader that measured replaces the grade so far, so the last one wins; "
                "rules fold over the grade at their place): "
                + "; ".join(described)
                + "."
            )
        else:
            lines.append("No grader is running now.")
        return lines

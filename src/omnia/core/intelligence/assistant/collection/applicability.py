"""Which of Omnia's switched-on features act on a deck or a note type, and how.

"When I study my Longman Picture deck with Typing Accuracy and Overdue Guard both on, what
happens?" needs two facts the guides cannot hold: which features are on HERE, with which
settings for this deck or note type, and in what order the graders decide a grade. This asks
every switched-on feature (``FeaturePlugin.describe_target``: a per-deck row, a note type's
own entry, the templates a grader acts on) and reads the grading order from the ease pipeline
(``PluginManager.grader_order()``). The guides then explain what those facts mean.

Plugin facts come from the registry, as for the facts sheet: ``core`` never imports a plugin
(ADR-019). Always-on features are named only when they have something to say about the target
(the Sample Library: "installed from a sample"); a setting of a category (Display Interval) is
not a feature acting on a deck.

Pure, apart from the repository and the registry it is handed.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.components.sections import SectionSetting
from omnia.core.plugin import FeatureTarget

if TYPE_CHECKING:
    from omnia.core.reviewer.ease_pipeline import GraderSlot

logger = get_logger("assistant")


@dataclass(frozen=True)
class FeatureFact:
    """One switched-on feature on one deck or note type.

    Attributes:
        plugin_id: The feature.
        detail: How it acts there (``describe_target``), or ``""``: with its feature-wide
            settings, as on every other deck and note type.
    """

    plugin_id: str
    detail: str = ""


class FeatureApplicability:
    """Resolves the features acting on a target (see the module docstring).

    Args:
        repo: The config repository (switches and settings).
        registry: The registered plugins by id.
        graders: The graders registered now, in the order they decide
            (``PluginManager.grader_order``).
    """

    def __init__(
        self,
        repo: Any,
        registry: Mapping[str, type[Any]],
        graders: Callable[[], Sequence[GraderSlot]] = tuple,
    ) -> None:
        self._repo = repo
        self._registry = registry
        self._graders = graders

    def for_target(self, target: FeatureTarget) -> list[FeatureFact]:
        """Every switched-on feature, with how it acts on ``target``, sorted by id."""
        facts = []
        for plugin_id in sorted(self._registry):
            cls = self._registry[plugin_id]
            if issubclass(cls, SectionSetting):
                continue
            always = not getattr(cls, "switchable", True)
            if not always and not self._is_on(plugin_id):
                continue
            detail = self._detail(plugin_id, cls, target)
            if always and not detail:
                continue
            facts.append(FeatureFact(plugin_id, detail))
        return facts

    def grading_order(self) -> list[str]:
        """The graders that rewrite a grade now, the first to decide first."""
        try:
            slots = self._graders()
        # Boundary: an order that cannot be read is left out, the rest is still sent.
        except Exception:
            logger.exception("assistant: cannot read the grading order")
            return []
        return [slot.plugin_id for slot in slots if slot.transforms]

    def _is_on(self, plugin_id: str) -> bool:
        try:
            return bool(self._repo.is_enabled(plugin_id))
        # Boundary: a switch that cannot be read reads as off, and is not sent.
        except Exception:
            logger.exception("assistant: cannot read whether %s is on", plugin_id)
            return False

    def _detail(self, plugin_id: str, cls: type[Any], target: FeatureTarget) -> str:
        try:
            return " ".join(str(cls().describe_target(self._repo, target)).split())
        # Boundary: one feature that cannot describe itself costs its detail, not the answer.
        except Exception:
            logger.exception("assistant: %s could not describe a target", plugin_id)
            return ""

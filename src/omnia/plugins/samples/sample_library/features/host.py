"""Starting and stopping the sample features: :class:`SampleFeatureHost` (ADR-040).

The Sample Library hosts every sample feature: when it starts (whenever Anki does — it has no
switch), each feature works out where it is on and attaches through the library's seams; when
it stops, every feature detaches. A feature on for no note type is not attached at all, so it
costs nothing on any card; it is told so instead (``idle``), which is when a feature that left
something in the collection while it ran lets go of it (a stop alone never does: a profile
closing and a restart after a setting changed both stop every feature).

One feature failing to start is logged and the others still start: the features are
independent, the way plugins are under the manager.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from typing import TYPE_CHECKING

from omnia.core.components.logs import get_logger
from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.features.declarations import (
    FeatureDeclarations,
)
from omnia.plugins.samples.sample_library.features.registry import (
    registered_sample_features,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

logger = get_logger("sample_library")


class SampleFeatureHost:
    """Attaches each registered sample feature to the note types it is on."""

    def __init__(
        self,
        catalog: Callable[[], SampleCatalog],
        note_types: Callable[[], Collection[str]],
    ) -> None:
        """Hold how to read the inputs; nothing is read until :meth:`start`.

        Args:
            catalog: Builds the shipped samples' catalog.
            note_types: Reads the collection's note type names.
        """
        self._catalog = catalog
        self._note_types = note_types

    def start(self, ctx: PluginContext) -> list[str]:
        """Attach every feature that is on for at least one note type.

        Returns:
            The ids of the features attached.
        """
        declarations = FeatureDeclarations(
            self._catalog(), ctx.config, self._read_note_types()
        )
        attached = []
        for feature_id, feature_cls in registered_sample_features().items():
            # Broad on purpose, the way the manager isolates plugins: a feature's settings
            # that do not parse, or a bug in one feature, must not keep the others off.
            try:
                scope = declarations.resolver(feature_cls).scope()
                if scope.is_empty:
                    feature_cls().idle(ctx)
                    continue
                feature_cls().attach(ctx, scope)
            except Exception:
                logger.exception("sample_library: could not start %s", feature_id)
                continue
            attached.append(feature_id)
        return attached

    def _read_note_types(self) -> Collection[str]:
        """The collection's note types; none when it cannot be read (logged).

        A feature then runs only where an entry switches it on by name: what is installed
        cannot be told, and that must not stop the library from starting.
        """
        try:
            return self._note_types()
        except Exception:
            logger.exception("sample_library: could not read the note types")
            return ()

    @staticmethod
    def stop(ctx: PluginContext) -> None:
        """Detach every registered feature; harmless for one that never attached."""
        for feature_id, feature_cls in registered_sample_features().items():
            try:
                feature_cls().detach(ctx)
            except Exception:
                logger.exception("sample_library: could not stop %s", feature_id)

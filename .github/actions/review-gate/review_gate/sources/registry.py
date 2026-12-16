"""Every reviewer class by chain id (:data:`REGISTRY`, ``@register``).

A source class registers itself with ``@register`` (its ``NAME`` is the id);
:meth:`SourceRegistry.discover` imports every module of ``review_gate.sources`` once, so a new
module is found without being listed anywhere. ``REVIEW_CHAIN`` ids resolve through
:meth:`SourceRegistry.get`; an id no class registers is reported loudly by the gate.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Generic, TypeVar

if TYPE_CHECKING:
    from review_gate.sources.base import ReviewSource, SourceContext

S = TypeVar("S", bound="type[ReviewSource]")
K = TypeVar("K")


class SourceRegistry:
    """Source classes by id, in registration order."""

    PACKAGE = "review_gate.sources"

    def __init__(self) -> None:
        self._classes: dict[str, type[ReviewSource]] = {}
        self._discovered = False

    def register(self, cls: S) -> S:
        """Register ``cls`` under its ``NAME`` (a class decorator)."""
        if not cls.NAME:
            raise ValueError(f"{cls.__name__} has no NAME to register under")
        known = self._classes.get(cls.NAME)
        if known is not None and known is not cls:
            raise ValueError(
                f"two sources claim {cls.NAME!r}: {known.__name__}, {cls.__name__}"
            )
        self._classes[cls.NAME] = cls
        return cls

    def discover(self) -> SourceRegistry:
        """Import every module of the sources package (once), so each registers itself.

        The modules register with the module-level :data:`REGISTRY` (``@register``): another
        registry (a test's) holds only the classes registered on it directly.
        """
        if self._discovered:
            return self
        self._discovered = True
        package = importlib.import_module(self.PACKAGE)
        for module in pkgutil.walk_packages(package.__path__, f"{self.PACKAGE}."):
            importlib.import_module(module.name)
        return self

    def get(self, name: str) -> type[ReviewSource] | None:
        """The class registered as ``name``; ``None`` when none is."""
        return self.discover()._classes.get(name)

    def ids(self) -> list[str]:
        """Every registered id."""
        return list(self.discover()._classes)

    def relay(self) -> list[str]:
        """The ids whose left-over files go on to the next relay entry."""
        return [name for name, cls in self.discover()._classes.items() if cls.RELAY]

    def of_kind(self, base: type[K]) -> dict[str, type[K]]:
        """The registered classes that subclass ``base``, by id."""
        return {
            n: c for n, c in self.discover()._classes.items() if issubclass(c, base)
        }

    def kind(self, base: type[K]) -> Mapping[str, type[K]]:
        """A live view of :meth:`of_kind` (read on every use)."""
        return _KindView(self, base)

    def build(self, name: str, context: SourceContext) -> ReviewSource | None:
        """The source ``name`` built for one run; ``None`` when no class registers it."""
        cls = self.get(name)
        return cls.build(context) if cls is not None else None


class _KindView(Mapping[str, type[K]], Generic[K]):
    """The registry's classes of one kind, read when used."""

    def __init__(self, registry: SourceRegistry, base: type[K]) -> None:
        self._registry = registry
        self._base = base

    def __getitem__(self, name: str) -> type[K]:
        return self._registry.of_kind(self._base)[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._registry.of_kind(self._base))

    def __len__(self) -> int:
        return len(self._registry.of_kind(self._base))


REGISTRY = SourceRegistry()
register = REGISTRY.register

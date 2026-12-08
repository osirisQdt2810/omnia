"""The learner's settings, as a guide page shown in the settings window reads them.

:class:`YourValues` is what :class:`~omnia.core.language.guides.GuideDefaults` asks for a
setting a guide quotes: its default (the config model's) and the learner's value, read through
the namespaced config repository the way the settings window reads a feature's form
(``feature_settings``), never from a file.

Pure: no ``aqt``/``anki``; the repository is handed in.
"""

from __future__ import annotations

from typing import Any, Optional, Protocol

from omnia.core.components.logs import get_logger

logger = get_logger()


class TypedSettings(Protocol):
    """The slice of :class:`~omnia.core.components.config.ConfigRepository` read here."""

    def feature_settings(self, plugin_id: str) -> Any:
        """The component's typed settings, or None when it has no config model."""
        ...


class YourValues:
    """Reads a setting's default and the learner's value of it (a ``SettingValues``).

    Args:
        repo: The config repository.
    """

    def __init__(self, repo: TypedSettings) -> None:
        self._repo = repo

    def __call__(self, component: str, field: str) -> Optional[tuple[Any, Any]]:
        """``(default, current)`` of ``component``'s ``field``, or None when unreadable."""
        try:
            settings = self._repo.feature_settings(component)
        # Boundary: an unparseable section must not break the guide; its notes are left out.
        except Exception:
            logger.warning("guides: %s has an unreadable section", component)
            return None
        known = (
            getattr(type(settings), "__fields__", {}) if settings is not None else {}
        )
        if field not in known:
            return None
        return known[field].default, getattr(settings, field)

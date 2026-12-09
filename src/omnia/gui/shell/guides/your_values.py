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

    One is made for each page drawn, so a component's settings are read once per page however
    many of its settings the page quotes.

    Args:
        repo: The config repository.
    """

    def __init__(self, repo: TypedSettings) -> None:
        self._repo = repo
        #: Each component's settings as read for this page; None when it has none or they
        #: could not be read.
        self._read: dict[str, Any] = {}

    def __call__(self, component: str, field: str) -> Optional[tuple[Any, Any]]:
        """``(default, current)`` of ``component``'s ``field``, or None when unreadable."""
        if component not in self._read:
            self._read[component] = self._settings(component)
        settings = self._read[component]
        known = (
            getattr(type(settings), "__fields__", {}) if settings is not None else {}
        )
        if field not in known:
            return None
        return known[field].default, getattr(settings, field)

    def _settings(self, component: str) -> Any:
        """``component``'s typed settings, or None when it has none or they are unreadable."""
        try:
            return self._repo.feature_settings(component)
        # Boundary: an unparseable section must not break the guide; its notes are left out.
        except Exception:
            logger.warning("guides: %s has an unreadable section", component)
            return None

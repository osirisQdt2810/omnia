"""The windows the panel opens (:class:`PanelWindows`, glue).

Each is deferred by a 0 ms timer: a window opened from inside a bridge callback never composites.
"""

from __future__ import annotations

from collections.abc import Callable

from omnia.core.components import services
from omnia.core.system import anki_compat

#: The settings window's opener (ADR-019: asked by name).
_SETTINGS_WINDOW = "omnia.settings"
_QUICK_ASKS = (
    "omnia:assistant",
    "window.omniaAssistant && window.omniaAssistant.openQuickAsks();",
)
_AI_SETTINGS = ("settings:AI", "")


class PanelWindows:
    """Opens the quick asks' editor, the AI settings and a guide.

    Args:
        closed: Called once the settings window is closed (the quick asks may have changed).
    """

    def __init__(self, closed: Callable[[], None]) -> None:
        self._closed = closed

    def settings(self, ai: bool) -> None:
        """The quick asks in the Assistant's pane, or (``ai``) the AI settings."""
        opener = services.lookup(_SETTINGS_WINDOW)
        if not callable(opener):
            return

        def show() -> None:
            opener(*(_AI_SETTINGS if ai else _QUICK_ASKS))
            self._closed()

        anki_compat.single_shot(0, show)

    @staticmethod
    def guide(path: str, section: int) -> None:
        """The guide page ``path`` on its section ``section``, in a guide window."""
        from omnia.core.language import i18n
        from omnia.core.language.guides import GuideCatalog, GuideSections
        from omnia.gui.shell.guides.dialog import GuideDialog

        def show() -> None:
            catalog = GuideCatalog(GuideCatalog.default_root())
            document = catalog.document(path)
            if document is None:
                return
            title, _sections = GuideSections.split(document.text_in(i18n.language()))
            dialog = GuideDialog(
                catalog,
                document,
                title=title or path,
                parent=anki_compat.main_window(),
            )
            dialog.show_place(section, -1)
            dialog.show()

        anki_compat.single_shot(0, show)

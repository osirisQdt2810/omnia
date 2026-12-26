"""Auto Flip's reviewer controls: the Ctrl+J toggle, the two-stage Enter, the deck gear menu."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import ShortcutLabel
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.auto_flip.reviewer.timer import FlipTimer

DECK_MENU_HOOK = "deck_browser_will_show_options_menu"
TOOLS_ACTION_LABEL = "Omnia · Auto-Flip (Ctrl+J)"
TOOLS_ACTION_SHORTCUT = "Ctrl+J"


class FlipControls:
    """Installs and removes the three ways the learner steers Auto Flip.

    Args:
        timer: The pending step the Enter key cancels.
        is_active: Whether the Ctrl+J toggle is on.
        announce: Tells the graders' status display that Auto Flip's status changed.
        context: The plugin's live context (None once disabled), for the deck dialog.
        passes: Whether Enter is not Auto Flip's now: a card asked in steps takes it as the
            answer to the step, and the countdown goes on meanwhile.
    """

    def __init__(
        self,
        timer: FlipTimer,
        *,
        is_active: Callable[[], bool],
        announce: Callable[[], None],
        context: Callable[[], Optional[Any]],
        passes: Callable[[], bool] = lambda: False,
    ) -> None:
        self._timer = timer
        self._is_active = is_active
        self._announce = announce
        self._context = context
        self._passes = passes
        self._tools_action: Optional[Any] = None

    def install(self, on_toggle: Callable[[bool], None], *, active: bool) -> None:
        """Add the Ctrl+J Tools action (checked as ``active``) and wrap Anki's Enter key."""
        self._tools_action = anki_compat.add_tools_menu_action(
            ShortcutLabel().in_text(TOOLS_ACTION_LABEL),
            on_toggle,
            checkable=True,
            checked=active,
            shortcut=TOOLS_ACTION_SHORTCUT,
        )
        anki_compat.wrap_reviewer_enter_key(self.on_enter_key)

    def show_active(self, active: bool) -> None:
        """Tick or untick the Tools action: the toggle was changed elsewhere."""
        if self._tools_action is not None:
            self._tools_action.setChecked(active)

    def remove(self) -> None:
        """Restore Anki's Enter key and remove the Tools action."""
        anki_compat.restore_reviewer_enter_key()
        anki_compat.remove_tools_menu_action(self._tools_action)
        self._tools_action = None

    def on_enter_key(self, _reviewer: Any, original: Callable[[], None]) -> None:
        """First Enter while a step is pending cancels it; the second does Anki's action."""
        if not self._is_active() or not self._timer.armed or self._passes():
            original()  # nothing pending (or suspended): exactly Anki's Enter
            return
        if not self._timer.enter_cancelled:
            self._timer.cancel_by_enter()
            self._announce()
            return
        original()

    def on_deck_menu(self, menu: Any, deck_id: int) -> None:
        """Add the per-deck "Omnia: Auto-Flip…" action to a deck's options menu.

        The dialog module is imported here: it subclasses ``QDialog`` (needs ``aqt.qt``), so a
        module-level import would break the headless import of this feature.
        """
        from omnia.gui.reviewing.auto_flip.deck_options import add_deck_menu_action

        ctx = self._context()
        if ctx is not None:
            add_deck_menu_action(menu, deck_id, ctx)

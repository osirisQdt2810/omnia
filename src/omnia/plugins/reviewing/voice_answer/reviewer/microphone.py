"""The microphone Voice Answer listens with on this computer (:class:`MicrophoneChoice`).

Read at each recording and listen, so switching it from the "sends no sound" notice applies to
the next take; that notice (a microphone sending only digital silence) and the level check under
the Microphone row are its two windows, kept here so Qt does not collect them while open.
"""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.speech.audio.devices import Microphones
from omnia.core.language import i18n
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

#: The guide's section on picking the microphone, where "sends no sound" is explained.
_MICROPHONE_ANCHOR = "pick-the-microphone-and-the-noise-handling"


class MicrophoneChoice:
    """This computer's microphone, the notice when it sends no sound, and its level check.

    Args:
        bridge: The reviewer operations (timers, a tooltip).
        plugin_id: Whose settings section the microphone is stored in.
        guide: The plugin's guide, whose microphone section the notice links.
        name: The microphone it listens with (``""``: the system default).
        config: Where a switch of microphone is stored (None: nowhere).
    """

    def __init__(
        self,
        bridge: ReviewerBridge,
        plugin_id: str,
        guide: str,
        name: str = "",
        config: Any = None,
    ) -> None:
        self._bridge = bridge
        self._plugin_id = plugin_id
        self._guide = guide
        #: The microphone's name (``""``: the system default).
        self.name = name
        self._config = config
        self._notice: Any = None
        self._level_check: Any = None

    def silent(self, device: str) -> None:
        """The microphone sent only digital silence: say so, offering another one and the
        guide. Deferred by a 0 ms timer: a window opened from inside a bridge callback never
        composites."""
        from omnia.gui.reviewing.voice_answer.silent_notice import (
            SilentMicrophoneNotice,
        )

        if self._notice is None:
            self._notice = SilentMicrophoneNotice(anki_compat.main_window())
        notice = self._notice
        self._bridge.single_shot(
            0,
            lambda: notice.show(
                device,
                Microphones.instead_of(device or Microphones.default_name()),
                use=self.use,
                guide=self.open_guide,
            ),
        )

    def use(self, name: str) -> None:
        """Make ``name`` this computer's Voice Answer microphone, from the next take on."""
        if self._config is not None:
            self._config.update_section(self._plugin_id, {"microphone": name})
        self.name = name
        self._bridge.tooltip(
            i18n.t(
                "Voice Answer now listens with {microphone}.",
                "Voice Answer giờ nghe bằng {microphone}.",
                microphone=name,
            ),
            4000,
        )

    def open_guide(self) -> None:
        """The guide's section on the microphone, in a guide window."""
        from omnia.gui.shell.guides.dialog import open_guide_link

        open_guide_link(
            f"{self._guide}/README.md",
            f"README.md#{_MICROPHONE_ANCHOR}",
            anki_compat.main_window(),
        )

    def check_level(self, value: Any, parent: Any = None) -> None:
        """The button under Microphone: its level check, on the microphone on screen."""
        from omnia.gui.reviewing.voice_answer.level_check import LevelCheckDialog

        self._level_check = LevelCheckDialog(str(value or ""), parent)
        self._level_check.open()

"""The connection service the clippers reach Anki through: its state and its port.

The service is Word Lookup's loopback server: the clippers look words up, ask for notes to be
made again and check phrases through it. There is ONE, on one port, for every clipper, so its
port is set here on its own rather than in a clipper's lookup settings. The running service is
reached through the ``PortControl`` Word Lookup publishes (``core/components/services``), never
by importing the facility: it moves to a port typed here at once, and the port is written only
once it is known to be free, as the Lookup dialog did before it.

Pure: nothing here imports ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.language.i18n import t
from omnia.plugins.general.word_lookup.config import WordLookupSettings
from omnia.plugins.general.word_lookup.server import PORT_CAPABILITY, PortControl

#: Word Lookup's config section (its component id).
_SECTION = "word_lookup"
#: The ports the service may take: the settings model's own bounds.
_LOWEST, _HIGHEST = 1024, 65535

#: What the service is doing, as the page shows it.
RUNNING = "running"
#: Word Lookup runs, but another program holds its port.
TAKEN = "taken"
#: Word Lookup publishes no service at all.
STOPPED = "stopped"


def published_control() -> Optional[PortControl]:
    """The running service's port, as Word Lookup publishes it (None when it does not)."""
    control = services.lookup(PORT_CAPABILITY)
    return control if isinstance(control, PortControl) else None


class ConnectionService:
    """Says whether the service runs and on which port, and moves it to another port.

    Args:
        repo: The config repository: the port is stored in Word Lookup's section.
        control: Finds the running service's ``PortControl`` (None when it does not run);
            Word Lookup's published one by default.
    """

    def __init__(
        self,
        repo: Any,
        control: Callable[[], Optional[PortControl]] = published_control,
    ) -> None:
        self._repo = repo
        self._control = control

    def state(self) -> dict[str, Any]:
        """``{"port", "state"}``: where it serves (``RUNNING``), a port another program holds
        (``TAKEN``), or no service at all (``STOPPED``, on the stored port)."""
        control = self._control()
        if control is None:
            return {"port": self._stored_port(), "state": STOPPED}
        return {"port": control.port, "state": RUNNING if control.serving else TAKEN}

    def apply(self, raw: Any) -> dict[str, Any]:
        """Serve on the port typed, then store it; a taken one is said and not stored.

        The running service moves at once, so the new port works without restarting Anki.
        Without a running service the port is only stored, for the next start.

        Returns:
            ``{"saved", "service"}`` — the service as it stands now — and ``"error"`` when
            nothing was stored.
        """
        port = self._port_of(raw)
        if port is None:
            return {
                "saved": False,
                "error": t(
                    "Type a port from {low} to {high}.",
                    "Hãy nhập một cổng từ {low} đến {high}.",
                    low=_LOWEST,
                    high=_HIGHEST,
                ),
                "service": self.state(),
            }
        control = self._control()
        moving = control is not None and not (control.serving and control.port == port)
        if moving and control is not None and not control.serve_on(port):
            return {
                "saved": False,
                "error": t(
                    "Port {port} is in use by another program: pick another.",
                    "Cổng {port} đang bị một chương trình khác dùng: hãy chọn cổng khác.",
                    port=port,
                ),
                "service": self.state(),
            }
        self._repo.update_section(_SECTION, {"port": port})
        return {"saved": True, "service": self.state()}

    @staticmethod
    def _port_of(raw: Any) -> Optional[int]:
        """``raw`` as a port the service may take, or None (the page is the untrusted side)."""
        try:
            port = int(str(raw).strip())
        except ValueError:
            return None
        return port if _LOWEST <= port <= _HIGHEST else None

    def _stored_port(self) -> int:
        settings = self._repo.feature_settings(_SECTION)
        if not isinstance(settings, WordLookupSettings):
            settings = WordLookupSettings()
        return int(settings.port)

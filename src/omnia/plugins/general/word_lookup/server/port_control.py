"""The lookup service's port, as its settings dialog changes it (:class:`PortControl`).

The port is bound once, when Word Lookup starts. Changing it used to mean restarting Anki —
the help said "or switch Word Lookup off and on", which a facility with no switch cannot do —
and a port another program held was a traceback in the log and nothing on screen. Word Lookup
publishes this through ``core/components/services`` while it runs (:data:`CAPABILITY`), so the Lookup
dialog, which is another window's, can move the service to the port typed and say at once
whether it is free; nothing imports the plugin to do it.
"""

from __future__ import annotations

from collections.abc import Callable

#: The name it is published under (``core.components.services.lookup``).
CAPABILITY = "word_lookup.port"


class PortControl:
    """What the dialog may ask of the running service: its port, whether it serves, a move.

    Args:
        port: The port the service is on (or was asked to bind) now.
        serving: Whether it is bound and answering.
        serve_on: Moves it to a port, keeping the old one when the new one is taken; returns
            whether it serves there.
    """

    def __init__(
        self,
        port: Callable[[], int],
        serving: Callable[[], bool],
        serve_on: Callable[[int], bool],
    ) -> None:
        self._port = port
        self._serving = serving
        self._serve_on = serve_on

    @property
    def port(self) -> int:
        """The port the service is on, or was asked to bind."""
        return self._port()

    @property
    def serving(self) -> bool:
        """Whether it is bound and answering."""
        return self._serving()

    def serve_on(self, port: int) -> bool:
        """Serve on ``port``; False (the old port kept) when it cannot be bound."""
        return self._serve_on(port)

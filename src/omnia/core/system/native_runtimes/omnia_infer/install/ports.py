"""Loopback ports for omnia-infer's gateway: whether one is free or answering, and picking one.

The gateway listens on a port fixed per machine (``machine.toml [omnia_infer].port``), so the
address the learner copied into another tool keeps working across restarts. It is picked once,
at install — :data:`PREFERRED` when nothing holds it, else any free port — and picked again
only when something else has taken it since.

The check binds the way the gateway will bind (uvicorn): with ``SO_REUSEADDR`` off Windows,
where that option would let it bind over a live listener and the check would always pass.
"""

from __future__ import annotations

import os
import socket

#: The port a new install tries first: a fixed number makes the address the same on every
#: machine the learner installs it on, which is easier to recognise. Not 8765-8767, where
#: Omnia's own sync and the speech runtimes sit by default.
PREFERRED = 8771

_HOST = "127.0.0.1"


class LoopbackPorts:
    """Free-port checks on ``127.0.0.1``."""

    def is_free(self, port: int) -> bool:
        """Whether ``port`` can be bound now (a race with the next bind is unavoidable)."""
        if not 1 <= port <= 65535:
            return False
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if os.name != "nt":
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((_HOST, port))
            except OSError:
                return False
        return True

    def listening(self, port: int) -> bool:
        """Whether something accepts a connection on ``port`` (a server is up there)."""
        if not 1 <= port <= 65535:
            return False
        try:
            with socket.create_connection((_HOST, port), timeout=1.0):
                return True
        except OSError:
            return False

    def pick(self, preferred: int = PREFERRED) -> int:
        """``preferred`` when it is free, else whatever free port the OS hands out."""
        if self.is_free(preferred):
            return preferred
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((_HOST, 0))
            return int(sock.getsockname()[1])

"""omnia-infer's per-machine settings: ``machine.toml [omnia_infer]`` (port, desired).

They describe the runtime installed on THIS computer, so they live beside the credentials in
``machine.toml`` and never in the synced collection (the repository routes the section there):
a port chosen on the Mac means nothing on the Windows PC, and stopping the server on one must
not stop it on the other.

``desired`` is the lifecycle rule of ADR-049 written down. ``"running"`` — the learner installed
or restarted it — means a request, or a profile opening, may start it when no process is up.
``"stopped"`` — only the learner's Stop writes it — means nothing starts it until they press
Restart. ``""`` means the install never finished (or the runtime was uninstalled): the row
offers Install. Quitting Anki writes nothing, so the server comes back with Anki.

The key is NOT here: it lives only in the secrets store (:class:`~.runtime_key.RuntimeKey`).
``registered_endpoint`` records, once, what became of the endpoint an older build registered
(ADR-068): ``"removed"`` or ``"kept"``.

Renamed from ``[omnia_llm]`` in 0.4 (ADR-010): while ``[omnia_infer]`` is absent the old section
is read in its place, and the first write copies it across before changing anything, so the
port and the learner's running/stopped choice survive the rename. The old section is never
written or deleted: an older build reading it sees what it saw before. ``mode`` and ``model``
are still read (an install from before 0.4 kept them here) but no longer written: the server's
own ``[managed]`` table is where its mode and models live now.

Pure, apart from the repository it is handed: raw reads (a hand-edited value never stops the
row from opening), merged writes (a key a newer build added survives, ADR-010/ADR-027).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.logging import get_logger
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

#: The section's name, which is also the runtime's (persisted, ADR-010).
SECTION = NAME
#: Where omnia-llm 0.3 kept the same settings: read while ``SECTION`` is absent, never written.
LEGACY_SECTION = LEGACY_NAME

RUNNING = "running"
STOPPED = "stopped"
#: The key recording what became of an older build's registered endpoint (persisted, ADR-010).
REGISTERED_ENDPOINT = "registered_endpoint"
_DESIRED = ("", RUNNING, STOPPED)
_MODES = ("cpu", "gpu")


@dataclass(frozen=True)
class OmniaInferChoice:
    """What ``machine.toml [omnia_infer]`` holds, each value already checked."""

    port: int = 0
    mode: str = "cpu"
    model: str = ""
    desired: str = ""


class OmniaInferSettings:
    """Reads and writes ``[omnia_infer]`` through the config repository."""

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    def read(self) -> OmniaInferChoice:
        """The stored choice; an unreadable or out-of-range value reads as its default."""
        raw = self._section()
        desired = str(raw.get("desired", "") or "")
        mode = str(raw.get("mode", "") or "")
        return OmniaInferChoice(
            port=_port(raw.get("port")),
            mode=mode if mode in _MODES else "cpu",
            model=str(raw.get("model", "") or ""),
            desired=desired if desired in _DESIRED else "",
        )

    def set_desired(self, desired: str) -> None:
        """Remember whether the learner wants the server running (``""`` once uninstalled)."""
        if desired not in _DESIRED:
            raise ValueError(f"desired must be one of {_DESIRED}, not {desired!r}")
        self._write({"desired": desired})

    def remember(self, *, port: int | None = None) -> None:
        """Store the gateway's port (one merged write); the other values are kept."""
        if port is not None:
            self._write({"port": _port(port)})

    def registered_endpoint(self) -> str:
        """What became of the endpoint an older build registered (``""``: not decided yet)."""
        return str(self._section().get(REGISTERED_ENDPOINT, "") or "")

    def remember_registered_endpoint(self, outcome: str) -> None:
        """Record ``outcome`` (``"removed"`` / ``"kept"``) so it is decided only once."""
        self._write({REGISTERED_ENDPOINT: outcome})

    def _write(self, values: dict[str, Any]) -> None:
        """Merge ``values`` into ``[omnia_infer]``, created from ``[omnia_llm]`` the first time."""
        if not self._raw(SECTION):
            legacy = self._raw(LEGACY_SECTION)
            values = {**legacy, **values}
        self._repo.update_section(SECTION, values)

    def _section(self) -> dict[str, Any]:
        """``[omnia_infer]``, or ``[omnia_llm]`` while the new section does not exist yet."""
        return self._raw(SECTION) or self._raw(LEGACY_SECTION)

    def _raw(self, section: str) -> dict[str, Any]:
        try:
            return self._repo.raw_section(section)
        # Boundary: a config that cannot be read must not stop the row from opening; it reads
        # as "not set up", a state the row handles anyway.
        except Exception:
            _logger.exception("omnia_infer: could not read [%s]", section)
            return {}


def _port(value: Any) -> int:
    """A usable port, or 0 (none chosen yet) — a hand-edited ``port = "x"`` must not break it."""
    if isinstance(value, bool):
        return 0
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return number if 1 <= number <= 65535 else 0

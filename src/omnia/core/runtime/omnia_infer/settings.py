"""omnia-infer's per-machine settings: ``machine.toml [omnia_infer]`` (port, mode, model, desired).

They describe the runtime installed on THIS computer, so they live beside the credentials in
``machine.toml`` and never in the synced collection (the repository routes the section there):
a port chosen on the Mac means nothing on the Windows PC, and stopping the server on one must
not stop it on the other.

``desired`` is the lifecycle rule of ADR-049 written down. ``"running"`` — the learner installed
or restarted it — means a request, or a profile opening, may start it when no process is up.
``"stopped"`` — only the learner's Stop writes it — means nothing starts it until they press
Restart. ``""`` means the install never finished (or the runtime was uninstalled): the row
offers Install. Quitting Anki writes nothing, so the server comes back with Anki.

The token is NOT here: it lives only in the secrets store, as the registered endpoint's key.

Pure, apart from the repository it is handed: raw reads (a hand-edited value never stops the
row from opening), merged writes (a key a newer build added survives, ADR-010/ADR-027).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.logging import get_logger
from omnia.core.runtime.omnia_infer.spec import NAME

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

#: The section's name, which is also the runtime's (persisted, ADR-010).
SECTION = NAME

RUNNING = "running"
STOPPED = "stopped"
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
        self._repo.update_section(SECTION, {"desired": desired})

    def remember(
        self,
        *,
        port: int | None = None,
        mode: str | None = None,
        model: str | None = None,
    ) -> None:
        """Store the given values (one merged write); the others are kept."""
        values: dict[str, Any] = {}
        if port is not None:
            values["port"] = _port(port)
        if mode is not None:
            if mode not in _MODES:
                raise ValueError(f"mode must be cpu or gpu, not {mode!r}")
            values["mode"] = mode
        if model is not None:
            values["model"] = model
        if values:
            self._repo.update_section(SECTION, values)

    def _section(self) -> dict[str, Any]:
        try:
            return self._repo.raw_section(SECTION)
        # Boundary: a config that cannot be read must not stop the row from opening; it reads
        # as "not set up", a state the row handles anyway.
        except Exception:
            _logger.exception("omnia_infer: could not read [%s]", SECTION)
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

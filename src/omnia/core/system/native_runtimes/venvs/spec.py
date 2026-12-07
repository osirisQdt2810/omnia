"""What a native runtime is (:class:`NativeRuntimeSpec`), and the registry the GUI lists them from."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class NativeRuntimeSpec:
    """Declarative description of one native-runtime provider's sidecar venv.

    Pure data — what to install, how to launch, where it listens, and how to present it in
    the GUI. The manager turns this into a venv + a process. ``server_argv`` / ``cli_argv``
    are *templates* whose placeholder tokens are substituted at launch (see the field docs
    and the manager methods).

    Attributes:
        name: Provider id; also the venv directory name (e.g. ``"viettts"``).
        section: GUI grouping key (e.g. ``"tts"`` / ``"llm"``) — which area's Advanced panel
            lists this runtime.
        label: Human-readable name shown in the GUI (e.g. ``"Piper (offline neural, local)"``).
        pip_packages: Packages to ``pip install`` into the venv.
        mode: ``"server"`` (a persistent localhost server) or ``"cli"`` (one-shot command).
        size_hint: Human-readable download size the user is about to fetch (e.g. ``"~50 MB"``,
            ``"~2 GB"``), shown next to the enable toggle.
        server_argv: argv template for ``mode="server"``. Supports the placeholder tokens
            ``{python}`` (the venv python), ``{bin}`` (the venv scripts dir), ``{home}`` (the
            runtime's data folder inside the venv), ``{host}`` and ``{port}``, plus whatever
            the caller passes to ``ensure_running(extra=...)`` (e.g. ``{mode}``), substituted
            per-launch.
        cli_argv: argv template for ``mode="cli"``. Supports ``{python}``, ``{bin}`` and
            ``{home}``; caller-supplied ``extra_argv`` is appended after it (see
            ``run_in_venv`` / ``run_capture_in_venv``).
        host: Bind/connect host for ``mode="server"``.
        port: Fixed port, or ``0`` to let the manager/caller pick a free one.
        min_python: Minimum host-Python ``(major, minor)`` the runtime's packages require.
            The manager only bootstraps the venv from an interpreter ``>=`` this. Defaults to
            ``(3, 9)`` (Anki's minimum); a provider whose package needs newer (e.g. viet-tts
            requires ``>=3.10``) sets it explicitly.
        max_python: EXCLUSIVE upper bound on the host-Python ``(major, minor)``, or None for
            no ceiling. For a runtime whose package caps the interpreter (kokoro declares
            ``<3.13``): without it the bootstrap would pick the best-ranked 3.13 and pip would
            reject the package with no hint that a 3.12 sitting next to it would have worked.
        log_name: File name of the server's log under ``<venv>/logs`` (e.g. ``"gateway.log"``),
            or ``""`` to discard its output as before. See :class:`RuntimeLog`.
    """

    name: str
    pip_packages: tuple[str, ...]
    mode: str
    section: str = ""
    label: str = ""
    size_hint: str = ""
    server_argv: tuple[str, ...] = ()
    cli_argv: tuple[str, ...] = ()
    host: str = "127.0.0.1"
    port: int = 0
    min_python: tuple[int, int] = (3, 9)
    max_python: Optional[tuple[int, int]] = None
    log_name: str = ""

    def __post_init__(self) -> None:
        if (
            not isinstance(self.min_python, tuple)
            or len(self.min_python) != 2
            or not all(isinstance(part, int) for part in self.min_python)
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: min_python must be a (major, minor) "
                f"int tuple, got {self.min_python!r}"
            )
        if self.max_python is not None and (
            not isinstance(self.max_python, tuple)
            or len(self.max_python) != 2
            or not all(isinstance(part, int) for part in self.max_python)
            or self.max_python <= self.min_python
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: max_python must be a (major, minor) "
                f"int tuple above min_python, got {self.max_python!r}"
            )
        if self.mode not in ("server", "cli"):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode must be 'server' or 'cli', "
                f"got {self.mode!r}"
            )
        if not self.section:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: section must be non-empty"
            )
        if not self.label:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: label must be non-empty"
            )
        if self.mode == "server" and not self.server_argv:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode='server' requires server_argv"
            )
        if self.mode == "cli" and not self.cli_argv:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode='cli' requires cli_argv"
            )
        if self.log_name and (
            Path(self.log_name).name != self.log_name or self.log_name in (".", "..")
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: log_name must be a bare file name, "
                f"got {self.log_name!r}"
            )


# Process-wide registry of declared native runtimes, keyed by ``spec.name``. Providers
# register their spec at import time (see viettts.py / piper.py); the GUI enumerates the
# registry to render the Advanced "native runtimes" panel per section.
NATIVE_RUNTIMES: dict[str, NativeRuntimeSpec] = {}


def register_native_runtime(spec: NativeRuntimeSpec) -> NativeRuntimeSpec:
    """Register ``spec`` under ``spec.name`` and return it (so it can be assigned inline).

    Re-registering the identical spec is a no-op (import-order safe). Registering a different
    spec under a name already taken is a programming error and raises.

    Raises:
        ValueError: If ``spec.name`` is already registered with a *different* spec.
    """
    existing = NATIVE_RUNTIMES.get(spec.name)
    if existing is not None and existing != spec:
        raise ValueError(
            f"native runtime {spec.name!r} already registered with a different spec"
        )
    NATIVE_RUNTIMES[spec.name] = spec
    return spec


def native_runtime(name: str) -> NativeRuntimeSpec | None:
    """Return the registered spec for ``name``, or None if unknown."""
    return NATIVE_RUNTIMES.get(name)


def available_native_runtimes() -> list[NativeRuntimeSpec]:
    """Return every registered spec, sorted by name (stable order for the GUI)."""
    return sorted(NATIVE_RUNTIMES.values(), key=lambda spec: spec.name)


def native_runtimes_by_section() -> dict[str, list[NativeRuntimeSpec]]:
    """Return registered specs grouped by ``section`` (each list sorted by name).

    The mapping is sorted by section, then by name within a section, so the GUI renders a
    deterministic layout.
    """
    grouped: dict[str, list[NativeRuntimeSpec]] = {}
    for spec in available_native_runtimes():
        grouped.setdefault(spec.section, []).append(spec)
    return {section: grouped[section] for section in sorted(grouped)}

"""Sidecar-venv manager for native-runtime providers (ADR-005).

Some providers need a **native** runtime that cannot be vendored or installed into Anki's
frozen interpreter: omnia-infer needs its own Python and heavy native deps (``torch``,
``llama-cpp-python``…). Per ADR-005 these run as out-of-process sidecars inside an
add-on-managed, per-provider virtualenv under ``user_files/native_envs/<provider>/``. The
venv's own interpreter owns the native ABI, so the wheels match by construction and a bad
install / crash stays isolated from Anki.

This package is the :class:`VenvManager` seam plus its data + injection points. It
is **pure-Python and headless-importable**: it imports no ``aqt``/``anki`` at module top
(``addon_user_files_dir`` is lazy-imported only inside :func:`default_manager`) and all
subprocess/socket work lives behind the injectable :class:`ProcessRunner`, so the manager
is fully unit-testable with a fake runner — no real venv, pip, or network in tests.

A venv is built from a host interpreter when one fits the runtime's bounds; when none does, the
manager given a :class:`~omnia.core.system.native_runtimes.venvs.standalone_python.StandalonePython` (the default one
is) downloads a pinned standalone CPython on the install click and builds from that (ADR-051).

omnia-infer (ADR-049, ADR-061) runs through this manager. Installing is an **explicit,
opt-in** user toggle; the request/call paths never auto-install — they raise a clear,
bilingual :class:`ProviderError` when the runtime is absent. Which runtimes exist is the
registry's to say (:mod:`omnia.core.system.native_runtimes.registry`); this package is only the
machinery each of them is installed and run with.

- ``spec``: :class:`VenvSpec`, what a runtime's venv holds and how it is run.
- ``process``: :class:`ProcessRunner`, the process/socket seam, :class:`SubprocessRunner`, and
  :func:`child_env`, the environment a child running another Python gets.
- ``interpreter``: :class:`BootstrapInterpreter`, the interpreter a venv is built from.
- ``standalone_python``: the pinned standalone CPython used when no host one fits (ADR-051).
- ``servers``: :class:`RuntimeServers`, the sidecar servers a manager started.
- ``manager``: :class:`VenvManager` and the process-wide :func:`default_manager`.
- ``files``: :class:`InstallMarker`, what a venv was installed with (an update is due when it
  is not the runtime's pins), and :class:`RuntimeLog`, its server's log.

Callers import from this package. A test that patches something the package uses internally
patches the defining submodule.
"""

from omnia.core.system.native_runtimes.venvs.interpreter import BootstrapInterpreter
from omnia.core.system.native_runtimes.venvs.manager import (
    VenvManager,
    default_manager,
)
from omnia.core.system.native_runtimes.venvs.process import (
    ProcessRunner,
    SubprocessRunner,
    child_env,
)
from omnia.core.system.native_runtimes.venvs.servers import RuntimeServers
from omnia.core.system.native_runtimes.venvs.spec import VenvSpec
from omnia.core.system.native_runtimes.venvs.standalone_python import StandalonePython

__all__ = [
    "BootstrapInterpreter",
    "ProcessRunner",
    "RuntimeServers",
    "StandalonePython",
    "SubprocessRunner",
    "VenvManager",
    "VenvSpec",
    "child_env",
    "default_manager",
]

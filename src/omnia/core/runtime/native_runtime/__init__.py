"""Sidecar-venv manager for native-runtime providers (ADR-005).

Some providers need a **native** runtime that cannot be vendored or installed into Anki's
frozen interpreter: ``piper`` needs ``onnxruntime`` (compiled C++), ``viet-tts`` needs
PyTorch. Per ADR-005 these run as out-of-process sidecars inside an add-on-managed,
per-provider virtualenv under ``user_files/native_envs/<provider>/``. The venv's own
interpreter owns the native ABI, so the wheels match by construction and a bad install /
crash stays isolated from Anki.

This package is the :class:`NativeRuntimeManager` seam plus its data + injection points. It
is **pure-Python and headless-importable**: it imports no ``aqt``/``anki`` at module top
(``addon_user_files_dir`` is lazy-imported only inside :func:`default_manager`) and all
subprocess/socket work lives behind the injectable :class:`ProcessRunner`, so the manager
is fully unit-testable with a fake runner — no real venv, pip, or network in tests.

A venv is built from a host interpreter when one fits the runtime's bounds; when none does, the
manager given a :class:`~omnia.core.runtime.standalone_python.StandalonePython` (the default one
is) downloads a pinned standalone CPython on the install click and builds from that (ADR-051).

viet-tts (server mode) and piper (cli mode) run through this manager. Installing is an
**explicit, opt-in** user toggle (the GUI in Phase C); the synthesis/run paths never
auto-install — they raise a clear "enable it in Advanced" :class:`ProviderError` when the
runtime is absent. A registry (:data:`NATIVE_RUNTIMES`) lets the GUI enumerate runtimes
grouped by section.

- ``spec``: :class:`NativeRuntimeSpec` and the registry (:data:`NATIVE_RUNTIMES`).
- ``process``: :class:`ProcessRunner`, the process/socket seam, and :class:`SubprocessRunner`.
- ``interpreter``: :class:`BootstrapInterpreter`, the interpreter a venv is built from.
- ``standalone_python``: the pinned standalone CPython used when no host one fits (ADR-051).
- ``servers``: :class:`RuntimeServers`, the sidecar servers a manager started.
- ``manager``: :class:`NativeRuntimeManager` and the process-wide :func:`default_manager`.
- ``install_marker``: :class:`InstallMarker`, what a venv was installed with (an update is due
  when it is not the runtime's pins).

Callers import from this package. A test that patches something the package uses internally
patches the defining submodule.
"""

from omnia.core.runtime.native_runtime.interpreter import BootstrapInterpreter
from omnia.core.runtime.native_runtime.manager import (
    NativeRuntimeManager,
    default_manager,
)
from omnia.core.runtime.native_runtime.process import ProcessRunner, SubprocessRunner
from omnia.core.runtime.native_runtime.servers import RuntimeServers
from omnia.core.runtime.native_runtime.spec import (
    NATIVE_RUNTIMES,
    NativeRuntimeSpec,
    available_native_runtimes,
    native_runtime,
    native_runtimes_by_section,
    register_native_runtime,
)
from omnia.core.runtime.native_runtime.standalone_python import StandalonePython

__all__ = [
    "NATIVE_RUNTIMES",
    "BootstrapInterpreter",
    "NativeRuntimeManager",
    "NativeRuntimeSpec",
    "ProcessRunner",
    "RuntimeServers",
    "StandalonePython",
    "SubprocessRunner",
    "available_native_runtimes",
    "default_manager",
    "native_runtime",
    "native_runtimes_by_section",
    "register_native_runtime",
]

"""Software Omnia installs and runs outside Anki's interpreter (ADR-005, ADR-049, ADR-079).

Anki ships a frozen Python whose site-packages the add-on must not touch, and vendored deps
must be pure-Python and cross-platform. Anything needing a COMPILED dependency — a codec on
PyAV, a model server — therefore runs out of process, in a virtualenv this add-on creates and
owns.

- ``contract``: :class:`NativeRuntime`, what every runtime is: one class per runtime, its identity
  read from its venv spec;
- ``registry``: :func:`register_native_runtime`, :func:`native_runtime` (the process's one
  instance) and :func:`native_runtimes_by_section`, what the Native-runtimes page lists;
- ``managed``: :class:`VenvRuntime`, a runtime that is a managed venv and nothing more;
- ``wakers``: who starts a runtime's server when a request needs it;
- ``folder_remover``: deleting a venv, and saying what could not be deleted;
- ``venvs``: the venv machinery every runtime is built on (:class:`VenvManager`);
- ``audio_codec`` and ``omnia_infer``: the two runtimes Omnia ships.

Each runtime registers its class when its module is imported. The registry imports the two
shipped ones itself the first time it is asked (:data:`~.registry.SHIPPED`), rather than this
package at import: their modules reach the provider and config packages, which import
``wakers`` from here, so an eager import would close that circle.
"""

from omnia.core.system.native_runtimes.contract import NativeRuntime
from omnia.core.system.native_runtimes.registry import (
    NATIVE_RUNTIMES,
    available_native_runtimes,
    native_runtime,
    native_runtimes_by_section,
    register_native_runtime,
)

__all__ = [
    "NATIVE_RUNTIMES",
    "NativeRuntime",
    "available_native_runtimes",
    "native_runtime",
    "native_runtimes_by_section",
    "register_native_runtime",
]

"""The omnia-llm runtime's declaration: its pinned release, how it serves, and its token name.

omnia-llm is the maintainer's own OpenAI-compatible gateway (``3rdparty/omnia-llm``), installed
as an ADR-005 venv runtime and run in its managed mode (ADR-049): everything it fetches — the
llama.cpp build, the model, its token store and logs — lives under ``{home}``, inside the venv,
so uninstalling frees it all (ADR-029).

The release is pinned by URL AND digest: pip refuses an archive whose SHA-256 differs from the
``#sha256=`` fragment, so a re-tagged or tampered release cannot be installed under this name.
GitHub's source archives are byte-stable in practice but not by promise; a hash mismatch means
re-downloading and re-pinning, never dropping the digest. The ``3rdparty/omnia-llm`` submodule
points at the same tag, for reading the contract this code is written against.
"""

from __future__ import annotations

from omnia.core.i18n import Text
from omnia.core.runtime.native_runtime import (
    NativeRuntimeSpec,
    register_native_runtime,
)

#: The omnia-llm release this build drives. Its CLI contract (``init``, ``engines fetch``,
#: ``models fetch``, ``token adopt --stdin``, ``serve --mode --exit-with-stdin``) is 0.3.0's;
#: 0.3.1 keeps it, and on Windows ends a model's processes at once when the gateway, started
#: without a console, stops.
VERSION = "0.3.1"
_ARCHIVE = f"https://github.com/osirisQdt2810/omnia-llm/archive/v{VERSION}.zip"
_SHA256 = "9a134920c994de896b42577e5094e3e98e4f7ba5c393b901d3c6a8a41e5fb7e6"
#: The pip requirement: the tagged source archive, checked against its digest by pip itself.
PACKAGE = f"omnia-llm @ {_ARCHIVE}#sha256={_SHA256}"

#: The name of the one token Omnia adopts into omnia-llm's store (a persisted name, ADR-010).
TOKEN_NAME = "omnia"

#: The runtime's registered name: the venv folder, the ``runtime`` value on its endpoint, the
#: waker's key and the ``[omnia_llm]`` section in ``machine.toml`` (persisted, ADR-010).
NAME = "omnia_llm"

SPEC: NativeRuntimeSpec = register_native_runtime(
    NativeRuntimeSpec(
        name=NAME,
        section="llm",
        label=Text("omnia-llm (local)", "omnia-llm (chạy trên máy)"),
        pip_packages=(PACKAGE,),
        mode="server",
        # omnia-llm declares requires-python >= 3.10.
        min_python=(3, 10),
        size_hint=Text("~60 MB + a model (~1.1 GB)", "~60 MB + một model (~1,1 GB)"),
        server_argv=(
            "{python}",
            "-m",
            "omnia_llm",
            "serve",
            "--home",
            "{home}",
            "--mode",
            "{mode}",
            "--host",
            "{host}",
            "--port",
            "{port}",
            # Ends the gateway, its engines first, when Anki's end of the stdin pipe closes —
            # however Anki ended. The pipe is the one `SubprocessRunner.popen` holds open.
            "--exit-with-stdin",
        ),
        log_name="gateway.log",
    )
)

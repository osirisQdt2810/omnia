"""The omnia-infer runtime's declaration: its pinned release, how it serves, and its token name.

omnia-infer is the maintainer's own OpenAI-compatible gateway (``3rdparty/omnia-infer``), installed
as an ADR-005 venv runtime and run in its managed mode (ADR-049): everything it fetches — the
llama.cpp builds, the models it is asked for, its token store and logs — lives under ``{home}``,
inside the venv, so uninstalling frees it all (ADR-029).

The release is pinned by URL AND digest: pip refuses an archive whose SHA-256 differs from the
``#sha256=`` fragment, so a re-tagged or tampered release cannot be installed under this name.
GitHub's source archives are byte-stable in practice but not by promise; a hash mismatch means
re-downloading and re-pinning, never dropping the digest. The ``3rdparty/omnia-infer`` submodule
points at the same tag, for reading the contract this code is written against.
"""

from __future__ import annotations

from omnia.core.i18n import Text
from omnia.core.runtime.native_runtime import (
    NativeRuntimeSpec,
    register_native_runtime,
)

#: The omnia-infer release this build drives (renamed from omnia-llm in 0.4.0; 0.4.1 checks a
#: Linux C library before any download and says ``glibc_too_old`` / ``engine_unusable`` instead
#: of falling back to another backend; 0.4.2 reports a setup job's percent without going
#: backwards; 0.5.0 runs each model in a mode of its own — ``selection.choices``,
#: ``selection.on_gpu``, ``PUT /setup`` per kind, ``POST /stop {"device"}`` — ADR-067; 0.5.1
#: refuses a ``model`` it does not serve with ``404 model_not_served`` instead of answering with
#: another model of the kind). Its CLI contract:
#: ``init --home H [--mode] [--text] [--stt]...`` (a home with no model is valid; a 0.3 home is
#: upgraded in place), ``token adopt <name> --stdin [--admin]``, ``serve --home H
#: --exit-with-stdin``; every failure prints ``{"event": "error", "code", "message"}``.
VERSION = "0.5.1"
_ARCHIVE = f"https://github.com/osirisQdt2810/omnia-infer/archive/v{VERSION}.zip"
_SHA256 = "bb2bb85bf7715aece384988d77c661f0368824ad68af7b50d865b7fd236f9eb2"
#: The pip requirement: the tagged source archive, checked against its digest by pip itself.
PACKAGE = f"omnia-infer[stt] @ {_ARCHIVE}#sha256={_SHA256}"

#: The name of the one token Omnia adopts into omnia-infer's store (a persisted name, ADR-010).
TOKEN_NAME = "omnia"

#: The runtime's registered name: the venv folder, the ``runtime`` value on its endpoint, the
#: waker's key and the ``[omnia_infer]`` section in ``machine.toml`` (persisted, ADR-010).
NAME = "omnia_infer"
#: The same four names under omnia-llm 0.3 (ADR-010): read and migrated, never written again.
LEGACY_NAME = "omnia_llm"

SPEC: NativeRuntimeSpec = register_native_runtime(
    NativeRuntimeSpec(
        name=NAME,
        section="llm",
        label=Text("omnia-infer (local)", "omnia-infer (chạy trên máy)"),
        pip_packages=(PACKAGE,),
        mode="server",
        # omnia-infer declares requires-python >= 3.10.
        min_python=(3, 10),
        size_hint=Text(
            "~200 MB; a model is downloaded when you pick one",
            "~200 MB; model chỉ được tải khi bạn chọn",
        ),
        server_argv=(
            "{python}",
            "-m",
            "omnia_infer",
            "serve",
            "--home",
            "{home}",
            # No --mode: the home's config.toml carries it ([managed].mode), and the setup API
            # changes it on the running server, so a restart serves what was chosen last.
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

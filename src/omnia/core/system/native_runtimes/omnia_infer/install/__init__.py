"""omnia-infer's command line, run in its venv: the commands, the install pipeline, the ports.

* :mod:`.cli` — :class:`OmniaInferCli`, one method per omnia-infer command, its JSON lines read;
* :mod:`.installer` — :class:`OmniaInferInstaller`, the model-free install pipeline;
* :mod:`.legacy_migration` — :class:`LegacyOmniaLlmMigration`, the move from omnia-llm 0.3;
* :mod:`.leftover_engine` — :class:`LeftoverEngine`, an engine a killed gateway left behind;
* :mod:`.ports` — :class:`LoopbackPorts`, the gateway's per-machine loopback port;
* :mod:`.toolkit` — :class:`InstallToolkit`, those collaborators of one runtime, built on use.

Pure: no ``aqt``/``anki``; processes go through the injected runtime manager and runner.

Modules:

- ``cli``: omnia-infer's command line, run in its venv: one method per command Omnia uses.
- ``installer``: The install pipeline: the omnia-infer commands that set up its home, in order —
  and no model.
- ``leftover_engine``: An engine a dead gateway left behind on macOS/Linux, found and cleared
  before the next start.
- ``legacy_migration``: Moving an omnia-llm 0.3 install to omnia-infer 0.4, once (ADR-010).
- ``ports``: Loopback ports for omnia-infer's gateway: whether one is free or answering, and
  picking one.
- ``toolkit``: The install-side collaborators of one runtime, each built over its manager on
  use.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.install.cli import (
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)
from omnia.core.system.native_runtimes.omnia_infer.install.installer import (
    STEP_LABELS,
    InstallProgress,
    OmniaInferInstaller,
)
from omnia.core.system.native_runtimes.omnia_infer.install.leftover_engine import (
    LeftoverEngine,
)
from omnia.core.system.native_runtimes.omnia_infer.install.legacy_migration import (
    LegacyOmniaLlmMigration,
)
from omnia.core.system.native_runtimes.omnia_infer.install.ports import (
    PREFERRED,
    LoopbackPorts,
)
from omnia.core.system.native_runtimes.omnia_infer.install.toolkit import InstallToolkit

__all__ = [
    "PREFERRED",
    "STEP_LABELS",
    "InitReport",
    "InstallCancelledError",
    "InstallProgress",
    "InstallToolkit",
    "LeftoverEngine",
    "LegacyOmniaLlmMigration",
    "LoopbackPorts",
    "OmniaInferCli",
    "OmniaInferInstaller",
]

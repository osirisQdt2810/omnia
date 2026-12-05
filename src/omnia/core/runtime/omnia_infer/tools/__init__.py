"""omnia-infer's command line, run in its venv: the commands, the install pipeline, the ports.

* :mod:`.cli` — :class:`OmniaInferCli`, one method per omnia-infer command, its JSON lines read;
* :mod:`.installer` — :class:`OmniaInferInstaller`, the model-free install pipeline;
* :mod:`.legacy_migration` — :class:`LegacyOmniaLlmMigration`, the move from omnia-llm 0.3;
* :mod:`.leftover_engine` — :class:`LeftoverEngine`, an engine a killed gateway left behind;
* :mod:`.ports` — :class:`LoopbackPorts`, the gateway's per-machine loopback port.

Pure: no ``aqt``/``anki``; processes go through the injected runtime manager and runner.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_infer.tools.cli import (
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)
from omnia.core.runtime.omnia_infer.tools.installer import (
    FIRST_MODE,
    STEP_LABELS,
    InstallProgress,
    OmniaInferInstaller,
)
from omnia.core.runtime.omnia_infer.tools.leftover_engine import LeftoverEngine
from omnia.core.runtime.omnia_infer.tools.legacy_migration import (
    LegacyOmniaLlmMigration,
)
from omnia.core.runtime.omnia_infer.tools.ports import PREFERRED, LoopbackPorts

__all__ = [
    "FIRST_MODE",
    "PREFERRED",
    "STEP_LABELS",
    "InitReport",
    "InstallCancelledError",
    "InstallProgress",
    "LeftoverEngine",
    "LegacyOmniaLlmMigration",
    "LoopbackPorts",
    "OmniaInferCli",
    "OmniaInferInstaller",
]

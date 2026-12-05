"""omnia-infer's command line, run in its venv: the commands, the install pipeline, the ports.

* :mod:`.cli` — :class:`OmniaInferCli`, one method per omnia-infer command, its JSON lines read;
* :mod:`.installer` — :class:`OmniaInferInstaller`, the install and mode-switch pipelines;
* :mod:`.leftover_engine` — :class:`LeftoverEngine`, an engine a killed gateway left behind;
* :mod:`.ports` — :class:`LoopbackPorts`, the gateway's per-machine loopback port.

Pure: no ``aqt``/``anki``; processes go through the injected runtime manager and runner.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_infer.tools.cli import (
    Download,
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)
from omnia.core.runtime.omnia_infer.tools.installer import (
    STEP_LABELS,
    InstallProgress,
    OmniaInferInstaller,
)
from omnia.core.runtime.omnia_infer.tools.leftover_engine import LeftoverEngine
from omnia.core.runtime.omnia_infer.tools.ports import PREFERRED, LoopbackPorts

__all__ = [
    "PREFERRED",
    "STEP_LABELS",
    "Download",
    "InitReport",
    "InstallCancelledError",
    "InstallProgress",
    "LeftoverEngine",
    "LoopbackPorts",
    "OmniaInferCli",
    "OmniaInferInstaller",
]

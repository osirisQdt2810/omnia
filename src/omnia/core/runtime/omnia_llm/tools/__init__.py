"""omnia-llm's command line, run in its venv: the commands, the install pipeline, the ports.

* :mod:`.cli` — :class:`OmniaLlmCli`, one method per omnia-llm command, its JSON lines read;
* :mod:`.installer` — :class:`OmniaLlmInstaller`, the install and mode-switch pipelines;
* :mod:`.leftover_engine` — :class:`LeftoverEngine`, an engine a killed gateway left behind;
* :mod:`.ports` — :class:`LoopbackPorts`, the gateway's per-machine loopback port.

Pure: no ``aqt``/``anki``; processes go through the injected runtime manager and runner.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_llm.tools.cli import (
    Download,
    InitReport,
    InstallCancelledError,
    OmniaLlmCli,
)
from omnia.core.runtime.omnia_llm.tools.installer import (
    STEP_LABELS,
    InstallProgress,
    OmniaLlmInstaller,
)
from omnia.core.runtime.omnia_llm.tools.leftover_engine import LeftoverEngine
from omnia.core.runtime.omnia_llm.tools.ports import PREFERRED, LoopbackPorts

__all__ = [
    "PREFERRED",
    "STEP_LABELS",
    "Download",
    "InitReport",
    "InstallCancelledError",
    "InstallProgress",
    "LeftoverEngine",
    "LoopbackPorts",
    "OmniaLlmCli",
    "OmniaLlmInstaller",
]

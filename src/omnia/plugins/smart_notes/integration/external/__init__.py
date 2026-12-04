"""Smart Notes and the world outside Anki: the clippers, and the notes they push in.

* :mod:`.integrations` — the registry of external integrations whose notes get generated;
* :mod:`.gateway` — :class:`IntegrationGateway`, which generates the smart fields of a pushed
  note;
* :mod:`.installer` — :class:`ClipperInstaller`, the one-click installer for the companion
  clippers;
* :mod:`.install_page` — the page the web-clipper install lands on;
* :mod:`.browser` — the Chrome profile a user actually uses, and where Chrome lives.

The installer imports :mod:`.install_page` and :mod:`.browser` when it needs them (tests replace
their functions on those modules), so this package does not re-export them.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.integration.external.gateway import IntegrationGateway
from omnia.plugins.smart_notes.integration.external.installer import (
    ClipperInstaller,
    CommandRunner,
    InstallError,
    SubprocessCommandRunner,
)
from omnia.plugins.smart_notes.integration.external.integrations import (
    AUTOGEN_TAG,
    INTEGRATIONS,
    Integration,
    integration_for_key,
    integration_for_tags,
)

__all__ = [
    "AUTOGEN_TAG",
    "INTEGRATIONS",
    "ClipperInstaller",
    "CommandRunner",
    "InstallError",
    "Integration",
    "IntegrationGateway",
    "SubprocessCommandRunner",
    "integration_for_key",
    "integration_for_tags",
]

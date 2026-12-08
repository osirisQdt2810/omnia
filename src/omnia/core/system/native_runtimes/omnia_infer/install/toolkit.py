"""The install-side collaborators of one omnia-infer runtime (:class:`InstallToolkit`).

Each is built over the runtime's venv manager the moment it is used, unless a test handed one
in, so building the runtime never touches Anki's paths.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.system.native_runtimes.omnia_infer.install.cli import OmniaInferCli
from omnia.core.system.native_runtimes.omnia_infer.install.installer import (
    OmniaInferInstaller,
)
from omnia.core.system.native_runtimes.omnia_infer.install.leftover_engine import (
    LeftoverEngine,
)
from omnia.core.system.native_runtimes.omnia_infer.install.legacy_migration import (
    LegacyOmniaLlmMigration,
)
from omnia.core.system.native_runtimes.omnia_infer.spec import SPEC
from omnia.core.system.native_runtimes.venvs import (
    SubprocessRunner,
    VenvManager,
    default_manager,
)


class InstallToolkit:
    """The venv manager, command line, installer, leftover engine and omnia-llm move, and
    the serve command's own placeholders (:attr:`extra`).

    Args:
        manager: The venv manager; the process-wide one by default.
        cli, installer, leftover, migration: The collaborators, injected by tests.
    """

    def __init__(
        self,
        manager: Optional[VenvManager] = None,
        *,
        cli: Optional[OmniaInferCli] = None,
        installer: Optional[OmniaInferInstaller] = None,
        leftover: Optional[LeftoverEngine] = None,
        migration: Optional[LegacyOmniaLlmMigration] = None,
    ) -> None:
        self._manager = manager
        self._cli = cli
        self._installer = installer
        self._leftover = leftover
        self._migration = migration

    @property
    def extra(self) -> dict[str, str]:
        """The serve command's ``{models}``: the gateway keeps downloaded weights in the
        add-on's ``user_files/models``, which an AnkiWeb update keeps, and so do an Update and
        an uninstall of the runtime's own folder."""
        from omnia import addon_user_files_dir

        return {"models": str(addon_user_files_dir() / "models")}

    @property
    def manager(self) -> VenvManager:
        return self._manager or default_manager()

    @property
    def cli(self) -> OmniaInferCli:
        return self._cli or OmniaInferCli(self.manager)

    @property
    def installer(self) -> OmniaInferInstaller:
        return self._installer or OmniaInferInstaller(self.manager, self.cli)

    @property
    def leftover(self) -> LeftoverEngine:
        return self._leftover or LeftoverEngine(
            self.manager.home_dir(SPEC), SubprocessRunner()
        )

    @property
    def migration(self) -> LegacyOmniaLlmMigration:
        return self._migration or LegacyOmniaLlmMigration(
            self.manager, self.installer, self.cli
        )

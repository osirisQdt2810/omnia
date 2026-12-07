"""The one-click installer the Integrations tab drives (:class:`ClipperInstaller`)."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from omnia.core.language.i18n import Text
from omnia.plugins.smart_notes.integration.external.installer.commands import (
    CommandRunner,
    InstallError,
    Progress,
)
from omnia.plugins.smart_notes.integration.external.installer.desktop import (
    DesktopAppInstaller,
)
from omnia.plugins.smart_notes.integration.external.installer.source import (
    ClipperSource,
)
from omnia.plugins.smart_notes.integration.external.installer.web import (
    WebExtensionInstaller,
)
from omnia.plugins.smart_notes.integration.external.integrations import Integration


class IntegrationInstaller(Protocol):
    """What one ``install_kind`` knows how to do: install it, and launch it once installed."""

    def install(self, integration: Integration, progress: Progress) -> None:
        """Install (or upgrade) ``integration``, reporting each step through ``progress``."""

    def launch(self, integration: Integration) -> str:
        """Open or reload an installed ``integration``; return a line for the user."""


class ClipperInstaller:
    """Clones + builds + installs (desktop) or reveals (web) a clipper integration.

    A facade over one :class:`IntegrationInstaller` per ``install_kind`` and the shared
    :class:`ClipperSource`.
    """

    def __init__(
        self,
        *,
        clones_dir: Path,
        host_python: str | None,
        runner: CommandRunner,
        platform: str | None = None,
        install_root: Path | None = None,
        token_provider: Callable[[], str] | None = None,
    ) -> None:
        """Initialise the installer.

        Args:
            clones_dir: Directory to clone the clipper repos into (e.g. ``user_files/clippers``).
            host_python: Path to a real Python 3.10+ to build the venv from, or ``None`` if none
                was found (a desktop install then fails with a clear message).
            runner: The subprocess runner (injected; a fake in tests).
            platform: ``sys.platform`` override (for tests). Defaults to the running platform.
            install_root: Override the directory the built app is installed under (for tests, so
                they never touch the real ``/Applications``). ``None`` uses the per-platform
                default(s) — see :class:`~.desktop.DesktopAppInstaller`.
            token_provider: Returns the loopback token the web clipper needs to ask Omnia to
                regenerate a note, handed over in the Reload URL because a browser extension
                cannot read the file the desktop clipper takes it from. Injected rather than
                looked up here: the token belongs to another plugin, and only the dialog layer
                is allowed to know both. ``None`` (or a blank result) simply omits it, and the
                extension keeps whatever token it already had.
        """
        resolved = platform if platform is not None else sys.platform
        self._source = ClipperSource(clones_dir, runner)
        # One installer per ``install_kind``: a new kind is a new class here, and nothing that
        # dispatches on the kind needs to change.
        self._installers: dict[str, IntegrationInstaller] = {
            "desktop": DesktopAppInstaller(
                self._source,
                runner,
                host_python=host_python,
                platform=resolved,
                install_root=install_root,
            ),
            "web": WebExtensionInstaller(
                self._source,
                runner,
                platform=resolved,
                token_provider=token_provider or (lambda: ""),
            ),
        }

    def install(self, integration: Integration, progress: Progress) -> None:
        """Install ``integration`` per its ``install_kind`` (progress reported via ``progress``)."""
        if not integration.repo_url or not integration.install_kind:
            raise InstallError(
                Text(
                    "{name} can't be installed automatically.",
                    "Không cài tự động được {name}.",
                ).format(name=integration.name)
            )
        installer = self._installers.get(integration.install_kind)
        if installer is None:
            raise InstallError(
                Text(
                    "Unknown install kind {kind}.", "Không rõ kiểu cài {kind}."
                ).format(kind=repr(integration.install_kind))
            )
        installer.install(integration, progress)

    def launch(self, integration: Integration) -> str:
        """Open or reload an already-installed integration; return a line for the user.

        Separate from :meth:`install` because the two answer different questions. Install is a
        long job that clones, builds and copies; this is the short one a user wants when the
        thing is already there and they just want it in front of them — a desktop app that was
        quit, or an extension that needs picking up an edit.

        Args:
            integration: The registered integration to launch.

        Returns:
            A short sentence naming what happened, shown next to the button.

        Raises:
            InstallError: When it cannot be launched, with the reason a user can act on.
        """
        installer = self._installers.get(integration.install_kind)
        if installer is not None:
            return installer.launch(integration)
        raise InstallError(
            Text(
                "{name} cannot be opened from here.", "Không mở được {name} từ đây."
            ).format(name=integration.name)
        )

    def status(self, integration: Integration) -> dict[str, bool]:
        """Return ``{"installed", "upgrade"}`` for ``integration``'s Integrations-tab button.

        See :meth:`ClipperSource.status`.
        """
        return self._source.status(integration)

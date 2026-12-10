"""A clipper's cloned repo: fetched, marked when installed, and compared with the remote."""

from __future__ import annotations

from pathlib import Path

from omnia.core.language.i18n import t
from omnia.plugins.intelligence.smart_notes.clippers.install.commands import (
    CommandRunner,
    InstallError,
    Progress,
)
from omnia.plugins.intelligence.smart_notes.clippers.integrations import Integration

# Marker file written into a clone after a successful install, holding the installed commit SHA.
# status() compares it against the remote main HEAD to offer Install / Upgrade / Up-to-date
# (mirrors the ``.omnia-installed`` marker the native-runtime manager uses for its venvs).
_MARKER = ".omnia-installed"


class ClipperSource:
    """The clones directory: one git clone per integration, and its install marker.

    The marker records the commit an install was built from, so :meth:`status` can offer
    Install / Upgrade / Up-to-date by comparing it with the remote ``main`` HEAD.
    """

    def __init__(self, clones_dir: Path, runner: CommandRunner) -> None:
        self._clones_dir = clones_dir
        self._runner = runner

    @property
    def clones_dir(self) -> Path:
        """The directory every clone lives under (e.g. ``user_files/clippers``)."""
        return self._clones_dir

    def dir(self, integration: Integration) -> Path:
        """Where ``integration``'s clone lives."""
        return self._clones_dir / integration.key

    def clone_or_update(self, integration: Integration, progress: Progress) -> Path:
        """Clone the integration's repo, or move the clone already there to the remote ``main``.

        The clone is Omnia's own build copy, never edited by hand, so an update resets it to
        the remote ``main`` rather than pulling: a pull refuses to fast-forward once the remote
        history was rewritten (a force-push), and the Upgrade button would fail for good.
        Untracked files (the install marker, build output) are left alone.
        """
        dest = self.dir(integration)
        if (dest / ".git").is_dir():
            progress(
                t("Updating {name}…", "Đang cập nhật {name}…", name=integration.name)
            )
            git = ["git", "-C", str(dest)]
            self._runner.run([*git, "fetch", "--depth", "1", "origin", "main"])
            self._runner.run([*git, "reset", "--hard", "FETCH_HEAD"])
        else:
            progress(t("Cloning {name}…", "Đang tải {name} về…", name=integration.name))
            dest.parent.mkdir(parents=True, exist_ok=True)
            self._runner.run(
                ["git", "clone", "--depth", "1", integration.repo_url, str(dest)]
            )
        return dest

    def status(self, integration: Integration) -> dict[str, bool]:
        """Return ``{"installed", "upgrade"}`` for ``integration``'s install button.

        * ``installed`` — a prior install wrote the commit marker into the clone.
        * ``upgrade`` — the integration's remote ``main`` HEAD differs from the installed commit,
          i.e. there are new commits to pull + rebuild.

        A network failure on the remote lookup is treated as "no upgrade" so a flaky connection
        never shows a false Upgrade prompt (the button just stays "Up to date").
        """
        if not integration.repo_url or not integration.install_kind:
            return {"installed": False, "upgrade": False}
        marker = self.dir(integration) / _MARKER
        if not marker.is_file():
            return {"installed": False, "upgrade": False}
        installed = marker.read_text(encoding="utf-8").strip()
        remote = self._remote_head(integration)
        return {"installed": True, "upgrade": bool(remote) and remote != installed}

    def write_marker(self, src: Path) -> None:
        """Record the just-installed commit SHA so :meth:`status` can detect a later upgrade.

        Best-effort: if ``rev-parse`` fails the marker is simply not written (the button then
        shows "Install" again rather than crashing the install).
        """
        if not src.is_dir():
            return
        try:
            sha = self._runner.run_capture(
                ["git", "-C", str(src), "rev-parse", "HEAD"]
            ).strip()
        except InstallError:
            return
        if sha:
            (src / _MARKER).write_text(sha, encoding="utf-8")

    def _remote_head(self, integration: Integration) -> str:
        """The remote ``main`` HEAD SHA, or ``""`` if it can't be reached."""
        try:
            out = self._runner.run_capture(
                ["git", "ls-remote", integration.repo_url, "refs/heads/main"]
            )
        except InstallError:
            return ""
        first = out.strip().split("\n", 1)[0] if out.strip() else ""
        return first.split()[0] if first else ""

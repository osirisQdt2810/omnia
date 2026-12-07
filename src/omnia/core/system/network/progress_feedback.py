"""A pinned download's conversation with the progress dialog it runs under.

:class:`~omnia.core.system.network.pinned_download.DownloadFeedback` is the seam; this is its one Anki
implementation, shared by every caller that downloads under ``run_in_background(..., label=…)``:
piper's voices, kokoro's weights, and the Sync pane's Tailscale installer.

Headless-importable: :mod:`omnia.core.system.anki_compat` imports ``aqt`` lazily, and outside Anki both
directions are no-ops.
"""

from __future__ import annotations

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.core.system.network.pinned_download import DownloadFeedback

_logger = get_logger("pinned_download")


class AnkiProgressFeedback(DownloadFeedback):
    """Wires a download to the progress dialog the background op is already running under.

    The interactive paths (the editor button, the Studio preview, the account voice test, the
    Tailscale installer) run off the Qt main thread inside a ``QueryOp`` **with** an indeterminate
    progress dialog: its label is the one channel a large download has to say how far it has
    got, and closing it the one way out of a multi-minute fetch on a slow link. The review-time
    pre-generation path deliberately runs without a dialog (it must not interrupt a review), so
    there both directions are no-ops — as they are outside Anki, in tests and headless imports.
    Neither is a failure worth aborting a working download for, so both are swallowed here.
    """

    def report(self, message: str) -> None:
        # Boundary: a cosmetic label must never break an otherwise working download.
        try:
            anki_compat.progress_label(message)
        except Exception:
            _logger.debug("could not update the progress dialog", exc_info=True)

    def cancelled(self) -> bool:
        try:
            return anki_compat.progress_was_cancelled()
        except Exception:  # no dialog / no Anki: nobody can have clicked Cancel
            _logger.debug("could not read the cancel flag", exc_info=True)
            return False

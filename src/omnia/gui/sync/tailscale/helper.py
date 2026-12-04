"""The Tailscale row's glue: detection and the installer off the Qt thread, and the app.

The row (:mod:`.row`) only draws; this owns what it shows and the three ops its buttons send:

* ``mesh-check`` — ask the detector again (the pane also asks every time it opens);
* ``mesh-install`` — download the official installer, verified, and open it; on Linux open
  the official install page instead;
* ``mesh-open`` — open the Tailscale app, so the user can sign in.

Detection and the download run through :func:`~omnia.core.anki_compat.run_in_background` with
``uses_collection=False``: neither touches the collection, and the download takes long enough
that holding Anki's one collection thread for it would put "Processing…" over the whole app.
The download runs under a progress dialog whose label counts the megabytes and whose Cancel
stops it; the file is opened only once :class:`~omnia.core.network.pinned_download.PinnedDownloader`
has verified it.

Opening goes through the OS (:func:`~omnia.core.anki_compat.open_local_path`): the installer is
then the OS's, and so are the approvals it asks for — nothing is installed silently.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Optional

from omnia.core import anki_compat
from omnia.core.i18n import Text, message_of, t, tr
from omnia.core.logging import get_logger
from omnia.core.network.pinned_download import DownloadFeedback
from omnia.core.providers.errors import ProviderError
from omnia.core.sync.tailscale import (
    LINUX_INSTALL_PAGE,
    InstallerError,
    TailscaleDetector,
    TailscaleInstaller,
    TailscaleStatus,
)
from omnia.gui.embedded import PageOp
from omnia.gui.sync.tailscale.row import TailscaleRow

logger = get_logger("sync")


class _DialogFeedback(DownloadFeedback):
    """The download's two-way conversation with the progress dialog it runs under.

    The same shape as the voice store's: a label that counts the megabytes, and a Cancel the
    download polls between chunks. Neither may break a working download, so both swallow what
    a vanished dialog raises.
    """

    def report(self, message: str) -> None:
        try:
            anki_compat.progress_label(tr(message))
        except Exception:
            logger.debug("sync: could not update the progress dialog", exc_info=True)

    def cancelled(self) -> bool:
        try:
            return anki_compat.progress_was_cancelled()
        except Exception:  # no dialog: nobody can have clicked Cancel
            logger.debug("sync: could not read the cancel flag", exc_info=True)
            return False


class TailscaleHelper:
    """Owns the Tailscale row: what it shows, and what its buttons do.

    Args:
        on_change: Called on the Qt thread whenever the row changes, so the page redraws.
            It receives the detection when the change IS a fresh detection — the one moment the
            page should rebuild its ID from the addresses found — and None when only the row's
            note changed, so a stale answer never overwrites an ID built after it.
        parent: The window to put the download's progress dialog over.
        detector: Reads Tailscale's state; the real one by default.
        installer: Fetches the installer; the real one by default.
    """

    def __init__(
        self,
        on_change: Callable[[Optional[TailscaleStatus]], None],
        *,
        parent: Callable[[], Any] = lambda: None,
        detector: Optional[TailscaleDetector] = None,
        installer: Optional[TailscaleInstaller] = None,
    ) -> None:
        self._on_change = on_change
        self._parent = parent
        self._detector = detector or TailscaleDetector()
        self._installer = installer or TailscaleInstaller()
        self._row = TailscaleRow()
        self._closed = False

    @property
    def row(self) -> TailscaleRow:
        """What the row shows now."""
        return self._row

    @property
    def status(self) -> Optional[TailscaleStatus]:
        """The last detection, or None before the first one answered."""
        return self._row.status

    def ops(self) -> Mapping[str, PageOp]:
        """The row's ops, answered by the page alongside its own."""
        return {
            "mesh-check": self._on_check,
            "mesh-install": self._on_install,
            "mesh-open": self._on_open,
        }

    def close(self) -> None:
        """The pane is gone: answers that land later change nothing on screen."""
        self._closed = True

    def check(self) -> None:
        """Ask the detector, off the Qt thread; the row is redrawn when it answers."""
        anki_compat.run_in_background(
            self._detector.detect,
            on_success=self._detected,
            on_failure=self._detection_failed,
            uses_collection=False,
        )

    # --- ops --------------------------------------------------------------------------
    def _on_check(self, _data: dict[str, Any]) -> None:
        self._row = replace(self._row, note="", failed=False)
        self.check()

    def _on_install(self, _data: dict[str, Any]) -> None:
        if self._row.busy:
            return  # one download at a time; the button is disabled, this is the backstop
        if not self._installer.downloadable:
            anki_compat.open_external_url(LINUX_INSTALL_PAGE)
            self._update(
                note=Text(
                    "Tailscale's install page opened in your browser. Follow its steps, sign "
                    "in, then press Check again.",
                    "Trang cài đặt Tailscale đã mở trong trình duyệt. Làm theo các bước ở "
                    "đó, đăng nhập, rồi bấm Kiểm tra lại.",
                ),
                failed=False,
            )
            return
        self._update(note="", failed=False, busy=True)
        anki_compat.run_in_background(
            lambda: self._installer.download(_DialogFeedback()),
            on_success=self._downloaded,
            on_failure=self._download_failed,
            parent=self._parent(),
            label=t("Omnia: downloading Tailscale…", "Omnia: đang tải Tailscale…"),
            uses_collection=False,
        )

    def _on_open(self, _data: dict[str, Any]) -> None:
        status = self._row.status
        if status is None or not status.app:
            return
        anki_compat.open_local_path(status.app)
        self._update(
            note=Text(
                "Tailscale is opening. Sign in with the same account on both computers, then "
                "press Check again.",
                "Tailscale đang mở. Đăng nhập cùng một tài khoản trên cả hai máy tính, rồi "
                "bấm Kiểm tra lại.",
            ),
            failed=False,
        )

    # --- callbacks (Qt thread) ----------------------------------------------------------
    def _detected(self, status: TailscaleStatus) -> None:
        self._row = replace(self._row, status=status)
        if not self._closed:
            self._on_change(status)

    def _detection_failed(self, exc: Exception) -> None:
        # A probe that raised is a bug here, not a state: the row claims no state it cannot
        # back, says so, and keeps Check again in reach.
        logger.error("sync: could not detect Tailscale", exc_info=exc)
        self._update(
            note=Text(
                "Could not check Tailscale on this computer — see the Omnia log.",
                "Không kiểm tra được Tailscale trên máy tính này — xem log của Omnia.",
            ),
            failed=True,
        )

    def _downloaded(self, path: Any) -> None:
        anki_compat.open_local_path(path)
        self._update(
            note=Text(
                "The installer is open. Approve it, sign in to Tailscale with the same "
                "account on both computers, then press Check again.",
                "Bộ cài đã mở. Hãy duyệt nó, đăng nhập Tailscale cùng một tài khoản trên cả "
                "hai máy tính, rồi bấm Kiểm tra lại.",
            ),
            failed=False,
            busy=False,
        )

    def _download_failed(self, exc: Exception) -> None:
        # InstallerError and the downloader's errors already say what happened and what to do;
        # anything else is a bug HERE, and the user still gets words rather than a traceback.
        if isinstance(exc, (InstallerError, ProviderError)):
            message = message_of(exc)
        else:
            logger.error("sync: downloading Tailscale failed", exc_info=exc)
            message = t(
                "Something went wrong on this computer — see the Omnia log.",
                "Đã có lỗi trên máy tính này — xem log của Omnia.",
            )
        self._update(note=message, failed=True, busy=False)

    def _update(self, **changes: Any) -> None:
        self._row = replace(self._row, **changes)
        if not self._closed:
            self._on_change(None)

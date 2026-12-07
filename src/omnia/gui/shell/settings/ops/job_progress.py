"""What runs behind the window: the Sync button and every card's job, polled (:class:`JobProgress`)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()


class JobProgress:
    """Polls the background jobs and pushes what changed into the page.

    A part of the settings window, holding no state of its own: everything it reads and pushes
    goes through the window it serves.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def watch(self) -> None:
        """Keep the Sync button and every plugin card showing what is running behind them.

        A background job outlives every window that can show it — that is the point of running
        it in the background — so this polls rather than being called back into: a closed dialog
        simply stops asking, where a callback held by one is a call into a deleted webview.

        ONE timer for both. Two would double the wake-ups for the same 500ms of nothing
        happening, and would let the Sync button and the cards disagree about what "now" is.
        """
        from aqt import mw

        if self._window._sync_timer is None:
            self._window._sync_timer = mw.progress.timer(
                500, self.tick, True, parent=self._window
            )
        self.tick()

    def tick(self) -> None:
        """One poll: the sync button, then every plugin card."""
        self._sync_tick()
        self.jobs_tick()

    def _sync_tick(self) -> None:
        from omnia.core.sync.pull.progress import DONE, FAILED
        from omnia.gui.shell.sync.pull.job import current

        job = current()
        if job is None:
            self._push_sync_progress(None, "")
            return
        progress = job.snapshot()
        finished = progress.phase in (DONE, FAILED)
        self._push_sync_progress(
            None if finished else progress.percent,
            job.result if finished else progress.summary(),
        )

    def jobs_tick(self) -> None:
        """Keep every plugin card showing whatever its plugin says it is doing.

        Generic on purpose: this asks each card's plugin for ``<id>.progress`` and renders what
        answers, so a plugin gains a progress bar by publishing a
        :class:`~omnia.core.system.concurrency.progress.JobTracker` and this file learns nothing about
        it. A plugin that publishes none is simply not drawn — ``lookup`` answering ``None`` is
        the whole answer.

        Polled, like the sync watcher and for the same reason: the job outlives every window
        that can show it, so a closed dialog stops asking where a callback held by one is a call
        into a deleted webview.
        """
        from omnia.core.components import services
        from omnia.core.system.concurrency.progress import progress_service

        for plugin in self._window._manager.components():
            tracker = services.lookup(progress_service(plugin.id))
            if tracker is None:
                # Either the plugin has no jobs, or it is switched off and withdrew the
                # service mid-run. Clear whatever was last drawn rather than leaving a stale
                # bar sitting at 60% forever.
                self._push_card_progress(plugin.id, None, "", False)
                continue
            try:
                progress = tracker.snapshot()
            except Exception:  # pragma: no cover - a third-party tracker is not ours
                logger.exception("settings: %s reported unreadable progress", plugin.id)
                continue
            self._push_card_progress(
                plugin.id,
                progress.percent,
                progress.summary(),
                bool(progress.active and not progress.cancelled),
            )

    def _push_card_progress(
        self, plugin_id: str, percent: Any, text: str, stoppable: bool
    ) -> None:
        if self._window._jobs_shown.get(plugin_id) == (percent, text, stoppable):
            return  # nothing changed; do not repaint the page for it
        self._window._jobs_shown[plugin_id] = (percent, text, stoppable)
        self._window.eval_js(
            "window.omniaSettings.setCardProgress("
            + json.dumps(plugin_id)
            + ", "
            + json.dumps(percent)
            + ", "
            + json.dumps(text)
            + ", "
            + json.dumps(stoppable)
            + ");"
        )

    def on_stop_job(self, data: dict[str, Any]) -> dict[str, Any]:
        """Ask one plugin's running job to stop.

        Asks; it does not force. The job stops where stopping is safe — for a batch that is
        between notes, so none is left half-generated — which is why the button goes to
        "Stopping…" rather than straight to gone.
        """
        from omnia.core.components import services
        from omnia.core.system.concurrency.progress import progress_service

        tracker = services.lookup(progress_service(str(data.get("id", ""))))
        cancel = getattr(tracker, "cancel", None)
        if callable(cancel):
            cancel()
        self.jobs_tick()
        return {}

    def _push_sync_progress(self, percent: Any, tip: str) -> None:
        if (percent, tip) == self._window._sync_shown:
            return  # nothing changed; do not repaint the page for it
        self._window._sync_shown = (percent, tip)
        self._window.eval_js(
            "window.omniaSettings.setActionProgress("
            + json.dumps("sync")
            + ", "
            + json.dumps(percent)
            + ", "
            + json.dumps(tip)
            + ");"
        )

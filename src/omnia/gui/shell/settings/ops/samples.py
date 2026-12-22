"""The samples' panes: their buttons, their features' forms, and the restart after a change (:class:`SampleOps`)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.gui.shell.settings.form.controls.shortcut_capture import (
    describe_shortcut,
)
from omnia.gui.shell.settings.page import (
    SAMPLE_FEATURES_PANE,
)

if TYPE_CHECKING:
    from omnia.gui.shell.settings.dialog import SettingsDialog
    from omnia.plugins.samples.library.catalog import Sample

logger = get_logger()

#: The plugin that hosts the sample features: restarted when a sample is installed, or when a
#: feature's settings are saved from a sample's pane, so the features run where they now should.
_SAMPLE_LIBRARY = "sample_library"


class SampleOps:
    """The ops of a sample's pane and of the Features pane.

    A part of the settings window, holding no state of its own: everything it reads and pushes
    goes through the window it serves.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    # --- the samples' panes --------------------------------------------------------------
    def sample_payload(self, sample: Sample) -> dict[str, Any]:
        """What ``sample``'s pane draws, as it stands now."""
        return self._window._samples.payload(
            sample,
            # Read once per pane, on the main thread (it is cheap), for the features' pickers.
            choices=CollectionChoices.read(),
            describe_shortcut=describe_shortcut,
        )

    def features_payload(self) -> dict[str, Any]:
        """What the Features pane draws, as it stands now."""
        return self._window._samples.features_pane.payload(
            # Read once per pane, on the main thread (it is cheap), for the pickers.
            choices=CollectionChoices.read(),
            describe_shortcut=describe_shortcut,
        )

    def on_sample_action(self, data: dict[str, Any]) -> None:
        """Run one of a sample's buttons (``install``, ``update``, ``tools``, ``mark``).

        Its questions are Qt dialogs, so the flow is DEFERRED off this bridge callback, like
        every window opened from this page; when it ends the pane is drawn again
        (``showSample``).
        """
        sample = self._window._samples.sample(str(data.get("id", "")))
        op = str(data.get("op", ""))
        if sample is None:
            return
        from aqt.qt import QTimer

        from omnia.gui.samples.library.actions import SampleActions

        actions = SampleActions(
            self._window._samples,
            self._window,
            on_done=self._show_sample,
            on_features_changed=self.restart_sample_features,
            on_tools_written=self.restart_smart_notes,
        )
        QTimer.singleShot(0, lambda: actions.run(op, sample))

    def _show_sample(self, sample_id: str) -> None:
        """Draw sample ``sample_id``'s pane again from what is stored now."""
        sample = self._window._samples.sample(sample_id)
        if sample is not None:
            payload = json.dumps(self.sample_payload(sample))
            self._window.eval_js(f"window.omniaSettings.showSample({payload});")

    def on_save_sample_feature(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep a sample feature's form as it changes, and restart the sample features.

        Sent by a feature's form — in a sample's pane, or on its tab of the Features pane — half
        a second after the last change; what it replaces is remembered for the toast's Undo
        (``undo-sample-feature``).

        Returns:
            ``{}``, or ``{"error": ...}`` when nothing was written; a switch the feature
            refuses to turn on also answers the pane as stored (as Undo does), so it is drawn
            off again.
        """
        feature = self._window._samples.feature(str(data.get("feature", "")))
        values = data.get("values")
        if feature is None or not isinstance(values, dict):
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}
        # Broad at the UI boundary: what a failed config write (or the check before it)
        # raises depends on the storage backend, and the learner must see that nothing was
        # saved.
        try:
            # A switch the feature refuses to turn on stays off: the pane is drawn again as
            # stored, with the reason (ADR-124).
            refusal = self._window._samples.feature_refusal(feature, values)
            if refusal:
                return {"error": refusal, **self._pane_now()}
            error = self._window._samples.save_feature(
                feature, values, pane=self._window._pane
            )
        except Exception:
            logger.exception("settings: saving %s failed", feature.id)
            error = t(
                "Those settings could not be saved — see the Omnia log.",
                "Không lưu được các cài đặt này — xem log của Omnia.",
            )
        if error:
            return {"error": error}
        self.restart_sample_features()
        return {}

    def on_undo_sample_feature(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last feature save back, and answer the pane on screen as it now stands.

        Returns:
            ``{"sample": payload}`` for a sample's pane, ``{"sampleFeatures": payload}`` for
            the Features pane, or ``{"error": ...}``.
        """
        try:
            undone = self._window._samples.undo_feature()
        except Exception:
            logger.exception("settings: undoing a sample feature's save failed")
            undone = None
        if undone is None:
            return {"error": t("Nothing to undo.", "Không có gì để hoàn tác.")}
        self.restart_sample_features()
        return self._pane_now()

    def _pane_now(self) -> dict[str, Any]:
        """The pane on screen as it now stands: ``{"sampleFeatures": payload}`` for the
        Features pane, ``{"sample": payload}`` for a sample's, else ``{}``."""
        if self._window._pane == SAMPLE_FEATURES_PANE.id:
            return {"sampleFeatures": self.features_payload()}
        sample = self._window._samples.sample_of_pane(self._window._pane)
        return {"sample": self.sample_payload(sample)} if sample is not None else {}

    def restart_smart_notes(self) -> None:
        """Start a running Smart Notes again, so it loads the tools a sample just wrote.

        A Smart Notes that is off loads them when it is turned on; a failure is only logged.
        """
        try:
            self._window._manager.reload("smart_notes")
        except Exception:
            logger.exception("settings: restarting Smart Notes for new tools failed")

    def restart_sample_features(self) -> None:
        """Start the sample features again on what is stored now; a failure is only logged."""
        try:
            self._window._manager.reload(_SAMPLE_LIBRARY)
        except Exception:
            logger.exception("settings: restarting the sample features failed")

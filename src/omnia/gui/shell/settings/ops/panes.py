"""Opening a pane: what it draws, the page in its frame, and the pane reopened next time."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language import i18n
from omnia.core.language.i18n import t
from omnia.gui.shell.settings.page import (
    AI_FEATURES_PANE,
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLES_PANE,
    SETTINGS_PANE_PREFIX,
    OmniaPane,
)

if TYPE_CHECKING:
    from omnia.gui.shell.settings.dialog import SettingsDialog

#: Where the pane the window was last on is kept: Anki's per-profile state, beside the window
#: sizes Anki itself remembers there. Local to this computer and never synced — where a window
#: was left is not a setting.
_LAST_PANE = "omnia.settings.pane"


class PaneOps:
    """The ``openPane`` and ``embed`` ops, the window's title, and a page's link to another pane.

    A part of the settings window, holding no state of its own: the pane on screen and the
    scripts waiting for a pane are the window's.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def open(self, data: dict[str, Any]) -> dict[str, Any]:
        """A view was opened: title the window after it, remember it, send what it draws.

        Answers a feature with declared settings with the payload its pane's form draws; a
        category's settings sections with one payload per tab (``tabs``); a sample with its
        state, buttons and features (``sample``); the Features pane with the form of each
        feature samples share (``sampleFeatures``); a settings pane, or the AI category's Features pane, that
        draws a page of its own with that page (``embed``), the first time only — its frame
        keeps it; and anything else
        (the overview, the Samples list, a feature whose settings are a window of its
        own, an id this build does not have) with ``{}``. Opening never opens that window: its
        pane's own button does (``configure``).
        """
        window = self._window
        pane_id = str(data.get("id", ""))
        omnia = self.omnia_pane(pane_id)
        samples_pane = self.category_pane(pane_id)
        sample = window._samples.sample_of_pane(pane_id)
        category = window._settings_category(pane_id)
        plugin = window._plugin(pane_id)
        known = any(
            pane is not None for pane in (omnia, samples_pane, sample, category, plugin)
        )
        window._pane = pane_id if known else ""
        LastPane.remember(window._pane)
        window.setWindowTitle(window._window_title())
        if omnia is not None:
            return self.embed_payload(omnia.id)
        if samples_pane is SAMPLE_FEATURES_PANE:
            return {"sampleFeatures": window._samples_ops.features_payload()}
        if samples_pane is AI_FEATURES_PANE:
            return self.embed_payload(samples_pane.id)
        if samples_pane is not None:
            return {}
        if sample is not None:
            payload = {"sample": window._samples_ops.sample_payload(sample)}
            if window._frames.has(pane_id):
                # A page under the sample's body (Study Path's map), the first time only.
                payload.update(self.embed_payload(pane_id))
            return payload
        if category is not None:
            return self.settings_payload(category)
        if plugin is not None and plugin.id in window._feature_pages():
            return self.embed_payload(plugin.id)
        if plugin is None or plugin.has_custom_config_dialog():
            return {}
        payload = window._config_ops.panel_payload(plugin)
        if window._frames.has(plugin.id):
            # A page under its form (Phrase Check): the form, and the page in its frame.
            payload.update(self.embed_payload(plugin.id))
        return payload

    def title(self) -> str:
        """ "Omnia — Auto Flip" while a feature's pane is open: the title follows the pane."""
        window = self._window
        pane_id = window._pane
        omnia = self.omnia_pane(pane_id) or self.category_pane(pane_id)
        if omnia is not None:
            return t("Omnia — {name}", "Omnia — {name}", name=i18n.tr(omnia.label))
        sample = window._samples.sample_of_pane(pane_id)
        if sample is not None:
            return t("Omnia — {name}", "Omnia — {name}", name=sample.title)
        category = window._settings_category(pane_id)
        if category is not None:
            return t(
                "Omnia — {name}",
                "Omnia — {name}",
                name=window._settings_pane(category).title(
                    window._category_title(category)
                ),
            )
        plugin = window._plugin(pane_id) if pane_id else None
        if plugin is None:
            return t("Omnia — All-in-One Toolkit", "Omnia — Bộ công cụ đa năng")
        return t("Omnia — {name}", "Omnia — {name}", name=plugin.name or plugin.id)

    def settings_payload(self, category: str) -> dict[str, Any]:
        """What ``category``'s settings pane draws: its page (once), or its tabs' forms.

        A tab with a page under its form (Grading Status' order) has that page too, the first
        time only, under ``embeds`` by the tab's id.
        """
        window = self._window
        pane_id = SETTINGS_PANE_PREFIX + category
        if window._frames.has(pane_id):
            return self.embed_payload(pane_id)
        tabs = window._sections().tabs(category)
        embeds = {
            plugin.id: page
            for plugin in tabs
            if window._frames.has(plugin.id)
            and (page := self.embed_payload(plugin.id).get("embed")) is not None
        }
        payload: dict[str, Any] = {
            "tabs": [window._sections_ops.tab_payload(plugin) for plugin in tabs]
        }
        if embeds:
            payload["embeds"] = embeds
        return payload

    def embed_payload(self, pane_id: str) -> dict[str, Any]:
        """The page pane ``pane_id`` draws in its frame, the first time only (the frame keeps it).

        A script another page left for it (:meth:`open_with`) runs in it once it is
        there: the page queues it until its document has loaded.
        """
        window = self._window
        page = window._frames.open(pane_id)
        script = window._pane_scripts.pop(pane_id, "")
        if script:
            window._frames.run(pane_id, script)
        return {"embed": page} if page is not None else {}

    def open_with(self, pane_id: str, script: str) -> None:
        """Put pane ``pane_id`` on screen, running ``script`` in the page it draws."""
        window = self._window
        window._pane_scripts[pane_id] = script
        window.eval_js(f"window.omniaSettings.openPane({json.dumps(pane_id)});")

    def embed(self, data: dict[str, Any]) -> Any:
        """A message from the page drawn in a settings pane's frame, answered by that page."""
        window = self._window
        return window._frames.answer(
            str(data.get("id", "")), str(data.get("message", ""))
        )

    @staticmethod
    def omnia_pane(pane_id: str) -> Optional[OmniaPane]:
        """The pane of the whole add-on ``pane_id`` names (Sync), or None."""
        return next((pane for pane in OMNIA_PANES if pane.id == pane_id), None)

    @staticmethod
    def category_pane(pane_id: str) -> Optional[OmniaPane]:
        """A category's own pane ``pane_id`` names (Samples, the two Features), or None."""
        return next(
            (
                pane
                for pane in (SAMPLES_PANE, SAMPLE_FEATURES_PANE, AI_FEATURES_PANE)
                if pane.id == pane_id
            ),
            None,
        )


class LastPane:
    """The pane the window was last on, kept in Anki's per-profile state."""

    @staticmethod
    def remembered() -> str:
        """The pane the window was last on in this profile, or "" (the overview)."""
        profile = LastPane._profile()
        return str(profile.get(_LAST_PANE, "")) if profile is not None else ""

    @staticmethod
    def remember(pane: str) -> None:
        """Keep ``pane`` as the one to reopen on; a missing profile keeps nothing."""
        profile = LastPane._profile()
        if profile is not None:
            profile[_LAST_PANE] = pane

    @staticmethod
    def _profile() -> Optional[dict[str, Any]]:
        """Anki's state for the open profile, saved by Anki when the profile closes."""
        from aqt import mw

        profile = getattr(getattr(mw, "pm", None), "profile", None)
        return profile if isinstance(profile, dict) else None

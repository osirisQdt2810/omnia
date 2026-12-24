"""The Assistant's pane: thin glue between its page and its session.

The Assistant is not a plugin (ADR-047): no card, no switch, no sidebar item. Its pane
(``omnia:assistant``) opens from a button on the sidebar's Omnia row, beside Sync, and draws this
page in its frame (``gui/shell/kit/embedded``). Everything that decides anything is in ``core/intelligence/assistant``;
the conversation is :class:`~.session.AssistantSession`'s, which outlives this page; this answers
the page's ops and pushes the session's events into it.

The ops: ``ask``, ``stop``, ``new-conversation``, ``conversations`` (the saved ones, for the
History popover), ``open-conversation`` and ``delete-conversation`` (one of them), ``bookmark``
(the open one, or not), ``source`` (a cited section, for the reader),
``source-link`` (a link in the reader), ``open-in-pane``, ``open-guide`` (the Assistant's own
guide), ``open-ai-settings``, ``share-setup`` ("Use my collection"), ``include-cards``
("Let the Assistant read my cards"), ``browse-deck`` (a deck an answer's collection facts or
deck sources describe, in Anki's Browse window), ``browse-note`` (a note an answer cites, in
Browse), ``manual-link`` (a link in an answer: only Anki's manual opens), ``mic`` and
``mic-cancel`` (a spoken question; ``mic-stop``, Esc, ends a live one keeping its words),
``models`` and ``save-ai-choice`` (its Model section: which text model answers and which speech
recognition the microphone uses, ADR-048, and its "Live transcription" switch, ADR-120:
``live-transcription``), ``model-chip`` (the name the composer's Model chip shows),
``quick-asks``, ``save-quick-asks``, ``ask-shortcut`` and ``card-button`` (its Quick asks view,
:class:`~.quick_asks.QuickAskEditor`). Only loaded inside Anki; Qt is touched only through the host and lazily.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import CONSUMER, NEEDS_SETUP
from omnia.core.language import i18n
from omnia.core.language.guides import GuideCatalog
from omnia.core.language.i18n import t
from omnia.core.registry import get_registered
from omnia.gui.shell.assistant.document import AssistantDocument
from omnia.gui.shell.assistant.quick_asks import QuickAskEditor
from omnia.gui.shell.assistant.session import AssistantSession
from omnia.gui.shell.assistant.source_reader import SourceReader
from omnia.gui.shell.assistant.voice import ComposerMic, LiveTranscription
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels

logger = get_logger("assistant")

#: The AI settings' pane, opened on Local models (where omnia-infer is installed or restarted).
_AI_SETTINGS = (
    "settings:AI",
    "window.aiSettings && window.aiSettings.showTab('runtimes');",
)
#: The Assistant's own guide, under the guidance root.
_GUIDE = "assistant/README.md"


class AssistantPage(EmbeddedPage):
    """The Assistant's page in its pane (see the module docstring).

    Args:
        session: The window's conversation.
        host: Where the page is drawn (its pushes, other panes, guides).
        repo: The configuration its Model section reads and writes (``[ai_presets]``).
        catalog: The bundled guides (the shipped ones by default).
    """

    def __init__(
        self,
        session: AssistantSession,
        host: FrameHost,
        *,
        repo: Any,
        catalog: GuideCatalog | None = None,
    ) -> None:
        self._session = session
        self._host = host
        self._catalog = catalog or GuideCatalog(GuideCatalog.default_root())
        self._reader = SourceReader(self._catalog, services.lookup, get_registered())
        # Kept: a bound method is a new object at every access, and detach compares.
        self._listener = self._push
        self._live = LiveTranscription(
            lambda: session.settings.live_transcription(), session.live_speech
        )
        self._mic = ComposerMic(
            self._transcriber,
            self._listener,
            live=self._live,
            streamer=session.live_speech,
        )
        # Its Model section: the Assistant's own choices, stored as a consumer's (ADR-048).
        self._repo = repo
        self._models = FeatureModels.of(CONSUMER)
        self._asks = QuickAskEditor(repo, self._listener, parent=host.parent_widget)
        session.attach(self._listener)
        session.warm()
        self._live.refresh()

    def html(self) -> str:
        """The page, on the thread as the session has it, its Model chip named."""
        from aqt.theme import theme_manager

        state = {**self._session.state(), "model": self._on_model_chip({})}
        return AssistantDocument.document(state, dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """The page's ops."""
        return {
            "ask": self._on_ask,
            "stop": lambda _data: self._session.stop(),
            "new-conversation": lambda _data: self._session.new_conversation(),
            "conversations": lambda _data: self._session.conversations(),
            "open-conversation": self._on_open_conversation,
            "delete-conversation": self._on_delete_conversation,
            "bookmark": lambda data: self._session.bookmark(data.get("on") is True),
            "source": self._on_source,
            "source-link": self._on_source_link,
            "open-in-pane": self._on_open_in_pane,
            "open-guide": self._on_open_guide,
            "open-ai-settings": self._on_open_ai_settings,
            "share-setup": self._on_share_setup,
            "include-cards": self._on_include_cards,
            "browse-deck": self._on_browse_deck,
            "browse-note": self._on_browse_note,
            "manual-link": self._on_manual_link,
            "mic": lambda _data: self._mic.press(),
            "mic-cancel": lambda _data: self._mic.cancel(),
            "mic-stop": lambda _data: self._mic.stop(),
            "live-transcription": self._on_live_transcription,
            "quick-asks": self._asks.payload,
            "save-quick-asks": self._asks.save,
            "ask-shortcut": self._asks.record_shortcut,
            "card-button": self._asks.set_button,
            "models": self._on_models,
            "model-chip": self._on_model_chip,
            "save-ai-choice": self._on_save_ai_choice,
            "endpoint-models": self._on_endpoint_models,
        }

    def close(self) -> None:
        """The frame is going: the session keeps the thread; a spoken question is dropped."""
        self._session.detach(self._listener)
        self._mic.cancel()

    # --- ops ------------------------------------------------------------------------------
    def _on_ask(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._session.ask(str(data.get("text", ""))[:2000])

    def _on_open_conversation(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._session.open_conversation(str(data.get("id", ""))[:64])

    def _on_delete_conversation(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._session.delete_conversation(str(data.get("id", ""))[:64])

    def _on_source(self, data: dict[str, Any]) -> dict[str, Any]:
        ref = data.get("ref")
        if not isinstance(ref, dict):
            return {}
        return self._reader.payload(
            ref, i18n.language(), str(data.get("language", "") or "")
        )

    def _on_source_link(self, data: dict[str, Any]) -> dict[str, Any]:
        current = data.get("current")
        if not isinstance(current, dict):
            return {}
        found = self._reader.follow(current, str(data.get("href", "")), i18n.language())
        external = found.get("external")
        if external:
            self._open_url(str(external))
            return {}
        return found

    def _on_open_in_pane(self, data: dict[str, Any]) -> None:
        target = self._reader.pane(str(data.get("kind", "")), str(data.get("key", "")))
        if target is None:
            return
        where, what = target
        if where == "plugin":
            if self._host.show_guide is not None:
                self._host.show_guide(what)
            return
        if self._host.open_pane is not None:
            self._host.open_pane(where, what)

    def _on_open_guide(self, _data: dict[str, Any]) -> dict[str, Any]:
        return self._reader.payload(
            {"kind": "guide", "key": "assistant", "path": _GUIDE, "section": 0},
            i18n.language(),
        )

    def _on_open_ai_settings(self, _data: dict[str, Any]) -> None:
        if self._host.open_pane is not None:
            self._host.open_pane(*_AI_SETTINGS)

    def _on_models(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Its Model section, read afresh: Omnia's default may have changed in AI settings;
        with the "Live transcription" switch and what it decides now."""
        if self._models is None:
            return {}
        return {**self._models.payload(self._repo), "live": self._live.payload()}

    def _on_live_transcription(self, data: dict[str, Any]) -> dict[str, Any]:
        """Turn "Live transcription" on or off; answer with the switch as it is now."""
        self._session.settings.set_live_transcription(data.get("on") is True)
        return self._live.payload()

    def _on_model_chip(self, _data: dict[str, Any]) -> dict[str, str]:
        """The Model chip: the model the next question goes to, by name, and its tooltip."""
        try:
            pick = self._session.model_pick()
        # Boundary: a chip that cannot name the model still opens the Model section.
        except Exception:
            logger.exception("assistant: could not name the model for its chip")
            pick = None
        if pick is None or pick.state == NEEDS_SETUP:
            name = t("Choose a model", "Chọn model")
            full = name
        else:
            name = (
                pick.model or pick.label or t("Omnia’s default", "Mặc định của Omnia")
            )
            full = " · ".join(part for part in (pick.label, pick.model) if part) or name
        return {
            "name": name,
            "title": t(
                "Model: {model}. Choose the text model that answers and the speech "
                "recognition the microphone uses.",
                "Model: {model}. Chọn model văn bản trả lời và nhận dạng giọng nói cho "
                "micro.",
                model=full,
            ),
        }

    def _on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models for its Model section's pickers (pushed back)."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        return ModelListRequest(self._repo.llm_settings, self._host.eval_js)(data)

    def _on_save_ai_choice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one of its model choices; answer with the section as stored now. A new speech
        model is asked, off the Qt thread, whether it transcribes live."""
        if self._models is None:
            return {}
        saved = self._models.save(self._repo, data)
        if data.get("kind") == "stt":
            self._live.refresh()
        return {**saved, "live": self._live.payload()}

    def _on_share_setup(self, data: dict[str, Any]) -> None:
        self._session.settings.set_share_setup(bool(data.get("on")))

    def _on_include_cards(self, data: dict[str, Any]) -> None:
        self._session.settings.set_include_cards(bool(data.get("on")))

    def _on_browse_deck(self, data: dict[str, Any]) -> None:
        self._session.browse(str(data.get("deck", ""))[:500])

    def _on_browse_note(self, data: dict[str, Any]) -> None:
        self._session.browse_note(str(data.get("note", ""))[:30])

    def _on_manual_link(self, data: dict[str, Any]) -> None:
        href = str(data.get("href", ""))
        if self._session.service.allows_link(href):
            self._open_url(href)
        else:
            logger.warning("assistant: refused a link that is not Anki's manual")

    # --- glue -----------------------------------------------------------------------------
    def _transcriber(self) -> Any:
        return self._session.speech()

    def _push(self, method: str, payload: dict[str, Any]) -> None:
        self._host.eval_js(
            f"window.omniaAssistant && window.omniaAssistant.{method}("
            f"{json.dumps(payload)});"
        )

    @staticmethod
    def _open_url(url: str) -> None:
        from omnia.core.system import anki_compat

        anki_compat.open_external_url(url)

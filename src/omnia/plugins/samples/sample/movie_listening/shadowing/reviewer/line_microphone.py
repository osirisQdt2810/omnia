"""The microphone of the card's Shadowing tab (:class:`LineMicrophone`).

The page (``gui/samples/sample/movie_listening/shadowing/web/microphone.js``) sends the line to be
said; Voice Answer's spoken practice, found by name while it is on (ADR-019), listens on the
learner's own microphone and speech model; the words heard are pushed back. Nothing here grades.
Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

import omnia.gui.samples.sample.movie_listening.shadowing as _gui
from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, language, text_of, tr
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    ShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.judging import LineJudge

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("shadowing")

#: Voice Answer's spoken practice, and Auto Flip's runtime, asked for by name.
VOICE, AUTO_FLIP = "voice_answer.practice", "auto_flip.runtime"
#: Where the running reviewer is kept, so the stop finds the one that started.
RUNNING = "shadowing.microphone"
#: The longest line a page may send.
_MAX_LINE = 600

LABELS = {
    "say": Text("Say it", "Nói câu này"),
    "stop": Text("Done", "Xong"),
    "again": Text("Say it again", "Nói lại"),
    "listening": Text("Listening…", "Đang nghe…"),
    "hearing": Text("Checking…", "Đang kiểm tra…"),
    "nothing": Text("Nothing was heard.", "Không nghe thấy gì."),
    "heard": Text("Heard: {text}", "Đã nghe: {text}"),
    "no_voice": Text(
        "Turn on Voice Answer to have what you say checked.",
        "Hãy bật Voice Answer để được kiểm tra câu bạn nói.",
    ),
}


class LineMicrophone:
    """Hears the lines said on the cards the feature is on for.

    Args:
        feature_id: The feature's id: its ``pycmd`` namespace.
        scope: Where the feature is on, and its settings.
    """

    def __init__(self, feature_id: str, scope: FeatureScope) -> None:
        self._id = feature_id
        self._scope = scope
        settings = scope.settings
        self._settings = (
            settings if isinstance(settings, ShadowingSettings) else ShadowingSettings()
        )
        self._judge = LineJudge()
        self._ctx: Optional[PluginContext] = None
        # Bumped by every take and every card: a late word of an old one is dropped.
        self._take = 0

    # --- lifecycle --------------------------------------------------------------------------
    def attach(self, ctx: PluginContext) -> None:
        """Draw and route through ``ctx.web``."""
        self._ctx = ctx
        script = read_asset(_gui.__file__, "web", "microphone.js")
        ctx.web.add_asset(
            self._id,
            WebAsset(
                css=read_asset(_gui.__file__, "web", "microphone.css"),
                question_js=script,
                answer_js=script,
            ),
        )
        ctx.web.add_dynamic(self._id, on_question=self.side_js, on_answer=self.side_js)
        for op, handler in (
            ("listen", self.on_listen),
            ("stop", self.on_stop),
            ("cancel", self.on_cancel),
        ):
            ctx.web.add_handler(self._id, op, handler)
        anki_compat.subscribe_hook("reviewer_will_end", self.cancel)
        services.provide(RUNNING, self)

    def stop(self) -> None:
        """Undo :meth:`attach`."""
        if self._ctx is None:
            return
        self._ctx.web.remove(self._id)
        anki_compat.unsubscribe_hook("reviewer_will_end", self.cancel)
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        self.cancel()
        self._ctx = None

    @staticmethod
    def detach() -> None:
        """Stop the reviewer running now; harmless when none runs."""
        running = services.lookup(RUNNING)
        if isinstance(running, LineMicrophone):
            running.stop()

    # --- the page ---------------------------------------------------------------------------
    def side_js(self, card: Any) -> Optional[str]:
        """Start the page's part on a card the feature is on for."""
        self.cancel()
        if card is None or not self._scope.applies_to(
            anki_compat.card_note_type_name(card)
        ):
            return None
        start = {
            "card_id": int(card.id),
            "labels": {key: tr(text) for key, text in LABELS.items()},
            "lang": language(),
            "voice": self._practice() is not None,
            "auto": self._settings.listen_after_line,
        }
        return f"window.omniaShadowing.start({json.dumps(start)});"

    def on_listen(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Hear the learner say ``data["text"]``."""
        line = " ".join(str(data.get("text") or "").split())[:_MAX_LINE]
        practice, card = self._practice(), anki_compat.current_card()
        if practice is None:
            return {"ok": False, "error": tr(LABELS["no_voice"])}
        if not line or card is None or str(card.id) != str(data.get("card_id")):
            return {"ok": False, "error": ""}
        self.cancel()
        self._take += 1
        take = self._take
        self._hold_auto_flip()
        try:
            practice.listen(lambda update: self._heard(take, line, update))
        # Broad at this boundary: another feature's failure is a line said to the learner.
        except Exception as exc:
            logger.exception("shadowing: could not listen")
            return {"ok": False, "error": tr(text_of(exc))}
        return {"ok": True}

    def on_stop(self, _data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """The learner has finished the line: check what was said."""
        practice = self._practice()
        if practice is not None:
            practice.stop()
        return {"ok": True}

    def on_cancel(self, _data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """The learner moved to another line or tab."""
        self.cancel()
        return {"ok": True}

    def cancel(self, *_args: Any) -> None:
        """Drop the take in progress, with the microphone."""
        if not self._take:
            return
        self._take = 0
        practice = self._practice()
        if practice is not None:
            practice.cancel()

    # --- helpers ----------------------------------------------------------------------------
    def _heard(self, take: int, line: str, update: dict[str, Any]) -> None:
        if take != self._take:
            return
        shown: dict[str, Any] = {
            "phase": update.get("phase", ""),
            "done": bool(update.get("done")),
            "message": update.get("error") or update.get("note") or "",
        }
        text = " ".join(str(update.get("text") or "").split())
        if update.get("done"):
            # Over: a cancel after this has no microphone to close.
            self._take = 0
            if text:
                verdict = self._judge.judge(line, text)
                shown.update(
                    text=text,
                    percent=verdict.percent,
                    words=[
                        {"text": w.text, "ok": w.ok, "heard": w.heard}
                        for w in verdict.words
                    ],
                )
        anki_compat.reviewer_eval(
            "if (window.omniaShadowing) "
            f"{{ window.omniaShadowing.heard({json.dumps(shown)}); }}"
        )

    @staticmethod
    def _practice() -> Any:
        practice = services.lookup(VOICE)
        return practice if callable(getattr(practice, "listen", None)) else None

    @staticmethod
    def _hold_auto_flip() -> None:
        """Auto Flip leaves this card alone from now on: its learner is speaking."""
        hold = getattr(services.lookup(AUTO_FLIP), "hold", None)
        if callable(hold):
            hold()

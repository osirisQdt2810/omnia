"""Anki's real reviewer, on a freshly dealt synthetic card (:class:`ReviewerSurface`).

Each step goes through the entry point a learner's action reaches: Anki's own reviewer calls
(show the answer, Enter, an answer button, which the ease pipeline wraps), a shortcut's own
``QShortcut``, a Tools-menu action, a click in the card. The private reviewer calls are kept
here, in one place, so an Anki version that renames one breaks one file.

Voice Answer's take is real too, up to the microphone: the record shortcut starts the take, the
canned recorder hands over silence, the canned speech-to-text "hears" the shot's transcript,
and the feature checks it, flips the card and grades as it would for a voice. The Pronunciation
check's buttons are pressed through the ops they send (``pron_recheck``, ``pron_probe``,
``pron_say``, ``pron_retake``), and a step waits until the panel's slow step has finished.
"""

from __future__ import annotations

import json
import time
from typing import Any

from aqt.qt import QKeySequence, QRect, QShortcut

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.fakes import CannedServices
from scripts.dev.guide_shots.driver.page import PageScript, hide_tooltips, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import BAR, PAGE, Crop, Region, Step

#: Anki's main window, pinned for every reviewer picture (no wider than a picture may be).
WINDOW_SIZE = (960, 720)
#: Auto Flip's countdown ring (``plugins/reviewing/auto_flip/reviewer/countdown.py``).
_COUNTDOWN = "omnia-autoflip-timer"
#: Holds the ring still at ``left`` of ``total`` seconds.
_FREEZE_COUNTDOWN = """(function(left, total){
  var timers = window.__omniaAutoflipTimers || {};
  Object.keys(timers).forEach(function(k){ clearInterval(timers[k]); delete timers[k]; });
  var box = document.getElementById(%s); if (!box) return false;
  var ring = box.querySelector('.omnia-ring'), label = box.querySelector('.omnia-secs');
  var circ = parseFloat(ring.getAttribute('stroke-dasharray'));
  ring.setAttribute('stroke-dashoffset', circ * (1 - Math.min(1, left / total)));
  label.textContent = left.toFixed(1);
  return true;
})(%s, %s)"""


class ReviewerSurface:
    """Opens the reviewer on a dealt deck, runs its steps, and frames it."""

    def __init__(self, mw: Any, manager: Any, canned: CannedServices) -> None:
        self._mw = mw
        self._manager = manager
        self._canned = canned
        self._card = PageScript(mw.reviewer.web)
        self._bar = PageScript(mw.reviewer.bottom.web)
        self._zoom_before = float(mw.reviewer.web.zoomFactor())

    def open(self, deck_id: int) -> None:
        """Study deck ``deck_id``: its first card, question side."""
        mw = self._mw
        mw.resize(*WINDOW_SIZE)
        mw.col.decks.select(deck_id)
        mw.moveToState("overview")
        pump(300)
        mw.moveToState("review")
        self._until(
            lambda: mw.reviewer.card is not None and mw.reviewer.state == "question"
        )
        self._card.wait_for("document.getElementById('qa') && qa.innerHTML.length > 0")
        pump(700)

    def steps(self) -> StepRunner:
        """The runner for the reviewer's steps, generic and its own."""
        return StepRunner(
            {PAGE: self._card, BAR: self._bar},
            {
                "show_answer": self._show_answer,
                "type": self._type,
                "enter": lambda _step: self._enter(),
                "answer": self._answer,
                "menu": self._menu,
                "record": lambda _step: self._record(),
                "speak": self._speak,
                "pronunciation": lambda _step: self._pronunciation(),
                "recheck": self._recheck,
                "probe": lambda _step: self._check_op("pron_probe", {}, reveal=True),
                "retake": self._retake,
                "say": self._say,
                "zoom": self._zoom,
                "freeze_countdown": self._freeze_countdown,
            },
        )

    def framing(self, crop: Crop) -> Framing:
        """The main window, its reviewer area, the card, the bar, or one element."""
        mw = self._mw
        # Anki dims the card to 30% when an operation (a Memory Stages sweep) lands while the
        # main window lacks the focus, and undims it at the next focus. Offscreen it never has
        # the focus; a learner's window does, and never shows the dimmed card.
        mw.fade_in_webview()
        pump(100)
        pages = [self._card, self._bar]
        area = mw.form.centralwidget
        if crop.region is Region.WINDOW:
            return Framing(widget=mw, pages=pages)
        if crop.region is Region.REVIEWER:
            return Framing(widget=area, rect=self._padded(area.rect(), 0), pages=pages)
        if crop.region in (Region.CARD, Region.BAR):
            view = (
                mw.reviewer.web
                if crop.region is Region.CARD
                else mw.reviewer.bottom.web
            )
            rect = QRect(view.mapTo(area, view.rect().topLeft()), view.size())
            return Framing(widget=area, rect=self._padded(rect, crop.pad), pages=pages)
        page = self._bar if crop.within == BAR else self._card
        box = page.box(crop.selector)
        if box is None:
            raise LookupError(f"nothing matches {crop.selector!r}")
        view = page.view
        zoom = view.zoomFactor()
        origin = view.mapTo(area, view.rect().topLeft())
        x, y, width, height = (value * zoom for value in box)
        rect = QRect(
            round(origin.x() + x), round(origin.y() + y), round(width), round(height)
        )
        return Framing(widget=area, rect=self._padded(rect, crop.pad), pages=pages)

    def close(self) -> None:
        """Leave the reviewer for the deck list, its zoom as Anki had it."""
        self._mw.reviewer.web.setZoomFactor(self._zoom_before)
        self._mw.moveToState("deckBrowser")
        pump(300)

    # --- steps ------------------------------------------------------------------------
    def _show_answer(self, _step: Step) -> None:
        self._mw.reviewer._showAnswer()
        self._until(lambda: self._mw.reviewer.state == "answer")
        pump(800)

    def _type(self, step: Step) -> None:
        text = json.dumps(str(step.arg("text")))
        self._card.run(
            f"(function(){{var b=document.getElementById('typeans');if(!b)return false;"
            f"b.value={text};b.dispatchEvent(new Event('input',{{bubbles:true}}));"
            f"return true;}})()"
        )
        pump(200)

    def _enter(self) -> None:
        self._mw.reviewer.onEnterKey()
        pump(800)

    def _answer(self, step: Step) -> None:
        card = self._mw.reviewer.card
        # Through the class attribute the ease pipeline wraps, as an answer button is.
        self._mw.reviewer._answerCard(int(step.arg("ease")))
        self._until(lambda: self._mw.reviewer.card is not card)
        self._card.wait_for("document.getElementById('qa') && qa.innerHTML.length > 0")
        pump(800)

    def _menu(self, step: Step) -> None:
        """Trigger one of Omnia's commands, named by its shortcut, or by the text or the English
        label it has in the Tools menu.

        The shortcut and the English label name it in every language, so one list serves the
        EN and the VI pictures; the shortcut on every system too, and it alone names a command the
        menu does not list.
        """
        from omnia.core.system.anki_compat import ui as anki_ui

        wanted = str(step.arg("action"))
        for action in (*self._mw.form.menuTools.actions(), *self._mw.actions()):
            names = {action.text(), action.shortcut().toString()}
            # Omnia keeps each entry's label pair to relabel it; its str is the English.
            names.add(str(anki_ui._tools_labels.get(action, "")))
            if wanted in names:
                hide_tooltips()  # the action's own tooltip replaces any older one
                action.trigger()
                pump(600)
                return
        raise LookupError(f"no command {wanted!r} in the Tools menu or by shortcut")

    def _record(self) -> None:
        """Voice Answer's record shortcut, pressed once: a take starts (or stops)."""
        settings = self._manager.config.feature_settings("voice_answer")
        self._press(str(settings.shortcut))
        pump(400)

    def _speak(self, step: Step) -> None:
        """Say the shot's transcript: start a take if none runs, then stop it and wait.

        ``recheck`` and ``voice`` say what a stronger model hears in the same take, and what
        the model hears when the synthetic voice reads the expected answer.
        """
        self._canned.hear_step(step)
        controller = self._voice_controller()
        if controller.phase != "recording":
            self._record()
        self._record()
        self._until(lambda: controller.phase == "idle", timeout_s=20)
        pump(1200)

    def _pronunciation(self) -> None:
        """Open the Pronunciation check from its 🗣 in the bottom bar."""
        self._bar.click("[data-plugin='voice_answer.pron']")
        self._card.wait_for("document.getElementById('omnia-pron-panel')")
        pump(1500)
        self._card.run(
            "document.getElementById('omnia-pron-panel').scrollIntoView({block: 'start'})"
        )
        pump(300)

    def _recheck(self, step: Step) -> None:
        """Re-check the take; with no ``provider``/``model``, the one chosen in the settings."""
        self._check_op(
            "pron_recheck",
            {"provider": step.arg("provider", ""), "model": step.arg("model", "")},
            reveal=True,
        )

    def _retake(self, step: Step) -> None:
        """↻ Try again: a new take of ``transcript``, started and stopped from the panel."""
        self._canned.hear_step(step)
        self._send("pron_retake", {})
        pump(400)
        self._check_op("pron_retake", {})

    def _say(self, step: Step) -> None:
        """🔊: ``text`` (by default the whole expected answer) in the configured voice."""
        text = step.arg("text") or self._check_state().expected
        self._check_op("pron_say", {"text": str(text)})

    def _check_op(self, op: str, data: dict[str, Any], *, reveal: bool = False) -> None:
        """Send one of the Pronunciation check's ops as its button does; wait for its result.

        Args:
            reveal: Bring the panel's end into view, where the result is added.
        """
        self._send(op, data)
        pump(300)
        self._until(lambda: not self._check_state().busy, timeout_s=20)
        pump(1200)
        if reveal:
            self._card.run(
                "document.getElementById('omnia-pron-panel')"
                ".scrollIntoView({block: 'end'})"
            )
            pump(300)

    def _zoom(self, step: Step) -> None:
        """Draw the card at ``percent`` of its size."""
        self._mw.reviewer.web.setZoomFactor(int(step.arg("percent")) / 100)
        pump(500)

    def _freeze_countdown(self, step: Step) -> None:
        """Stop Auto Flip's ring at ``seconds`` left of this side's delay.

        The ring counts down by the clock, so where it stands at the grab moves from run to
        run; held still, the picture is the same every time.
        """
        settings = self._manager.config.feature_settings("auto_flip")
        total = float(
            settings.delay_answer_seconds
            if self._mw.reviewer.state == "answer"
            else settings.delay_question_seconds
        )
        script = _FREEZE_COUNTDOWN % (
            json.dumps(_COUNTDOWN),
            step.arg("seconds"),
            total,
        )
        if not self._card.run(script):
            raise LookupError("no Auto Flip countdown on the card")

    # --- helpers ----------------------------------------------------------------------
    def _send(self, op: str, data: dict[str, Any]) -> None:
        """Send one of the Pronunciation check's ops as its button does."""
        message = json.dumps({"plugin": "voice_answer", "op": op, "data": data})
        self._card.run(f"pycmd({json.dumps('omnia:' + message)}); true")

    def _press(self, keys: str) -> None:
        """Fire the reviewer shortcut bound to ``keys``, through its own ``QShortcut``."""
        wanted = QKeySequence(keys).toString()
        for shortcut in self._mw.findChildren(QShortcut):
            if shortcut.isEnabled() and shortcut.key().toString() == wanted:
                shortcut.activated.emit()
                return
        raise LookupError(f"no shortcut is bound to {keys!r}")

    def _check_state(self) -> Any:
        """The Pronunciation check of the take on screen (its ``busy``, its ``expected``)."""
        check = getattr(self._manager.component("voice_answer"), "_check", None)
        state = getattr(check, "_check", None)
        if state is None:
            raise LookupError(
                "no take of this card is kept for the Pronunciation check"
            )
        return state

    def _voice_controller(self) -> Any:
        plugin = self._manager.component("voice_answer")
        controller = getattr(plugin, "_controller", None)
        if controller is None:
            raise LookupError("Voice Answer is not on for this shot")
        return controller

    def _padded(self, rect: QRect, pad: int) -> QRect:
        return rect.adjusted(-pad, -pad, pad, pad)

    @staticmethod
    def _until(condition: Any, timeout_s: float = 10.0) -> None:
        deadline = time.monotonic() + timeout_s
        while not condition():
            if time.monotonic() > deadline:
                raise TimeoutError("the reviewer did not get there in time")
            pump(100)

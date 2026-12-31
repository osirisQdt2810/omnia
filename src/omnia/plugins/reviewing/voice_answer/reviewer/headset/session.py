"""What Voice Answer does about a Bluetooth headset that is both its microphone and the speakers,
over one review session (:class:`HeadsetSession`).

Such a headset switches to its call profile when its microphone opens and back when it closes,
and whatever plays during a switch loses its start. The Bluetooth headset setting (this
computer's, ``listening.input_fields``) picks what is done:

* **Wait for the switch** (the default): each time the take's microphone closes (the recorder's and the live
  stream's ``on_close``), the next audio waits until the headset is seen back in its music
  profile, plus a short margin
  (:class:`~omnia.core.intelligence.speech.audio.headset.AudioSettle`): Anki's next clips start
  after a silence cut at that moment, whoever plays them (the verdict, the side's own sounds,
  the items said aloud), and the template's own HTML5 audio is held by the page's media watcher
  until then. No switch seen, no wait. Between two takes the headset is kept playing, a sound
  without a sound in the page (:class:`~.quiet_sound.QuietSound`): one that stopped as the back
  showed took four seconds to play its audio.
* **Keep the mic open**: one input stream, opened as the session's first card shows and kept
  open (its sound dropped) until the session ends, so the headset stays in its call profile and
  never switches between takes. The first card's audio waits through that one switch the same
  way, until the headset is seen in its call profile. A stream Qt stops (the switch itself can)
  is opened again, a few times at most.

A session runs from the first side the reviewer shows to ``reviewer_will_end`` (the reviewer
closing, or Anki going to the deck list), or to the feature switching off (a setting changed):
whether the microphone and the speakers are one headset is looked up once, as it starts, and
when they are not, nothing is done: no wrap of Anki's player, no hook of it, no page script.
With one, the player's wrap adds nothing until a switch is seen.

Whether a side may listen while its own audio plays (the back, TODO 77; the question, TODO 79)
is asked here too, as each side is shown (:meth:`HeadsetSession.private_output`): only when the
sound goes to headphones and opening the microphone for a take switches nothing (another
microphone, or Keep the mic open).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.headset import AudioSettle, HeadsetProbe
from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.reviewer.media_watch import MediaWatch
from omnia.plugins.reviewing.voice_answer.listening.input_fields import (
    HEADSET_KEEP_OPEN,
    HEADSET_WAIT,
)
from omnia.plugins.reviewing.voice_answer.reviewer.headset.quiet_sound import QuietSound

logger = get_logger("voice_answer")

#: Who the page's hold is registered as with the web injector (beside Voice Answer's own).
PAGE_OWNER = "voice_answer.headset"
#: How often a stream Qt stopped is opened again in one session, and after how long.
_REOPENS = 3
_REOPEN_MS = 1000


def _drop(_chunk: bytes) -> None:
    """The kept stream's sound: nothing listens to it."""


class HeadsetSession:
    """Runs the Bluetooth headset setting over one review session.

    Args:
        mode: The setting (``wait`` or ``keep_open``; ``""``, the session before the feature
            is enabled, does nothing).
        microphone: This computer's microphone's name (``""``: the system default), read as a
            session starts.
        settle: Holds the audio after a switch (None: nothing is done).
        keeper: The stream kept open in ``keep_open`` (a ``LiveMicInput``; None: none).
        web: The web injector the page's hold is registered with (None: the page is not held).
        run_js: Runs a script in the reviewer webview.
        timer: ``(milliseconds, callback)``, a one-shot timer on the main thread.
        probe: Tells the headset the microphone and the speakers are.
    """

    def __init__(
        self,
        mode: str = "",
        microphone: Callable[[], str] = lambda: "",
        *,
        settle: Optional[AudioSettle] = None,
        keeper: Any = None,
        web: Any = None,
        run_js: Callable[[str], None] = lambda _js: None,
        timer: Callable[[int, Callable[[], None]], None] = lambda _ms, _then: None,
        probe: Optional[HeadsetProbe] = None,
    ) -> None:
        self._mode = mode
        self._microphone = microphone
        self._settle = settle if mode in (HEADSET_WAIT, HEADSET_KEEP_OPEN) else None
        self._keeper = keeper if mode == HEADSET_KEEP_OPEN else None
        self._web = web
        self._run_js = run_js
        self._timer = timer
        self._probe = probe or HeadsetProbe()
        #: The headset the running session found (``""``: none, or no session).
        self.headset = ""
        self._running = False
        self._reopens = 0
        # Whether the page may still hold the template's audio for this session.
        self._page_held = False
        if self._settle is not None:
            self._settle.when_settled(self._page_release)

    @classmethod
    def of(
        cls,
        settings: Any,
        microphone: Any,
        bridge: Any,
        web: Any,
        user_files: Path,
    ) -> HeadsetSession:
        """The session ``settings`` ask for, on ``microphone`` (whose ``name`` is read as it
        starts): Keep the mic open, or else Wait for the switch."""
        keep = str(settings.bluetooth_headset) == HEADSET_KEEP_OPEN
        mode = HEADSET_KEEP_OPEN if keep else HEADSET_WAIT

        def name() -> str:
            return str(microphone.name)

        return cls(
            mode,
            name,
            settle=AudioSettle(user_files / "voice_answer", bridge.single_shot),
            keeper=LiveMicInput(device=name) if mode == HEADSET_KEEP_OPEN else None,
            web=web,
            run_js=bridge.eval,
            timer=bridge.single_shot,
        )

    @property
    def settle(self) -> Optional[AudioSettle]:
        """What holds the audio after a switch (None: no session): a feature putting clips in
        front of a side's sounds asks it for the silence first."""
        return self._settle

    def hooks(self) -> list[tuple[str, Callable[..., Any]]]:
        """``(hook, callback)`` pairs the plugin subscribes with its own (none without a
        session)."""
        if self._settle is None:
            return []
        return [
            ("reviewer_will_play_question_sounds", self.on_side),
            ("reviewer_will_play_answer_sounds", self.on_side),
            ("reviewer_will_end", self.end),
        ]

    def on_side(self, *_args: Any) -> None:
        """A side is about to play its audio: the session starts with its first one; later,
        what the page held of the side before is dropped, and a kept stream Qt stopped is
        opened again."""
        if not self._running:
            self._start()
            return
        self._drop_page_hold()
        if self.headset:
            self._keep()

    def private_output(self) -> bool:
        """Whether the sound goes to headphones the microphone cannot hear, and a take opening
        the microphone switches nothing (another microphone, or Keep the mic open), read now;
        not when the devices cannot be read."""
        why = self._probe.listen_over(
            self._microphone(), kept_open=self._mode == HEADSET_KEEP_OPEN
        )
        logger.info(
            "voice_answer: listening over the audio: %s",
            "yes" if why == "" else f"no ({why or 'the devices cannot be read'})",
        )
        return why == ""

    def mic_closed(self) -> None:
        """A take's microphone closed: with Wait, the next audio waits for the switch back."""
        if self._mode == HEADSET_WAIT and self.headset and self._settle is not None:
            self._settle.mic_closed()

    def page_js(self, _card: Any) -> str:
        """A side's script: the headset kept playing, and the template's own audio held while
        it switches."""
        script = self._settle.page_hold() if self._settle is not None else ""
        self._page_held = self._page_held or bool(script)
        return "\n".join(filter(None, (self._quiet_js(), script)))

    def _quiet_js(self) -> str:
        """What keeps the headset playing (``""``: the microphone kept open does)."""
        waits = self._mode == HEADSET_WAIT and self.headset
        return QuietSound.start() if waits else ""

    def end(self, *_args: Any) -> None:
        """The session is over: the kept stream closes, nothing more is held, and what the
        page still holds is dropped. Safe when none runs."""
        if self._quiet_js():
            self._run_js(QuietSound.stop())
        self._running = False
        self.headset = ""
        self._reopens = 0
        if self._keeper is not None:
            self._keeper.stop()
        if self._settle is not None:
            self._settle.uninstall()
        if self._web is not None:
            self._web.remove(PAGE_OWNER)
        self._drop_page_hold()

    def _start(self) -> None:
        """Look for the shared headset once; with one, hold the audio (and keep the stream)."""
        self._running = True
        if self._settle is None:
            return
        self.headset = self._probe.shared(self._microphone()) or ""
        if not self.headset:
            logger.info(
                "voice_answer: the microphone and the speakers are not one Bluetooth "
                "headset: nothing to do"
            )
            return
        logger.info(
            "voice_answer: %r is the microphone and the speakers (%s)",
            self.headset,
            self._mode,
        )
        self._settle.install()
        if self._web is not None:
            self._web.add_dynamic(
                PAGE_OWNER, on_question=self.page_js, on_answer=self.page_js
            )
        if quiet := self._quiet_js():
            self._run_js(quiet)  # from the first side: its own script has run by now
        self._keep()

    def _keep(self) -> None:
        """Open the kept stream when it is not (Keep the mic open); its opening switches the
        headset, so the audio that follows waits as after a take."""
        if self._keeper is None or self._keeper.active:
            return
        try:
            self._keeper.start(_drop, self._stopped)
        # Boundary: whatever opening the microphone raises costs the keeping, never the review.
        except Exception:
            logger.exception("voice_answer: could not keep the microphone open")
            return
        if self._settle is not None:
            self._settle.mic_opened()

    def _stopped(self, why: str) -> None:
        """Qt stopped the kept stream (main thread): it is opened again, a few times at most."""
        logger.warning("voice_answer: the microphone kept open stopped (%s)", why)
        if self._running and self._reopens < _REOPENS:
            self._reopens += 1
            self._timer(_REOPEN_MS, self._reopen)

    def _reopen(self) -> None:
        if self._running and self.headset:
            self._keep()

    def _page_release(self) -> None:
        """The headset has switched: the template's plays it held may go."""
        if self._page_held:
            self._page_held = False
            self._run_js(AudioSettle.page_release())

    def _drop_page_hold(self) -> None:
        """Drop what the page holds for this session (a new side, or the reviewer closing)."""
        if self._page_held:
            self._page_held = False
            self._run_js(MediaWatch.cancel_script())

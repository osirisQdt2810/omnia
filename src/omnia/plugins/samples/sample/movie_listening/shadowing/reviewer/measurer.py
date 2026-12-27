"""Hears a take of a line and tells its page what it came to: :class:`TakeMeasurer`.

The words first, from the card's own speech model, sent no prompt: a model told the line would hear
the line. The sounds, when a sounds model is chosen, at the same time and shown as soon as they are
there. Published by name (:data:`MEASURER`), so that a line said while Voice Answer listens is
measured the same way: whoever asks the lines hands its recording over.

The page is told ``{type: "take", index, state, …}``: ``measuring``; ``result`` with the
:class:`~..measuring.TakeResult` and ``right``, ``pending`` while the sounds are still to come;
``failed`` with ``error``. Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.core.intelligence.speech.pronunciation.phonemes import (
    SoundCheck,
    SoundComparison,
)
from omnia.core.language.i18n import message_of
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    SceneShadowingNoteType,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import (
    SpokenLine,
    TakeResult,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

logger = get_logger("sample_library")

#: The name it is published under: ``measure(card, index, take)``.
MEASURER = "spoken_take.measurer"
#: Voice Answer's spoken practice, by name (ADR-019): the microphone, the card's speech model and
#: its rule of what is right.
PRACTICE = "voice_answer.practice"
#: A film's lines are English.
LANGUAGE = "en"
#: Models used this lately are still loaded: a server lets one go after half an hour, or when
#: another needs its room.
WARM_FOR = 300.0
_WAV = "audio/wav"


class TakeMeasurer:
    """Measures one take at a time; a newer one makes the older one's results no news.

    Args:
        ctx: Where the sounds model comes from.
        link: The scene on screen.
        take: Holds the recording for as long as it may be played back.
    """

    def __init__(self, ctx: PluginContext, link: SceneLink, take: TakeFile) -> None:
        self._ctx = ctx
        self._link = link
        self._take = take
        #: When the models were last used, or woken (monotonic seconds).
        self._used = -WARM_FOR
        #: The line the page asks now, and its place among those it asks.
        self._line: Optional[SpokenLine] = None
        self._index = -1
        self._number = 0

    def publish(self) -> None:
        """Measure what others heard, too."""
        services.provide(MEASURER, self)

    def withdraw(self) -> None:
        """Stop, and forget the recording."""
        if services.lookup(MEASURER) is self:
            services.revoke(MEASURER)
        self.forget()

    def forget(self) -> None:
        """Another line, or another card: the recording is deleted, late results are no news."""
        self._number += 1
        self._line = None
        self._index = -1
        self._take.discard()

    def ask(self, index: int, line: Optional[SpokenLine]) -> None:
        """The page asks ``line`` now; the same one again keeps its recording."""
        if index != self._index or line is None:
            self.forget()
        self._index, self._line = index, line

    def wake(self, card: Any) -> None:
        """Have both models loaded: Shadowing is on screen, so a take is coming."""
        entry = self._link.entry(card)
        if (
            not isinstance(entry, SceneShadowingNoteType)
            or not entry.measures
            or time.monotonic() - self._used < WARM_FOR
        ):
            return
        self._used = time.monotonic()
        practice: Any = services.lookup(PRACTICE)
        wanted: list[Callable[[], Any]] = []
        if practice is not None:
            wanted.append(practice.model)
        if entry.hears_sounds:
            wanted.append(lambda: self.sounds_model(entry))
        for build in wanted:
            try:
                model = build()
            # Broad at this boundary: a model that cannot be built is told with the first take.
            except Exception as exc:
                logger.info("scene_shadowing: no model to wake: %s", exc)
                continue
            anki_compat.run_in_background(
                model.warm,
                on_success=lambda _none: None,
                on_failure=lambda exc: logger.info("scene_shadowing: %s", exc),
                uses_collection=False,
            )

    def measure(self, card: Any, index: int, take: bytes) -> None:
        """Keep ``take``, a recording of line ``index``, and tell the page how it was said."""
        entry = self._link.entry(card)
        line = self._line
        if (
            not isinstance(entry, SceneShadowingNoteType)
            or line is None
            or index != self._index
        ):
            return
        self._number += 1
        card_id = int(card.id)
        try:
            self._take.keep(take, owner=card_id)
        except OSError as exc:
            logger.warning("scene_shadowing: the take could not be kept: %s", exc)
        if not entry.measures:
            self._link.tell("take", index=index, state="kept")
            return
        self._used = time.monotonic()
        self._link.tell("take", index=index, state="measuring")
        _Hearing(self, card_id, index, line, self._number).start(take, entry)

    def news(self, card_id: int, number: int) -> bool:
        """Whether take ``number`` is still the last one, of the card on screen."""
        return number == self._number and self._link.shows(card_id)

    def tell(self, index: int, state: str, **more: Any) -> None:
        """Hand the page one message about its take."""
        self._link.tell("take", index=index, state=state, **more)

    def sounds_model(self, entry: SceneShadowingNoteType) -> Any:
        """The chosen sounds model."""
        return self._ctx.providers.stt(
            provider=entry.sounds_provider,
            model=entry.sounds_model,
            mode=entry.sounds_mode,
            sounds=True,
        )


class _Hearing:
    """One take on its way: its words and its sounds, whichever comes first."""

    def __init__(
        self,
        owner: TakeMeasurer,
        card_id: int,
        index: int,
        line: SpokenLine,
        number: int,
    ) -> None:
        self._owner = owner
        self._card_id = card_id
        self._index = index
        self._line = line
        self._number = number
        self._words: Optional[DetailedTranscript] = None
        self._check: Optional[SoundCheck] = None
        self._pending = False
        self._no_sounds = ""
        self._pace_counts = 1.0

    def start(self, take: bytes, entry: SceneShadowingNoteType) -> None:
        """Ask both models at once."""
        practice: Any = services.lookup(PRACTICE)
        try:
            words = practice.model()
        # Broad at this boundary: Voice Answer went off, or its model cannot be built (no key, a
        # deleted endpoint): the card says so.
        except Exception as exc:
            self._failed(exc)
            return
        self._pending = entry.hears_sounds
        self._pace_counts = entry.pace_counts
        self._run(
            lambda: words.transcribe_detailed(take, mime=_WAV, language=LANGUAGE),
            self._heard,
            self._failed,
        )
        if not entry.hears_sounds:
            return
        try:
            sounds = self._owner.sounds_model(entry)
        except Exception as exc:
            self._deaf(exc)
            return

        def listen() -> SoundCheck:
            heard = sounds.transcribe_phonemes(
                take, mime=_WAV, language=LANGUAGE, reference=self._line.text
            )
            return SoundComparison().compare(heard)

        self._run(listen, self._sounded, self._deaf)

    @staticmethod
    def _run(
        op: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[Exception], None],
    ) -> None:
        anki_compat.run_in_background(
            op, on_success=done, on_failure=failed, uses_collection=False
        )

    # --- what comes back --------------------------------------------------------------------
    def _heard(self, words: DetailedTranscript) -> None:
        self._words = words
        self._show()

    def _sounded(self, check: SoundCheck) -> None:
        self._check = check
        self._pending = False
        self._show()

    def _deaf(self, exc: Exception) -> None:
        """No sounds this time: the rest of the result stands without them."""
        logger.warning("scene_shadowing: no sounds: %s", exc)
        self._no_sounds = message_of(exc) or type(exc).__name__
        self._pending = False
        self._show()

    def _failed(self, exc: Exception) -> None:
        logger.warning("scene_shadowing: a take was not heard: %s", exc)
        if self._owner.news(self._card_id, self._number):
            self._owner.tell(
                self._index, "failed", error=message_of(exc) or type(exc).__name__
            )

    def _show(self) -> None:
        words = self._words
        if words is None or not self._owner.news(self._card_id, self._number):
            return
        if not words.text.strip():
            self._owner.tell(self._index, "nothing")
            return
        result = TakeResult(self._line, words.words, self._check, self._pace_counts)
        practice: Any = services.lookup(PRACTICE)
        self._owner.tell(
            self._index,
            "result",
            pending=self._pending,
            no_sounds=self._no_sounds,
            right=bool(
                practice is not None and practice.says(words.text, self._line.text)
            ),
            result=result.payload(),
        )

"""One take heard the way a check window's picks say, each result kept for the window's life
(no ``aqt``/``anki`` import).

Switching Words ↔ Sounds, the sounds model or the hint used to hear the whole take again (about
5 s each time). :class:`TakeListener` keeps what each model heard of the take, in two parts:

* the **words**, by ``(word model, prompt)``: what the grading model heard (with the hint's
  prompt, or none);
* the **sounds**, by ``(sounds model, expected text, language)``: what the sounds model heard
  against the expected answer.

A :class:`ListenRequest` names the parts a mode needs; a part already heard is reused, so going
back to a mode is instant, and Sounds after Words only asks the sounds model. A missing part is
heard off the Qt thread (the page's ``run_async``), never twice at once; the result reaches the
page only while its request is still the one the window wants (a later pick replaces it). A
sounds model that failed is said once, and asked again the next time it is wanted. Each part's
time is logged ("heard the sounds with … in 4812 ms"; "… from the window's results in 0 ms").

A new take (:meth:`TakeListener.reset`) forgets everything, and drops what was still on its way.
"""

from __future__ import annotations

import dataclasses
import time
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.pronunciation.check.report import Heard, HeardSounds
from omnia.core.intelligence.speech.pronunciation.modes.registry import MODES
from omnia.core.language.i18n import tr

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.pronunciation.modes import SoundsMode

logger = get_logger("pronunciation")

#: Runs ``op`` off the Qt thread: ``(op, on_success, on_failure, label)``.
RunAsync = Callable[..., None]


@dataclass(frozen=True)
class ListenRequest:
    """What one look at the take needs: the mode, its models, the take and what was meant.

    Attributes:
        mode: A :data:`MODES` id.
        words: The ``STTProvider`` that hears words.
        words_key: Who that is (provider, model), as the window's results are kept by.
        audio: The take.
        mime: Its type.
        language: The language spoken (``""``: the model detects it).
        expected: The text meant (``""``: nothing to line up).
        model: The word model asked for, named on a result whose reply names none.
        prompt: Sent to the word model (``""``: none, the hint is off).
        sounds: The sounds model's ``STTProvider`` (None: none picked, or Words mode).
        sounds_key: Who that is (provider, model, mode).
        label: What the progress says while a part downloads a model (None: nothing).
    """

    mode: str
    words: Any
    words_key: tuple[str, ...]
    audio: bytes
    mime: str
    language: str = ""
    expected: str = ""
    model: str = ""
    prompt: str = ""
    sounds: Optional[Any] = None
    sounds_key: tuple[str, ...] = ()
    label: Optional[str] = None

    @property
    def hears_sounds(self) -> bool:
        """Whether its mode needs the sounds too."""
        return MODES.create(self.mode).hears_sounds

    def word_part(self) -> Hashable:
        return ("words", self.words_key, self.prompt)

    def sound_part(self) -> Hashable:
        return ("sounds", self.sounds_key, self.expected, self.language)


@dataclass
class _Wanted:
    request: ListenRequest
    on_heard: Callable[[Heard], None]
    on_failed: Callable[[Exception], None]


class TakeListener:
    """Hears one take part by part, keeping each part for the window's life.

    Args:
        run_async: ``(op, on_success, on_failure, label)``, off the Qt thread; its callbacks
            come back on the Qt thread.
        clock: Seconds, for the log's timings.
        sounds_mode: Hears the sounds part.
    """

    def __init__(
        self,
        run_async: RunAsync,
        *,
        clock: Callable[[], float] = time.monotonic,
        sounds_mode: Optional[SoundsMode] = None,
    ) -> None:
        # The modes import this package's report: SoundsMode is read once they are loaded.
        from omnia.core.intelligence.speech.pronunciation.modes import SoundsMode

        self._run_async = run_async
        self._clock = clock
        self._sounds_mode = sounds_mode or SoundsMode()
        self._words: dict[Hashable, Heard] = {}
        self._sounds: dict[Hashable, HeardSounds] = {}
        self._busy: set[Hashable] = set()
        self._wanted: Optional[_Wanted] = None
        # Bumped by every new take: a part of the previous one is dropped on arrival.
        self._generation = 0

    def reset(self) -> None:
        """A new take: nothing is known of it, and nothing on its way is wanted."""
        self._generation += 1
        self._words.clear()
        self._sounds.clear()
        self._busy.clear()
        self._wanted = None

    def keep_words(self, words_key: tuple[str, ...], prompt: str, heard: Heard) -> None:
        """What a word model already heard of the take (the page transcribed it itself)."""
        self._words[("words", words_key, prompt)] = heard

    def knows_words(self, request: ListenRequest) -> bool:
        """Whether the words ``request`` needs were heard already (only its sounds wait)."""
        return request.word_part() in self._words

    def cached(self, request: ListenRequest) -> Optional[Heard]:
        """``request``'s result from the parts already heard, or None while one is missing."""
        words = self._words.get(request.word_part())
        if words is None:
            return None
        heard = words.against(request.expected, request.language)
        if not request.hears_sounds:
            return heard
        if request.sounds is None:
            from omnia.core.intelligence.speech.pronunciation.modes.sounds import (
                NO_SOUNDS_MODEL,
            )

            sounds: Optional[HeardSounds] = HeardSounds(error=tr(NO_SOUNDS_MODEL))
        else:
            sounds = self._sounds.get(request.sound_part())
        if sounds is None:
            return None
        return dataclasses.replace(heard, sounds=sounds)

    def listen(
        self,
        request: ListenRequest,
        on_heard: Callable[[Heard], None],
        on_failed: Callable[[Exception], None],
    ) -> Optional[Heard]:
        """``request``'s result at once when every part is known; else None, and the parts
        missing are heard: ``on_heard`` gets the result once they are (``on_failed`` the
        failure of one), unless another request is wanted by then."""
        sound_part = request.sound_part()
        failed = self._sounds.get(sound_part)
        if failed is not None and failed.error:
            del self._sounds[sound_part]  # asked again: a sounds model may be back
        started = self._clock()
        heard = self.cached(request)
        if heard is not None:
            self._wanted = None
            logger.info(
                "pronunciation: %s from the window's results in %d ms",
                request.mode,
                round((self._clock() - started) * 1000),
            )
            return heard
        self._wanted = _Wanted(request, on_heard, on_failed)
        self._hear_missing(request)
        return None

    def prefetch(self, request: ListenRequest) -> None:
        """Hear ``request``'s missing parts quietly, for a switch the window may make next."""
        self._hear_missing(request)

    # --- the parts ---------------------------------------------------------------------
    def _hear_missing(self, request: ListenRequest) -> None:
        word_part, sound_part = request.word_part(), request.sound_part()
        if word_part not in self._words and word_part not in self._busy:
            self._start(word_part, request, "the words", self._hear_words)
        if (
            request.hears_sounds
            and request.sounds is not None
            and sound_part not in self._sounds
            and sound_part not in self._busy
        ):
            self._start(sound_part, request, "the sounds", self._hear_sounds)

    def _start(
        self,
        part: Hashable,
        request: ListenRequest,
        what: str,
        hear: Callable[[ListenRequest], Any],
    ) -> None:
        generation, started = self._generation, self._clock()
        self._busy.add(part)

        def done(result: Any) -> None:
            if generation != self._generation:
                return
            self._busy.discard(part)
            words = part == request.word_part()
            (self._words if words else self._sounds)[part] = result
            # Named by its model: (provider, model[, mode]).
            who = (request.words_key if words else request.sounds_key)[1:2]
            logger.info(
                "pronunciation: heard %s with %s in %d ms",
                what,
                who[0] if who else "?",
                round((self._clock() - started) * 1000),
            )
            self._deliver()

        def failed(exc: Exception) -> None:
            if generation != self._generation:
                return
            self._busy.discard(part)
            logger.warning("pronunciation: hearing %s failed: %s", what, exc)
            wanted = self._wanted
            if wanted is not None and part in (
                wanted.request.word_part(),
                wanted.request.sound_part(),
            ):
                self._wanted = None
                wanted.on_failed(exc)

        self._run_async(lambda: hear(request), done, failed, request.label)

    @staticmethod
    def _hear_words(request: ListenRequest) -> Heard:
        """The take, word by word, by the word model (off the Qt thread)."""
        return Heard.listen(
            request.words,
            request.audio,
            request.mime,
            language=request.language,
            expected="",
            model=request.model,
            prompt=request.prompt,
        )

    def _hear_sounds(self, request: ListenRequest) -> HeardSounds:
        """The take's sounds, by the sounds model, against the text meant (off the Qt
        thread)."""
        return self._sounds_mode.hear_sounds(
            request.sounds,
            request.audio,
            request.mime,
            language=request.language,
            expected=request.expected,
        )

    def _deliver(self) -> None:
        """Hand the wanted request its result once every part of it is known."""
        wanted = self._wanted
        if wanted is None:
            return
        heard = self.cached(wanted.request)
        if heard is not None:
            self._wanted = None
            wanted.on_heard(heard)

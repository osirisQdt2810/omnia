"""Whether the composer's next spoken question is transcribed live, and why not (ADR-120).

Live transcription needs three things: the Assistant's "Live transcription" switch on, its
speech model one of the learner's own omnia-infer endpoints whose model follows the spoken
language live (omnia-infer's ``stream`` capability and ``stream_languages``), and the answer to
that, which is the server's and is asked off the Qt thread. :class:`LiveTranscription` keeps that
answer (:meth:`~LiveTranscription.refresh`, when the pane opens and after a model choice) and
decides at a press, never blocking (:meth:`~LiveTranscription.decision`): a question it cannot
take live is transcribed from a whole recording, and the label says which, and why.

The spoken language is the interface language: an English question streams on an English live
model; a Vietnamese one, which no live model follows yet (omnia-infer 1.5's bench: 99 % word
errors and more), is transcribed whole by Whisper.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr

logger = get_logger("assistant")

#: Why a question is transcribed whole, each said after the label's "transcribed when you stop".
_OFF = Text("live transcription is off", "chép lời trực tiếp đang tắt")
_NOT_ENDPOINT = Text(
    "live transcription needs a speech model on an omnia-infer endpoint",
    "chép lời trực tiếp cần một model giọng nói trên endpoint omnia-infer",
)
_CHECKING = Text(
    "checking whether the speech model can transcribe live",
    "đang kiểm tra model giọng nói có chép lời trực tiếp được không",
)
_NOT_LIVE = Text(
    "{model} does not transcribe live",
    "{model} không chép lời trực tiếp",
)
_NOT_LANGUAGE = Text(
    "{model} does not transcribe {language} live",
    "{model} không chép lời trực tiếp {language}",
)
#: The interface languages, as a reason names them.
_LANGUAGE_NAMES = {
    "en": Text("English", "Tiếng Anh"),
    "vi": Text("Vietnamese", "Tiếng Việt"),
}


@dataclass(frozen=True)
class LiveDecision:
    """How the next spoken question is taken.

    Attributes:
        live: Transcribed while spoken (else from a whole recording).
        reason: Why not, in the current language (``""`` when live).
        model: The live model (``""`` when not live).
    """

    live: bool
    reason: str = ""
    model: str = ""


class LiveTranscription:
    """The Assistant's live-transcription choice (see the module docstring).

    Args:
        enabled: Reads the "Live transcription" switch.
        streamer: Builds the live provider for the Assistant's speech choice, or None when it
            is no endpoint of the learner's own; cheap (no network).
        language: The spoken language's code (the interface language by default).
        spawn: ``(work, name)``: runs ``work`` off the Qt thread.
    """

    def __init__(
        self,
        enabled: Callable[[], bool],
        streamer: Callable[[], Optional[Any]],
        language: Optional[Callable[[], str]] = None,
        spawn: Optional[Callable[[Callable[[], None], str], Any]] = None,
    ) -> None:
        from omnia.core.language import i18n

        self._enabled = enabled
        self._streamer = streamer
        self._language = language or i18n.language
        self._spawn = spawn or _in_background

    @property
    def language(self) -> str:
        """The spoken language a live question is started in."""
        return self._language()

    def decision(self) -> LiveDecision:
        """How a question pressed now is taken; never blocks (an unknown model is asked in the
        background, and taken whole this time)."""
        if not self._enabled():
            return LiveDecision(False, tr(_OFF))
        try:
            provider = self._streamer()
        # Boundary: a speech choice that cannot be built is taken whole; it says why there.
        except Exception as exc:
            logger.info("assistant: no live speech provider: %s", exc)
            return LiveDecision(False, tr(_NOT_ENDPOINT))
        if provider is None:
            return LiveDecision(False, tr(_NOT_ENDPOINT))
        model = str(getattr(provider, "model", "") or "")
        languages = provider.known_languages()
        if languages is None:
            self.refresh()
            return LiveDecision(False, tr(_CHECKING))
        if not languages:
            return LiveDecision(False, tr(_NOT_LIVE.format(model=model)))
        language = self.language
        if language not in languages:
            name = _LANGUAGE_NAMES.get(language)
            return LiveDecision(
                False,
                tr(
                    _NOT_LANGUAGE.format(
                        model=model, language=tr(name) if name else language
                    )
                ),
            )
        return LiveDecision(True, model=model)

    def refresh(self) -> None:
        """Ask the server, off the Qt thread, what the speech model follows live."""

        def ask() -> None:
            try:
                provider = self._streamer()
                if provider is not None:
                    provider.languages()
            # Boundary: a server that cannot answer leaves the question to be taken whole.
            except Exception:
                logger.exception(
                    "assistant: could not ask whether the speech model is live"
                )

        self._spawn(ask, "omnia-assistant-live-stt")

    def payload(self) -> dict[str, Any]:
        """The switch as the Model section draws it, with what it decides now."""
        decision = self.decision()
        return {
            "on": self._enabled(),
            "live": decision.live,
            "label": t("Live transcription", "Chép lời trực tiếp"),
            "help": t(
                "Words appear in the box while you speak, and are corrected once you stop. "
                "Needs a speech model marked live; off: your question is transcribed when you "
                "finish it.",
                "Chữ hiện trong ô khi bạn nói, và được sửa lại khi bạn dừng. Cần một model "
                "giọng nói có dấu trực tiếp; tắt: câu hỏi được chép lời khi bạn nói xong.",
            ),
            "status": (
                t("Live with {model}", "Trực tiếp với {model}", model=decision.model)
                if decision.live
                else decision.reason
            ),
        }


def _in_background(work: Callable[[], None], name: str) -> Any:
    from omnia.core.system.native_runtimes.omnia_infer import in_background

    return in_background(work, name)

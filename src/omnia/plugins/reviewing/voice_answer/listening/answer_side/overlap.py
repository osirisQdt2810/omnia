"""Why listening while the card's audio plays cannot act on this computer now (pure).

Every setting that listens while something plays (the answer side's tick box "while the audio
plays", the question's "Listen while the card's audio plays", and "Speak as soon as ✓ or ✗
shows") is greyed by :class:`OverlapLine` (its ``status_from``) with the reason, and explained by
:data:`ONLY_WITH_HEADPHONES` or :data:`ONLY_WITH_HEADPHONES_AT_ONCE` (TODO 77, TODO 79, ADR-156).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.intelligence.speech.audio.headset import (
    SPEAKERS,
    SWITCHES,
    UNKNOWN,
    HeadsetProbe,
)
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.input_fields import (
    HEADSET_KEEP_OPEN,
)

#: Why the back cannot listen while its audio plays on this computer now (TODO 77), by what
#: :meth:`~omnia.core.intelligence.speech.audio.headset.HeadsetProbe.listen_over` says.
_CANNOT_OVERLAP = {
    SPEAKERS: Text(
        "Sound goes to speakers — it listens after the audio",
        "Âm thanh phát ra loa — nó nghe sau khi audio phát xong",
    ),
    UNKNOWN: Text(
        "Can't tell if sound goes to headphones — it listens after the audio",
        "Không rõ âm thanh có phát ra tai nghe không — nó nghe sau khi audio phát xong",
    ),
    SWITCHES: Text(
        "Your microphone is your Bluetooth headphones — it listens after the audio "
        "(Keep the mic open, or another microphone, lets it)",
        "Micro của bạn là tai nghe Bluetooth — nó nghe sau khi audio phát xong (Giữ micro "
        "mở, hoặc một micro khác, sẽ cho phép)",
    ),
}
#: The same for "Speak as soon as ✓ or ✗ shows", which waits for what Omnia says.
WAITS_FOR_OMNIA = {
    SPEAKERS: Text(
        "Sound goes to speakers — it listens once Omnia has finished speaking",
        "Âm thanh phát ra loa — nó nghe sau khi Omnia đọc xong",
    ),
    UNKNOWN: Text(
        "Can't tell if sound goes to headphones — it listens once Omnia has finished speaking",
        "Không rõ âm thanh có phát ra tai nghe không — nó nghe sau khi Omnia đọc xong",
    ),
    SWITCHES: Text(
        "Your microphone is your Bluetooth headphones — it listens once Omnia has finished "
        "speaking (Keep the mic open, or another microphone, lets it)",
        "Micro của bạn là tai nghe Bluetooth — nó nghe sau khi Omnia đọc xong (Giữ micro "
        "mở, hoặc một micro khác, sẽ cho phép)",
    ),
}
#: The watch-out every "while the audio plays" setting shares (the tick box on the answer
#: side and the question's "Listen while the card's audio plays"): when listening over the audio runs.
ONLY_WITH_HEADPHONES = Text(
    "Only when the sound goes to headphones and the microphone is not that Bluetooth "
    "headset (or Bluetooth headset is Keep the mic open); otherwise it listens after the "
    "audio, and a line under it says why.",
    "Chỉ khi âm thanh phát ra tai nghe và micro không phải chính tai nghe Bluetooth đó (hoặc "
    "Tai nghe Bluetooth là Giữ micro mở); nếu không, nó nghe sau khi audio phát xong, và một "
    "dòng bên dưới cho biết lý do.",
)
#: The watch-out of "Speak as soon as ✓ or ✗ shows".
ONLY_WITH_HEADPHONES_AT_ONCE = Text(
    "Only when the sound goes to headphones and the microphone is not that Bluetooth headset (or "
    "Bluetooth headset is Keep the mic open); otherwise it listens once Omnia has finished "
    "speaking, and a line under it says why.",
    "Chỉ khi âm thanh phát ra tai nghe và micro không phải chính tai nghe Bluetooth đó (hoặc Tai "
    "nghe Bluetooth là Giữ micro mở); nếu không, nó nghe sau khi Omnia đọc xong, và một dòng "
    "bên dưới cho biết lý do.",
)


class OverlapLine:
    """Why a setting that listens while something plays (on the answer side, or the question's
    row in the settings model) cannot act on this computer now (its ``status_from``, which greys it):
    the sound goes to speakers, or to an output that does not say, or the microphone is the
    Bluetooth headset itself and is opened for each take.

    Args:
        probe: Reads this computer's devices.
        lines: What is said for each reason (by default: it listens after the card's audio).
    """

    def __init__(
        self,
        probe: Optional[HeadsetProbe] = None,
        lines: Mapping[str, str] = _CANNOT_OVERLAP,
    ) -> None:
        self._probe = probe or HeadsetProbe()
        self._lines = lines

    def __call__(self, values: Mapping[str, Any]) -> Any:
        """The line for ``values``' microphone and Bluetooth headset (``""``: it can act, or
        the devices cannot be read here)."""
        why = self._probe.listen_over(
            str(values.get("microphone") or ""),
            kept_open=str(values.get("bluetooth_headset")) == HEADSET_KEEP_OPEN,
        )
        return self._lines.get(why or "", "")


class RoundOverlapLine(OverlapLine):
    """:class:`OverlapLine` of a round's "Answer while the card's audio plays": a round whose
    items are typed opens no microphone, so nothing keeps it from acting.

    Args:
        answer_by: The key of the round's Voice | Keyboard.
        typed: The value of it that means Keyboard.
    """

    def __init__(self, answer_by: str, typed: str) -> None:
        super().__init__()
        self._answer_by = answer_by
        self._typed = typed

    def __call__(self, values: Mapping[str, Any]) -> Any:
        """The line for ``values`` (``""``: the round is typed, or it can act)."""
        if str(values.get(self._answer_by)) == self._typed:
            return ""
        return super().__call__(values)

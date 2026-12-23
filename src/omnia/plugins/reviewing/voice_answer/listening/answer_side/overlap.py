"""Why listening while the card's audio plays cannot act on this computer now (pure).

Every "while the audio plays" setting (the answer side's two tick boxes, the question's "Listen
while the card's audio plays") is greyed by :class:`OverlapLine` (its ``status_from``) with
the reason, and explained by :data:`ONLY_WITH_HEADPHONES` (TODO 77, TODO 79).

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
#: The watch-out every "while the audio plays" setting shares (both tick boxes on the answer
#: side and the question's "Listen while the card's audio plays"): when listening over the audio runs.
ONLY_WITH_HEADPHONES = Text(
    "Only when the sound goes to headphones and the microphone is not that Bluetooth "
    "headset (or Bluetooth headset is Keep the mic open); otherwise it listens after the "
    "audio, and a line under it says why.",
    "Chỉ khi âm thanh phát ra tai nghe và micro không phải chính tai nghe Bluetooth đó (hoặc "
    "Tai nghe Bluetooth là Giữ micro mở); nếu không, nó nghe sau khi audio phát xong, và một "
    "dòng bên dưới cho biết lý do.",
)


class OverlapLine:
    """Why a "while the audio plays" setting (a tick box on the answer side, the question's
    row in the settings model) cannot act on this computer now (its ``status_from``, which greys it):
    the sound goes to speakers, or to an output that does not say, or the microphone is the
    Bluetooth headset itself and is opened for each take.

    Args:
        probe: Reads this computer's devices.
    """

    def __init__(self, probe: Optional[HeadsetProbe] = None) -> None:
        self._probe = probe or HeadsetProbe()

    def __call__(self, values: Mapping[str, Any]) -> Any:
        """The line for ``values``' microphone and Bluetooth headset (``""``: it can act, or
        the devices cannot be read here)."""
        why = self._probe.listen_over(
            str(values.get("microphone") or ""),
            kept_open=str(values.get("bluetooth_headset")) == HEADSET_KEEP_OPEN,
        )
        return _CANNOT_OVERLAP.get(why or "", "")

"""The "Fit to the answer" block of a result card, every word in Omnia's language (pure).

Each :class:`~.targets.FitMeter` becomes a meter the learner reads at a glance: a share from 0 to
100%, its band (at least 80% "Sounds right", 50 to 80% "Close — check the highlighted sound",
under 50% "Sounds like something else"), and one line naming what the audio was weighed
against ("Your audio fits “pounce” 63% as well as “pounds”."). The letters of the target that
differ from what was heard are marked, and in Sounds mode the first sound heard otherwise in
those words is named beside the meter ("/s/": "/s/ heard as /z/").

The block says why there is no meter too: no Scoring model is chosen (one line saying where to
choose one), the scores are on their way, or the Scoring model failed. Its title names the
Scoring method in use when it is known ("Fit to the answer · By sounds (phoneme model)").
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from difflib import SequenceMatcher
from typing import Any, Optional

from omnia.core.intelligence.speech.pronunciation.phonemes import SoundCheck
from omnia.core.language.i18n import Text, t, tr
from omnia.plugins.reviewing.voice_answer.feedback.fit.targets import FitMeter

#: From this share on, the audio sounds right.
RIGHT = 0.8
#: From this share on (below :data:`RIGHT`), it is close.
CLOSE = 0.5
#: A target longer than this many words is "the answer" in the line, not quoted whole.
_QUOTED_WORDS = 4

TITLE = Text("Fit to the answer", "Khớp với đáp án")
BANDS = {
    "right": Text("Sounds right", "Nghe đúng rồi"),
    "close": Text(
        "Close — check the highlighted sound", "Gần đúng — xem lại âm được tô sáng"
    ),
    "else": Text("Sounds like something else", "Nghe giống từ khác"),
}
#: No Scoring model is chosen: the meter is not drawn, this line says where to choose one.
NO_SCORER = Text(
    "Fit to the answer needs a Scoring model: pick one in Voice Answer → Listening & "
    "recognition → Scoring model by words or by sounds.",
    "Mục Khớp với đáp án cần một Model chấm điểm: hãy chọn trong Voice Answer → Nghe & nhận "
    "dạng → Model chấm điểm theo từ hoặc theo âm.",
)
WEIGHING = Text(
    "Weighing your audio against the answer…",
    "Đang so âm thanh của bạn với đáp án…",
)
FAILED = Text(
    "Fit to the answer could not be weighed: {error}",
    "Không tính được mức khớp với đáp án: {error}",
)

_WORD = re.compile(r"\w+(?:['’]\w+)*")


class FitReport:
    """Builds a card's ``fit`` block.

    Args:
        method: The Scoring method in use, named in the title (``""``: not named).
    """

    def __init__(self, method: str = "") -> None:
        self._method = method

    @property
    def title(self) -> str:
        """``"Fit to the answer"``, with the Scoring method in use when known."""
        return f"{tr(TITLE)} · {tr(self._method)}" if self._method else tr(TITLE)

    @staticmethod
    def band(ratio: Optional[float]) -> str:
        """``right``, ``close`` or ``else`` for a share (None: not heard, ``else``)."""
        if ratio is None:
            return "else"
        if ratio >= RIGHT:
            return "right"
        return "close" if ratio >= CLOSE else "else"

    def block(
        self, meters: Sequence[FitMeter], *, sounds: Optional[SoundCheck] = None
    ) -> dict[str, Any]:
        """The meters, each worded (``sounds``: the take's sounds, in Sounds mode)."""
        return {
            "title": self.title,
            "meters": [self.meter(meter, sounds) for meter in meters],
            "status": "",
            "error": "",
            "hint": "",
        }

    def note(
        self, *, hint: str = "", status: str = "", error: str = ""
    ) -> dict[str, Any]:
        """A block with no meter: why (``hint``), what is on its way, or what failed."""
        return {
            "title": self.title,
            "meters": [],
            "status": status,
            "error": error,
            "hint": hint,
        }

    def no_scorer(self) -> dict[str, Any]:
        """No Scoring model is chosen: one line saying where to choose one."""
        return self.note(hint=tr(NO_SCORER))

    def weighing(self) -> dict[str, Any]:
        """The scores are on their way."""
        return self.note(status=tr(WEIGHING))

    def failed(self, error: object) -> dict[str, Any]:
        """The Scoring model failed (the error said in its own words)."""
        return self.note(error=tr(FAILED.format(error=error)))

    def meter(
        self, meter: FitMeter, sounds: Optional[SoundCheck] = None
    ) -> dict[str, Any]:
        """One meter: ``{target, parts, percent, band, band_label, line, sound}``."""
        band = self.band(meter.ratio)
        percent = None if meter.ratio is None else round(meter.ratio * 100)
        return {
            "target": meter.target,
            "parts": self.parts(meter) if band != "right" else [],
            "percent": percent,
            "band": band,
            "band_label": tr(BANDS[band]),
            "line": self.line(meter, percent),
            "sound": self.sound(meter, sounds) if band != "right" else None,
        }

    @staticmethod
    def line(meter: FitMeter, percent: Optional[int]) -> str:
        """What the meter weighed, in a sentence."""
        target, heard = meter.target, meter.heard
        if meter.ratio is None:
            return t(
                "“{target}” was not heard in your take.",
                "Không nghe thấy “{target}” trong bản ghi của bạn.",
                target=target,
            )
        if meter.said:
            return t(
                "Heard as “{target}”.", "Nghe được đúng “{target}”.", target=target
            )
        if len(target.split()) > _QUOTED_WORDS:
            if percent is not None and percent >= 100:
                return t(
                    "Your audio fits the answer at least as well as what was heard.",
                    "Âm thanh của bạn khớp với đáp án ít nhất bằng những gì nghe được.",
                )
            return t(
                "Your audio fits the answer {percent}% as well as what was heard.",
                "Âm thanh của bạn khớp với đáp án bằng {percent}% so với những gì nghe "
                "được.",
                percent=percent,
            )
        heard = heard.strip().rstrip(".!?…,;:")
        if percent is not None and percent >= 100:
            return t(
                "Your audio fits “{target}” at least as well as “{heard}”.",
                "Âm thanh của bạn khớp với “{target}” ít nhất bằng “{heard}”.",
                target=target,
                heard=heard,
            )
        return t(
            "Your audio fits “{target}” {percent}% as well as “{heard}”.",
            "Âm thanh của bạn khớp với “{target}” bằng {percent}% so với “{heard}”.",
            target=target,
            percent=percent,
            heard=heard,
        )

    @classmethod
    def parts(cls, meter: FitMeter) -> list[dict[str, Any]]:
        """The target in pieces, ``mark`` on what differs from what was heard (case aside):
        word by word, and inside a word heard as a like one, its letters ("pounce" against
        "pounds" marks "ce"; "have breakfast" against "eat breakfast" marks "have"). Nothing
        heard: one plain piece."""
        target = meter.target
        heard = meter.heard.strip().rstrip(".!?…,;:")
        if not heard or len(target.split()) > _QUOTED_WORDS:
            return [{"text": target, "mark": False}]
        mine, theirs = target.split(" "), heard.split(" ")
        matcher = SequenceMatcher(
            None, [w.lower() for w in mine], [w.lower() for w in theirs], autojunk=False
        )
        parts: list[dict[str, Any]] = []
        for op, start, end, other_start, other_end in matcher.get_opcodes():
            for index in range(start, end):
                if index:
                    cls._add(parts, " ", False)
                word = mine[index]
                paired = op == "replace" and end - start == other_end - other_start
                if op == "equal":
                    cls._add(parts, word, False)
                elif paired:
                    for text, mark in cls._letters(
                        word, theirs[other_start + index - start]
                    ):
                        cls._add(parts, text, mark)
                else:
                    cls._add(parts, word, True)
        return parts or [{"text": target, "mark": False}]

    @staticmethod
    def _letters(word: str, heard: str) -> list[tuple[str, bool]]:
        """``word``'s letters, marked where ``heard`` differs; the whole word when the two are
        not alike (under half the letters shared)."""
        matcher = SequenceMatcher(None, word.lower(), heard.lower(), autojunk=False)
        if matcher.ratio() < 0.5:
            return [(word, True)]
        return [
            (word[start:end], op != "equal")
            for op, start, end, _s, _e in matcher.get_opcodes()
            if start < end
        ]

    @staticmethod
    def _add(parts: list[dict[str, Any]], text: str, mark: bool) -> None:
        """``text`` after the last piece: joined to it when both are marked alike."""
        if parts and parts[-1]["mark"] == mark:
            parts[-1]["text"] += text
        else:
            parts.append({"text": text, "mark": mark})

    @staticmethod
    def sound(
        meter: FitMeter, sounds: Optional[SoundCheck]
    ) -> Optional[dict[str, str]]:
        """The first sound heard otherwise in the target's words (Sounds mode), or None."""
        if sounds is None:
            return None
        wanted = {word.lower() for word in _WORD.findall(meter.target)}
        for row in sounds.words:
            if {word.lower() for word in _WORD.findall(row.word)} & wanted:
                for diff in row.diffs:
                    return {
                        "ipa": f"/{diff.expected or diff.heard}/",
                        "line": diff.sentence(),
                    }
        return None

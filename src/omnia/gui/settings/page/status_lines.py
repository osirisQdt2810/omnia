"""Each feature's status line on the overview: how it is set up now, in one line.

"Question 3 s, answer 3 s · waits for audio" says more on the overview than the feature's
description does, and saves opening its pane to find out (UI_DESIGN §5.1). A feature with no
line here shows its description instead, as does one whose stored settings cannot be read.

A gui-side table keyed by plugin id (UI_DESIGN §6.3 allows either home): the lines are
presentation, and keeping them here leaves the plugins and ``core`` untouched. Each line reads the
plugin's stored settings by key, with the plugin's own defaults, and is a ``Text`` pair so the
page resolves it in either language.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from omnia.core import i18n
from omnia.core.i18n import Text

#: How a stored shortcut reads on this platform (supplied by the dialog, which has Qt).
ShortcutDescriber = Callable[[str], str]

_SEP = " · "

_FLIP_AUTO = Text("Question {q} s, answer {a} s", "Câu hỏi {q} giây, đáp án {a} giây")
_FLIP_SEMI = Text("You flip; answer {a} s", "Bạn tự lật; đáp án {a} giây")
_FLIP_WAITS = Text("waits for audio", "chờ audio phát xong")
_SPEED = Text("Front {front}×, back {back}×", "Mặt trước {front}×, mặt sau {back}×")
_RECORD = Text("Record with {keys}", "Ghi âm bằng {keys}")
_NO_RECORD = Text("No record shortcut", "Chưa có phím ghi âm")
_GRADES_SPEECH = Text("grades from what you said", "chấm theo những gì bạn nói")
_PASS = Text("Pass mark {pass_mark}%", "Ngưỡng đạt {pass_mark}%")
_AGAIN_BELOW = Text("Again below {cutoff}%", "Again dưới {cutoff}%")
_EASY_FROM = Text("Easy from {cutoff}%", "Easy từ {cutoff}%")
_CAPS = Text(
    "Caps to Hard from {ratio}× the interval late",
    "Hạ xuống Hard khi trễ từ {ratio}× interval",
)
_AGAIN_PAST = Text(
    "Again when Hard would wait over {days} days",
    "Again khi Hard vẫn hẹn quá {days} ngày",
)
_CORRECTS = Text(
    "Corrects into {target}, explains in {explain}",
    "Sửa sang {target}, giải thích bằng {explain}",
)
_SAVES_TO = Text("saves to {deck}", "lưu vào {deck}")


def _num(value: Any) -> str:
    """A number as a person writes it: 3, 2.5, 0.8 — no trailing ".0"."""
    return f"{float(value):g}"


def _percent(value: Any) -> str:
    return str(round(float(value) * 100))


# ponytail: one line per plugin, written here -- when the plugins carry their own (UI-5's
# settings seams), move each line next to its model and delete its entry here.
class StatusLines:
    """The overview's one line per feature, from the feature's stored settings.

    Args:
        describe_shortcut: How a stored shortcut reads on this platform (``⇧⌘R`` on macOS).
            The default shows it as stored.
    """

    #: Plugin id -> the method that writes its line.
    LINES: ClassVar[dict[str, str]] = {
        "auto_flip": "_auto_flip",
        "audio_speed": "_audio_speed",
        "voice_answer": "_voice_answer",
        "typed_accuracy": "_typed_accuracy",
        "overdue_guard": "_overdue_guard",
        "phrase_check": "_phrase_check",
    }

    def __init__(self, describe_shortcut: ShortcutDescriber = str) -> None:
        self._describe = describe_shortcut

    def of(self, plugin_id: str, values: Mapping[str, Any]) -> str:
        """``plugin_id``'s line from its stored ``values``, or "" to show its description.

        A section another build wrote, or one edited by hand, may hold a value of the wrong
        type; the line is then left out rather than taking the page down with it.
        """
        name = self.LINES.get(plugin_id)
        if name is None:
            return ""
        try:
            line: str = getattr(self, name)(values)
        except (TypeError, ValueError, AttributeError):
            return ""
        return line

    def _auto_flip(self, values: Mapping[str, Any]) -> str:
        answer = _num(values.get("delay_answer_seconds", 3.0))
        if values.get("mode", "auto") == "semi_auto":
            timing = _FLIP_SEMI.format(a=answer)
        else:
            question = _num(values.get("delay_question_seconds", 3.0))
            timing = _FLIP_AUTO.format(q=question, a=answer)
        parts = [timing]
        if values.get("wait_for_audio", True):
            parts.append(_FLIP_WAITS)
        return i18n.join(_SEP, parts)

    def _audio_speed(self, values: Mapping[str, Any]) -> str:
        return _SPEED.format(
            front=_num(values.get("rate", 1.0)),
            back=_num(values.get("answer_rate", 1.0)),
        )

    def _voice_answer(self, values: Mapping[str, Any]) -> str:
        keys = str(values.get("shortcut", "Ctrl+Shift+R"))
        parts = [_RECORD.format(keys=self._describe(keys)) if keys else _NO_RECORD]
        if values.get("grade_from_coverage", False):
            parts.append(_GRADES_SPEECH)
        return i18n.join(_SEP, parts)

    def _typed_accuracy(self, values: Mapping[str, Any]) -> str:
        parts = [_PASS.format(pass_mark=_percent(values.get("threshold", 0.7)))]
        again = float(values.get("again_threshold", 0.0))
        if again > 0 and values.get("again_ease", "again") != "no":
            parts.insert(0, _AGAIN_BELOW.format(cutoff=_percent(again)))
        easy = float(values.get("high_threshold", 0.0))
        if easy > 0 and values.get("high_ease", "easy") != "no":
            parts.append(_EASY_FROM.format(cutoff=_percent(easy)))
        return i18n.join(_SEP, parts)

    def _overdue_guard(self, values: Mapping[str, Any]) -> str:
        parts = [_CAPS.format(ratio=_num(values.get("ratio", 0.8)))]
        days = int(values.get("force_again_after_days", 7))
        if days > 0:
            parts.append(_AGAIN_PAST.format(days=days))
        return i18n.join(_SEP, parts)

    def _phrase_check(self, values: Mapping[str, Any]) -> str:
        parts = [
            _CORRECTS.format(
                target=str(values.get("target_language", "English")),
                explain=str(values.get("language", "English")),
            )
        ]
        deck = str(values.get("save_deck", ""))
        if deck:
            parts.append(_SAVES_TO.format(deck=deck))
        return i18n.join(_SEP, parts)

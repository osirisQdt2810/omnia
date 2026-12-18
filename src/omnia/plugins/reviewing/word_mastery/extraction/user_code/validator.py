"""Checking a custom rule before it is saved (:class:`CodeValidator`).

Pure: no ``aqt``/``anki`` imports. In order, each step only when the one before passed:

1. it compiles and defines exactly one subclass of its base (:class:`~.loader.CodeLoader`; a
   syntax error says its line);
2. its method has the exact signature: ``split(self, field: str) -> list[str]`` or
   ``pick(self, item: str) -> str | None`` (``inspect.signature``), and the class is built with
   no arguments;
3. a dry run on real notes: each sample in turn, every exception caught and said with the
   sample it came from, every return value checked against the signature, all of it within
   :data:`TIME_LIMIT_S` (:class:`~.deadline.Deadline`: a rule that takes longer is stopped and
   refused).
"""

from __future__ import annotations

import inspect
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, text_of
from omnia.core.system.user_code import UserCodeError
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker import (
    AnswerPicker,
)
from omnia.plugins.reviewing.word_mastery.extraction.items.splitter import (
    ItemSplitter,
)
from omnia.plugins.reviewing.word_mastery.extraction.user_code.deadline import (
    Deadline,
    RuleTimeoutError,
)
from omnia.plugins.reviewing.word_mastery.extraction.user_code.loader import CodeLoader

#: How long the whole dry run may take.
TIME_LIMIT_S = 2.0
#: How many samples the dry run reads at most.
SAMPLES = 20


@dataclass(frozen=True)
class _Shape:
    """What one base's method must look like.

    Attributes:
        method: Its name.
        argument: The name of its one argument (a ``str``).
        returns: Its return annotation as the learner is told to write it.
        spellings: Every spelling of that annotation accepted.
    """

    method: str
    argument: str
    returns: str
    spellings: frozenset[str]

    @property
    def signature(self) -> str:
        """The method's first line, as the learner writes it."""
        return f"def {self.method}(self, {self.argument}: str) -> {self.returns}"


_SHAPES: dict[type, _Shape] = {
    ItemSplitter: _Shape(
        "split", "field", "list[str]", frozenset({"list[str]", "List[str]"})
    ),
    AnswerPicker: _Shape(
        "pick",
        "item",
        "str | None",
        frozenset({"str | None", "Optional[str]", "None | str", "Union[str, None]"}),
    ),
}


@dataclass(frozen=True)
class CodeReport:
    """What the check found.

    Attributes:
        problems: Each problem, for the learner: a :class:`~omnia.core.language.i18n.Text`
            pair, shown with ``tr`` (empty: the rule may be saved).
        results: The dry run's answers, sample by sample (for the settings' preview).
    """

    problems: tuple[str, ...] = ()
    results: tuple[Any, ...] = ()

    @property
    def ok(self) -> bool:
        """Nothing stops the save."""
        return not self.problems


class CodeValidator:
    """Checks a custom rule's source (see the module docstring).

    Args:
        loader: Compiles the source (a store is not needed).
        time_limit_s: How long the dry run may take (shortened in tests).
    """

    def __init__(
        self, loader: Optional[CodeLoader] = None, time_limit_s: float = TIME_LIMIT_S
    ) -> None:
        self._loader = loader or CodeLoader()
        self._limit = time_limit_s

    def check(self, code: str, base: type, samples: Sequence[str]) -> CodeReport:
        """Every problem of ``code`` as a rule of ``base``, run on ``samples``."""
        try:
            cls = self._loader.compile(code, base)
        except UserCodeError as exc:
            return CodeReport((text_of(exc),))
        shape = _SHAPES[base]
        problem = self._signature(cls, shape)
        if problem is not None:
            return CodeReport((problem,))
        try:
            instance = cls()
        except Exception as exc:
            return CodeReport(
                (
                    Text(
                        "{name}() could not be built with no arguments: {error}",
                        "không tạo được {name}() khi không có đối số: {error}",
                    ).format(name=cls.__name__, error=f"{type(exc).__name__}: {exc}"),
                )
            )
        return self._dry_run(getattr(instance, shape.method), base, samples)

    @staticmethod
    def _signature(cls: type, shape: _Shape) -> Optional[Text]:
        wanted = Text(
            "{method}() must be written as {signature}",
            "{method}() phải được viết là {signature}",
        ).format(method=shape.method, signature=shape.signature)
        method = getattr(cls, shape.method, None)
        if not callable(method):
            return wanted
        params = list(inspect.signature(method).parameters.values())
        names = [p.name for p in params]
        annotations = [_annotation(p.annotation) for p in params[1:]]
        result = _annotation(inspect.signature(method).return_annotation)
        if (
            names != ["self", shape.argument]
            or annotations != ["str"]
            or result not in shape.spellings
        ):
            return wanted
        return None

    def _dry_run(self, method: Any, base: type, samples: Sequence[str]) -> CodeReport:
        results: list[Any] = []
        try:
            with Deadline(self._limit):
                for number, sample in enumerate(samples[:SAMPLES], start=1):
                    problem = self._one(method, base, number, sample, results)
                    if problem is not None:
                        return CodeReport((problem,))
        except RuleTimeoutError:
            return CodeReport(
                (
                    Text(
                        "the dry run took longer than {seconds} s",
                        "chạy thử mất hơn {seconds} giây",
                    ).format(seconds=f"{self._limit:g}"),
                )
            )
        return CodeReport((), tuple(results))

    @staticmethod
    def _one(
        method: Any, base: type, number: int, sample: str, results: list[Any]
    ) -> Optional[Text]:
        """Run one sample; the problem it shows, or None (its result kept in ``results``)."""
        try:
            value = method(sample)
        except RuleTimeoutError:
            raise
        except Exception as exc:
            return Text(
                "sample {number} raised {error}",
                "mẫu {number} báo lỗi {error}",
            ).format(number=number, error=f"{type(exc).__name__}: {exc}")
        if not _returns_right(base, value):
            return Text(
                "sample {number} returned {value!r}, not what the signature promises",
                "mẫu {number} trả về {value!r}, không đúng như chữ ký hàm",
            ).format(number=number, value=value)
        results.append(value)
        return None


def _annotation(value: Any) -> str:
    """An annotation as written: a string (``from __future__ import annotations``) or an object."""
    if value is inspect.Parameter.empty:
        return ""
    if isinstance(value, str):
        return value.replace("typing.", "").strip()
    text = inspect.formatannotation(value)
    return text.replace("typing.", "").strip()


def _returns_right(base: type, value: Any) -> bool:
    if base is ItemSplitter:
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    return value is None or isinstance(value, str)

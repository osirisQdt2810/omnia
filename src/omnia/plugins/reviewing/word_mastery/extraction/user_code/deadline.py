"""A time limit on the learner's code, enforced while it runs (:class:`Deadline`).

Pure: no ``aqt``/``anki`` imports. Python cannot stop a thread from outside, so the limit is
kept from inside: while a :class:`Deadline` is open, the running thread traces every bytecode
instruction of every function it calls and raises :class:`RuleTimeoutError` the first time one
runs past the limit (instructions, not lines: before Python 3.12 a one-line ``while True: pass``
emits no line events). A loop that never ends is stopped at once; time spent inside one C call (a
regular expression that backtracks for ever) is not seen until it returns. The tracer is the thread's own and is put
back as it was, so a debugger or a coverage tool is interrupted for the length of the rule only.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from types import FrameType, TracebackType
from typing import Any, Optional

_Tracer = Callable[[FrameType, str, Any], Any]


class RuleTimeoutError(Exception):
    """The learner's code ran past its time limit."""


class Deadline:
    """Raises :class:`RuleTimeoutError` in the code run inside it once ``seconds`` have passed."""

    def __init__(self, seconds: float) -> None:
        self._seconds = seconds
        self._until = 0.0
        self._before: Optional[_Tracer] = None

    def __enter__(self) -> Deadline:
        self._until = time.monotonic() + self._seconds
        self._before = sys.gettrace()
        sys.settrace(self._trace)
        return self

    def __exit__(
        self,
        kind: Optional[type[BaseException]],
        error: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        sys.settrace(self._before)

    def _trace(self, frame: FrameType, event: str, arg: Any) -> Optional[_Tracer]:
        if event == "call":
            frame.f_trace_opcodes = True
        if time.monotonic() > self._until:
            raise RuleTimeoutError(f"ran longer than {self._seconds:g} s")
        return self._trace

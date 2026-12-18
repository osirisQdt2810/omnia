"""What a learner's Python may import and call, read without running it (:class:`CodeGuard`).

Pure: no ``aqt``/``anki`` imports. The source is parsed with ``ast`` and nothing is executed: a
syntax error is reported with its line, an import outside :attr:`CodeGuard.allowed` is refused,
and so is a call to a builtin that builds and runs code from a string (``eval``, ``exec``…),
which would defeat the one guarantee kept: the source the learner read is the source that runs.
"""

from __future__ import annotations

import ast
from typing import ClassVar

from omnia.core.language.i18n import Text


class UserCodeError(Exception):
    """A learner's code was refused or could not run; the message is written for the learner.

    Raised with a :class:`~omnia.core.language.i18n.Text`, so a UI shows it in the interface
    language (``message_of``) and the log reads its English.
    """


class CodeGuard:
    """Refuses a source that imports outside :attr:`allowed` or calls a flagged builtin.

    Subclasses set :attr:`allowed`, the error they raise (:attr:`error`) and how the code is
    named in a message (:attr:`who`).
    """

    #: Dotted prefixes the code may import (``"urllib.parse"`` does not open ``urllib``).
    allowed: ClassVar[frozenset[str]] = frozenset()
    #: Builtins that build and run code from a string: always refused.
    flagged: ClassVar[frozenset[str]] = frozenset(
        {"__import__", "breakpoint", "compile", "eval", "exec", "globals", "input"}
    )
    #: The exception every refusal raises.
    error: ClassVar[type[Exception]] = UserCodeError
    #: How a message names the code.
    who: ClassVar[Text] = Text("the code", "đoạn code")

    def check(self, code: str) -> None:
        """Parse ``code`` and raise :attr:`error` when it is out of bounds.

        Raises:
            Exception: :attr:`error`, on a syntax error (with its line), a refused import or a
                flagged call.
        """
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            raise self.error(
                Text(
                    "{who} has a syntax error on line {line}: {error}",
                    "{who} có lỗi cú pháp ở dòng {line}: {error}",
                ).format(who=self.who, line=exc.lineno, error=exc.msg)
            ) from exc
        for node in ast.walk(tree):
            self._check_node(node)

    def _check_node(self, node: ast.AST) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                self._check_module(alias.name)
        elif isinstance(node, ast.ImportFrom):
            # A relative import (level > 0) has no package to resolve against here.
            if node.level:
                raise self.error(
                    Text(
                        "{who} may not use a relative import",
                        "{who} không được dùng import tương đối",
                    ).format(who=self.who)
                )
            self._check_module(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in self.flagged
        ):
            raise self.error(self.flagged_call(node.func.id))

    def flagged_call(self, call: str) -> Text:
        """The refusal of a call to the flagged builtin ``call``."""
        return Text(
            "{who} may not call {call}()", "{who} không được gọi {call}()"
        ).format(who=self.who, call=call)

    def _check_module(self, module: str) -> None:
        parts = module.split(".")
        prefixes = {".".join(parts[: index + 1]) for index in range(len(parts))}
        if not prefixes & self.allowed:
            raise self.error(
                Text(
                    "{who} may not import {module} — allowed: {allowed}",
                    "{who} không được import {module} — được phép: {allowed}",
                ).format(
                    who=self.who,
                    module=repr(module),
                    allowed=", ".join(sorted(self.allowed)),
                )
            )

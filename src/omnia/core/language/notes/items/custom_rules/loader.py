"""Compiling a learner's custom rule into its class (:class:`CodeLoader`).

Pure: no ``aqt``/``anki`` imports. The source is read by Omnia's user-code guard and executed
as a module of its own (:mod:`omnia.core.system.user_code`, the machinery Smart Notes' user
tools are compiled by), and must define exactly one subclass of the rule's base: an
:class:`~..splitting.splitter.ItemSplitter` or an :class:`~..answer_part.picker.AnswerPicker`.
A compiled class is kept by its source's name: the same file is not executed again while the
plugin runs.
"""

from __future__ import annotations

from typing import Optional, TypeVar

from omnia.core.language.i18n import Text
from omnia.core.language.notes.items.custom_rules.store import CodeStore
from omnia.core.system.user_code import CodeGuard, UserCodeError, UserModule

_Base = TypeVar("_Base", bound=type)
_MODULE_PREFIX = "omnia_item_rule_"
#: Where a rule's base classes were before they moved to core, and where they are now (most
#: specific first): an import of the old path is refused with the new one named, always a
#: module a rule may import (the old package root held both bases: both are named).
_MOVED = (
    (
        "omnia.plugins.reviewing.word_mastery.extraction.items",
        "omnia.core.language.notes.items.splitting",
    ),
    (
        "omnia.plugins.reviewing.word_mastery.extraction.answer_part",
        "omnia.core.language.notes.items.answer_part",
    ),
    (
        "omnia.plugins.reviewing.word_mastery.extraction",
        "omnia.core.language.notes.items.splitting or"
        " omnia.core.language.notes.items.answer_part",
    ),
)


class RuleGuard(CodeGuard):
    """What a custom rule may import: text tools, and the base classes it subclasses.

    A rule written before those classes moved to core (it imports them from Memory Stages'
    ``extraction`` package) is refused with the module to import instead.
    """

    allowed = frozenset(
        {
            "__future__",
            "collections",
            "dataclasses",
            "functools",
            "html",
            "itertools",
            "json",
            "math",
            "re",
            "string",
            "typing",
            "unicodedata",
            "omnia.core.language.notes.items.answer_part",
            "omnia.core.language.notes.items.splitting",
            "omnia.core.language.notes.text",
        }
    )
    who = Text("the custom rule", "quy tắc tự viết")

    def _check_module(self, module: str) -> None:
        for old, new in _MOVED:
            if module == old or module.startswith(old + "."):
                raise self.error(
                    Text(
                        "{who} imports a module that moved: use {new} instead of {old}",
                        "{who} import một module đã chuyển chỗ: hãy dùng {new} thay cho {old}",
                    ).format(who=self.who, new=new, old=module)
                )
        super()._check_module(module)


class CodeLoader:
    """Compiles custom rules, from text or from this computer's store.

    Args:
        store: Where the learner's sources are kept (None: only :meth:`compile` works).
        guard: The import check (injected in tests).
    """

    def __init__(
        self, store: Optional[CodeStore] = None, guard: Optional[CodeGuard] = None
    ) -> None:
        self._store = store
        self._guard = guard or RuleGuard()
        self._loaded: dict[tuple[str, type], type] = {}

    def load(self, slug: str, base: _Base) -> _Base:
        """The class stored as ``slug``, compiled once.

        Raises:
            UserCodeError: This computer has no such file, or it does not compile into exactly
                one subclass of ``base``.
        """
        key = (slug, base)
        if key not in self._loaded:
            code = self._store.read(slug) if self._store is not None else None
            if code is None:
                raise UserCodeError(
                    Text(
                        "the custom rule is not on this computer",
                        "quy tắc tự viết không có trên máy tính này",
                    )
                )
            self._loaded[key] = self.compile(code, base, name=slug)
        return self._loaded[key]  # type: ignore[return-value]

    def compile(self, code: str, base: _Base, *, name: str = "draft") -> _Base:
        """The one subclass of ``base`` that ``code`` defines.

        Raises:
            UserCodeError: The guard refuses it (with the line of a syntax error), running it
                raises, or it defines no subclass of ``base``, or more than one.
        """
        self._guard.check(code)
        module_name = _MODULE_PREFIX + name.replace("-", "_")
        try:
            module = UserModule.execute(code, module_name, f"<custom rule {name}>")
        except Exception as exc:
            raise UserCodeError(
                Text(
                    "the custom rule failed to run: {error}",
                    "quy tắc tự viết không chạy được: {error}",
                ).format(error=f"{type(exc).__name__}: {exc}")
            ) from exc
        finally:
            UserModule.forget(module_name)
        found = [
            value
            for value in vars(module).values()
            if isinstance(value, type)
            and issubclass(value, base)
            and value is not base
            and value.__module__ == module_name
        ]
        if len(found) != 1:
            raise UserCodeError(
                Text(
                    "the custom rule must define exactly one subclass of {base}; it defines "
                    "{count}",
                    "quy tắc tự viết phải định nghĩa đúng một lớp con của {base}; nó định "
                    "nghĩa {count}",
                ).format(base=base.__name__, count=len(found))
            )
        return found[0]  # type: ignore[return-value]

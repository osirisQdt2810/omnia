"""Loading the user's tool files so each one registers ``user:<slug>`` — one at a time, safely.

Each file is checked by the :class:`ImportGuard`, executed as its own module, and must register
exactly its own name; a file that breaks is logged and skipped, and the others still load.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from types import ModuleType
from typing import TYPE_CHECKING, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.engine.tools.base import Tool
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
    TOOL_REGISTRY,
    register_tool,
    registered_tools,
    unregister_tool,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.guard import ImportGuard
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import (
    USER_TOOL_PREFIX,
    UserToolError,
    failure_reason,
    user_tool_name,
    validate_slug,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.source import UserToolSource
from omnia.plugins.intelligence.smart_notes.toolbox.user.store import UserToolStore

if TYPE_CHECKING:
    import logging

logger = get_logger("smart_notes")


#: ``sys.modules`` key for a loaded tool. Registered before exec because pydantic v1 resolves a
#: model's annotations through ``sys.modules[cls.__module__].__dict__`` at class-creation time.
_MODULE_PREFIX = "omnia_user_tool_"


@dataclass(frozen=True)
class UserToolLoad:
    """The outcome of loading ONE user tool file."""

    slug: str
    error: str = ""

    @property
    def ok(self) -> bool:
        """Whether the tool compiled and registered."""
        return not self.error

    @property
    def name(self) -> str:
        """The registry name the file was loaded under."""
        return user_tool_name(self.slug)


class UserToolLoader:
    """Compiles the files in a :class:`UserToolStore` and registers them as tools.

    Two rules make loading safe to run at plugin start:

    * **One bad file costs only itself.** Every file is compiled and registered inside its own
      guard, so a module that raises at import is logged and SKIPPED — startup continues and
      every other tool still loads. (The rest of the seam already assumes this: the registry's
      catalog/field-derivation walks and the pipeline's attempt guard each isolate one tool.)
    * **A file may only claim its own name.** The registry is snapshotted around the exec, and
      the module must have registered exactly ``user:<slug>`` — nothing else. A file that tries
      to register ``ai`` (or a second name) is rolled back and reported, so a user tool can
      never shadow a builtin whatever its ``@register_tool`` argument says.
    """

    def __init__(
        self,
        store: UserToolStore,
        *,
        guard: Optional[ImportGuard] = None,
        log: Optional[logging.Logger] = None,
    ) -> None:
        self._store = store
        self._guard = guard if guard is not None else ImportGuard()
        self._log = log if log is not None else logger
        self._loaded: set[str] = set()

    @property
    def store(self) -> UserToolStore:
        """The store this loader reads from."""
        return self._store

    @property
    def loaded(self) -> tuple[str, ...]:
        """The registry names this loader currently has registered, sorted."""
        return tuple(sorted(self._loaded))

    def load_all(self) -> list[UserToolLoad]:
        """Load every tool file in the store, skipping (and logging) the ones that break.

        Idempotent: re-running it re-compiles each file and rebinds its name, so a tool the user
        just saved or edited takes effect without restarting Anki. Names whose file has since
        disappeared are unregistered.

        Returns:
            One :class:`UserToolLoad` per file, in slug order.
        """
        slugs = self._store.slugs()
        for name in tuple(self._loaded):
            if name[len(USER_TOOL_PREFIX) :] not in slugs:
                self._unregister(name)
        return [self.load(slug) for slug in slugs]

    def load(self, slug: str) -> UserToolLoad:
        """Load ONE tool file and register it, returning the outcome instead of raising.

        Args:
            slug: The tool's slug.

        Returns:
            A successful :class:`UserToolLoad`, or one carrying the user-facing failure reason.
        """
        try:
            source = self._store.read(slug)
            if source is None:
                raise UserToolError(
                    Text(
                        "no tool file for {slug}", "không có tệp công cụ cho {slug}"
                    ).format(slug=repr(slug))
                )
            cls = self.compile_tool(source, filename=str(self._store.path_for(slug)))
            self._register(source.name, cls)
        except (
            Exception
        ) as exc:  # one broken file must never break startup or its siblings
            self._log.exception("smart_notes: skipped the user tool %r", slug)
            return UserToolLoad(slug, error=failure_reason(exc))
        return UserToolLoad(slug)

    def compile_tool(self, source: UserToolSource, *, filename: str = "") -> type[Tool]:
        """Check, execute and return ``source``'s tool class WITHOUT registering it globally.

        Used for both a real load and the dialog's test run, so a candidate is compiled by
        exactly the code that will later load it. The registry is restored before returning
        either way: registration is the caller's decision (:meth:`load` makes it, the test box
        does not).

        Args:
            source: The tool's slug + code.
            filename: The path to attribute the code to in tracebacks (defaults to a marker
                naming the draft).

        Returns:
            The ``Tool`` subclass the module registered.

        Raises:
            UserToolError: When the guard refuses it, the module raises while executing, or it
                did not register exactly ``user:<slug>``.
        """
        validate_slug(source.slug)
        self._guard.check(source.code)
        name = source.name
        module = ModuleType(_MODULE_PREFIX + source.slug.replace("-", "_"))
        module.__file__ = filename or f"<omnia user tool {source.slug}>"
        before = dict(TOOL_REGISTRY)
        TOOL_REGISTRY.pop(name, None)  # a reload must not read as a name conflict
        baseline = set(TOOL_REGISTRY)
        sys.modules[module.__name__] = module
        try:
            exec(compile(source.code, module.__file__, "exec"), module.__dict__)
            added = set(TOOL_REGISTRY) - baseline
            if added != {name}:
                registered = ", ".join(repr(other) for other in sorted(added))
                raise UserToolError(
                    Text(
                        "a user tool must register exactly {name}; this one registered "
                        "{registered}",
                        "công cụ của người dùng phải đăng ký đúng {name}; công cụ này đăng ký "
                        "{registered}",
                    ).format(name=repr(name), registered=registered)
                    if registered
                    else Text(
                        "a user tool must register exactly {name}; this one registered nothing",
                        "công cụ của người dùng phải đăng ký đúng {name}; công cụ này không "
                        "đăng ký gì",
                    ).format(name=repr(name))
                )
            cls = TOOL_REGISTRY[name]
            if not (isinstance(cls, type) and issubclass(cls, Tool)):
                raise UserToolError(
                    Text(
                        "{name} is not a Tool subclass, so nothing could run it",
                        "{name} không phải lớp con của Tool, nên không gì chạy được nó",
                    ).format(name=repr(name))
                )
            return cls
        except UserToolError:
            raise
        except Exception as exc:
            raise UserToolError(
                Text(
                    "the tool failed to load: {error}",
                    "công cụ không nạp được: {error}",
                ).format(error=failure_reason(exc))
            ) from exc
        finally:
            TOOL_REGISTRY.clear()
            TOOL_REGISTRY.update(before)

    def unload_all(self) -> None:
        """Unregister every ``user:`` tool in the registry (the plugin's disable teardown).

        Deliberately keyed on the NAMESPACE rather than on this instance's bookkeeping. A
        loader owns ``user:`` as a whole — that is what lets it rebind an edited file — and more
        than one instance can exist in a process: the plugin builds one at enable, and the
        settings dialog builds another when it opens. Iterating ``self._loaded`` meant a tool
        authored in the dialog survived disabling the feature, because the plugin's loader had
        never heard of it. The registry is the shared truth, so teardown reads it.
        """
        for name in [n for n in registered_tools() if n.startswith(USER_TOOL_PREFIX)]:
            self._unregister(name)

    def _register(self, name: str, cls: type[Tool]) -> None:
        """Bind ``name`` to ``cls``, replacing a previous load of the same tool."""
        unregister_tool(name)  # only ever a `user:` name this loader owns
        register_tool(name)(cls)
        self._loaded.add(name)

    def _unregister(self, name: str) -> None:
        """Drop ``name`` from the registry and from this loader's bookkeeping."""
        unregister_tool(name)
        self._loaded.discard(name)

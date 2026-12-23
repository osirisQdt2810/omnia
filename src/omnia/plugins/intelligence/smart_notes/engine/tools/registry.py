"""Tool self-registration registry — the smart-notes mirror of ``@register_tts``.

Same shape as :mod:`omnia.core.intelligence.providers.tts.registry`: each tool class registers itself with
the :func:`register_tool` decorator at import time, and everything else (the pipeline, the
settings catalog, the dependency derivation) reads :data:`TOOL_REGISTRY` instead of a
hand-maintained table. Adding a tool is therefore one subclass + one decorator + one import in
``tools/__init__.py`` — no edit to the service, the pipeline, or the UI.

A tool another plugin publishes (:mod:`...toolbox.contributed`) is answered here too, beside
the registered ones: :func:`get_tool` and :func:`registered_tools` see it while it is
published, so nothing that walks the tools has to know where one came from.

Pure module: imports only :mod:`.base`, :mod:`...toolbox.contributed` (which imports only
:mod:`.base`) plus stdlib, so concrete tools depend on it without a cycle (``registry`` ←
``base``; tools ← ``registry``; ``__init__`` ← tools).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import tr
from omnia.plugins.intelligence.smart_notes.engine.tools.base import Tool
from omnia.plugins.intelligence.smart_notes.toolbox.contributed import (
    ContributedTool,
    ContributedTools,
)

logger = get_logger("smart_notes")

if TYPE_CHECKING:
    from collections.abc import Callable

    from omnia.plugins.intelligence.smart_notes.config import CompiledToolSpec
    from omnia.plugins.intelligence.smart_notes.engine.tools.base import ToolContext

# name -> tool class. Builtin names are bare slugs ("ai", "cloze"); user-authored tools loaded
# from ``user_files/tools/`` register namespaced names ("user:<slug>"), so the two can never
# collide.
TOOL_REGISTRY: dict[str, type[Tool]] = {}


def register_tool(name: str) -> Callable[[type[Tool]], type[Tool]]:
    """Register a :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool` under ``name``.

    Args:
        name: The unique, stable config key the field's tool chain stores.

    Returns:
        A class decorator that records the class under ``name``.

    Raises:
        ValueError: If ``name`` is empty, or is already bound to a DIFFERENT class.
            Re-registering the SAME class under the same name is a no-op (so a module
            re-imported under a second path does not explode).
    """
    if not name:
        raise ValueError("register_tool requires a non-empty name")

    def decorator(cls: type[Tool]) -> type[Tool]:
        existing = TOOL_REGISTRY.get(name)
        if existing is not None and existing is not cls:
            raise ValueError(
                f"Tool name {name!r} already registered to {existing.__name__}"
            )
        TOOL_REGISTRY[name] = cls
        return cls

    return decorator


def unregister_tool(name: str) -> bool:
    """Remove ``name`` from the registry, returning whether it was registered.

    The counterpart :func:`register_tool` deliberately lacks: rebinding a name to a DIFFERENT
    class raises, which is right for builtins (a duplicate name is a bug) and wrong for the
    ``user:`` namespace, where re-loading an edited file is the normal case. The user-tool
    loader owns that namespace on disk — it drops a name before rebinding it, and drops one for
    good when the user deletes the file, so the picker stops offering a tool that no longer
    exists without restarting Anki.

    Args:
        name: The registered tool name.

    Returns:
        True when a registration was removed.
    """
    return TOOL_REGISTRY.pop(name, None) is not None


def get_tool(name: str) -> type[Tool] | None:
    """Return the tool CLASS registered under ``name``, or published under it by another
    plugin (:mod:`...toolbox.contributed`); None when neither."""
    return TOOL_REGISTRY.get(name) or ContributedTools.get(name)


def registered_tools() -> list[str]:
    """Return the names of the registered tools and of the ones other plugins publish, sorted."""
    return sorted(set(TOOL_REGISTRY) | set(ContributedTools.names()))


def resolve_tool(name: str) -> Tool | None:
    """Instantiate the tool registered under ``name`` (or None when unknown).

    Tools are stateless and take no constructor arguments, so instantiating per resolve is
    free and keeps the registry free of shared instances. An unknown name is NOT an error: a
    field may reference a user tool this device does not have, and the pipeline degrades that
    to an ``unknown_tool`` attempt and tries the next tool.
    """
    cls = get_tool(name)
    return None if cls is None else cls()


def tool_referenced_fields(specs: Iterable[CompiledToolSpec]) -> list[str]:
    """Return the note fields a compiled tool chain reads through its params.

    Feeds :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_prerequisites`, so a tool param
    that names a field (``sentence_field``, ``source_field``) becomes a real dependency edge
    for ordering, blocking and the graph UI. Unknown tools contribute nothing — a chain
    referencing a tool this device lacks must still order and generate.

    Args:
        specs: The rule's compiled tool chain, in run order.

    Returns:
        The referenced field names in chain order, duplicates included (the caller de-dupes
        case-insensitively alongside the prompt's refs).
    """
    referenced: list[str] = []
    for spec in specs:
        cls = get_tool(spec.name)
        if cls is None:
            continue
        # Guarded for the same reason the pipeline guards `run`: this is called while compiling
        # a note's rules, so a tool that raises here would abort the WHOLE note. From Phase 4 the
        # registry can hold user-authored classes loaded off disk, where that is a real risk.
        try:
            referenced.extend(cls.referenced_fields(spec.params))
        except Exception:
            logger.exception(
                "smart_notes: tool %r failed to report its referenced fields", spec.name
            )
    return referenced


def chain_reads_prompt(specs: Iterable[CompiledToolSpec]) -> bool:
    """Whether any tool in a compiled chain reads the field's PROMPT.

    The question :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_source_fields` asks before
    treating the prompt's ``{{refs}}`` as dependency edges. A chain of tools that all declare
    their own inputs (``cloze``'s ``sentence_field``, ``cloze_audio``'s ``source_field``) never
    looks at the prompt, so a prompt left behind from an earlier configuration must not keep
    ordering — or worse, BLOCKING — that field on refs nothing will read. Asked WITH each tool's
    params, because those same tools DO read the prompt when their param is blank.

    True for an empty chain (which compiles to the single ``ai`` tool) and true for a tool this
    build cannot resolve: an unknown chain cannot be judged, and dropping a real edge is the
    worse of the two mistakes — it lets a field generate before its input exists, which is wrong
    content rather than a wasted wait.

    Args:
        specs: The rule's compiled tool chain, in run order.

    Returns:
        True when at least one tool in the chain reads the prompt.
    """
    chain = list(specs)
    if not chain:
        return True
    for spec in chain:
        cls = get_tool(spec.name)
        if cls is None:
            return True
        try:
            if bool(cls.reads_prompt(spec.params)):
                return True
        except Exception:  # a malformed class must not decide the graph on our behalf
            logger.exception(
                "smart_notes: tool %r could not report whether it reads the prompt",
                spec.name,
            )
            return True
    return False


def chain_is_free(specs: Iterable[CompiledToolSpec]) -> bool:
    """Whether running a compiled chain again costs nothing and makes the same value.

    True when every tool is known here, ``deterministic`` and provider-free — a picker, a
    filename extractor. That is what lets a run make such a row again just to check it (a
    derived refresh; a follower whose source was made but came out the same): the remake
    spends nothing, and is only written when it differs. A voice, an image or an LLM call
    is never free, even when deterministic (``cloze_audio`` speaks with the row's voice).

    False for an empty chain (it compiles to the ``ai`` tool) and for a tool this build cannot
    resolve: what it would do cannot be known, so it is never run again on the learner's
    behalf. A class that does not declare its flags counts as costly.
    """
    chain = list(specs)
    if not chain:
        return False
    for spec in chain:
        cls = get_tool(spec.name)
        if (
            cls is None
            or not getattr(cls, "deterministic", False)
            or getattr(cls, "uses_provider", True)
        ):
            return False
    return True


def tool_kinds(cls: type[Tool]) -> frozenset[str]:
    """Return ``cls.kinds`` defensively, as an empty set when the class is malformed.

    Reading a class attribute is not safe once the registry can hold classes this repo did not
    write (Phase 4 loads user-authored tools from ``user_files/tools/``). ``getattr`` with a
    default only swallows ``AttributeError`` — the likelier slip is ``kinds`` written as a
    ``@property``, where the attribute EXISTS and is a property object, so ``kind in cls.kinds``
    raises ``TypeError`` from whatever is walking the registry. A bare string is the other trap:
    ``"tts" in "text"`` is a substring test, not membership.
    """
    try:
        kinds = cls.kinds
    except (
        Exception
    ):  # a descriptor that raises is still a malformed class, not our crash
        logger.exception("smart_notes: tool %r could not report its kinds", cls)
        return frozenset()
    if isinstance(kinds, (str, bytes)) or not isinstance(kinds, Iterable):
        logger.error(
            "smart_notes: tool %r declares kinds=%r, which is not a set of kinds",
            cls,
            kinds,
        )
        return frozenset()
    try:
        return frozenset(str(kind) for kind in kinds)
    except Exception:
        logger.exception("smart_notes: tool %r has an unreadable kinds", cls)
        return frozenset()


def tool_required_params(cls: type[Tool]) -> frozenset[str]:
    """Return ``cls.required_params`` defensively, empty when the class is malformed.

    Same rationale as :func:`tool_kinds` — the registry can hold user-authored classes loaded
    off disk, so a ``required_params`` written as a raising property or a bare string must cost
    that tool its validation, not take the picker down with it.
    """
    try:
        required = cls.required_params
    except Exception:  # a descriptor that raises is a malformed class, not our crash
        logger.exception(
            "smart_notes: tool %r could not report its required params", cls
        )
        return frozenset()
    if isinstance(required, (str, bytes)) or not isinstance(required, Iterable):
        logger.error(
            "smart_notes: tool %r declares required_params=%r, which is not a set of names",
            cls,
            required,
        )
        return frozenset()
    try:
        return frozenset(str(param) for param in required)
    except Exception:
        logger.exception("smart_notes: tool %r has an unreadable required_params", cls)
        return frozenset()


def tools_catalog(ctx: ToolContext) -> list[dict[str, Any]]:
    """Build the settings-UI payload describing every registered tool.

    Baked into the smart-notes dialog (like the provider catalog) so the tools picker paints
    without a ``pycmd`` round-trip.

    Args:
        ctx: The live tool context, so each tool can report what this machine is missing.

    Returns:
        One dict per tool, sorted by name: ``name``, ``label``, ``description``, ``kinds``
        (sorted), ``deterministic``, ``uses_provider`` (what makes the row's Provider/Model/Voice
        cells apply), ``required_params`` (the params the picker refuses to
        leave blank — see :attr:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool.required_params`),
        ``params_schema`` (the pydantic JSON schema, or None), ``unavailable_reason`` — the
        tool's ADVICE, which the picker shows without disabling the tool (see
        :meth:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool.availability`) —
        and ``prefill``: a tool another plugin publishes may say what each note type's field
        starts with when it is added (``{note type: [{field, params}]}``; ``{}`` otherwise).
    """
    catalog: list[dict[str, Any]] = []
    for name in registered_tools():
        cls = get_tool(name)
        if cls is None:  # withdrawn between listing and reading: not offered
            continue
        # One broken tool must cost only its own row, not the whole picker (and not the dialog,
        # which bakes this payload at open time). Phase 4 loads user-authored classes off disk.
        try:
            catalog.append(
                {
                    "name": name,
                    "label": tr(cls.label),
                    "description": tr(cls.description),
                    "kinds": sorted(tool_kinds(cls)),
                    "deterministic": cls.deterministic,
                    "uses_provider": cls.uses_provider,
                    "required_params": sorted(tool_required_params(cls)),
                    "params_schema": _params_schema(cls),
                    "unavailable_reason": cls.availability(ctx),
                    "prefill": (
                        cls.prefill() if issubclass(cls, ContributedTool) else {}
                    ),
                }
            )
        except Exception:
            logger.exception("smart_notes: tool %r could not describe itself", name)
    return catalog


def _params_schema(cls: type[Tool]) -> dict[str, Any] | None:
    """``cls``'s params JSON schema with the words a reader sees in the interface language.

    A param's ``title``/``description`` and its ``enum_labels`` are ``Text`` pairs; the schema
    pydantic hands back holds them as they are, so they are resolved here, on a copy (pydantic
    caches the schema it returns).
    """
    if cls.params_model is None:
        return None
    schema = cls.params_model.schema()
    properties = {
        key: _resolved_property(prop)
        for key, prop in (schema.get("properties") or {}).items()
    }
    return {**schema, "properties": properties}


def _resolved_property(prop: dict[str, Any]) -> dict[str, Any]:
    """One schema property with its shown words resolved (see :func:`_params_schema`)."""
    resolved = dict(prop)
    for key in ("title", "description"):
        if key in resolved:
            resolved[key] = tr(resolved[key])
    if isinstance(resolved.get("enum_labels"), list):
        resolved["enum_labels"] = [tr(label) for label in resolved["enum_labels"]]
    return resolved

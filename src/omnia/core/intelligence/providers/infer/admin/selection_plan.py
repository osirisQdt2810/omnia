"""``SelectionPlan``: a pick merged into what a server serves now, as ONE selection update.

``PUT /admin/selection`` replaces a kind's whole choice. For ``text``, ``image`` and
``embeddings`` that is one model, so a pick simply names it. ``stt`` and ``tts`` are lists: a
server serves several speech and voice models at once (a Smart Notes field speaking Vietnamese
with one, Voice Answer listening with another), so a pick there must keep every other model the
server serves rather than unload it. The Keys card's Save and a feature pane's mode switch both
plan their picks here, so the two can never disagree about what a pick keeps.

Pure: no I/O; it reads a :class:`~omnia.core.system.native_runtimes.omnia_infer.report.ServedSelection`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import SelectionUpdate
    from omnia.core.system.native_runtimes.omnia_infer.report import ServedSelection

#: The kinds a server serves several models of at once.
LIST_KINDS = frozenset({"stt", "tts"})


class SelectionPlan:
    """The picks to send, each kind merged into what the server serves now.

    Args:
        served: What the server serves now (``GET /admin/selection``).
    """

    def __init__(self, served: ServedSelection) -> None:
        self._served = served
        self._kinds: dict[str, Any] = {}

    def choose(self, kind: str, model: str, mode: str) -> SelectionPlan:
        """Serve ``model`` as ``kind`` in ``mode``; a list kind keeps the others it serves."""
        from omnia.core.intelligence.providers.infer.contract import ModelChoice

        wanted = ModelChoice(model=model, mode=mode)
        if kind not in LIST_KINDS:
            self._kinds[kind] = wanted
            return self
        self._kinds[kind] = (wanted, *self._others(kind, model))
        return self

    def drop(self, kind: str, model: str) -> SelectionPlan:
        """Stop serving ``model`` as the list ``kind`` (``stt``/``tts``); the others stay."""
        if kind in LIST_KINDS:
            self._kinds[kind] = self._others(kind, model)
        return self

    @property
    def kinds(self) -> frozenset[str]:
        """The kinds this plan changes."""
        return frozenset(self._kinds)

    def update(self) -> SelectionUpdate:
        """The one ``PUT /admin/selection`` body: every kind not planned is left as it is."""
        from omnia.core.intelligence.providers.infer.contract import SelectionUpdate

        return SelectionUpdate(**self._kinds)

    def _others(self, kind: str, model: str) -> tuple[Any, ...]:
        """Every model ``kind`` serves but ``model``, in its own mode: as this plan already
        has it, else as the server serves it now.

        A served model the server's filter no longer offers (``filtered``) is left out: named
        again, it would have the whole update refused (``400 model_not_offered``).
        """
        from omnia.core.intelligence.providers.infer.contract import ModelChoice

        planned = self._kinds.get(kind)
        if planned is not None:
            return tuple(choice for choice in planned if choice.model != model)
        return tuple(
            ModelChoice(model=served.model, mode=served.mode or "cpu")
            for served in self._served.served(kind)
            if served.model != model and not served.filtered
        )

"""Removing an installed model from one mode of an endpoint: the 🗑 on its row in the card's
open model list.

The 🗑 sits on the row of each installed model inside the opened list, as its own hit zone, so
the learner sees which model it removes, in the row's mode (only for a key the server lets
manage models; this computer's omnia-infer always has one). What goes is the server's
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.RemovalPlan`, read from its
listing with each mode's engine (:meth:`InferAdmin.usage`): the model's files only when no
other mode of it stays installed, its runtime only when no other installed model in a mode uses
that engine. When the model is gone from every mode, every choice that named it would point at
nothing; so before anything is sent the learner is shown where it is used, and after it is gone
each of those places falls back
(:class:`~omnia.core.intelligence.providers.endpoints.ModelUsages`):

* ``endpoint_remove_preview`` reads the plan off the Qt thread and pushes
  ``window.__snEndpointRemovePreview(provider, {model, mode, possible, question, places, more})``
  for the confirm: what goes and what stays, and every place that uses the model when it goes
  from every mode (at most :data:`SHOWN` of them, the rest counted);
* ``endpoint_remove`` reads the plan again, sends its ``DELETE /admin/models/{id}?part=…&mode=…``
  (which stops what runs on it first), waits for the server's job off the Qt thread, then — on
  the main thread — falls the places back when the model left every mode, lets every picker ask
  the server again, and pushes ``window.__snEndpointRemoved(provider, {model, freed,
  fell_back})`` (or ``{error}``).

Only loaded inside Anki.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t, tr
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext
from omnia.gui.intelligence.settings.controllers.installs.card import EndpointCard

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.endpoints import ModelUsages
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.system.native_runtimes.omnia_infer import RemovalPlan

logger = get_logger("ai_settings")

#: The places a confirm lists by name; the others are counted ("and 3 more").
SHOWN = 8
_MODES = ("cpu", "gpu")
#: How long a removal may take on the server before the card says it could not tell.
_WAIT_SECONDS = 120.0
_POLL_SECONDS = 0.5


class ModelRemovalController:
    """The 🗑 on an installed model's row: who uses it, then remove it and fall them back.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        components: Returns every component instance (``PluginManager.components()``, the
            ones already built), each asked where its own settings name the model. None (a
            window opened without the manager): an instance of each registered component,
            built on the first 🗑 and kept for the page's other presses.
        admin: Builds the :class:`InferAdmin` a call goes through; injected by tests.
        sleep: Waits between two reads of the server's job; injected by tests.
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        components: Optional[Callable[[], Iterable[Any]]] = None,
        admin: Optional[Callable[[], InferAdmin]] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._ctx = ctx
        self._components = components
        self._built: Optional[list[Any]] = None
        self._admin_factory = admin
        self._sleep = sleep
        self._card = EndpointCard(ctx)

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "endpoint_remove_preview": self.on_endpoint_remove_preview,
            "endpoint_remove": self.on_endpoint_remove,
        }

    def on_endpoint_remove_preview(self, data: dict[str, Any]) -> None:
        """What removing ``model`` from ``mode`` deletes and who keeps the rest, and (when it
        leaves every mode) every place that uses it, for the confirm (pushed back)."""
        provider = str(data.get("provider", ""))
        model = str(data.get("model", ""))
        mode = str(data.get("mode", ""))
        config = self._card.config_of(provider, data)
        if not provider or not model or mode not in _MODES or not config["base_url"]:
            self._push_preview(provider, {"model": model, "error": self._refused()})
            return

        def read() -> Optional[RemovalPlan]:
            return self._admin().usage(config).plan(model, mode)

        def answer(plan: Optional[RemovalPlan]) -> None:
            self._push_preview(provider, self._preview(provider, model, mode, plan))

        anki_compat.run_in_background(
            read,
            on_success=answer,
            on_failure=lambda exc: self._push_preview(
                provider, {"model": model, **self._card.failure_of(exc)}
            ),
            uses_collection=False,
        )

    def _preview(
        self, provider: str, model: str, mode: str, plan: Optional[RemovalPlan]
    ) -> dict[str, Any]:
        """The confirm's payload, on the main thread (the places read the settings)."""
        if plan is None:
            return {"model": model, "mode": mode, "error": self._not_installed()}
        places = self._usages().places(provider, model) if plan.leaves_model else []
        return {
            "model": model,
            "mode": mode,
            "possible": plan.possible,
            "question": tr(plan.question()),
            "places": [
                {"label": tr(place.label), "after": tr(place.after)}
                for place in places[:SHOWN]
            ],
            "more": max(len(places) - SHOWN, 0),
        }

    def on_endpoint_remove(self, data: dict[str, Any]) -> None:
        """Remove ``model`` from ``mode`` on the card's server as its plan says, then fall its
        places back when it left every mode."""
        provider = str(data.get("provider", ""))
        model = str(data.get("model", ""))
        mode = str(data.get("mode", ""))
        config = self._card.config_of(provider, data)
        if not provider or not model or mode not in _MODES or not config["base_url"]:
            self._push(provider, {"model": model, "error": self._refused()})
            return

        def remove() -> tuple[dict[str, Any], bool]:
            from omnia.core.system.native_runtimes.omnia_infer import JobStatus

            admin = self._admin()
            plan = admin.usage(config).plan(model, mode)
            if plan is None or not plan.possible:
                refused = self._not_installed() if plan is None else tr(plan.question())
                return {"state": "failed", "error": refused}, False
            job = admin.remove_model(config, model, mode=plan.mode, part=plan.part)
            status = JobStatus.read(job)
            waited = 0.0
            while status.running and waited < _WAIT_SECONDS:
                self._sleep(_POLL_SECONDS)
                waited += _POLL_SECONDS
                status = JobStatus.read(admin.job(config, status.job_id))
            return status.payload(), plan.leaves_model

        anki_compat.run_in_background(
            remove,
            on_success=lambda done: self._settle(provider, model, *done),
            on_failure=lambda exc: self._push(
                provider, {"model": model, **self._card.failure_of(exc)}
            ),
            uses_collection=False,
        )

    def _settle(
        self, provider: str, model: str, job: dict[str, Any], gone: bool = True
    ) -> None:
        """On the main thread: the model left that mode; when it left every mode, every
        place that used it falls back."""
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        if job.get("state") != "done":
            error = job.get("error") or t(
                "The server did not say the model was removed; check its card again.",
                "Server chưa báo đã gỡ model; hãy xem lại thẻ của nó.",
            )
            self._push(provider, {"model": model, "error": error})
            return
        usages = self._usages()
        places = usages.places(provider, model) if gone else []
        usages.fall_back(places)
        EndpointModelLister.forget()
        self._push(
            provider,
            {"model": model, "freed": job.get("freed", ""), "fell_back": len(places)},
        )

    def _usages(self) -> ModelUsages:
        from omnia.core.intelligence.providers.endpoints import ModelUsages

        return ModelUsages(self._ctx.repo, self._all_components())

    def _all_components(self) -> Iterable[Any]:
        """The manager's components, else every registered one, built once and kept: each
        only reads its settings here, so a second 🗑 (or the fall-back after the first) need
        not build every component again on the Qt thread."""
        if self._components is not None:
            return self._components()
        if self._built is None:
            self._built = _registered_components()
        return self._built

    def _admin(self) -> InferAdmin:
        if self._admin_factory is not None:
            return self._admin_factory()
        from omnia.core.intelligence.providers.infer import InferAdmin

        return InferAdmin.for_endpoint(self._ctx.repo, timeout=30)

    @staticmethod
    def _refused() -> str:
        return t("The server did not accept the request.", "Server không nhận yêu cầu.")

    @staticmethod
    def _not_installed() -> str:
        return t(
            "That model is not installed in this mode any more; check the card again.",
            "Model đó không còn được cài ở chế độ này; hãy xem lại thẻ.",
        )

    def _push(self, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.__snEndpointRemoved({json.dumps(provider)}, {json.dumps(payload)});"
        )

    def _push_preview(self, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.__snEndpointRemovePreview({json.dumps(provider)}, "
            f"{json.dumps(payload)});"
        )


def _registered_components() -> list[Any]:
    """A fresh instance of every registered component (a window opened without the manager):
    each only reads its settings here."""
    from omnia.core.registry import get_registered

    return [cls() for cls in get_registered().values()]

"""What removing one model from one mode may delete on an omnia-infer server (pure).

The unit a learner installs and removes on the 🔑 Keys card is a model in a mode: each mode is a
catalog variant with its own engine and weights format (Whisper on a Mac's CPU runs on one engine
with one format, on its GPU on another; on a CUDA machine one engine serves both modes from the
same files). :class:`RuntimeUsage` reads the server's listing asked with ``diagnostics=true``
(each mode's engine, its ``backend``: the catalog's variant → engine mapping) and the set installed,
and :meth:`RuntimeUsage.plan` says what a Remove of ``(model, mode)`` deletes
(:class:`RemovalPlan`):

* the model's **files**, only when no other mode of it stays installed: the server keeps a
  model's files in one folder for every mode and removes them all at once;
* its **runtime** (the engine's environment, a venv), only when no other installed
  ``(model, mode)`` runs on that engine; else, when the files must stay, only that mode's
  record of the engine (every other model on it runs in the other mode), so the mode reads
  not installed while the venv stays;
* nothing, when neither may go: the plan says who still uses them.

The plan is also the confirm's words ("Frees 2.6 GB: the model 2.5 GB + its runtime 120 MB (no
other installed model uses it).", "Frees 2.5 GB. The CPU runtime stays: Whisper base · CPU still
uses it.", "Its files stay: the CPU still uses them. Nothing is freed on disk.") and the
``DELETE`` it sends (``part``, ``mode``). Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from omnia.core.language.i18n import Text, join
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import size_text

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import LibraryListing

#: The modes a model may be installed in, CPU first.
MODES = ("cpu", "gpu")
#: What the runtime part of a plan does.
KEEP, MODE_ONLY, WHOLE = "keep", "mode", "whole"


@dataclass(frozen=True)
class Variant:
    """One model in one mode, as the server lists it.

    Attributes:
        model: The model id.
        name: Its name, for the words.
        mode: ``cpu`` | ``gpu``.
        engine: The engine serving it there (``""``: the server did not say).
        installed: Whether a request naming it in this mode loads it (its runtime prepared
            and its files there).
        runtime_mib: What its engine's environment takes for this mode.
        files_mib: What its files take on disk.
    """

    model: str
    name: str
    mode: str
    engine: str = ""
    installed: bool = False
    runtime_mib: int = 0
    files_mib: int = 0

    def label(self) -> Text:
        """ "Whisper base · CPU", the way the confirm names it."""
        return Text("{name} · {mode}", "{name} · {mode}").format(
            name=self.name or self.model, mode=self.mode.upper()
        )


@dataclass(frozen=True)
class RemovalPlan:
    """What a Remove of :attr:`target` deletes, who keeps the rest, and the request it is.

    Attributes:
        target: The variant removed.
        files: Its model's files go (no other mode of it stays installed).
        runtime: :data:`WHOLE` (its engine's environment goes), :data:`MODE_ONLY` (only that
            mode's record of the engine: the mode reads not installed, the venv stays) or
            :data:`KEEP`.
        env_mode: The ``mode`` the request names for the environment (``""``: every mode the
            model resolves to that engine in).
        files_kept_for: The other installed modes of the model, which keep its files.
        runtime_users: The other installed variants running on its engine.
    """

    target: Variant
    files: bool
    runtime: str
    env_mode: str = ""
    files_kept_for: tuple[Variant, ...] = ()
    runtime_users: tuple[Variant, ...] = ()

    @property
    def possible(self) -> bool:
        """Whether the Remove changes anything (else the mode cannot be removed alone)."""
        return self.files or self.runtime != KEEP

    @property
    def leaves_model(self) -> bool:
        """Whether the model is installed in no mode afterwards (the places using it fall
        back)."""
        return self.files

    @property
    def part(self) -> str:
        """The request's ``part``: ``all`` | ``weights`` | ``env`` (``""``: nothing to send)."""
        if self.files:
            return "all" if self.runtime == WHOLE else "weights"
        return "env" if self.runtime != KEEP else ""

    @property
    def mode(self) -> str:
        """The request's ``mode`` (``""``: every mode)."""
        return self.env_mode if self.runtime != KEEP else ""

    @property
    def freed_mib(self) -> int:
        """What it frees, as the plan knows it (the job says what it really freed)."""
        files = self.target.files_mib if self.files else 0
        runtime = self.target.runtime_mib if self.runtime == WHOLE else 0
        return files + runtime

    def question(self) -> Text:
        """The confirm's words: what is freed, and what stays and why."""
        if not self.possible:
            return Text(
                "It cannot be removed on its own: its files are used by {files}, and its "
                "runtime by {users}. Nothing is freed on disk.",
                "Không gỡ riêng được: tệp của nó đang được {files} dùng, và runtime của nó "
                "đang được {users} dùng. Không giải phóng gì trên ổ đĩa.",
            ).format(
                files=_names(self.files_kept_for), users=_names(self.runtime_users)
            )
        files = size_text(self.target.files_mib)
        runtime = size_text(self.target.runtime_mib)
        if self.files and self.runtime == WHOLE:
            return Text(
                "Frees {total}: the model {files} + its runtime {runtime} (no other "
                "installed model uses it).",
                "Giải phóng {total}: model {files} + runtime của nó {runtime} (không model "
                "nào khác đã cài dùng nó).",
            ).format(total=size_text(self.freed_mib), files=files, runtime=runtime)
        if self.files and self.runtime_users:
            return Text(
                "Frees {files}. The {mode} runtime stays: {users} still uses it.",
                "Giải phóng {files}. Runtime {mode} vẫn giữ: {users} vẫn dùng nó.",
            ).format(
                files=files,
                mode=self.target.mode.upper(),
                users=_names(self.runtime_users),
            )
        if self.files:
            return Text("Frees {files}.", "Giải phóng {files}.").format(files=files)
        stays = Text(
            "Its files stay: the {modes} still uses them.",
            "Tệp của nó vẫn giữ: {modes} vẫn dùng chúng.",
        ).format(modes=", ".join(v.mode.upper() for v in self.files_kept_for))
        if self.runtime == WHOLE:
            return Text(
                "Frees {runtime}: its runtime (no other installed model uses it). {stays}",
                "Giải phóng {runtime}: runtime của nó (không model nào khác đã cài dùng "
                "nó). {stays}",
            ).format(runtime=runtime, stays=stays)
        return Text(
            "{stays} Nothing is freed on disk.",
            "{stays} Không giải phóng gì trên ổ đĩa.",
        ).format(stays=stays)


class RuntimeUsage:
    """Which installed variants use which engine and files, read from a listing.

    Args:
        variants: Every model's variant in every mode the server lists it in.
    """

    def __init__(self, variants: Iterable[Variant]) -> None:
        self._variants = tuple(variants)

    @classmethod
    def read(cls, listing: LibraryListing) -> RuntimeUsage:
        """The variants of a ``GET /admin/models?diagnostics=true`` answer (a mode with no
        ``backend`` has an unknown engine: it never counts as sharing one)."""
        found: list[Variant] = []
        for model in listing.models:
            for mode in MODES:
                state = model.modes.get(mode)
                if state is None:
                    continue
                backend = getattr(state, "backend", None)
                found.append(
                    Variant(
                        model=model.id,
                        name=model.name,
                        mode=mode,
                        engine=str(getattr(backend, "engine", "") or ""),
                        installed=bool(state.supported and state.installed),
                        runtime_mib=int(state.env_mib or 0),
                        files_mib=int(
                            model.installed_mib or state.weights_mib or model.size_mib
                        ),
                    )
                )
        return cls(found)

    def variant(self, model: str, mode: str) -> Optional[Variant]:
        """``model`` in ``mode``, or None when the server does not list it there."""
        return next(
            (v for v in self._variants if v.model == model and v.mode == mode), None
        )

    def users(self, engine: str, *, besides: Variant) -> tuple[Variant, ...]:
        """The installed variants other than ``besides`` running on ``engine``."""
        if not engine:
            return ()
        return tuple(
            v
            for v in self._variants
            if v.installed and v.engine == engine and v != besides
        )

    def plan(self, model: str, mode: str) -> Optional[RemovalPlan]:
        """What removing ``model`` from ``mode`` deletes (None: it is not installed there)."""
        target = self.variant(model, mode)
        if target is None or not target.installed:
            return None
        siblings = tuple(
            v for v in self._variants if v.model == model and v.mode != mode
        )
        kept_for = tuple(v for v in siblings if v.installed)
        files = not kept_for
        users = self.users(target.engine, besides=target)
        same_mode = [v for v in users if v.mode == mode]
        if not target.engine:
            runtime = KEEP  # the server did not say which engine: never guess a removal
        elif not users:
            runtime = WHOLE
        elif not same_mode and not files:
            runtime = MODE_ONLY
        else:
            runtime = KEEP
        # Every mode of the model resolved to this engine: ``""`` removes it for all of them.
        # Else only this mode: ``""`` would also remove the other mode's (another) engine.
        one_engine = all(v.engine == target.engine for v in siblings)
        env_mode = "" if runtime == WHOLE and one_engine else mode
        return RemovalPlan(
            target=target,
            files=files,
            runtime=runtime,
            env_mode=env_mode,
            files_kept_for=kept_for,
            runtime_users=users,
        )


def _names(variants: Sequence[Variant]) -> Text:
    """Their labels, joined (at most three, then "and N more")."""
    shown = [v.label() for v in variants[:3]]
    if len(variants) > 3:
        shown.append(
            Text("and {count} more", "và {count} chỗ khác").format(
                count=len(variants) - 3
            )
        )
    return join(", ", shown)

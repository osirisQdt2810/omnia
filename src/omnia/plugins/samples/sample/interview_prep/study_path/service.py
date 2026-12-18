"""Study Path while it runs: its hooks, its sweeps, its map (:class:`StudyPathService`).

A sample feature is built anew on every start of the Sample Library, so what lives between two
calls (the runner, the last map) is held here, and published while it runs under
:data:`StudyPathService.CAPABILITY` (ADR-019): the map's page finds it by name, and finds
nothing once the feature stops. The page's listeners are published the same way, under
:data:`StudyPathService.LISTENERS` (ADR-089), so neither side holds the other.

Everything that touches the collection runs on the collection thread (a collection op for a
write, a background query for a read); this object only schedules and hands results back.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.components.services import CardHolds
from omnia.core.language.i18n import join, message_of, t
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_prep.study_path.config import (
    StudyPathSettings,
)
from omnia.plugins.samples.sample.interview_prep.study_path.decks import (
    DeckMover,
    DeckOrganiser,
)
from omnia.plugins.samples.sample.interview_prep.study_path.report import PathReport
from omnia.plugins.samples.sample.interview_prep.study_path.rules import (
    MARK_KEY,
    OWNER,
    DailyBudget,
    Role,
)
from omnia.plugins.samples.sample.interview_prep.study_path.sweep import (
    FIRST_SWEEP_DELAY_MS,
    HOLD,
    PathRunner,
    PathWriter,
    SweepJob,
    SweepSetup,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("study_path")

#: The screens whose end means reviews may have opened something.
_REVIEW_STATES = ("review",)
#: How long the unlock toast stays up.
TOAST_MS = 5000
#: The toast's first line: the feature's name, the same in every language.
_TOAST_HEAD = "<b>Study Path</b>"  # i18n: keep (a feature name)


class StudyPathService:
    """Study Path running on the note types of one scope.

    Args:
        ctx: The Sample Library's context (its config, log and seams).
        scope: Where Study Path is on, and with which settings.
    """

    #: The name the running service is published under.
    CAPABILITY = "study_path.map"
    #: The prefix the map's listeners are published under.
    LISTENERS = "study_path.listener."
    #: Where the map is drawn: its bundle's pane in the settings window (Interview Prep's).
    MAP_PANE = "sample:interview-prep"
    #: What Omnia publishes to open its settings window on a pane, with a script for the page
    #: drawn there (a name, so no settings code is imported here).
    SETTINGS = "omnia.settings"

    def __init__(self, ctx: PluginContext, scope: FeatureScope) -> None:
        self._ctx = ctx
        settings = scope.settings
        self._settings = (
            settings if isinstance(settings, StudyPathSettings) else StudyPathSettings()
        )
        self._entries = {
            name: (
                getattr(entry, "role", "none"),
                dict(getattr(entry, "card_roles", {})),
            )
            for name, entry in scope.entries.items()
        }
        self._runner = PathRunner(self._make_job, self._on_swept, ctx.log)
        self._report: Optional[PathReport] = None

    # --- lifecycle ---------------------------------------------------------------------
    def start(self) -> None:
        """Declare the hold, hook in, publish, and sweep once the window has settled."""
        CardHolds.declare(HOLD)
        anki_compat.subscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.subscribe_hook("state_did_change", self._on_state)
        anki_compat.subscribe_hook("sync_did_finish", self._on_sync)
        anki_compat.subscribe_hook("day_did_change", self._on_day)
        services.provide(self.CAPABILITY, self)
        self._runner.arm_first()

    def stop(self) -> None:
        """Unhook and withdraw; the locks stay (switching off is :meth:`release_all`'s)."""
        self._runner.close()
        anki_compat.unsubscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.unsubscribe_hook("state_did_change", self._on_state)
        anki_compat.unsubscribe_hook("sync_did_finish", self._on_sync)
        anki_compat.unsubscribe_hook("day_did_change", self._on_day)
        if services.lookup(self.CAPABILITY) is self:
            services.revoke(self.CAPABILITY)
        CardHolds.withdraw(OWNER)

    @classmethod
    def running(cls) -> Optional[StudyPathService]:
        """The service running now, or None."""
        found = services.lookup(cls.CAPABILITY)
        return found if isinstance(found, StudyPathService) else None

    @classmethod
    def release_all(cls) -> None:
        """Study Path is off on every note type: let every lock go (if there is one).

        Looked for first off the main thread, so a collection with nothing of ours (every
        start of an Omnia where Study Path was never on) writes nothing at all.
        """
        cls.notify({"state": "off", "fsrs": True})
        anki_compat.single_shot(FIRST_SWEEP_DELAY_MS, cls._release_if_marked)

    @classmethod
    def notify(cls, payload: Mapping[str, Any]) -> None:
        """Hand ``payload`` to every open map."""
        for listener in services.provided(cls.LISTENERS).values():
            try:
                listener(dict(payload))  # type: ignore[operator]
            # Broad at this boundary: a page gone half-closed must not stop the others.
            except Exception:
                logger.exception("study_path: a map listener failed")

    # --- what the map asks -------------------------------------------------------------
    def recheck(self) -> None:
        """A full sweep now; the map is pushed when it is done."""
        self._runner.request_now()

    def last_report(self) -> Optional[PathReport]:
        """The map of the last sweep, or None before the first one."""
        return self._report

    def note_states(self, note_ids: Iterable[int]) -> dict[int, dict[str, Any]]:
        """Where each of ``note_ids`` stands at the last sweep (Conversation View's steps).

        ``{note id: {state, locked, missing, topics}}`` (:class:`~.report.notes.NoteStates`);
        empty before the first sweep, and for a note that plays no gated role.
        """
        report = self._report
        return report.note_states(note_ids) if report is not None else {}

    def open_topic(self, topic_key: str) -> bool:
        """Open the settings window on the map's Topics view, ``topic_key`` in focus.

        False (nothing opens) for a topic the last map does not have, or where Omnia has no
        settings window to open.
        """
        report = self._report
        opener = services.lookup(self.SETTINGS)
        if report is None or not report.knows(topic_key) or not callable(opener):
            return False
        opener(
            self.MAP_PANE,
            f"window.studyPath && window.studyPath.focusTopic({json.dumps(topic_key)})",
        )
        return True

    def preview_organise(self, done: Callable[[dict[str, Any]], None]) -> None:
        """The dry run of Organise decks, read off the main thread, then ``done(preview)``."""
        setup = self._setup()

        def read() -> dict[str, Any]:
            col = anki_compat.main_window().col
            snapshot = setup.reader(col).read(col)
            return DeckOrganiser(setup.layout).plan(snapshot).payload()

        anki_compat.run_in_background(
            read,
            on_success=done,
            on_failure=lambda exc: done({"error": message_of(exc)}),
        )

    def apply_organise(
        self, fingerprint: str, done: Callable[[dict[str, Any]], None]
    ) -> None:
        """Move the cards the confirmed preview listed, as one undo step, then re-sweep."""
        setup = self._setup()
        mover = DeckMover(
            lambda col: setup.reader(col).read(col), DeckOrganiser(setup.layout)
        )

        def moved(_changes: Any) -> None:
            done({"moved": True})
            self._runner.request_now()

        anki_compat.run_collection_op(
            lambda col: mover.apply(col, fingerprint),
            on_success=moved,
            on_failure=lambda exc: done({"error": message_of(exc)}),
        )

    # --- sweeps ------------------------------------------------------------------------
    def _setup(self) -> SweepSetup:
        settings = self._settings
        return SweepSetup(
            entries=self._entries,
            rules=settings.thresholds(),
            layout=settings.layout(),
            prefix=settings.topic_prefix,
            release_to_front=settings.release_to_front,
            lock_started=settings.lock_started_notes,
            budgets=self._budgets(),
        )

    def _make_job(self) -> SweepJob:
        return SweepJob(self._setup())

    def _counters(self) -> dict[str, Any]:
        """The stored ``{role: {day, count}}``, read FRESH: a sweep changes it while on."""
        stored = self._ctx.config.raw_section(OWNER).get("unlock_counter")
        return dict(stored) if isinstance(stored, Mapping) else {}

    def _budgets(self) -> dict[Role, DailyBudget]:
        counters = self._counters()
        return {
            role: DailyBudget.from_stored(cap, counters.get(role.value))
            for role, cap in self._settings.caps().items()
        }

    def _on_swept(self, job: SweepJob) -> None:
        """Keep the day's count, push the map, and say what opened."""
        if job.plan.opened:
            counters = self._counters()
            for role in job.plan.released_notes:
                if role in job.budgets:
                    counters[role.value] = job.budgets[role].stored()
            try:
                self._ctx.config.update_section(OWNER, {"unlock_counter": counters})
            # Broad at this boundary: what a failed config write raises depends on the
            # storage backend. A lost count only lets a few more notes open today.
            except Exception:
                logger.exception("study_path: could not save the day's count")
        self._report = job.report
        self.notify(job.report.payload())
        if job.news and self._settings.show_unlock_toasts:
            anki_compat.show_tooltip(join("<br>", [_TOAST_HEAD, *job.news]), TOAST_MS)

    # --- hooks -------------------------------------------------------------------------
    def _on_answer(self, reviewer: Any, card: Any, _ease: int) -> None:
        """A learn or practice answer may open something: sweep once the answers stop.

        Never raises: it runs after every answer, and a bug here must cost the follow-up only.
        """
        try:
            if self._role_of(card) in (Role.LEARN, Role.PRACTICE):
                # Read NOW, while the answer is the step on top: the sweep runs later.
                self._runner.request_soon(anki_compat.undo_last_step(), reviewer)
        except Exception:
            logger.exception("study_path: could not process an answer")

    def _role_of(self, card: Any) -> Role:
        found = self._entries.get(anki_compat.card_note_type_name(card))
        if found is None:
            return Role.NONE
        role, cards = found
        own = cards.get(anki_compat.card_template_name(card))
        return Role.read(own if own is not None else role)

    def _on_state(self, new_state: str, old_state: str) -> None:
        if old_state in _REVIEW_STATES and new_state != old_state:
            self._runner.request_now()

    def _on_sync(self, *_args: Any) -> None:
        self._runner.request_now()

    def _on_day(self) -> None:
        self._runner.request_now()

    # --- switched off ------------------------------------------------------------------
    @classmethod
    def _release_if_marked(cls) -> None:
        if cls.running() is not None:
            return  # switched on again meanwhile
        window = anki_compat.main_window()
        if window is None or getattr(window, "col", None) is None:
            return

        def marked() -> bool:
            return bool(anki_compat.find_card_ids(f"has-cd:{MARK_KEY}", window.col))

        anki_compat.run_in_background(
            marked,
            on_success=lambda found: cls._release() if found else None,
            on_failure=lambda exc: logger.error("study_path: %s", exc),
        )

    @staticmethod
    def _release() -> None:
        anki_compat.run_collection_op(
            PathWriter().clear_all, on_failure=StudyPathService._release_failed
        )

    @staticmethod
    def _release_failed(exc: Exception) -> None:
        logger.error("study_path: could not release its locks: %s", exc)
        anki_compat.show_tooltip(
            t(
                "Omnia: Study Path could not unsuspend the cards it held — see the Omnia "
                "log.",
                "Omnia: Study Path không bỏ tạm ngưng được các thẻ nó đã giữ — xem log của "
                "Omnia.",
            )
        )

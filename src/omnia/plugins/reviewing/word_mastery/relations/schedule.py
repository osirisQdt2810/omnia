"""When Memory Stages sweeps the collection, and what a sweep leaves for the next one."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.plugin import PluginContext
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings
from omnia.plugins.reviewing.word_mastery.relations.gate import (
    UnlockGate,
)
from omnia.plugins.reviewing.word_mastery.relations.sweep import (
    SweepPlanner,
    UnlockBudget,
)
from omnia.plugins.reviewing.word_mastery.relations.sweeper import (
    CollectionSweeper,
    SweepRunner,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

logger = get_logger()

# Long enough for the main window to settle after the profile opens; the sweep itself runs on
# the collection thread.
FIRST_SWEEP_DELAY_MS = 2000


class SweepSchedule:
    """The unlock-chain sweeps of one enable: on profile open, after a sync, after an answer.

    Args:
        plugin_id: The config section the sweep's state is kept in (``word_mastery``).
    """

    def __init__(self, plugin_id: str) -> None:
        self._plugin_id = plugin_id
        self._ctx: Optional[PluginContext] = None
        self._settings = WordMasterySettings()
        self._setups: Mapping[str, NoteTypeSetup] = {}
        self._gate = UnlockGate()
        self._lapsed: set[int] = set()
        self._runner: Optional[SweepRunner] = None
        # Bumped per enable, so a first-sweep timer armed by an earlier enable (before a
        # settings reload) does not fire a second full sweep.
        self._generation = 0

    @property
    def running(self) -> bool:
        """Sweeps can be requested (between :meth:`open` and :meth:`close`)."""
        return self._runner is not None

    def open(
        self,
        ctx: PluginContext,
        settings: WordMasterySettings,
        setups: Mapping[str, NoteTypeSetup],
        lapsed: set[int],
    ) -> None:
        """Start taking sweep requests; ``lapsed`` is the plugin's live set of lapsed cards."""
        self._ctx = ctx
        self._settings = settings
        self._setups = setups
        self._lapsed = lapsed
        self._runner = SweepRunner(self.make_sweeper, ctx.log, self.on_swept)

    def arm_first_sweep(self) -> None:
        """One full sweep once the main window has settled (replaced by an earlier sync)."""
        self._generation += 1
        generation = self._generation
        anki_compat.single_shot(
            FIRST_SWEEP_DELAY_MS, lambda: self._first_sweep(generation)
        )

    def request(self, note_ids: Optional[list[int]], **kwargs: Any) -> None:
        """Sweep ``note_ids`` (None: every configured note) on the collection thread.

        Keyword arguments go to :meth:`~.sweeper.SweepRunner.request` (``initiator``,
        ``join_step``).
        """
        if self._runner is not None:
            self._runner.request(note_ids, **kwargs)

    def on_sync(self, *_args: Any) -> None:
        """A sync landing before the startup sweep's timer replaces it: one sweep, not two."""
        self._generation += 1
        self.request(None)

    def close(self, *, switched_off: bool) -> None:
        """Stop sweeping; when the learner ``switched_off`` the feature, release every lock.

        A profile close or a settings reload leaves the feature on, and its cards locked.
        Switched off, it leaves no trace: every card Omnia locked is unsuspended and every mark
        goes.
        """
        if self._runner is not None:
            self._runner.close()
        if switched_off:
            anki_compat.run_collection_op(
                CollectionSweeper.clear_all, on_failure=self._clear_failed
            )
        self._runner = None
        self._ctx = None

    def make_sweeper(self) -> CollectionSweeper:
        """The sweeper for one run, over the settings and lapses as they are now."""
        to_front = self._settings.release_to_front
        return CollectionSweeper(
            self._setups,
            SweepPlanner(
                self._gate,
                hold_below=self._settings.hold_below,
                release_to_front=to_front,
            ),
            lapsed=frozenset(self._lapsed),
            budgets={name: self.budget(name) for name in self._setups},
            catch_up=to_front and not self.caught_up(),
        )

    def budget(self, note_type: str) -> UnlockBudget:
        """``note_type``'s unlock budget today, read FRESH: the stored count changes while on.

        Stored per note type (``unlock_counter = {note type: {day, count}}``); the flat
        ``{day, count}`` kept before ADR-091 reads as a fresh day.
        """
        setup = self._setups.get(note_type)
        cap = setup.daily_unlock_cap if setup is not None else 0
        return UnlockBudget.from_stored(cap, self._counters().get(note_type))

    def _counters(self) -> dict[str, Any]:
        if self._ctx is None:
            return {}
        stored = self._ctx.config.raw_section(self._plugin_id).get("unlock_counter")
        if not isinstance(stored, dict):
            return {}
        return {k: v for k, v in stored.items() if isinstance(v, dict)}

    def caught_up(self) -> bool:
        """The one-off "move earlier releases to the front" already ran on this collection.

        Read FRESH, like the budget: the first full sweep sets it while the plugin is enabled.
        Kept in the plugin's config, which lives in (and syncs with) the collection — so it is
        once per collection, not per device. Two devices sweeping before they sync both catch
        up, which only moves the same cards to the front twice.
        """
        # ponytail: cards released while the option is switched off are not caught up when it
        # is switched back on -- clear ``front_catch_up`` when the option goes off if that
        # matters to anyone.
        if self._ctx is None:
            return False
        stored = self._ctx.config.raw_section(self._plugin_id).get("front_catch_up")
        return isinstance(stored, dict) and stored.get("done") is True

    def on_swept(self, sweeper: CollectionSweeper) -> None:
        """Persist what a sweep leaves behind for the next one.

        The unlock count, so the daily cap holds across restarts and devices; and that the
        one-off catch-up ran, so it runs once.
        """
        if self._ctx is None:
            return
        values: dict[str, Any] = {}
        if sweeper.plan.released_notes:
            counters = self._counters()
            for name in sweeper.plan.released_by_type:
                if name in sweeper.budgets:
                    counters[name] = sweeper.budgets[name].stored()
            values["unlock_counter"] = counters
        if sweeper.caught_up:
            values["front_catch_up"] = {"done": True}
        if not values:
            return
        try:
            self._ctx.config.update_section(self._plugin_id, values)
        # Broad at this boundary: what a failed config write raises depends on the storage
        # backend. A lost count only lets a few more notes unlock today; a lost catch-up flag
        # only moves the same cards to the front once more.
        except Exception:
            logger.exception("word_mastery: could not save the sweep's state")

    def _first_sweep(self, generation: int) -> None:
        if generation == self._generation and self._runner is not None:
            self._runner.request(None)

    @staticmethod
    def _clear_failed(exc: Exception) -> None:
        logger.error("word_mastery: could not release locked cards: %s", exc)
        anki_compat.show_tooltip(
            t(
                "Omnia: Memory Stages could not unsuspend its locked cards — see the Omnia "
                "log.",
                "Omnia: Memory Stages không bỏ tạm ngưng được các thẻ nó đã khóa — xem log "
                "của Omnia.",
            )
        )

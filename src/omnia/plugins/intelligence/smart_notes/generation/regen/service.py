"""The regeneration capability Smart Notes publishes for other plugins (:class:`RegenerationService`).

See the package docstring for the contract; this module is the service itself and the two
policies its callers differ by (the clippers' buttons, the review-edit refresh).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.plugins.intelligence.smart_notes.engine import (
    compile_note_type_rules,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import note_materializer
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    StatusRecorder,
    judges_whole_note,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.classifier import (
    FieldClassifier,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.note_access import (
    NoteAccess,
    NoteSnapshot,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.outcome import (
    STATUS_BLOCKED,
    STATUS_ERROR,
    STATUS_GENERATED,
    STATUS_READY,
    STATUS_SKIPPED,
    FieldOutcome,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.wording import (
    is_are,
    join_names,
    skip_message,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesNoteTypeConfig,
        SmartNotesSettings,
    )
    from omnia.plugins.intelligence.smart_notes.engine import (
        GenerationResult,
        GenerationService,
    )


logger = get_logger("smart_notes")


@dataclass(frozen=True)
class _Policy:
    """What distinguishes one caller of the shared regeneration path from another.

    ``allowed`` is the caller's own switch, read from the CURRENT settings on every request.
    ``off_message`` is what every attempted field reports when that switch is off.
    ``compare_and_set`` keeps (rather than overwrites) a target that changed between the read
    and the write-back — see :meth:`NoteAccess.write_back`. ``status_alone`` lets a
    run that wrote no content still write the note to record its generation status.
    """

    allowed: Callable[[SmartNotesSettings], bool]
    off_message: str
    compare_and_set: bool
    status_alone: bool = True


# The clippers' regenerate buttons: their own switch, and an unconditional write (the clipper
# contract, ADR-019, is unchanged by the review-edit refresh).
_CLIPPER_POLICY = _Policy(
    allowed=lambda settings: bool(settings.regenerate_from_clippers),
    off_message="Regeneration from the clippers is switched off "
    "(Tools → Omnia → Smart Notes).",
    compare_and_set=False,
)


# The review-edit refresh: a separate switch, and compare-and-set, because it runs in the
# background while the user goes on reviewing — possibly a sibling card of the same note.
_REVIEW_EDIT_POLICY = _Policy(
    allowed=lambda settings: bool(settings.refresh_after_review_edit),
    off_message="Refreshing after a review edit is switched off "
    "(Tools → Omnia → Smart Notes).",
    compare_and_set=True,
    # This runs while the user reviews, and ANY note write redraws the card on screen. A run
    # that changed no content is not worth that for a tag; content writes still carry it.
    status_alone=False,
)


class RegenerationService:
    """Turns Smart Notes' generation machinery into an interface a stranger can call safely.

    Published under :data:`REGENERATION_SERVICE` while the plugin is enabled and withdrawn on
    disable, so a consumer's ``lookup`` returning ``None`` IS the "Smart Notes is off" answer.
    """

    def __init__(
        self,
        settings_provider: Callable[[], Optional[SmartNotesSettings]],
        service: GenerationService,
        *,
        logger: Any = None,
    ) -> None:
        """Initialise the service.

        Args:
            settings_provider: Returns the CURRENT settings, or ``None`` when there is no
                collection to read them from. Called fresh on every request — the store
                re-reads the collection per action, so a toggle flipped mid-session (or on
                another device) applies to the very next click.
            service: The plugin's generation service, shared with every other entry point.
            logger: Where failures are recorded; defaults to the add-on's ``smart_notes``
                logger.
        """
        self._settings_provider = settings_provider
        self._service = service
        self._notes = NoteAccess()
        self._classifier = FieldClassifier()
        self._logger = logger if logger is not None else get_logger("smart_notes")

    # --- the published capability ----------------------------------------------------------
    def can_regenerate(self) -> bool:
        """Whether the user has left the clippers' regenerate buttons switched on.

        Note-independent, so a caller asks it once to decide whether to offer the buttons at
        all; :meth:`regenerate` re-checks it anyway, because the answer can change between the
        render and the click.

        Raises:
            Exception: The settings could not be read (see :meth:`_settings`). Deliberately
                not swallowed: the clipper's write path turns that into a server error rather
                than telling the user they switched the buttons off.
        """
        settings = self._settings()
        return bool(settings is not None and settings.regenerate_from_clippers)

    def field_states(self, note_id: int) -> dict[str, str]:
        """Return one status per field of the note, generating NOTHING.

        The clipper renders a button and a tooltip per field from this, so it must be cheap and
        it must never raise: an unreadable note, a broken config, anything at all, degrades to
        an empty map (no buttons) rather than an exception the UI cannot act on.

        A field that would be attempted is :data:`STATUS_READY`; the rest carry the same reason
        codes :meth:`regenerate` would report. :data:`STATUS_BLOCKED` here is a PREDICTION — the
        hard prerequisites this build can see, evaluated against the note as it stands and
        assuming every other attempted field succeeds. It is deliberately optimistic (it can
        only under-report), because a run is the authority and a preview that refused a field
        the engine would have generated is worse than one that offered it.

        The master switch is NOT folded in: it is note-independent, :meth:`can_regenerate`
        already answers it, and duplicating it here would let the two disagree.
        """
        try:
            snapshot = self._notes.read(note_id)
            config = self._config_for(snapshot)
            # ``None`` = every field of the note, resolved in ONE place (see :meth:`FieldClassifier.classify`),
            # so this preview and the run it previews cannot drift into different field lists.
            order, refusals, candidates = self._classifier.classify(
                config, snapshot, None
            )
            blocked = self._classifier.predicted_blocks(config, snapshot, candidates)
            return {
                name: (
                    refusals[name].status
                    if name in refusals
                    else (STATUS_BLOCKED if name in blocked else STATUS_READY)
                )
                for name in order
            }
        except (
            Exception
        ):  # boundary: a UI asking "what can I offer?" gets an answer, always
            self._logger.exception(
                "smart_notes: could not read field states for note %s", note_id
            )
            return {}

    def regenerate(
        self, note_id: int, fields: Optional[Sequence[str]] = None
    ) -> list[FieldOutcome]:
        """Regenerate ``fields`` of the note (every field it has when ``None``).

        **Always overwrites.** This entry point exists to make a field AGAIN, so the per-field
        ``overwrite`` flag — which protects an automatic batch from clobbering work already
        done — is not what a user pressing a button labelled "regenerate" meant.

        The per-field ``enabled`` checkbox is honoured STRICTLY: a field whose Generate box is
        unticked comes back :data:`STATUS_RULE_OFF` and is not generated. The DAG is honoured
        among whatever was requested, so a field asked for together with the field it reads sees
        the fresh value, while a field asked for ALONE reads its dependency as the note holds it.

        Returns one :class:`FieldOutcome` per requested field, always, in the requested order —
        and for ``fields=None`` that is every field the NOTE has, in the note type's own order,
        exactly the list :meth:`field_states` previews. One field failing never stops another,
        and no per-field problem is raised — it is reported.

        Raises:
            Exception: Only when the note itself cannot be read (it was deleted, or Anki's main
                thread never answered). Everything after that point is an outcome, not a raise.
        """
        return self._regenerate(note_id, fields, _CLIPPER_POLICY)

    def refresh(self, note_id: int, fields: Sequence[str]) -> list[FieldOutcome]:
        """Remake ``fields`` because a field they depend on was edited while reviewing.

        Called by the review-edit refresher
        (:class:`~omnia.plugins.intelligence.smart_notes.generation.edit_refresh.ReviewEditRefresher`)
        with the stale closure of the user's edit, never with the edited fields themselves. Runs the
        SAME path as :meth:`regenerate` — always overwrites, honours ``overwrite_scope`` and the
        per-field Generate box — with two differences:

        * gated by ``refresh_after_review_edit``, not by ``regenerate_from_clippers``: turning
          the clipper buttons off must not silently stop this, nor the other way round;
        * **compare-and-set.** A target the user changed while it was being generated is kept
          and reported :data:`STATUS_SKIPPED`. The refresh runs in the background while the
          user goes on reviewing, so the next card may well be a sibling of this note — and a
          field they fix there must survive the write-back of a refresh they never watched.

        Raises:
            Exception: Only when the note itself cannot be read (see :meth:`regenerate`).
        """
        return self._regenerate(note_id, list(fields), _REVIEW_EDIT_POLICY)

    def _regenerate(
        self, note_id: int, fields: Optional[Sequence[str]], policy: _Policy
    ) -> list[FieldOutcome]:
        """The body :meth:`regenerate` and :meth:`refresh` share, parameterised by ``policy``.

        ``fields`` of ``None`` means every field the note has.
        """
        snapshot = self._notes.read(note_id)
        settings = self._settings()
        config = self._config_for(snapshot, settings)
        order, refusals, candidates = self._classifier.classify(
            config, snapshot, None if fields is None else list(fields)
        )
        if settings is None or not policy.allowed(settings):
            # Refusals are kept as they are: "there is no rule for this field" stays true
            # whatever the switch says, and pointing the user at a setting that would not help
            # them is worse than saying nothing.
            return [
                refusals.get(name)
                or FieldOutcome(name, STATUS_BLOCKED, policy.off_message)
                for name in order
            ]
        if config is None or not candidates:
            return [refusals[name] for name in order]
        return self._run(
            snapshot,
            config,
            settings,
            order,
            refusals,
            candidates,
            compare_and_set=policy.compare_and_set,
            status_alone=policy.status_alone,
        )

    # --- classification (shared by both public methods) -------------------------------------
    def _config_for(
        self,
        snapshot: NoteSnapshot,
        settings: Optional[SmartNotesSettings] = None,
    ) -> Optional[SmartNotesNoteTypeConfig]:
        """Return the note type's smart-notes config, or ``None`` when it has none."""
        if settings is None:
            settings = self._settings()
        if settings is None:
            return None
        return settings.note_type_config(snapshot.note_type)

    # --- the run ------------------------------------------------------------------------------
    def _run(
        self,
        snapshot: NoteSnapshot,
        config: SmartNotesNoteTypeConfig,
        settings: SmartNotesSettings,
        order: list[str],
        refusals: dict[str, FieldOutcome],
        candidates: list[str],
        *,
        compare_and_set: bool = False,
        status_alone: bool = True,
    ) -> list[FieldOutcome]:
        """Generate the candidate fields, write them back, and account for every one of them.

        ``compare_and_set`` turns on the write-back's compare-and-set (see
        :meth:`NoteAccess.write_back`): a target that changed since ``snapshot`` was read is kept.
        ``status_alone`` allows a write that only records the generation status.
        """
        writer = GeneratedNoteWriter(StatusRecorder.for_settings(settings))
        rows = {row.field: row for row in config.fields}
        # A one-off config holding ONLY the requested rows, exactly as they are configured. Not
        # ``single_field_config``: that forces ``enabled=True`` for the editor menu, which here
        # would silently generate a field whose Generate box the user deliberately unticked.
        sub_config = config.copy(update={"fields": [rows[name] for name in candidates]})
        # Memoised per note so the media bytes are added ONCE: the chain needs the reference
        # during the run, the write-back needs it afterwards, and a second ``add_media_file``
        # would store a second copy under a renamed file the note never points at. Kept raw
        # (main-thread only) and wrapped for the generation phase below; the write-back already
        # runs on the main thread, so it calls this directly.
        materialize_once = note_materializer(snapshot.note_id)
        # Read once and used twice — to decide, and to explain. A field the scope protects is
        # dropped silently by `should_skip_rule`, so the reason has to be reconstructed after
        # the fact from the same value that caused it.
        scope = str(settings.overwrite_scope)
        try:
            # Pooled, like every other generation path. "Generate all" on a note with ten
            # fields is ten provider round trips, and a person is watching a spinner while they
            # happen; serial would make the DAG's independent branches wait on each other for
            # no reason. The pool is built here and torn down by the context manager, and the
            # ceiling is the same `workers()` the batch runner and the editor button use, so
            # this surface cannot fan out wider than they do.
            with pooled_dispatch(settings.workers()) as dispatch:
                results, blocked, failed = self._service.generate_note(
                    sub_config,
                    dict(snapshot.fields),
                    allow_empty_fields=bool(settings.allow_empty_fields),
                    force_overwrite=True,
                    # Honoured HERE above all, because this is the one entry point that forces
                    # overwrite: the editor button and review pre-generation only fill empty
                    # fields, which every scope permits. A user who chose `ours_only` to protect
                    # what they typed by hand, then used the clipper's "generate this field",
                    # had it destroyed anyway — and the setting sits three rows above the
                    # "a clipper can rewrite a field you edited by hand" warning it appears to
                    # answer.
                    overwrite_scope=scope,
                    # A refresh nobody watches must not empty what the note already holds.
                    keep_filled=compare_and_set,
                    materialize=lambda rule, result: self._notes.on_main(
                        lambda: materialize_once(rule, result)
                    ),
                    note_id=snapshot.note_id,
                    dispatch=dispatch,
                )
        except Exception as exc:
            # A whole-note failure — a hard dependency cycle in the note type's rules, or a
            # media write that could not reach the main thread. No single field is to blame, so
            # every attempted field carries the same reason and the caller still gets its full
            # list back rather than an exception it cannot render.
            self._logger.exception(
                "smart_notes: regeneration of note %s failed outright", snapshot.note_id
            )
            # English on purpose, not ``message_of``: the outcomes go back to a clipper through
            # the loopback, and its replies stay English (the clipper speaks its own language).
            reason = str(exc) or exc.__class__.__name__  # i18n: keep
            self._record_broken(snapshot, writer, materialize_once, status_alone)
            return [
                refusals.get(name) or FieldOutcome(name, STATUS_ERROR, reason)
                for name in order
            ]
        # Only a run that judged every generatable field may CLEAR tags; a partial one (one
        # field regenerated while another is still empty and failed) can only add them.
        status = GenerationStatus.of(
            blocked,
            failed,
            complete=judges_whole_note(config, candidates, snapshot.fields),
        )
        written, kept = self._notes.write_back(
            snapshot,
            results,
            materialize_once,
            writer,
            status,
            unchanged_since=snapshot.fields if compare_and_set else None,
            status_alone=status_alone,
        )
        outcomes = dict(refusals)
        for rule, _result in results:
            name = rule.target_field
            if name in kept:
                outcomes[name] = FieldOutcome(
                    name,
                    STATUS_SKIPPED,
                    "Edited while it was being regenerated — your edit was kept.",
                )
                continue
            outcomes[name] = (
                FieldOutcome(name, STATUS_GENERATED, "", written[name])
                if name in written
                else FieldOutcome(
                    name,
                    STATUS_ERROR,
                    "Generated, but the note could not be updated — see the Omnia log.",
                )
            )
        for block in blocked:
            outcomes[block.target_field] = FieldOutcome(
                block.target_field,
                STATUS_BLOCKED,
                f"Needs {join_names(block.missing)}, which {is_are(block.missing)} still empty.",
            )
        for failure in failed:
            # Both FailedField kinds land here: ``error`` (a tool broke) and ``unproductive``
            # (every tool declined). The chain's own summary — "cloze: word not found; ai: HTTP
            # 401" — is the message, because it is the only text that says WHICH step gave up.
            outcomes[failure.field] = FieldOutcome(
                failure.field,
                STATUS_ERROR,
                # English (``str``): the outcome is a clipper's loopback reply (ADR-032).
                str(failure.error) or "The generation chain produced nothing.",
            )
        self._account_for_skips(sub_config, snapshot, candidates, outcomes, scope)
        return [outcomes[name] for name in order]

    def _account_for_skips(
        self,
        sub_config: SmartNotesNoteTypeConfig,
        snapshot: NoteSnapshot,
        candidates: list[str],
        outcomes: dict[str, FieldOutcome],
        overwrite_scope: str,
    ) -> None:
        """Give a status to every candidate the engine never reported on.

        This is a DERIVATION, not a signal the engine emits. ``should_skip_rule`` drops a field
        silently, and ``generate_note`` offers no way to tell "skipped" from "never scheduled" —
        so a field appearing in none of ``results``/``blocked``/``failed`` was skipped, and the
        reason has to be worked out from the state that reached it.

        Forcing overwrite rules out the already-filled branch, but NOT the scope branch: a
        field whose current content the scope protects is dropped here too. Without
        ``overwrite_scope`` this derivation reported those as "found nothing to generate" — to a
        user who had just asked for a regeneration, about a field that is not empty, with no
        mention of the one setting that caused it.
        """
        missing = [name for name in candidates if name not in outcomes]
        if not missing:
            return
        rules = {
            rule.target_field: rule for rule in compile_note_type_rules(sub_config)
        }
        for name in missing:
            outcomes[name] = FieldOutcome(
                name,
                STATUS_SKIPPED,
                skip_message(
                    rules.get(name),
                    snapshot.fields,
                    outcomes,
                    overwrite_scope=overwrite_scope,
                ),
            )

    def _record_broken(
        self,
        snapshot: NoteSnapshot,
        writer: GeneratedNoteWriter,
        materialize: Callable[[Any, GenerationResult], str],
        status_alone: bool,
    ) -> None:
        """Tag a note whose whole run raised as failed — never at the cost of the reply."""
        try:
            self._notes.write_back(
                snapshot,
                [],
                materialize,
                writer,
                GenerationStatus(broken=True),
                status_alone=status_alone,
            )
        except Exception:  # the caller is already reporting the run's own failure
            self._logger.exception(
                "smart_notes: could not record the failure of note %s", snapshot.note_id
            )

    def _settings(self) -> Optional[SmartNotesSettings]:
        """Read the CURRENT settings on the Qt main thread.

        The provider reads the collection's config (``col.get_config``), and every public
        method here may be running off the main thread — the clippers call from an HTTP worker,
        the review-edit refresh from a background op that does not hold the collection. Read
        there, it would be two threads in the backend at once.
        """
        return self._notes.on_main(self._settings_provider)

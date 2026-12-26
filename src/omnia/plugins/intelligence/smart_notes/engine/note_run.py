"""One note's level-by-level generation state: the gates, the chaining, and the commit.

This is the whole of ``generate_note``'s note-level policy, lifted out of its ``for`` loop and
split into the two phases that loop always had implicitly:

* a READ phase — the row's own condition (``applies_when``), the hard-prerequisite block gate
  and the skip predicate — which must see a consistent field map and decide, for a whole
  dependency level at once, what runs;
* a WRITE phase — results, ``produced``, the working map, ``materialize`` — which must apply
  in rule order.

Making the split explicit is what lets a level's fields run concurrently without their gates
racing each other's writes. Both phases run on the caller's (driver) thread; only the tool
chains between them are dispatched. That placement is not incidental:

* the skip predicate is the SILENT drop path (a skipped field is recorded nowhere), so
  evaluating it inside a worker against a map another worker is mutating would resurrect
  precisely the "no output, no error" bug this feature spent a release removing;
* ``materialize`` writes media through Anki's collection, so keeping it on the driver thread
  is what makes the per-note memo dict safe without a lock — and what makes a cancelled wave
  unable to orphan a media file.

Having ONE object own this also means the batch runner can overlap many notes without a second
implementation of the same gates drifting away from this one.

**Following a source** (``FieldDep.recompute``). A field that already holds a value is normally
skipped, which is right for the expensive rows and wrong for the cheap derived ones: when a run
remakes ``Synonyms``, a ``Relation (synonym)`` picked from the OLD list would otherwise stay
behind. A rule with a ``recompute`` edge onto a field whose value this run CHANGED is therefore
dispatched again even though it is filled (still under the overwrite scope), and picks from the
source as it stands after the run.

A FREE follower (:func:`~.tools.registry.chain_is_free`: a picker, no provider, no voice) also
follows a source this run MADE (dispatched for itself, whatever came of it): that keeps it right
when the source came out the same or failed — a pick left over from an older list is put right
too, instead of waiting for a change that may never come — and checking costs nothing. A follower
that costs something to make again (a voice, an image, an LLM call) follows only a CHANGED
source: remaking every voice whose source came out the same is what had a derived refresh
re-voice thousands of notes, leaving the old clips behind. An empty follower is not following
anything: it is filled like any empty field.

A follower's remake is only reported when it differs from what the field holds, and a follower
is never "made" for this purpose — so a chain of followers stops at the first one that came out
the same. A follower whose chain now declines (the source no longer yields anything) is cleared
rather than left describing the old source.

**Cleaning a list** (``list_cleanup``). A text result whose rule carries a
:class:`~omnia.plugins.intelligence.smart_notes.config.ListCleanup` is cleaned by
:class:`~omnia.plugins.intelligence.smart_notes.engine.lists.sanitiser.ListSanitiser` before it
is chained or written, so the batched route and the single-note route clean alike.

Pure logic — no ``aqt``/``anki``, no threading.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Optional, Union

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import text_of
from omnia.plugins.intelligence.smart_notes.engine.dependencies.ordering import (
    order_rule_levels,
    order_rules,
)
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.lists.sanitiser import ListSanitiser
from omnia.plugins.intelligence.smart_notes.engine.rules import (
    blocking_prerequisites,
    should_skip_rule,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import chain_is_free
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    unstamp,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
    from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
        PipelineResult,
    )

logger = get_logger("smart_notes")

_Materializer = Callable[["SmartNotesFieldRule", "GenerationResult"], str]


@dataclass(frozen=True)
class BlockedField:
    """A field that was NOT generated because a HARD prerequisite was empty/failed.

    ``missing`` lists the prerequisite field names (display case) that were blank or had
    themselves been blocked/failed. Blocking is transitive: a blocked field puts no value in
    the working map, so its own hard dependents block in turn.

    Every name here is one the chain READS — see :func:`blocking_prerequisites`. A field that
    only appears in the row's ``depends_on`` cannot reach this list, because its contents have
    no route into the output and waiting for them could not change the result. That is what
    makes "needs" an honest word for everything in ``missing``.
    """

    target_field: str
    missing: list[str]


@dataclass(frozen=True)
class FailedField:
    """A field whose whole tool chain ran without producing anything, and was isolated.

    Recording it (instead of letting the exception abort the whole note) lets sibling fields
    that already succeeded still be written; ``error`` is the chain's attempt summary — for the
    legacy single-``ai`` chain, the provider exception's own message — for surfacing a
    count/diagnostic to the user. Like a blocked field, it produces no value, so its own hard
    dependents block transitively.

    ``kind`` splits the two ways a chain ends empty-handed:

    * ``"error"`` — at least one tool BROKE (provider/network failure, bad params). This is the
      only kind a pre-tools config can produce, since the ``ai`` tool either produces or raises.
    * ``"unproductive"`` — every tool simply declined (``not_applicable``) or came up empty:
      nothing is wrong, there was just nothing to make here.

    ``note_id`` is the note the field belongs to. It defaults to 0 and is carried purely so a
    log line stays attributable once several notes generate at once — with notes interleaved,
    "which note was that?" is otherwise unanswerable from ``omnia.log``.
    """

    field: str
    error: str
    kind: str = "error"
    note_id: int = 0


class NoteRun:
    """The generation state of ONE note, walked one dependency level at a time.

    Usage is a three-beat loop the caller drives, so the caller — not the engine — decides how
    widely each level is actually run::

        while not run.done:
            level = run.next_dispatch()          # gates, on this thread
            run.commit(dispatch.run(units))      # chaining + media, on this thread
        results, blocked, failed = run.finish()

    The caller's ``fields`` map is never mutated: a working copy is taken at construction (the
    editor path hands in the live note's values and reads them again afterwards).
    """

    def __init__(
        self,
        rules: list[SmartNotesFieldRule],
        fields: dict[str, str],
        *,
        note_id: int = 0,
        allow_empty_fields: bool = False,
        force_overwrite: bool = False,
        overwrite_scope: str = ALWAYS,
        keep_filled: bool = False,
        materialize: Optional[_Materializer] = None,
    ) -> None:
        if force_overwrite:
            rules = [rule.copy(update={"overwrite": True}) for rule in rules]
        self.note_id = note_id
        self.working: dict[str, str] = dict(fields)
        self._allow_empty_fields = allow_empty_fields
        # Deciding to refresh filled fields (force_overwrite / the per-field flag) is a separate
        # question from whose work may be destroyed doing it.
        self._overwrite_scope = overwrite_scope
        # Nobody asked for these fields by name, so an empty answer does not empty a filled one.
        self._keep_filled = keep_filled
        self._materialize = materialize
        self._levels = order_rule_levels(rules)
        # Each rule's position in ``order_rules``' one-at-a-time order. Levels are a DIFFERENT
        # (equally valid) topological order, so outputs assembled level-major would come back in
        # a different sequence than they always have — for the golden fixture, [Def, Pic, Audio,
        # Usage] instead of the [Def, Usage, Pic, Audio] three tests pin. Sorting on this at
        # finish() is what keeps the observable triple identical to the sequential engine's.
        self._position = {
            id(rule): index for index, rule in enumerate(order_rules(rules))
        }
        self._level_index = 0
        self._dispatched: list[SmartNotesFieldRule] = []
        self._snapshot: Mapping[str, str] = MappingProxyType({})
        # Every output list is kept as (canonical position, value) so finish() can restore
        # order_rules' order without having to search for the rule that produced an entry.
        self._results: list[
            tuple[int, tuple[SmartNotesFieldRule, GenerationResult]]
        ] = []
        self._blocked: list[tuple[int, BlockedField]] = []
        self._failed: list[tuple[int, FailedField]] = []
        # Lower-cased target names that generated a non-error result this run. Media results
        # ARE chained (as their reference) when a materializer is supplied, but a caller that
        # supplies none still leaves them out of ``working``; ``produced`` records the success
        # either way, so a hard prerequisite on a media field stays satisfied.
        self._produced: set[str] = set()
        # Lower-cased target names whose value this run actually CHANGED, and those dispatched
        # for THEMSELVES (not as followers) whatever came of it: what a ``recompute`` edge
        # follows (the second only for a free follower). Then the rules dispatched only because
        # they follow one.
        self._changed: set[str] = set()
        self._made: set[str] = set()
        self._following: set[int] = set()

    @property
    def done(self) -> bool:
        """Whether every dependency level has been dispatched and committed."""
        return self._level_index >= len(self._levels)

    @property
    def snapshot(self) -> Mapping[str, str]:
        """The read-only field map the CURRENT level's rules must all see.

        Frozen once per level, before any of it is dispatched, so every rule in the level reads
        the same values no matter what order they finish in. Read-only so a tool that mutates
        what it was handed fails loudly here instead of silently changing a sibling's inputs.
        """
        return self._snapshot

    def next_dispatch(self) -> list[SmartNotesFieldRule]:
        """Advance to the next level and return the rules of it that must actually run.

        Applies the gates, in rule order, on the calling thread: a rule not meant for this note
        (its ``applies_when`` field is empty) is dropped first and recorded nowhere, so it is
        neither made, nor blocked, nor counted; a rule with an unmet hard prerequisite is
        recorded as a :class:`BlockedField` and dropped; a rule the skip predicate rejects is
        dropped silently (as it always has been). Freezes :attr:`snapshot` for whatever remains.
        """
        level = self._levels[self._level_index]
        self._level_index += 1
        dispatch: list[SmartNotesFieldRule] = []
        for rule in level:
            if not rule.applies_to(self.working):
                # Empty by design on this kind of note: reporting it blocked would bury the
                # notes that really wait on something under the ones that never will.
                continue
            missing = self._missing_hard_prerequisites(rule)
            if missing:
                self._blocked.append(
                    (
                        self._position[id(rule)],
                        BlockedField(rule.target_field, missing),
                    )
                )
                continue  # writes no value → hard dependents block transitively
            if should_skip_rule(
                rule,
                self.working,
                allow_empty_fields=self._allow_empty_fields,
                overwrite_scope=self._overwrite_scope,
            ):
                if not self._follows_a_source(rule):
                    continue
                self._following.add(id(rule))
            else:
                self._made.add(rule.target_field.strip().lower())
            dispatch.append(rule)
        self._dispatched = dispatch
        self._snapshot = MappingProxyType(dict(self.working))
        return list(dispatch)

    def commit(self, outcomes: list[Union[PipelineResult, Exception]]) -> None:
        """Apply the level's outcomes, in the order :meth:`next_dispatch` returned its rules.

        ``outcomes`` must align one-to-one with that list — which is exactly why the dispatch
        seam guarantees input order. An outcome that is an ``Exception`` is a worker that broke
        outside the pipeline's own guard; it becomes that field's :class:`FailedField` rather
        than escaping to the caller, so one field can never discard a note's siblings (nor, in
        a batch, be blamed on every note in the wave).
        """
        if len(outcomes) != len(self._dispatched):
            raise ValueError(
                f"commit got {len(outcomes)} outcomes for {len(self._dispatched)} rules"
            )
        for rule, outcome in zip(self._dispatched, outcomes, strict=True):
            position = self._position[id(rule)]
            if isinstance(outcome, Exception):
                self._failed.append(
                    (
                        position,
                        FailedField(
                            rule.target_field, text_of(outcome), "error", self.note_id
                        ),
                    )
                )
                continue
            following = id(rule) in self._following
            if outcome.produced is None and following and not outcome.errored:
                # It follows a source that no longer yields anything: what it holds was made
                # from the OLD source, so it is cleared instead of left behind.
                self._apply(rule, position, GenerationResult("text", text=""))
                continue
            if outcome.produced is None:
                # The chain is exhausted: one field's failure must not abort the note. (The
                # pipeline already logged any tool that raised, with its traceback.)
                self._failed.append(
                    (
                        position,
                        FailedField(
                            rule.target_field,
                            outcome.summary,
                            "error" if outcome.errored else "unproductive",
                            self.note_id,
                        ),
                    )
                )
                # Not added to results/produced/working, so its hard dependents block
                # transitively (same as a blocked field).
                continue
            self._apply(rule, position, outcome.produced)
        self._dispatched = []

    def _apply(
        self, rule: SmartNotesFieldRule, position: int, result: GenerationResult
    ) -> None:
        """Record one produced result, chain it into the working map, and note a change."""
        result = self._cleaned(rule, result)
        target = rule.target_field.strip().lower()
        before = str(self.working.get(rule.target_field, ""))
        value: Optional[str] = None
        if result.kind == "text" and result.text is not None:
            value = result.text
        elif result.kind in ("image", "tts") and self._materialize is not None:
            # Media belongs in the working map too — as the REFERENCE the note will hold,
            # not as bytes. Without it a field reading an audio field sees blank, and
            # should_skip_rule drops that field before its tools are ever consulted: no
            # output, no error, nothing to explain it. That is exactly what a tool
            # extracting a filename out of [sound:…] needs to read.
            value = self._materialize(rule, result)
        self._produced.add(target)
        if value is None:
            # A media result with no materializer: no reference to chain or compare, so it is
            # reported but not counted as a change its followers would re-read stale.
            self._results.append((position, (rule, result)))
            return
        if (
            self._keep_filled
            and _visible(before)
            and not _visible(value)
            and not chain_is_free(rule.tools)
        ):
            logger.info(
                "smart_notes: note %s: the new %s came back empty; the old one is kept",
                self.note_id,
                rule.target_field,
            )
            return
        changed = _visible(value) != _visible(before)
        self.working[rule.target_field] = value
        if changed:
            self._changed.add(target)
        elif id(rule) in self._following:
            return  # remade only to follow a source, and it came out the same: no write
        self._results.append((position, (rule, result)))

    def _cleaned(
        self, rule: SmartNotesFieldRule, result: GenerationResult
    ) -> GenerationResult:
        """``result`` with its list cleaned when the rule asks for it (``list_cleanup``)."""
        cleanup = rule.list_cleanup
        if cleanup is None or result.kind != "text" or not result.text:
            return result
        head = self._value(cleanup.head_field.strip() or rule.base_field)
        excluded = self._value(cleanup.exclude_field.strip())
        text = ListSanitiser(head, excluded).clean(result.text)
        return result if text == result.text else replace(result, text=text)

    def _value(self, name: str) -> str:
        """A field's value in the working map (case-insensitive), without Omnia's mark."""
        if not name:
            return ""
        wanted = name.lower()
        for key, value in self.working.items():
            if key.strip().lower() == wanted:
                return unstamp(str(value))
        return ""

    def _follows_a_source(self, rule: SmartNotesFieldRule) -> bool:
        """Whether a filled ``rule`` must be made again because a source it follows moved.

        Asked only of a rule the skip predicate has just dropped. It runs again when one of its
        ``recompute`` edges points at a field this run changed — or, for a free rule only, made
        (see the module docstring) — AND the predicate, with the overwrite switch on, would let
        it: so the overwrite scope still protects what the user wrote, and a rule whose sources
        are all blank still waits.
        """
        follows = {
            dep.field.strip().lower() for dep in rule.depends_on if dep.recompute
        }
        moved = self._changed
        if chain_is_free(rule.tools):
            moved = moved | self._made
        if not follows & moved:
            return False
        return not should_skip_rule(
            rule.copy(update={"overwrite": True}),
            self.working,
            allow_empty_fields=self._allow_empty_fields,
            overwrite_scope=self._overwrite_scope,
        )

    def finish(
        self,
    ) -> tuple[
        list[tuple[SmartNotesFieldRule, GenerationResult]],
        list[BlockedField],
        list[FailedField],
    ]:
        """Return ``(results, blocked, failed)`` in :func:`order_rules`' canonical order.

        Sorting here — rather than trusting the order things happened to be committed in — is
        what makes the triple independent of the level structure, of the worker count and of
        completion order. Callers (and three golden tests) read these lists positionally.
        """
        return (
            [value for _, value in sorted(self._results, key=lambda item: item[0])],
            [value for _, value in sorted(self._blocked, key=lambda item: item[0])],
            [value for _, value in sorted(self._failed, key=lambda item: item[0])],
        )

    def _missing_hard_prerequisites(self, rule: SmartNotesFieldRule) -> list[str]:
        """Return the rule's hard prerequisites that are unmet (case-insensitive).

        A prerequisite is satisfied when it holds a non-blank value in the working map (an input
        field or a chained text result) OR its producing rule generated successfully this run
        (covers image/tts fields, whose embed refs are not chained into the map when no
        materializer was supplied). It is "missing" only when it is genuinely blank AND was not
        produced — the case where it was itself blocked or its generation yielded an empty
        value, which propagates the block transitively.

        Safe to evaluate one level at a time: a hard prerequisite IS an edge, so its producer
        sits in an EARLIER level and has already committed. No rule can be waiting on a sibling
        of its own level.
        """
        present = {
            name.strip().lower()
            for name, value in self.working.items()
            if str(value).strip()
        }
        present |= self._produced
        return [
            prereq
            for prereq in blocking_prerequisites(rule)
            if prereq.strip().lower() not in present
        ]


def _visible(value: str) -> str:
    """``value`` as a reader sees it, for "did it change": without Omnia's mark or edge space."""
    return unstamp(value).strip()

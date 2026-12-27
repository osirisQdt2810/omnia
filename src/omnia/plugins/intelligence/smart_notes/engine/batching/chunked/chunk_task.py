"""One batched call for several notes' same field (:class:`ChunkTask`), and what it degrades into."""

from __future__ import annotations

import json
import secrets
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import TYPE_CHECKING, Any, Optional, Union

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.provider import PromptParts
from omnia.core.language.i18n import Text, text_of
from omnia.plugins.intelligence.smart_notes.config import DEFAULT_TOOL_NAME
from omnia.plugins.intelligence.smart_notes.engine.batching.batcher import (
    FieldWork,
    WaveTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.budget import (
    FieldBudget,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.protocol import (
    ENVELOPE,
    ID_BYTES,
    ITEMS_SCHEMA,
    BatchShapeError,
    collapsed_indexes,
    match_items,
    parse_batch_items,
)
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
    extract_field_refs,
)
from omnia.plugins.intelligence.smart_notes.engine.markdown import (
    answer_to_html,
)
from omnia.plugins.intelligence.smart_notes.engine.models import ReplyCheck
from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
    PipelineResult,
    ToolAttempt,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub


logger = get_logger("smart_notes")


@dataclass(frozen=True)
class ChunkAttempt:
    """What one batched call came back with: what matched, and how it failed if it did.

    ``responded`` is the distinction the ladder turns on. An answer that ARRIVED and none of
    which could be routed is a shape problem the model will repeat: its field goes to
    single-note calls for the rest of the run (no halved retry first). A call that never
    produced an answer at all is a provider problem: its notes go to individual calls, where
    the retry policy and per-field isolation apply.
    """

    matched: dict[int, str] = dataclass_field(default_factory=dict)
    error: Optional[Exception] = None
    # A 429 is the one failure that must not fan out into K individual retries.
    rate_limited: bool = False
    responded: bool = False


class ChunkTask(WaveTask):
    """K notes' worth of ONE field, answered by a single provider call — or safely by fewer.

    Owns the whole fallback ladder documented at the top of this module. Nothing it does can
    produce a wrong-content-no-error outcome: every route out of here either applies content the
    provider tagged with that exact note's id, or runs the note's own ordinary call, or records
    an explicit field error.
    """

    def __init__(
        self,
        slots: Sequence[int],
        works: Sequence[FieldWork],
        *,
        providers: ProviderHub,
        budget: FieldBudget,
        key: tuple[str, ...],
    ) -> None:
        super().__init__(slots)
        self._works = list(works)
        self._providers = providers
        self._budget = budget
        self._key = key
        self._check = ReplyCheck()

    def run(self) -> list[Union[PipelineResult, Exception]]:
        """Resolve every note in the chunk, one way or another, in slot order."""
        resolved: dict[int, PipelineResult] = {}
        self._resolve(list(range(len(self._works))), resolved)
        return [resolved[index] for index in range(len(self._works))]

    def _resolve(self, indexes: list[int], resolved: dict[int, PipelineResult]) -> None:
        """Fill ``resolved`` for every index in ``indexes``, descending the ladder as needed."""
        attempt = self._send(indexes)
        if attempt.rate_limited:
            # No fan-out. K individual retries inside a rate-limit window amplify precisely the
            # thing that limited us — and ``kind="error"`` (which an error attempt produces)
            # keeps every one of these notes out of ``empty_note_ids``, whose consumer deletes
            # clipped notes. A provider outage must never look like "nothing to make here".
            error = attempt.error or ProviderError(
                Text("rate limited", "bị giới hạn tần suất"), status_code=429
            )
            for index in indexes:
                resolved[index] = errored(error)
            self._log("rate-limited, no fallback", indexes, attempt.error)
            return
        for index, content in attempt.matched.items():
            resolved[index] = produced(content)
        missing = [index for index in indexes if index not in resolved]
        if not missing:
            return
        if attempt.responded and not attempt.matched and len(missing) > 1:
            # An answer arrived and none of it could be routed — a truncated reply, a refusal,
            # ids we never sent, or (the common case with a small local model) JSON that is
            # broken for a multi-note answer. Such a model does not get better at it on the
            # next chunk: the field goes to single-note calls for the rest of the run, at once,
            # instead of spending a halved retry on every cohort first.
            self._budget.unusable(self._key, 1)
            self._log(
                "unusable response; single-note calls for this field from now on",
                missing,
                attempt.error,
            )
        else:
            self._log("falling back per note", missing, attempt.error)
        for index in missing:
            resolved[index] = self._solo(index)

    def _send(self, indexes: list[int]) -> ChunkAttempt:
        """Make ONE batched call for ``indexes`` and report what could be routed from it."""
        by_id: dict[str, int] = {}
        items: list[dict[str, Any]] = []
        values_by_index: dict[int, Mapping[str, str]] = {}
        for index in indexes:
            item_id = secrets.token_hex(ID_BYTES)
            while item_id in by_id:  # pragma: no cover - 1-in-16M, but silence is worse
                item_id = secrets.token_hex(ID_BYTES)
            by_id[item_id] = index
            values_by_index[index] = self._values(self._works[index])
            items.append({"id": item_id, "values": values_by_index[index]})
        rule = self._works[indexes[0]].rule
        parts = PromptParts(
            ENVELOPE.replace("__TASK__", rule.prompt),
            json.dumps(items, ensure_ascii=False),
        )
        llm = self._providers.llm(model=rule.model, provider=rule.provider)
        try:
            raw, _usage = llm.generate_json(
                # A COPY: the schema is a module constant handed to provider code that is
                # contractually allowed to "adapt it to its own wire format", and every chunk of
                # a wave would otherwise pass the same object from a different thread. No
                # shipped provider mutates it; one deepcopy per chunk is cheaper than finding
                # out that a future one does.
                parts,
                schema=deepcopy(ITEMS_SCHEMA),
                # Sized to THIS chunk, not to the module's ceiling — see FieldBudget.tokens_for
                # for why a chunk caps its output where a solo call does not.
                max_tokens=self._budget.tokens_for(self._key, len(indexes)),
            )
        except ProviderError as exc:
            # No answer arrived, so there is no shape to retry smaller: an individual call
            # restores the retry policy and per-field isolation, which is the best response to a
            # provider that is failing.
            return ChunkAttempt(error=exc, rate_limited=exc.status_code == 429)
        except Exception as exc:  # a broken provider must not escape the wave
            return ChunkAttempt(error=exc)
        try:
            pairs = parse_batch_items(raw)
        except BatchShapeError as exc:
            return ChunkAttempt(error=exc, responded=True)
        matched = match_items(pairs, by_id)
        collapsed = collapsed_indexes(matched, values_by_index)
        if collapsed:
            # One answer returned for several items whose own inputs differ: the model answered
            # one of them and copied it across the others, and there is no way to tell which. The
            # group is dropped — the notes in it become unmatched, which is the case the ladder
            # already handles. When the collapse was total nothing is left, so this still lands on
            # the "arrived but nothing could be routed" rung, exactly as the old whole-chunk check
            # did; when it was partial the items the model really did answer are still applied.
            self._log("collapsed answers, discarding", sorted(collapsed), None)
            matched = {
                index: content
                for index, content in matched.items()
                if index not in collapsed
            }
        thinking = {i for i, text in matched.items() if self._check.is_thinking(text)}
        if thinking:
            # Unmatched, as above: each of these notes is asked on its own.
            self._log("the model's own thinking, discarding", sorted(thinking), None)
            matched = {i: text for i, text in matched.items() if i not in thinking}
        if matched:
            self._budget.observe(
                self._key, max(len(content) for content in matched.values())
            )
        return ChunkAttempt(matched=matched, responded=True)

    def _values(self, work: FieldWork) -> dict[str, str]:
        """The note's values for the refs its own template names — and nothing else.

        A smaller payload, and less of another note's material in front of the model: context
        bleed cannot be parsed away, so the only lever is not putting the material there.
        """
        seen: dict[str, str] = {}
        for ref in extract_field_refs(work.rule.prompt):
            name = ref.strip()
            if name and name not in seen:
                seen[name] = str(work.fields.get(name, ""))
        return seen

    def _solo(self, index: int) -> PipelineResult:
        """Run one note's field the ordinary way, after the chunk could not answer for it."""
        work = self._works[index]
        try:
            return work.solo()
        except Exception as exc:  # mirrors the pipeline's own per-field isolation
            logger.exception(
                "smart_notes: batch fallback failed for field %r on note %s",
                work.rule.target_field,
                work.note_id,
            )
            return errored(exc)

    def _log(
        self, what: str, indexes: Sequence[int], error: Optional[Exception]
    ) -> None:
        """Record a ladder step with the chunk's field and the notes it affected."""
        logger.info(
            "smart_notes: batch %r for field %r: %s (notes %s)%s",
            self._key[0] or "?",
            self._key[1],
            what,
            ", ".join(str(self._works[index].note_id) for index in indexes),
            f" — {error}" if error is not None else "",
        )


def produced(content: str) -> PipelineResult:
    """Wrap batched content in the SAME tail an individually generated field produces.

    Markdown rendering and the ``ai`` provenance stamp both happen here for the same reason:
    without them a batched field would render differently from the identical field generated
    alone, and the batch summary's "fell back to a later tool" count would start firing on
    fields that did no such thing.
    """
    return PipelineResult(
        GenerationResult("text", text=answer_to_html(content), tool=DEFAULT_TOOL_NAME),
        (ToolAttempt(DEFAULT_TOOL_NAME, "produced"),),
    )


def errored(exc: Exception) -> PipelineResult:
    """An exhausted chain carrying ``exc``, so the note records a field ERROR.

    The ``kind`` matters more than the message: ``"error"`` is what
    :class:`~omnia.plugins.intelligence.smart_notes.engine.note_run.NoteRun` turns into a
    ``FailedField(kind="error")``, and that is what keeps the note out of ``empty_note_ids`` and
    therefore out of the clip discarder. A chunk failure miscategorised as "nothing to make
    here" would turn a provider outage into deleted user notes.
    """
    return PipelineResult(
        None, (ToolAttempt(DEFAULT_TOOL_NAME, "error", text_of(exc), error=exc),)
    )

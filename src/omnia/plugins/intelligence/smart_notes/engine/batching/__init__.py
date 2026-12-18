"""LAYER 3 — one provider call for the SAME field across several notes (K-note batching).

The only clean axis for batching is *same field, many notes*: those calls share a provider, a
model and a prompt TEMPLATE by construction, and they sit in the same dependency level, so
grouping them re-orders nothing. Batching across FIELDS would mix provider/model pairs and
dependency levels, and is never done here.

**The failure this module is built around is positional misalignment.** Send K items, get K-1
back, zip the answers onto the notes by POSITION, and every note after the gap silently
receives another note's content — which is then written to the collection with no error
anywhere. So every item carries an explicit, opaque id; matching is by id and only by id; the
array index is read for iteration and for nothing else; and any note whose id did not come back
falls back to its own individual call. A response that renumbers, drops, duplicates or
reorders items therefore costs extra calls, never wrong content.

Two shapes are treated as unusable even though they parse, because both are a model that has
lost the id↔item correspondence while still looking well-formed:

* a **repeated id** discards EVERY copy of itself, not merely the copies after the first —
  the first copy is not "the good one", it is the one that arrived first (:func:`match_items`);
* a **collapsed answer** — one string returned for two or more items whose own inputs differ —
  discards every item in that group (:func:`collapsed_indexes`). The check is per GROUP, not per
  chunk: a reply that copies item 1's answer onto items 2-4 and answers item 5 properly is
  PARTIALLY collapsed, and a whole-chunk test sees nothing wrong with it.

What a chunk can degrade into, in order (:meth:`ChunkTask.run`):

===========================  =================================================================
situation                    action
===========================  =================================================================
every id matched             done — one call for K notes
some ids matched             apply those; the rest fall back to individual calls
nothing usable came back     individual calls, and that field stays single-note for the run
some answers collapsed       those items are dropped; they fall back like any unmatched note
provider error (not 429)     straight to individual calls — not a shape problem
provider error, 429          NO fan-out: every note in the chunk gets an ``error`` field
===========================  =================================================================

The 429 row is the one that looks inconsistent and is not: fanning K individual retries into a
rate-limit window amplifies exactly the thing that limited us, and ``kind="error"`` is what
keeps those notes out of ``empty_note_ids`` — the list whose consumer DELETES clipped notes.

**Context bleed is not solved here, and cannot be.** A model given ten items in one request may
let item 3's subject matter leak into item 7's answer. That is a QUALITY risk no amount of
parsing discipline can detect, let alone fix. It is addressed in the prompt (an explicit
isolation instruction, and each item carrying only the values its own template references) and
mitigated by a smaller K; the residual is real, and it is why this sits behind an env flag at
all — ``OMNIA_SMART_NOTES_BATCHING = -1`` turns the feature off entirely and restores the
pre-batching path. The flag ships at 10, so the residual is accepted by default and the escape
hatch is one variable away.

**Batching also widens one poisoned note's blast radius from 1 to K.** Note content is
interpolated into a request shared with K-1 other notes, so instruction-shaped text inside one
field — and smart-notes' first-class input path is a web clipper, i.e. text a stranger wrote —
is read by the model as part of the same conversation that is answering for its neighbours. The
values are ``json.dumps``-escaped, so the envelope itself cannot be broken; what cannot be
escaped is that a model reads them. Solo generation contains such a note to itself. This is a
second reason the feature has an off switch at all — ``OMNIA_SMART_NOTES_BATCHING = -1``
restores solo generation — even though it ships on.

Pure logic — no ``aqt``/``anki``. The one piece of shared mutable state (:class:`FieldBudget`)
is written from a dispatch worker and therefore takes a lock.

- ``contract``: what a wave holds — :class:`FieldWork`, the :class:`WaveTask` every way of
  running one implements, and the :class:`WavePlanner` that plans them.
- ``solo``: :class:`SoloPlanner` / :class:`SoloTask`, one field per task (batching off).
- ``chunked``: :class:`FieldBatchRunner`, :class:`ChunkTask`, the wire ``protocol`` and the
  :class:`FieldBudget` (batching on).
- ``wave_dispatch``: :func:`run_wave`, a planned wave dispatched and its outcomes put back in order.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.batching.chunked import (
    ENVELOPE,
    ID_BYTES,
    ITEMS_SCHEMA,
    BatchShapeError,
    ChunkAttempt,
    ChunkTask,
    FieldBatchRunner,
    FieldBudget,
    chunk_key,
    collapsed_indexes,
    errored,
    match_items,
    parse_batch_items,
    produced,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.contract import (
    FieldWork,
    WavePlanner,
    WaveTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.solo import (
    SOLO_PLANNER,
    SoloPlanner,
    SoloTask,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.wave_dispatch import (
    run_wave,
)

__all__ = [
    "ENVELOPE",
    "ID_BYTES",
    "ITEMS_SCHEMA",
    "SOLO_PLANNER",
    "BatchShapeError",
    "ChunkAttempt",
    "ChunkTask",
    "FieldBatchRunner",
    "FieldBudget",
    "FieldWork",
    "SoloPlanner",
    "SoloTask",
    "WavePlanner",
    "WaveTask",
    "chunk_key",
    "collapsed_indexes",
    "errored",
    "match_items",
    "parse_batch_items",
    "produced",
    "run_wave",
]

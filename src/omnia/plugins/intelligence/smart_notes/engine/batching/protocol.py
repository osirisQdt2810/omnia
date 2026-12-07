"""The wire format of a batched call: the envelope, the items, matching replies to notes by id."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.intelligence.smart_notes.config import DEFAULT_TOOL_NAME

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule


# Bytes of randomness in an item id (6 hex characters). NOT the note id — a 13-digit epoch is
# something a model may reformat or truncate, and it would leak a stable identifier into the
# prompt. NOT an ordinal either: "n0".."n9" invites renumbering, and a hallucinated ordinal
# looks perfectly plausible. An opaque token that does not come back is unambiguously a MISS.
ID_BYTES = 3


# ```json … ``` around an otherwise fine answer is the single most common shape deviation, and
# refusing it would send a whole chunk down the fallback ladder for nothing.
_FENCE_RE = re.compile(r"\A\s*```[A-Za-z0-9_+-]*\s*\n(.*?)\n?\s*```\s*\Z", re.DOTALL)


# The envelope's head, identical for every chunk of a field — which is precisely the shape
# LAYER 2 caches, so the two layers compose instead of competing. The user's template is quoted
# VERBATIM and UNINTERPOLATED between the fences: nothing here rewrites what the user wrote.
ENVELOPE = (
    "You will perform the SAME task for several independent items.\n"
    "\n"
    "TASK (identical for every item; {{Field}} refers to that item's own values):\n"
    "<<<TASK\n"
    "__TASK__\n"
    "TASK>>>\n"
    "\n"
    "RULES\n"
    "- Treat every item in complete isolation. Never mention, reuse, or copy any content,\n"
    "  wording or subject matter from another item.\n"
    "- Substitute only that item's own values.\n"
    '- Return ONLY a JSON object: {"items":[{"id":"<the item\'s id, copied verbatim>",'
    '"content":"<the answer for that item>"}]}\n'
    "- Return exactly one object per item. Do not add, drop, merge or reorder ids.\n"
    "\n"
    "ITEMS\n"
)


# Vendor-neutral JSON Schema for the reply. Each provider adapts it to its own JSON mode (see
# LLMProvider.generate_json); a provider without one ignores it entirely and the parser below
# does the work. Deliberately minimal — no ``additionalProperties``, which some vendors' schema
# subsets reject.
ITEMS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["id", "content"],
            },
        }
    },
    "required": ["items"],
}


class BatchShapeError(ValueError):
    """A batched response could not be read as ``{"items":[{"id","content"}]}``.

    Distinct from a :class:`~omnia.core.intelligence.providers.errors.ProviderError`: the call SUCCEEDED and
    was paid for, the answer just came back in a shape we cannot route. The two lead to
    different rungs of the fallback ladder — a shape problem is worth one retry at half the
    size, a provider failure is not.
    """


def chunk_key(rule: SmartNotesFieldRule) -> Optional[tuple[str, ...]]:
    """The key rules are grouped on, or ``None`` when the rule must not be batched at all.

    The key is ``(note type, field, provider, model, template)``. Within one cohort and one
    round the note type and the template are already fixed, so provider/model could not differ
    either — the full tuple is computed anyway so that a future per-note provider override can
    never silently merge two different models into one call. It is the same ``(provider,
    model)`` pair :meth:`~omnia.core.intelligence.providers.ProviderHub.llm` caches on, which is what
    guarantees one chunk maps to exactly one provider instance.

    ``None`` — run it alone — for anything whose "one call" is not one text completion:

    * a non-text rule: image and tts return BYTES, one synthesis per note;
    * a rule whose chain is not the lone parameter-less ``ai`` tool: a deterministic or
      user-authored tool may make no provider call at all, and a chain has fallbacks a single
      merged request cannot express;
    * a rule with no template: its prompt IS one field's value, so there is no shared
      instruction to amortise and nothing the envelope would be quoting.
    """
    if rule.kind != "text":
        return None
    if len(rule.tools) != 1:
        return None
    only = rule.tools[0]
    if only.name != DEFAULT_TOOL_NAME or only.params:
        return None
    if not rule.prompt:
        return None
    return (
        rule.note_type,
        rule.target_field,
        rule.provider,
        rule.model,
        rule.prompt,
    )


def parse_batch_items(raw: str) -> list[tuple[Any, Any]]:
    """Read a batched response into its ``(id, content)`` pairs.

    Accepts ``{"items": [...]}`` or a bare top-level list, with or without a Markdown code
    fence. Anything else raises :class:`BatchShapeError` — the caller's cue to fall back, never
    to guess.

    Args:
        raw: The provider's answer, verbatim.

    Returns:
        One ``(id, content)`` pair per object in the array, unvalidated: deciding what is
        usable is :func:`match_items`' job, and it needs to see the rejects to count them.

    Raises:
        BatchShapeError: The answer was not JSON, or carried no array of items.
    """
    text = raw.strip()
    fence = _FENCE_RE.match(text)
    if fence is not None:
        text = fence.group(1)
    try:
        data = json.loads(text)
    except (ValueError, TypeError) as exc:
        raise BatchShapeError(f"response was not JSON ({exc})") from exc
    if isinstance(data, dict):
        data = data.get("items")
    if not isinstance(data, list):
        raise BatchShapeError("response carried no 'items' array")
    return [
        (entry.get("id"), entry.get("content"))
        for entry in data
        if isinstance(entry, dict)
    ]


def match_items(
    pairs: Sequence[tuple[Any, Any]], by_id: Mapping[str, int]
) -> dict[int, str]:
    """Route each returned item onto the note whose id it CARRIES — never onto its neighbour.

    This function is the whole safety property of LAYER 3, so it is worth stating what it does
    NOT do: it never reads a pair's position in ``pairs``. The index in the loop below exists
    only to walk the list. If K items were sent and K-1 come back, the notes that came back are
    matched and the one that did not is simply absent from the result — it cannot be handed
    another note's answer, because nothing here maps position to note.

    An id that is unknown (the model invented or renumbered it) is DISCARDED rather than applied
    to a best guess, and so is a non-string or blank ``content``.

    **A REPEATED id discards EVERY copy of itself, not just the copies after the first.** An id
    that comes back twice is a model that has lost the id↔item correspondence, and the first
    copy is not "the good one" — it is simply the one that arrived first. Keeping it and
    dropping the rest is the wrong-content-no-error outcome this whole module exists to make
    impossible: a duplicate whose first copy holds another item's answer writes that answer onto
    the note whose id it wears, silently, while the note that was actually answered falls back
    to a correct solo call and looks fine. Counting the ids up front and skipping the whole
    equivalence class costs one pass and turns the case back into what the ladder handles:
    unmatched notes, individual calls, extra cost, no corruption.

    Args:
        pairs: The ``(id, content)`` pairs :func:`parse_batch_items` read out.
        by_id: The ids this chunk actually sent, mapped to their note's index.

    Returns:
        ``{note index: content}`` for the items that matched, in no particular order.
    """
    seen = Counter(item_id for item_id, _content in pairs if isinstance(item_id, str))
    matched: dict[int, str] = {}
    for item_id, content in pairs:
        if not isinstance(item_id, str) or seen[item_id] > 1:
            continue  # unknown shape, or an id the model answered more than once
        index = by_id.get(item_id)
        if index is None:
            continue  # an id we never sent — never applied to anything
        if not isinstance(content, str) or not content.strip():
            continue
        matched[index] = content
    return matched


def collapsed_indexes(
    matched: Mapping[int, str], values: Mapping[int, Mapping[str, str]]
) -> set[int]:
    """The matched items that must be DISCARDED because they share one answer.

    The failure this catches is the commonest one in K-item batching and the only one the id
    discipline cannot see: the model answers one item, then repeats that answer under other ids
    it was given. Every id is correct, every id is unique, nothing is missing — and those notes
    are written one note's content.

    **Collapse is per GROUP, not per chunk.** An earlier version asked "did every matched item
    come back with the same string?", which only fires when the model collapses the WHOLE reply.
    A model that answers items 1-4 with item 1's text and then gives item 5 its own answer
    defeats that test completely — two distinct strings in the chunk, nothing discarded, four
    notes silently written a fifth note's content. So the question is asked of each equal-content
    group on its own: any answer string shared by two or more items whose own inputs DIFFER is
    unusable, and every item in that group is dropped (there is no way to tell which of them the
    model was actually answering). Full collapse is then just the case where the one group is the
    whole chunk, and it takes the same route it always did — nothing left to route, so the
    caller's ladder halves once and then falls back per note.

    Identical INPUTS are exempt, because two notes that really do carry the same word should get
    the same definition, and calling that a failure would fan a duplicate-heavy deck out into
    individual calls forever. A group that mixes both — some items sharing inputs, one not — is
    discarded whole for the same reason as above: the shared answer cannot be attributed.

    The cost of the wider check is extra calls on a legitimately low-cardinality field (a
    "part of speech" prompt whose honest answer is "noun" for half the deck): those notes fall
    back to the calls they would have made with batching off. That is the trade this module
    makes everywhere — never wrong content, sometimes more calls.

    Args:
        matched: What :func:`match_items` routed, keyed by the sender's item index.
        values: Each item's own interpolated values, keyed the same way.

    Returns:
        The indexes to drop from ``matched`` (empty when nothing collapsed).
    """
    groups: dict[str, list[int]] = {}
    for index, content in matched.items():
        groups.setdefault(content, []).append(index)
    collapsed: set[int] = set()
    for indexes in groups.values():
        if len(indexes) < 2:
            continue
        inputs = {
            json.dumps(values.get(index, {}), sort_keys=True, ensure_ascii=False)
            for index in indexes
        }
        if len(inputs) > 1:
            collapsed.update(indexes)
    return collapsed

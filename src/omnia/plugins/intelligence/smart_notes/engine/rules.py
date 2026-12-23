"""Pure rule compilation, selection, and prompt derivation for smart-notes generation.

No Anki imports. The data model is note-type-centric: a :class:`SmartNotesNoteTypeConfig`
names one base (input) field and configures how every OTHER field is generated. This module
compiles a note type's enabled, generatable fields into self-contained
:class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldRule` units
(:func:`compile_note_type_rules`), decides which rules to skip for a given note
(:func:`should_skip_rule`), derives the prompt / spoken text a rule needs
(:func:`prompt_for`, :func:`tts_text`), and exposes the batch-planning helpers
(:func:`dedupe_preserving_order`).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from omnia.core.intelligence.providers.llm.provider import PromptParts
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
    extract_field_refs,
    interpolate,
    split_prompt,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    may_overwrite,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        CompiledToolSpec,
        FieldDep,
        SmartNotesFieldConfig,
        SmartNotesFieldRule,
        SmartNotesNoteTypeConfig,
    )


def rule_source_fields(rule: SmartNotesFieldRule) -> list[str]:
    """Return the field names a rule DEPENDS on (prompt refs, or a real source field).

    These are the DERIVED dependencies the graph, ordering, and blocking read. They are the
    prompt's ``{{refs}}`` when a prompt is given **and some tool in the chain actually reads the
    prompt**; otherwise the rule's ``source_field`` — UNLESS that source is purely the
    empty-prompt → base fallback (``source_is_base_fallback``), in which case it is NOT a
    dependency and nothing is returned (so an empty-prompt field has no derived incoming edge).
    Generation reads ``source_field`` separately (see :func:`prompt_for` / :func:`tts_text`) and
    is unaffected.

    **The chain decides, not the prompt.** A field whose tools all declare their own inputs
    (``cloze_audio`` with a ``source_field``, say) never looks at the prompt, so a prompt left
    over from an earlier configuration is dead text — and treating its refs as dependencies gave
    that field a HARD edge onto a field the tool never reads, which blocks generation on every
    note where that field happens to be empty, silently and forever. The settings table already
    fades the Prompt cell for such a chain; before this, the UI said the prompt did not apply
    and the engine went on depending on it.
    """
    from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
        chain_reads_prompt,
    )

    if rule.prompt and chain_reads_prompt(rule.tools):
        return extract_field_refs(rule.prompt)
    if rule.source_field and not rule.source_is_base_fallback:
        return [rule.source_field]
    return []


def rule_inputs(rule: SmartNotesFieldRule) -> list[str]:
    """Return the fields a run of ``rule`` actually READS, in the order it would read them.

    The DERIVED half of :func:`rule_prerequisites`, and the distinction between the two is
    read-vs-depend. Prerequisites are wider on purpose: they union these with the rule's
    explicit ``depends_on`` entries, which are ordering edges — an ``auto`` classifier edge, a
    hand-drawn one, a SOFT one that by definition only orders and never blocks. None of those
    is an input, and anything reporting them AS inputs (the preview's input panel) names a
    field the run never opened, with a sample value attached that reads as "this is what I ran
    against".

    Two sources, both already honest about the chain: :func:`rule_source_fields` yields the
    prompt's ``{{refs}}`` only when some tool in the chain reads the prompt, and
    :func:`~omnia.plugins.intelligence.smart_notes.engine.tools.registry.tool_referenced_fields` yields
    whatever each tool's own params name.

    Args:
        rule: The compiled generation rule.

    Returns:
        Field names, de-duplicated case-insensitively with the first spelling kept.
    """
    from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
        tool_referenced_fields,
    )

    out: list[str] = []
    seen: set[str] = set()
    for name in [*rule_source_fields(rule), *tool_referenced_fields(rule.tools)]:
        lower = name.strip().lower()
        if not lower or lower in seen:
            continue
        seen.add(lower)
        out.append(name.strip())
    return out


def rule_prerequisites(rule: SmartNotesFieldRule) -> list[tuple[str, str]]:
    """Return ``(prerequisite_field, effective_kind)`` pairs for ``rule``.

    The SINGLE source of truth for what a rule depends on. Derived prerequisites default to
    kind ``"hard"`` and come from two places: the prompt ``{{refs}}`` / ``source_field``
    (:func:`rule_source_fields`) and the fields a TOOL param names (a ``cloze`` tool's
    ``sentence_field``, say — :func:`~omnia.plugins.intelligence.smart_notes.engine.tools.registry.tool_referenced_fields`).
    Deriving tool edges HERE is what makes ordering, blocking and the graph UI inherit them for
    free. They are UNIONed with the rule's explicit ``depends_on`` entries, and an explicit
    entry for the same field OVERRIDES the derived kind (e.g. recolours a derived hard edge to
    soft). Field names keep their original case; de-duplication is case-insensitive (first
    occurrence wins for the display name). Ordering uses every pair (both kinds order);
    blocking filters to ``"hard"``; the graph builder adds its ``derived`` flag on top.

    Args:
        rule: The compiled generation rule.

    Returns:
        ``(field, kind)`` pairs in stable order: derived prerequisites first (prompt/source
        refs, then tool-param refs), then any explicit-only prerequisites, each with its
        effective kind.
    """
    override = {dep.field.strip().lower(): dep.kind for dep in rule.depends_on}
    prerequisites: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name in rule_inputs(rule):
        lower = name.lower()
        seen.add(lower)
        prerequisites.append((name, override.get(lower, "hard")))
    for dep in rule.depends_on:
        lower = dep.field.strip().lower()
        if not lower or lower in seen:
            continue
        seen.add(lower)
        prerequisites.append((dep.field.strip(), dep.kind))
    return prerequisites


def reconcile_field_deps(
    prompt: str, classified: dict[str, str], current_deps: list[FieldDep]
) -> list[FieldDep]:
    """Rebuild ONE field's ``depends_on`` after its prompt changed (the prompt→graph sync).

    Pure and deterministic. The field's incoming edges are the union of its prompt ``{{refs}}``
    and its explicit ``depends_on``. The PROMPT is the source of truth for hard/soft, so every
    referenced edge is re-coloured to the fresh classification (the LLM re-reads the prompt's
    semantics on each change — graph and prompt stay 100% in sync):

    * Each CURRENT dep whose field is still referenced is KEPT, re-coloured to the fresh
      ``classified`` kind when one is given for it (else its kind is unchanged). This REPLACES the
      old decision B2 ("never re-colour an existing edge"): a prompt edit that makes a dependency
      optional/required now flips the edge soft/hard accordingly.
    * A current dep whose field VANISHED from the prompt is dropped iff it is an auto edge
      (``auto=True``, a stale classifier edge whose ref is gone); a user edge (``auto=False``)
      is kept (an explicit-only edge, or a user edge whose ref was removed — the user removes it
      in the graph, not us). The ``auto`` flag governs EXISTENCE, not kind.
    * Each NEWLY referenced field that has NO current entry gets a fresh classifier edge
      ``FieldDep(field=<original-case ref>, kind=classified[ref], auto=True)`` (defaulting to
      ``"hard"`` when the classifier returned no kind for it).

    The persisted classifier kind survives
    :meth:`~omnia.plugins.intelligence.smart_notes.engine.dependencies.graph.FieldGraph.from_config`'s
    recompute precisely because it is an EXPLICIT entry (a bare derived ref defaults to hard) —
    decision B1.

    Args:
        prompt: The field's NEW prompt template (its ``{{refs}}`` define the live edge set).
        classified: ``{ref_field_name: kind}`` for the (re)classified refs (case-insensitive
            keys; missing/blank kind defaults to ``"hard"``). Callers now classify ALL of the
            prompt's refs, so an existing edge is re-coloured to its entry here.
        current_deps: The field's existing ``depends_on`` entries.

    Returns:
        The reconciled ``depends_on`` list (kept entries in their original order, then the
        newly classified entries in the prompt's reference order).
    """
    from omnia.plugins.intelligence.smart_notes.config import FieldDep

    refs = extract_field_refs(prompt)
    ref_lower_to_display: dict[str, str] = {}
    for ref in refs:
        lower = ref.strip().lower()
        if lower and lower not in ref_lower_to_display:
            ref_lower_to_display[lower] = ref.strip()
    ref_lowers = set(ref_lower_to_display)
    classified_lower = {
        name.strip().lower(): (kind or "hard") for name, kind in classified.items()
    }

    kept: list[FieldDep] = []
    have_lowers: set[str] = set()
    for dep in current_deps:
        lower = dep.field.strip().lower()
        if lower in ref_lowers:
            # Still referenced → re-colour to the fresh classification (prompt is the truth); keep
            # the current kind only when this ref wasn't (re)classified this round.
            new_kind = classified_lower.get(lower, dep.kind)
            kept.append(
                dep if new_kind == dep.kind else dep.copy(update={"kind": new_kind})
            )
            have_lowers.add(lower)
        elif not dep.auto:
            kept.append(dep)  # user/explicit edge whose ref vanished → preserve
            have_lowers.add(lower)
        # else: a stale auto edge whose ref vanished → drop

    added: list[FieldDep] = []
    for lower, display in ref_lower_to_display.items():
        if lower in have_lowers:
            continue  # an existing edge already covers this ref (kept above)
        added.append(
            FieldDep(field=display, kind=classified_lower.get(lower, "hard"), auto=True)
        )
    return kept + added


def should_skip_rule(
    rule: SmartNotesFieldRule,
    fields: dict[str, str],
    *,
    allow_empty_fields: bool,
    overwrite_scope: str = ALWAYS,
) -> bool:
    """Return whether ``rule`` should be skipped for a note with ``fields``.

    Three skip conditions:

    * **empty sources** — skip when the rule references fields but they are ALL blank,
      unless ``allow_empty_fields``. (A rule that references no field is never skipped on
      this account.)
    * **already filled** — skip when ``target_field`` already holds a value, unless the
      rule's own ``overwrite`` flag is set.
    * **not ours to replace** — skip when the rule WOULD overwrite, but the content sitting
      there is not something ``overwrite_scope`` permits destroying.

    Args:
        rule: The compiled generation rule under consideration.
        fields: The note's current field values (including any freshly chained values).
        allow_empty_fields: Generate even when all referenced source fields are blank.
        overwrite_scope: What a regeneration may replace —
            :data:`~omnia.plugins.intelligence.smart_notes.generation.records.provenance.ALWAYS` (the default, and what Overwrite
            has always done), ``OURS_ONLY`` (protects what you wrote by hand), ``NOT_OURS``
            (protects what Omnia already paid to generate).

    Returns:
        ``True`` if the rule must be skipped, ``False`` to generate it.
    """
    current = str(fields.get(rule.target_field, ""))
    if current.strip():
        if not rule.overwrite:
            return True
        # Deciding to regenerate is not the same as being allowed to destroy what is there. A
        # sentence the user wrote by hand and one Omnia generated are indistinguishable to a
        # rule that only knows the field is non-empty, so the scope asks whose work it is.
        if not may_overwrite(current, overwrite_scope):
            return True
    sources = rule_source_fields(rule)
    if sources and not allow_empty_fields:
        return not any(str(fields.get(name, "")).strip() for name in sources)
    return False


def _compile_tools(
    field_config: SmartNotesFieldConfig,
) -> tuple[CompiledToolSpec, ...]:
    """Compile a field's persisted tool chain into the specs the pipeline runs.

    An EMPTY list — what every config written before tool chains existed carries — compiles to
    the legacy single-``ai`` chain, so those fields keep generating exactly as they did. The
    params dict is copied so the compiled rule never aliases the persisted config.
    """
    from omnia.plugins.intelligence.smart_notes.config import (
        CompiledToolSpec,
        default_tool_chain,
    )

    if not field_config.tools:
        # Empty and MEANT it, or empty because the config predates tool chains? The two used to
        # be indistinguishable and both answered `default_tool_chain()` — so unticking every
        # tool still reached a provider and still cost money, with only a chip in a column to
        # hint at it.
        #
        # Pydantic records which keys a payload actually carried, and that is the whole signal:
        # a row parsed from a pre-tools blob never mentioned `tools`, while the picker writes
        # the key on every row it renders. So an ABSENT key keeps the legacy AI default and a
        # PRESENT empty list means no tool.
        #
        # Read from `__fields_set__` rather than recorded in the config on purpose. Writing a
        # migration marker would put a new key into the synced blob, and a device on a
        # pre-ADR-010 release validates that blob with `extra="forbid"` and no try/except —
        # where an unknown key is not a lost setting but a crash on every note-add hook.
        if "tools" not in field_config.__fields_set__:
            return default_tool_chain()
        return ()
    return tuple(
        CompiledToolSpec(name=entry.tool, params=dict(entry.params))
        for entry in field_config.tools
    )


def compile_field_rule(
    field_config: SmartNotesFieldConfig, base_field: str
) -> SmartNotesFieldRule:
    """Compile ONE field config into a self-contained generation rule.

    The single site that turns a :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldConfig`
    into a :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldRule`, so generation, the
    dependency graph, and the consistency checker all derive a field's rule the same way and can
    never diverge. ``field`` → ``target_field``, ``type`` → ``kind``, the ``prompt`` template is
    carried through, and (for a field with no prompt) ``base_field`` is used as the implicit
    ``source_field`` so the field still generates from the base — that fallback source is flagged
    ``source_is_base_fallback`` so it is NOT treated as a derived dependency.

    A ``type`` only a NEWER Omnia implements is kept verbatim on the persisted row (so it syncs
    back intact) and neutralised HERE: ``kind`` degrades to ``"text"`` rather than tripping
    :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldRule`'s strict validator, which
    would take down the graph / consistency views that compile every row, generatable or not.
    Such a row is never generated —
    :meth:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesNoteTypeConfig.generatable_fields`
    excludes it.

    The row's ``tools`` chain is compiled here too (see :func:`_compile_tools`), so an empty
    chain becomes the legacy single-``ai`` chain, and ``base_field`` is threaded onto the rule
    so a tool whose params default to "the note type's base field" can resolve them. Its
    ``applies_when`` rides along for the run's gate (``NoteRun``): a note that leaves that field
    empty is not this rule's.

    Args:
        field_config: The persisted per-field config row.
        base_field: The note type's base (input) field, used as the empty-prompt source.

    Returns:
        The compiled :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldRule`.
    """
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule

    has_prompt = bool(field_config.prompt)
    return SmartNotesFieldRule(
        base_field=base_field,
        source_field="" if has_prompt else base_field,
        source_is_base_fallback=not has_prompt,
        target_field=field_config.field,
        kind=field_config.type if field_config.supports_generation() else "text",
        prompt=field_config.prompt,
        provider=field_config.provider,
        model=field_config.model,
        voice=field_config.voice,
        language=field_config.language,
        speed=field_config.speed,
        overwrite=field_config.overwrite,
        depends_on=list(field_config.depends_on),
        tools=_compile_tools(field_config),
        list_cleanup=field_config.list_cleanup,
        audio_tag=field_config.audio_tag,
        audio_split=field_config.audio_split,
        prompt_mode=field_config.prompt_mode,
        applies_when=field_config.applies_when,
    )


def compile_note_type_rules(
    config: SmartNotesNoteTypeConfig,
) -> list[SmartNotesFieldRule]:
    """Compile a note type's enabled, generatable fields into self-contained rules.

    The base field is never compiled (it is the input). Each
    :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldConfig` becomes one
    :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldRule` the engine can run:

    * ``field`` → ``target_field`` and ``type`` → ``kind``.
    * The ``prompt`` template is carried through; for a text/image field with no prompt the
      base field is used as the implicit prompt source (``source_field``), so a bare field
      still generates from the base.
    * For a tts field the prompt is the spoken-text template (it may reference ``{{Base}}``);
      with no prompt the base field is spoken directly via ``source_field``.

    Args:
        config: The note type's smart-notes config.

    Returns:
        One rule per generatable field, in their configured order.
    """
    base = config.base_field
    return [
        compile_field_rule(field, base).copy(update={"note_type": config.note_type})
        for field in config.generatable_fields()
    ]


def applies_to_deck(config: SmartNotesNoteTypeConfig, deck_id: int) -> bool:
    """Whether this note-type config applies to a card in ``deck_id`` ([] decks = all decks)."""
    return not config.decks or int(deck_id) in config.decks


def in_deck_scope(config: SmartNotesNoteTypeConfig, deck_ids: Iterable[int]) -> bool:
    """Whether this config applies to a NOTE whose cards live in ``deck_ids``.

    A note is in scope when any of its cards is. A config with no deck list applies everywhere
    — even to a note with no cards, which ``any`` over an empty list would otherwise refuse.
    """
    return not config.decks or any(applies_to_deck(config, d) for d in deck_ids)


def dedupe_preserving_order(ids: list[int]) -> list[int]:
    """Return ``ids`` with duplicates removed, keeping first-seen order.

    A batch over a deck/note-type or a multi-card selection can list the same NOTE twice (two
    cards of one note); generation is per note, so the batch runner de-dupes note ids first.
    """
    seen: set[int] = set()
    ordered: list[int] = []
    for value in ids:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


def prompt_for(rule: SmartNotesFieldRule, fields: dict[str, str]) -> str:
    """The prompt for a text/image rule: the template if given, else the source field."""
    if rule.prompt:
        return interpolate(rule.prompt, fields)
    return fields.get(rule.source_field, "")


def prompt_parts_for(rule: SmartNotesFieldRule, fields: dict[str, str]) -> PromptParts:
    """:func:`prompt_for`, split into the head a prompt cache can reuse and the rest.

    The same two branches as :func:`prompt_for`, and joining the result gives back exactly what
    :func:`prompt_for` returns — a text rule's request is unchanged by the split. A rule with no
    template has nothing repeated to cache (its whole prompt IS one field's value), so all of it
    goes in the suffix.
    """
    if rule.prompt:
        return split_prompt(rule.prompt, fields)
    return PromptParts("", fields.get(rule.source_field, ""))


def tts_items(text: str) -> list[str]:
    """The items a "one clip per item" tts row speaks: ``text`` split by ``||``, each trimmed,
    the blank ones dropped (as a card template splits a Parts field, so clip k is part k).
    """
    return [item.strip() for item in text.split("||") if item.strip()]


def tts_text(rule: SmartNotesFieldRule, fields: dict[str, str]) -> str:
    """The text a tts rule SPEAKS — its referenced field(s), never the prompt's prose.

    The result is STRIPPED of markup before it is spoken. A field's stored value is HTML with
    Anki's syntaxes in it, so without this a voice reads "strong" aloud for ``<strong>`` and
    recites media filenames from ``[sound:…]`` — see :func:`omnia.core.language.notes.text.strip_markup`.

    A TTS field only voices field content, so when a prompt is given we extract its ``{{refs}}``
    and speak ONLY their resolved values (deduped, in order). This means a verbose
    "You are a TTS expert… {{Word}}" prompt speaks just {{Word}}'s value — the instruction text is
    never read aloud. A prompt that contains NO field ref is a literal line, so it is spoken as
    written; with no prompt at all, the source field's value is spoken.
    """
    if rule.prompt:
        seen: set[str] = set()
        refs: list[str] = []
        for ref in extract_field_refs(rule.prompt):
            key = ref.strip().lower()
            if key and key not in seen:
                seen.add(key)
                refs.append(ref)
        if refs:
            # Speak only the referenced fields' content (empty when blank — never the prose).
            return strip_markup(
                interpolate(" ".join("{{" + ref + "}}" for ref in refs), fields)
            )
        return strip_markup(interpolate(rule.prompt, fields))
    return strip_markup(interpolate(fields.get(rule.source_field, ""), fields))


def blocking_prerequisites(rule: SmartNotesFieldRule) -> list[str]:
    """Return the field names that may BLOCK ``rule``: hard prerequisites the chain reads.

    PUBLIC, and named for what it decides rather than for how it filters. Three surfaces ask
    "would this field be held back" — the run, the clipper's field preview, and the graph's
    gen-order animation — and each used to answer with its own copy of ``kind == "hard"``. One
    of them changing is how a preview comes to disagree with the run it is previewing, which is
    worse than no preview at all.

    Two filters, and the second one is the point.

    ``"hard"`` — soft prerequisites order generation but never block, and the explicit
    kind-override (a derived source recoloured ``"soft"``) is already applied by
    :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_prerequisites`, so a softened source is
    correctly excluded.

    READ BY THE CHAIN — blocking exists so a tool is never run against an empty input and made
    to invent content from nothing. A field no tool opens cannot do that: its contents have no
    route into the output, so waiting for them is waiting for something that could not change
    the result either way. A Clone Field row reading one field, carrying an explicit edge onto
    another, was held on that other field forever and reported as needing it — the user was
    told their tool required a field it never asked for.

    The edge still ORDERS (``rule_prerequisites`` is what ordering reads, and it is untouched),
    so "generate this after that" is unaffected. What it no longer does is gate. Dependencies
    therefore follow the tool: swap the chain to ``ai`` and the prompt's refs become the
    blocking set instead, which is what the row then actually reads.

    One entry is not an edge at all: a row with NO prompt whose chain reads the prompt sends the
    base field as the whole of it, so the base field blocks — with or without an edge onto it,
    and whatever kind that edge is. See the comments in the body for why neither may opt out.

    Names keep their original case (for the ``missing`` report); matching is the caller's job.
    """
    from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
        chain_reads_prompt,
    )

    reads = {name.strip().lower() for name in rule_inputs(rule)}
    # The empty-prompt case, which `rule_inputs` deliberately leaves out and the run
    # deliberately reads. A field with no prompt feeds the BASE FIELD to the model
    # (`prompt_for` returns `fields[source_field]` for a prompt-less rule), but
    # `rule_source_fields` returns nothing for it — correctly, because the base field is always
    # present and so is not a graph EDGE. It is still the rule's entire input.
    #
    # Added here rather than in `rule_inputs`, which feeds `rule_prerequisites`: a derived base
    # edge there would give every promptless field an incoming arrow the graph is deliberately
    # not drawing. This is a question about blocking, so it is answered at the blocking gate.
    #
    # Held to the same rule as everything else, though: `source_is_base_fallback` only says the
    # row has no prompt, not that anything reads one. A promptless Clone row reads its own
    # `sentence_field` and never opens the prompt, so a leftover hard edge onto the base field
    # would have blocked it — exactly the "your tool needs a field it never asked for" message
    # this function exists to stop, reappearing through the branch meant to be the exception.
    #
    # Without it the one prerequisite that IS the whole prompt was invisible: a promptless
    # field on a note with a blank base field called the model with an empty prompt and wrote
    # back whatever it invented — one paid request per note, and content to clean up after.
    base_is_the_prompt = bool(
        rule.source_field
        and rule.source_is_base_fallback
        and chain_reads_prompt(rule.tools)
    )
    if base_is_the_prompt:
        reads.add(rule.source_field.strip().lower())
    prerequisites = rule_prerequisites(rule)
    blocking = [
        field
        for field, kind in prerequisites
        if kind == "hard" and field.strip().lower() in reads
    ]
    # And it blocks whether or not anyone drew the edge. Filtering through `rule_prerequisites`
    # alone closed the hole only for a row that happened to carry an explicit hard edge onto
    # the base field — for a promptless rule that list holds nothing but explicit `depends_on`
    # entries, and the DEFAULT row has none. So the default row, with a blank base, still sent
    # the model an empty prompt.
    #
    # Whatever KIND of edge is declared, too. Soft means "generate without it; it only makes
    # the result richer", which is never true of the one field that is the entire prompt —
    # without it there is nothing to generate from, only an empty request. So there is no soft
    # version of this dependency to honour, and an `auto` classifier edge that happened to come
    # out soft must not quietly reopen the hole.
    if base_is_the_prompt:
        already = {field.strip().lower() for field in blocking}
        if rule.source_field.strip().lower() not in already:
            blocking.append(rule.source_field)
    return blocking

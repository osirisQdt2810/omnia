"""Collection reads and writes: note types, notes, decks and searches."""

from __future__ import annotations

import copy
import random
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional

from omnia.core.system import anki_compat


class CollectionClosedError(RuntimeError):
    """The collection is gone (the profile is closing or closed): nothing more can be read
    or written, so a pass over many notes stops rather than failing on each of them."""


def update_note(note: Any, col: Optional[Any] = None) -> None:
    """Persist edits to ``note`` (must run on the main thread)."""
    if col is None:
        col = anki_compat.main_window().col
    col.update_note(note)


def update_notes(notes: list[Any], col: Optional[Any] = None) -> Any:
    """Persist edits to many notes as ONE undoable batch; return the ``OpChanges``.

    An EMPTY list short-circuits to an empty ``OpChanges``: ``col.update_notes([])`` still opens
    an undo entry, so a batch that turned out to have nothing to write would otherwise leave the
    user a do-nothing step at the top of their undo history. The returned value keeps the
    contract a ``CollectionOp`` expects (it reads ``.count``/``.changes`` off the result).
    """
    if not notes:
        from anki.collection import OpChanges

        return OpChanges()
    if col is None:
        col = anki_compat.main_window().col
    return col.update_notes(notes)


# --- collection reads (note types, decks, notes) ---------------------------------------
def note_type_names(col: Optional[Any] = None) -> list[str]:
    """Return every note-type (model) name in the collection."""
    if col is None:
        col = anki_compat.main_window().col
    return [model["name"] for model in col.models.all()]


def note_type_id_names(col: Optional[Any] = None) -> list[tuple[int, str]]:
    """Every note type as ``(id, name)``, in the collection's order."""
    if col is None:
        col = anki_compat.main_window().col
    return [(int(model["id"]), str(model["name"])) for model in col.models.all()]


def note_type_field_names(note_type: str, col: Optional[Any] = None) -> list[str]:
    """Return the field names of ``note_type`` (empty if the note type is unknown)."""
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    return [field["name"] for field in model["flds"]]


def note_type_template_names(note_type: str, col: Optional[Any] = None) -> list[str]:
    """Return the card-template names of ``note_type`` (empty if the note type is unknown)."""
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    return [template["name"] for template in model["tmpls"]]


def note_type_typed_template_names(
    note_type: str, col: Optional[Any] = None
) -> list[str]:
    """Return the templates of ``note_type`` whose FRONT asks to type the answer.

    A ``{{type:Field}}`` on the question side is the one place Anki itself checks recall
    character by character, so these are the cards whose grades mean the most.
    """
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    from omnia.core.language.notes.card_template import asks_typing

    return [t["name"] for t in model["tmpls"] if asks_typing(str(t.get("qfmt", "")))]


def note_type_template_sources(
    note_type: str, col: Optional[Any] = None
) -> list[tuple[str, str, str]]:
    """Return ``(template name, front source, back source)`` per template, in order."""
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    return [
        (t["name"], str(t.get("qfmt", "") or ""), str(t.get("afmt", "") or ""))
        for t in model["tmpls"]
    ]


def set_template_backs(col: Any, note_type: str, backs: Mapping[str, str]) -> Any:
    """Replace the back source of ``note_type``'s card templates, by template name.

    Only the text changes: no template is added, removed or moved, so the collection's schema
    does not (no full sync), and Anki keeps the save as one undo step. Saved from a copy, so a
    save that fails leaves the note type in memory as it was.

    Args:
        col: The collection (inside a ``CollectionOp``).
        backs: ``{template name: new back source}``.

    Returns:
        The ``OpChanges``; an empty one, with nothing saved, when nothing differs.
    """
    model = copy.deepcopy(col.models.by_name(note_type))
    changed = False
    for template in model["tmpls"] if model is not None else ():
        back = backs.get(str(template["name"]))
        if back is not None and back != template["afmt"]:
            template["afmt"] = back
            changed = True
    if not changed:
        from anki.collection import OpChanges

        return OpChanges()
    return col.models.update_dict(model)


def note_type_is_cloze(note_type: str, col: Optional[Any] = None) -> bool:
    """Whether ``note_type`` is a cloze note type (False when unknown)."""
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    return model is not None and model.get("type") == 1


def note_type_template_deck_ids(
    note_type: str, col: Optional[Any] = None
) -> dict[str, set[int]]:
    """Return, per template of ``note_type``, the home decks its cards are in.

    The HOME deck (``odid`` for a card in a filtered deck), as Anki resolves deck options. A
    cloze note type has one template whose cards carry every ``ord``; they all count for it.
    """
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return {}
    names = {int(t["ord"]): t["name"] for t in model["tmpls"]}
    out: dict[str, set[int]] = {name: set() for name in names.values()}
    rows = col.db.all(
        "select distinct c.ord, case when c.odid then c.odid else c.did end "
        "from cards c join notes n on c.nid = n.id where n.mid = ?",
        model["id"],
    )
    cloze = model.get("type") == 1
    for ord_, deck_id in rows:
        name = names.get(0) if cloze else names.get(int(ord_))
        if name is not None:
            out[name].add(int(deck_id))
    return out


def note_type_field_values(
    note_type: str,
    fields: Sequence[str],
    *,
    limit: Optional[int] = None,
    col: Optional[Any] = None,
) -> list[tuple[int, dict[str, str]]]:
    """Return ``(note id, {field: stored value})`` for the notes of ``note_type``.

    One query over the notes table rather than a ``get_note`` per note: the answer overlay reads
    one field of every note of a note type for its distractors, and the settings dialog samples
    a few hundred notes. Each field is cut out in SQL with the backend's ``field_at_index``, so
    only the fields asked for cross into Python. A field the note type does not have is left
    out.

    Args:
        fields: The field names to read.
        limit: Read at most this many notes, picked at random; None: all of them.
    """
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    ords = {f["name"]: int(f["ord"]) for f in model["flds"]}
    wanted = [(name, ords[name]) for name in fields if name in ords]
    if not wanted:
        return []
    columns = ", ".join("field_at_index(flds, ?)" for _ in wanted)
    sql = f"select id, {columns} from notes where mid = ?"
    args: list[Any] = [o for _name, o in wanted] + [model["id"]]
    if limit is not None:
        sql += " order by random() limit ?"
        args.append(int(limit))
    names = [name for name, _o in wanted]
    return [
        (
            int(row[0]),
            {name: str(v or "") for name, v in zip(names, row[1:], strict=True)},
        )
        for row in col.db.all(sql, *args)
    ]


def note_type_id(note_type: str, col: Optional[Any] = None) -> Optional[int]:
    """Return the id of the note type NAMED exactly ``note_type``, or None.

    For searches: ``note:"<name>"`` is a GLOB in Anki's search grammar (``_`` and ``*`` are
    wildcards), so ``note:"Vocab_EN"`` also matches a note type named ``Vocab EN``. ``mid:<id>``
    matches one note type only.
    """
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    return int(model["id"]) if model is not None else None


def find_card_ids(query: str, col: Optional[Any] = None) -> list[int]:
    """Return the ids of the cards matching a search ``query``."""
    if col is None:
        col = anki_compat.main_window().col
    return [int(cid) for cid in col.find_cards(query)]


def get_card(cid: int, col: Optional[Any] = None) -> Any:
    """Return the card with id ``cid``."""
    if col is None:
        col = anki_compat.main_window().col
    return col.get_card(cid)


def add_note_type_field(
    note_type: str, field_name: str, col: Optional[Any] = None
) -> list[str]:
    """Add ``field_name`` to ``note_type``'s schema and save it; return its field names.

    Used by the Smart Notes config UI's "Create field" action. A no-op (returns the existing
    names) when the note type is unknown or the field already exists. Must run on the main
    thread — it mutates the collection's note-type schema.
    """
    if col is None:
        col = anki_compat.main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    existing = [field["name"] for field in model["flds"]]
    if field_name in existing:
        return existing
    field = col.models.new_field(field_name)
    col.models.add_field(model, field)
    col.models.update_dict(model)
    return [field["name"] for field in model["flds"]]


def add_field_to_note_types(
    note_types: list[str],
    field_name: str,
    *,
    on_done: Optional[Callable[[list[str]], None]] = None,
) -> None:
    """Add ``field_name`` to each of ``note_types`` OFF the UI thread, as Anki's Fields dialog does.

    One ``CollectionOp`` for all of them: a schema change rewrites every note of the note type,
    which on a large collection is long enough to freeze Anki if done on the main thread. Field
    names compare case-insensitively (as Anki's do), so a note type that already has the field
    in another spelling is left alone. ``on_done`` receives the note types actually changed.
    """
    from aqt.operations import CollectionOp

    added: list[str] = []

    def op(col: Any) -> Any:
        changes, done = anki_compat.add_field_to_note_types_now(
            col, note_types, field_name
        )
        added.extend(done)
        return changes

    def success(_changes: Any) -> None:
        if on_done is not None:
            on_done(list(added))

    CollectionOp(parent=anki_compat.main_window(), op=op).success(
        success
    ).run_in_background()


def add_field_to_note_types_now(
    col: Any, note_types: list[str], field_name: str
) -> tuple[Any, list[str]]:
    """The body of :func:`add_field_to_note_types`; returns ``(OpChanges, note types changed)``."""
    from anki.collection import OpChanges

    changes: Any = OpChanges()
    added: list[str] = []
    wanted = field_name.strip().lower()
    for name in note_types:
        model = col.models.by_name(name)
        if model is None or any(
            str(f["name"]).strip().lower() == wanted for f in model["flds"]
        ):
            continue
        col.models.add_field(model, col.models.new_field(field_name))
        changes = col.models.update_dict(model)
        added.append(name)
    return changes, added


def deck_names(col: Optional[Any] = None) -> list[tuple[int, str]]:
    """Return ``(deck_id, deck_name)`` pairs for every deck (for the deck picker)."""
    if col is None:
        col = anki_compat.main_window().col
    return [(int(deck.id), deck.name) for deck in col.decks.all_names_and_ids()]


def create_deck(name: str, col: Optional[Any] = None) -> str:
    """Make the deck ``name`` (its parents too, ``Parent::Child``); return its name as stored.

    A deck of that name already there is left as it is. Anki tidies the name (spaces around
    ``::``), so the stored one is what a setting should keep.
    """
    if col is None:
        col = anki_compat.main_window().col
    deck_id = int(col.decks.id(name, create=True))
    return str(col.decks.name(deck_id))


def move_cards_to_decks(
    col: Any, moves: Mapping[str, Sequence[int]], *, undo_label: str
) -> Any:
    """Move cards to the decks named (full ``Parent::Child`` names), as ONE undo step.

    A deck that does not exist yet is created. Moving keeps everything a card has (review
    history, scheduling, custom data): it is Anki's own Change Deck, once per target deck, all
    merged into one named entry so one Ctrl+Z puts every card back. Nothing to move writes
    nothing and opens no entry.

    Args:
        col: The collection (inside a ``CollectionOp``).
        moves: ``{deck name: card ids}``.
        undo_label: The undo entry's name.

    Returns:
        The ``OpChanges`` of the merged step.
    """
    targets = {name: [int(cid) for cid in ids] for name, ids in moves.items() if ids}
    if not targets:
        from anki.collection import OpChanges

        return OpChanges()
    entry = col.add_custom_undo_entry(undo_label)
    for name, ids in targets.items():
        col.set_deck(ids, int(col.decks.id(name, create=True)))
    return anki_compat.merge_into_step(col, entry)


# --- read-only collection facts (the Assistant's collection context, ADR-058) -----------
def deck_tree_rows(col: Optional[Any] = None) -> list[dict[str, Any]]:
    """Every deck with what is due in it today, flattened from the scheduler's deck tree.

    One row per deck, parents before their children: ``{id, name, new, learning, review,
    cards, filtered}``. ``name`` is the full ``Parent::Child`` name, ``new``/``learning``/
    ``review`` are today's counts as the deck list shows them (limits applied, children
    included), ``cards`` the cards in the deck and its subdecks.
    """
    if col is None:
        col = anki_compat.main_window().col
    rows: list[dict[str, Any]] = []

    def walk(node: Any, prefix: str) -> None:
        for child in node.children:
            name = f"{prefix}::{child.name}" if prefix else str(child.name)
            rows.append(
                {
                    "id": int(child.deck_id),
                    "name": name,
                    "new": int(child.new_count),
                    "learning": int(child.learn_count),
                    "review": int(child.review_count),
                    "cards": int(child.total_including_children),
                    "filtered": bool(child.filtered),
                }
            )
            walk(child, name)

    walk(col.sched.deck_due_tree(), "")
    return rows


def deck_option_basics(deck_id: int, col: Optional[Any] = None) -> dict[str, Any]:
    """The basics of the options preset ``deck_id`` uses (``{"filtered": True}`` for a filtered
    deck, which has no preset).

    ``{preset, new_per_day, reviews_per_day, learning_steps, relearning_steps,
    desired_retention, maximum_interval}``; steps in minutes, as Anki stores them.
    """
    if col is None:
        col = anki_compat.main_window().col
    conf = col.decks.config_dict_for_deck_id(deck_id)
    if conf.get("dyn"):
        return {"filtered": True}
    new, rev, lapse = conf.get("new", {}), conf.get("rev", {}), conf.get("lapse", {})
    return {
        "preset": str(conf.get("name", "")),
        "new_per_day": int(new.get("perDay", 0)),
        "reviews_per_day": int(rev.get("perDay", 0)),
        "learning_steps": [float(step) for step in new.get("delays", [])],
        "relearning_steps": [float(step) for step in lapse.get("delays", [])],
        "desired_retention": float(conf.get("desiredRetention", 0) or 0),
        "maximum_interval": int(rev.get("maxIvl", 0) or 0),
    }


def card_state_counts(
    deck_ids: Sequence[int], col: Optional[Any] = None
) -> dict[str, int]:
    """How many cards of the decks ``deck_ids`` are in each state (home decks, so a card
    pulled into a filtered deck still counts for its own).

    ``{new, learning, review, relearning, suspended, buried}``: aggregate counts only.
    """
    if col is None:
        col = anki_compat.main_window().col
    counts = dict.fromkeys(
        ("new", "learning", "review", "relearning", "suspended", "buried"), 0
    )
    ids = ",".join(str(int(deck_id)) for deck_id in deck_ids)
    if not ids:
        return counts
    by_type = {0: "new", 1: "learning", 2: "review", 3: "relearning"}
    rows = col.db.all(
        f"select queue, type, count() from cards where did in ({ids}) "
        f"or odid in ({ids}) group by queue, type"
    )
    for queue, kind, count in rows:
        if queue == -1:
            state = "suspended"
        elif queue in (-2, -3):
            state = "buried"
        else:
            state = by_type.get(int(kind), "")
        if state:
            counts[state] += int(count)
    return counts


def deck_note_type_names(
    deck_ids: Sequence[int], col: Optional[Any] = None
) -> list[str]:
    """The note types of the cards in the decks ``deck_ids``, the most used first."""
    if col is None:
        col = anki_compat.main_window().col
    ids = ",".join(str(int(deck_id)) for deck_id in deck_ids)
    if not ids:
        return []
    rows = col.db.all(
        "select n.mid, count() from cards c join notes n on c.nid = n.id "
        f"where c.did in ({ids}) or c.odid in ({ids}) group by n.mid "
        "order by count() desc"
    )
    names = []
    for mid, _count in rows:
        model = col.models.get(mid)
        if model is not None:
            names.append(str(model["name"]))
    return names


def note_type_rows(col: Optional[Any] = None) -> list[dict[str, Any]]:
    """Every note type: ``{name, fields, templates: [(name, asks typing)], cloze, notes}``."""
    if col is None:
        col = anki_compat.main_window().col
    from omnia.core.language.notes.card_template import asks_typing

    counts = {
        int(mid): int(n)
        for mid, n in col.db.all("select mid, count() from notes group by mid")
    }
    return [
        {
            "name": str(model["name"]),
            "fields": [str(field["name"]) for field in model["flds"]],
            "templates": [
                (str(t["name"]), asks_typing(str(t.get("qfmt", "") or "")))
                for t in model["tmpls"]
            ],
            "cloze": model.get("type") == 1,
            "notes": counts.get(int(model["id"]), 0),
        }
        for model in col.models.all()
    ]


def note_type_templates(col: Optional[Any] = None) -> list[dict[str, Any]]:
    """Every note type's card templates, styling and field names: ``{name, css, fields,
    templates: [{name, ord, front, back}]}`` (read-only; the Assistant's template index).
    """
    if col is None:
        col = anki_compat.main_window().col
    return [
        {
            "name": str(model["name"]),
            "css": str(model.get("css", "") or ""),
            "fields": [str(f["name"]) for f in model["flds"]],
            "templates": [
                {
                    "name": str(t["name"]),
                    "ord": int(t.get("ord", index) or 0),
                    "front": str(t.get("qfmt", "") or ""),
                    "back": str(t.get("afmt", "") or ""),
                }
                for index, t in enumerate(model["tmpls"])
            ],
        }
        for model in col.models.all()
    ]


def note_stamps(limit: int, col: Optional[Any] = None) -> list[tuple[int, int]]:
    """``(note id, modified)`` of the ``limit`` notes changed last, newest first."""
    if col is None:
        col = anki_compat.main_window().col
    rows = col.db.all("select id, mod from notes order by mod desc limit ?", int(limit))
    return [(int(nid), int(mod)) for nid, mod in rows]


def note_field_rows(
    note_ids: Sequence[int], col: Optional[Any] = None
) -> list[dict[str, Any]]:
    """``{id, note_type, mod, fields}`` for each of ``note_ids`` still in the collection.

    One query per 500 ids over the notes table, its fields split by Anki's field separator
    and named from the note type: reading thousands of notes one ``get_note`` at a time
    held the collection for seconds.
    """
    if col is None:
        col = anki_compat.main_window().col
    models = {int(m["id"]): m for m in col.models.all()}
    found: list[dict[str, Any]] = []
    ids = [int(nid) for nid in note_ids]
    for start in range(0, len(ids), 500):
        batch = ids[start : start + 500]
        marks = ",".join("?" * len(batch))
        query = f"select id, mid, mod, flds from notes where id in ({marks})"
        for nid, mid, mod, flds in col.db.all(query, *batch):
            model = models.get(int(mid))
            if model is None:
                continue
            names = [str(f["name"]) for f in model["flds"]]
            values = str(flds).split("\x1f")
            found.append(
                {
                    "id": int(nid),
                    "note_type": str(model["name"]),
                    "mod": int(mod),
                    "fields": dict(zip(names, values, strict=False)),
                }
            )
    return found


def selected_deck_id(col: Optional[Any] = None) -> int:
    """The deck selected in Anki's deck list (the one Study opens)."""
    if col is None:
        col = anki_compat.main_window().col
    return int(col.decks.get_current_id())


def deck_name(deck_id: int, col: Optional[Any] = None) -> str:
    """The full name of deck ``deck_id`` (``""`` when it is gone)."""
    if col is None:
        col = anki_compat.main_window().col
    return str(col.decks.name_if_exists(deck_id) or "")


def find_note_ids(query: Any, col: Optional[Any] = None) -> list[int]:
    """Return the note ids matching a search ``query``.

    ``query`` is a search string (e.g. ``'note:"Basic"'``) or an ``anki.collection.SearchNode``,
    which Anki writes out itself (``build_search_string``): the way to search for text a learner
    typed or selected, every character of it escaped by Anki.
    """
    if col is None:
        col = anki_compat.main_window().col
    if not isinstance(query, str):
        query = col.build_search_string(query)
    return [int(nid) for nid in col.find_notes(query)]


def find_card_note_ids(query: str, col: Optional[Any] = None) -> list[int]:
    """Return the note ids of the cards matching a search ``query``."""
    if col is None:
        col = anki_compat.main_window().col
    return [int(col.get_card(cid).nid) for cid in col.find_cards(query)]


def get_note(nid: int, col: Optional[Any] = None) -> Any:
    """Return the note with id ``nid``."""
    if col is None:
        col = anki_compat.main_window().col
    return col.get_note(nid)


def get_note_or_none(nid: int, col: Optional[Any] = None) -> Optional[Any]:
    """Return the note with id ``nid``, or None when the collection no longer has it.

    Anki raises ``NotFoundError`` for a note that was deleted; a caller working from a
    snapshot taken earlier (a preview, a queued batch) needs "gone" as a value it can skip,
    not an exception that aborts everything else it was going to write.
    """
    from anki.errors import NotFoundError

    if col is None:
        col = anki_compat.main_window().col
    try:
        return col.get_note(nid)
    except NotFoundError:
        return None


def note_deck_ids(note: Any, col: Optional[Any] = None) -> list[int]:
    """Return the deck ids of a note's cards (for deck-scoped batch generation)."""
    if col is None:
        col = anki_compat.main_window().col
    return [int(c.did) for c in note.cards()]


def escape_search_term(text: str) -> str:
    """Escape a value for interpolation into a quoted Anki search term (``note:"..."``).

    Escapes ``\\`` then ``"`` so a note-type / deck name containing either character can't break
    out of the quotes or corrupt the query (Anki's search grammar escapes a double-quote inside a
    quoted term with a backslash). Order matters: escape the backslash first.
    """
    return text.replace("\\", "\\\\").replace('"', '\\"')


def add_notes(col: Any, notes: Sequence[Any], deck_id: int) -> None:
    """Add ``notes`` to deck ``deck_id``, as ONE step.

    Anki remembers 30 undo steps: notes added one after another push the caller's own step out
    after the thirtieth, and merging into it then fails although the notes are there.
    """
    from anki.collection import AddNoteRequest

    if notes:
        col.add_notes([AddNoteRequest(note, deck_id) for note in notes])


def random_note_of_type(
    note_type: str, deck_id: Optional[int] = None, col: Optional[Any] = None
) -> Any:
    """Return a note of ``note_type`` (optionally within ``deck_id``), or None if none exist.

    Genuinely random, not the first hit: the preview exists to show what a rule does across a
    real collection, and always sampling ``note_ids[0]`` made every preview of a note type
    return the same card — so a prompt that happens to suit that one note looked correct and a
    rule that only breaks on other notes looked fine.
    """
    if col is None:
        col = anki_compat.main_window().col
    query = f'note:"{anki_compat.escape_search_term(note_type)}"'
    if deck_id is not None:
        deck_name = col.decks.name(deck_id)
        if deck_name:
            safe_deck = anki_compat.escape_search_term(deck_name)
            query = f'{query} (deck:"{safe_deck}" or deck:"{safe_deck}::*")'
    note_ids = col.find_notes(query)
    return col.get_note(random.choice(list(note_ids))) if note_ids else None


def backup_collection(reason: str) -> bool:
    """Take an Anki backup of the open collection now; return whether one was made.

    Into Anki's own backup folder (``mw.pm.backupFolder()``), so the file shows up in Anki's
    restore list: a backup Omnia hid somewhere else is one the user cannot find on the day
    they need it. Forced (whatever Anki's backup interval) and waited for on the Qt thread,
    which is what Anki itself does before a risky operation: a backup taken after the risky
    write has started is not a backup.

    A failure is logged and reported as ``False``, never raised: the caller decides whether
    to go on without one (a sync goes on; a sample update asks).

    Args:
        reason: Why, for the log line (``"before AnkiVocabulary 1.8.0"``).
    """
    from omnia.core.components.logs import get_logger

    try:
        mw = anki_compat.main_window()
        mw.col.create_backup(
            backup_folder=str(mw.pm.backupFolder()),
            force=True,
            wait_for_completion=True,
        )
    except Exception:  # reported as False; the caller decides
        get_logger().exception("could not take a backup %s", reason)
        return False
    get_logger().info("took a backup %s", reason)
    return True

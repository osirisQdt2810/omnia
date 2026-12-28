"""A card's scheduling facts (interval, stability, queue), its template and its custom data."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Optional

from omnia.core.system import anki_compat


def next_interval_seconds(
    card: Any, ease: int, col: Optional[Any] = None
) -> Optional[int]:
    """Return the next interval (seconds) if ``card`` were answered at ``ease``.

    Handles the scheduler method renamed across Anki versions (``nextIvl`` →
    ``next_ivl``). Returns None if neither is available.

    Args:
        card: The card to predict for.
        ease: Ease button (1=Again .. 4=Easy).
        col: The collection; defaults to ``mw.col``.
    """
    if col is None:
        col = anki_compat.main_window().col
    sched = col.sched
    for attr in ("nextIvl", "next_ivl"):
        method = getattr(sched, attr, None)
        if callable(method):
            return int(method(card, ease))
    return None


def reschedule_answered_card(
    card_id: int, days: int, col: Optional[Any] = None
) -> None:
    """Move a card that was JUST answered to ``days`` from today, joined to that answer.

    Anki's *Set Due Date* with ``"N!"``: the due day moves to today + ``days`` and the
    interval becomes ``days`` too, so the next review grows from the shortened interval
    rather than from the one Anki first scheduled (plain ``"N"`` would keep that one, and
    SM-2's next Hard would restore it). The review log keeps the answer's grade; Set Due Date
    adds its own manual entry, as it does from the Browser. Set Due Date also takes a card
    out of a filtered deck: one answered in a filtered deck goes back to its home deck.

    Call it on the main thread right after the answer is recorded (a reviewer did-answer
    hook): the answer's undo step is then on top of the stack, and the reschedule is merged
    into it, so one Ctrl+Z undoes the answer and the reschedule together rather than leaving
    a "Set Due Date" step above the answer the learner meant to undo.

    Args:
        card_id: The answered card.
        days: Days from today, at least 1.
        col: The collection; defaults to ``mw.col``.
    """
    if col is None:
        col = anki_compat.main_window().col
    step = undo_last_step(col)
    col.sched.set_due_date([int(card_id)], f"{max(1, int(days))}!")
    if step:
        anki_compat.merge_into_step(col, step)


def card_last_review_ms(card: Any, col: Optional[Any] = None) -> Optional[int]:
    """Return the epoch-ms timestamp of the card's most recent review, or None.

    Reads the newest ``revlog`` row for the card; falls back to ``card.mod`` (seconds).
    """
    if col is None:
        col = anki_compat.main_window().col
    row = col.db.scalar("select max(id) from revlog where cid = ?", card.id)
    if row:
        return int(row)  # a revlog id IS the review epoch in milliseconds
    mod = getattr(card, "mod", None)
    return int(mod) * 1000 if mod else None


def card_styling(card: Any) -> str:
    """The styling (CSS) of ``card``'s note type; ``""`` when it cannot be read."""
    try:
        return str(card.note_type().get("css") or "")
    except Exception:  # a card whose note type has just gone
        return ""


def card_answers(card: Any, col: Optional[Any] = None) -> tuple[int, ...]:
    """Every answer the learner gave ``card``, Again to Easy as 1 to 4, the oldest first.

    Learning steps and filtered decks included; a reschedule by hand is no answer.
    """
    if col is None:
        col = anki_compat.main_window().col
    given = col.db.list(
        "select ease from revlog where cid = ? and ease > 0 order by id", card.id
    )
    return tuple(int(ease) for ease in given)


def card_reviews(card: Any, col: Optional[Any] = None) -> int:
    """Which review this one of ``card`` is, counted once it has left learning: 0 while it is new or
    learning, 1 at its first review, and so on. Learning again after a lapse adds none, nor do
    filtered decks studied ahead."""
    state = int(getattr(card, "type", 0) or 0)
    if state not in (_TYPE_REVIEW, _TYPE_RELEARNING):
        return 0
    if col is None:
        col = anki_compat.main_window().col
    done = col.db.scalar(
        "select count() from revlog where cid = ? and type = 1 and ease > 0", card.id
    )
    return int(done or 0) + (state == _TYPE_REVIEW)


# --- card memory, queue and custom data ------------------------------------------------
_SECS_PER_DAY = 86_400


# card.type / card.queue values (stable across Anki versions).
_TYPE_REVIEW = 2
_TYPE_RELEARNING = 3


_QUEUE_SUSPENDED = -1


_QUEUES_BURIED = (-2, -3)


# Shown today whenever present: new, (intraday) learning, preview. Day-learning (3) is due on a
# day number, like a review.
_QUEUES_ALWAYS_DUE = (0, 1, 4)


_QUEUES_DUE_BY_DAY = (2, 3)


#: The backend refuses a card whose serialized custom data reaches this many bytes.
CUSTOM_DATA_MAX_BYTES = 100


def fsrs_enabled(col: Optional[Any] = None) -> bool:
    """Whether the collection schedules with FSRS (the global ``fsrs`` config flag).

    Asked before trusting a card's memory state: with FSRS switched off, Anki stops updating
    the states cards already carry, so they go stale rather than missing.
    """
    if col is None:
        col = anki_compat.main_window().col
    return bool(col.get_config("fsrs", False))


def card_stability_days(card: Any) -> Optional[float]:
    """The card's FSRS stability in days, or None when it has no memory state."""
    state = getattr(card, "memory_state", None)
    stability = getattr(state, "stability", None) if state is not None else None
    return float(stability) if stability else None


def card_decay(card: Any) -> Optional[float]:
    """The card's FSRS-6 decay (``card.decay``, Anki 25.07+), or None."""
    decay = getattr(card, "decay", None)
    return float(decay) if decay else None


#: Where an options preset keeps its FSRS parameters, newest first: FSRS-6 (21), FSRS-5 (19),
#: and the key Anki used before them.
_FSRS_PARAM_KEYS = ("fsrsParams6", "fsrsParams5", "fsrsWeights")


def card_fsrs_params(card: Any, col: Optional[Any] = None) -> list[float]:
    """The FSRS parameters of the options preset ``card``'s home deck uses; ``[]`` for none.

    The newest set the preset holds (it keeps older ones once it is optimised anew); none in a
    filtered deck's card is its home deck's, and none at all before the preset was optimised.
    """
    if col is None:
        col = anki_compat.main_window().col
    deck_id = anki_compat.effective_deck_id(card)
    conf = col.decks.config_dict_for_deck_id(deck_id) if deck_id else {}
    for key in _FSRS_PARAM_KEYS:
        params = conf.get(key) or []
        if params:
            return [float(value) for value in params]
    return []


def card_elapsed_days(
    card: Any, col: Optional[Any] = None, now_secs: Optional[float] = None
) -> Optional[float]:
    """Days since the card was last reviewed, or None when that cannot be told cheaply.

    ``card.last_review_time`` (Anki 25.07+) when the card carries it. Otherwise, for a review
    card, the day it was last reviewed is its due day minus its interval (``odue`` in a filtered
    deck) — the scheduler's own arithmetic, with no revlog query, so it is cheap enough for a
    whole-collection sweep. New and learning cards without the timestamp give None.
    """
    import time

    last = getattr(card, "last_review_time", None)
    if last:
        now = time.time() if now_secs is None else now_secs
        return max(0.0, (now - float(last)) / _SECS_PER_DAY)
    if int(getattr(card, "type", 0)) != _TYPE_REVIEW:
        return None
    if col is None:
        col = anki_compat.main_window().col
    due = card.odue if getattr(card, "odid", 0) else card.due
    return float(max(0, int(col.sched.today) - (int(due) - int(card.ivl))))


#: The forgetting curve's decay when a card carries none: FSRS-4.5's.
_DEFAULT_DECAY = 0.5


def card_retrievability(card: Any, col: Optional[Any] = None) -> Optional[float]:
    """The card's chance of recall now (0-1), by the FSRS forgetting curve; None without one.

    ``R = (1 + factor * t / S) ** -decay`` with ``factor = 0.9 ** (-1 / decay) - 1``: ``S`` its
    stability, ``t`` the days since its last review, ``decay`` its own (FSRS-6) or FSRS-4.5's.
    None when the card has no memory state or its last review cannot be dated.
    """
    stability = card_stability_days(card)
    elapsed = card_elapsed_days(card, col) if stability else None
    if not stability or elapsed is None:
        return None
    decay = card_decay(card) or _DEFAULT_DECAY
    factor = 0.9 ** (-1.0 / decay) - 1.0
    return float((1.0 + factor * elapsed / stability) ** -decay)


def card_is_suspended(card: Any) -> bool:
    """``queue == -1``."""
    return int(getattr(card, "queue", 0)) == _QUEUE_SUSPENDED


def card_is_buried(card: Any) -> bool:
    """Buried by the scheduler (siblings) or by the user."""
    return int(getattr(card, "queue", 0)) in _QUEUES_BURIED


def card_due_today(card: Any, col: Optional[Any] = None) -> bool:
    """Whether the card would be shown in today's queue.

    New and intraday-learning cards always are (the daily limits decide WHICH new cards, not
    whether one may appear); a review or day-learning card is when its due day has come.
    Suspended and buried cards never are. In a filtered deck a review card's ``due`` is a sort
    position below today, so it counts as due, which is what studying that deck means.
    """
    queue = int(getattr(card, "queue", 0))
    if queue in _QUEUES_ALWAYS_DUE:
        return True
    if queue not in _QUEUES_DUE_BY_DAY:
        return False
    if col is None:
        col = anki_compat.main_window().col
    return int(card.due) <= int(col.sched.today)


def undo_last_step(col: Optional[Any] = None) -> int:
    """The id of the step on top of the undo stack (0 when empty), to join a follow-up write to.

    Read it at the moment of the action being followed up — on the main thread, right after it —
    and hand it to :func:`apply_card_changes` later.
    """
    if col is None:
        col = anki_compat.main_window().col
    return int(col.undo_status().last_step or 0)


def can_redo(col: Optional[Any] = None) -> bool:
    """Whether a step just undone can still be redone: any new write would drop it."""
    if col is None:
        col = anki_compat.main_window().col
    return bool(col.undo_status().redo)


def join_last_step(col: Any, label: str, write: Callable[[], Any]) -> Any:
    """Run ``write`` (inside a ``CollectionOp``) as part of the step on top of the undo stack,
    so Undo takes back what the learner did, not what followed from it.

    With an empty stack it is a step of its own, named ``label``.

    The step can be gone once the write is done (:func:`merge_into_step`).

    Args:
        col: The collection.
        label: The step's name when there is none to join.
        write: Writes, and returns the ``OpChanges`` of what it wrote (None: nothing).

    Returns:
        The ``OpChanges`` of the joined step, or the write's own when the step is gone.
    """
    from anki.collection import OpChanges

    step = undo_last_step(col) or col.add_custom_undo_entry(label)
    changes = write()
    return anki_compat.merge_into_step(
        col, step, OpChanges() if changes is None else changes
    )


def merge_into_step(col: Any, step: int, changes: Optional[Any] = None) -> Any:
    """Fold everything written since undo step ``step`` into it, when Anki still has it.

    Anki forgets a step that is undone, that another job folds into an earlier one, that thirty
    newer ones push out, or that a raw database write clears with the whole stack. What was
    written stands all the same, with undo steps of its own: that is no error to tell.

    Args:
        col: The collection.
        step: The step to fold into (``add_custom_undo_entry``, :func:`undo_last_step`).
        changes: The ``OpChanges`` of what was written, where the caller knows them.

    Returns:
        The ``OpChanges`` of the merged step; when it is gone, ``changes``, or else that
        anything may have changed, so every open window draws itself again.
    """
    from anki.errors import InvalidInput

    from omnia.core.components.logs import get_logger

    try:
        return col.merge_undo_entries(step)
    except InvalidInput:  # "target undo op not found"
        get_logger().debug("undo step %s is gone: the writes keep their own", step)
        return _anything_changed() if changes is None else changes


#: What Anki's windows listen for in an ``OpChanges``.
_CHANGES = (
    "card",
    "note",
    "deck",
    "tag",
    "notetype",
    "config",
    "note_text",
    "browser_table",
    "browser_sidebar",
    "study_queues",
)


def _anything_changed() -> Any:
    """``OpChanges`` that say everything may have changed."""
    from anki.collection import OpChanges

    return OpChanges(**dict.fromkeys(_CHANGES, True))


def collection_today(col: Optional[Any] = None) -> int:
    """The collection's day number (``sched.today``) — what "today" means to the scheduler."""
    if col is None:
        col = anki_compat.main_window().col
    return int(col.sched.today)


def card_template_name(card: Any) -> str:
    """The name of the card template ``card`` was generated from."""
    return str(card.template()["name"])


def answer_button_count(card: Any) -> int:
    """How many answer buttons ``card`` shows: 3 while (re)learning, 4 in review.

    Falls back to 4 when the scheduler is unreachable (not reviewing, or in tests).
    """
    try:
        return int(anki_compat.main_window().col.sched.answerButtons(card))
    except (AttributeError, TypeError, ValueError):
        return 4


def card_template_sources(card: Any) -> tuple[str, str]:
    """The front and back template source ``card`` was rendered from (``("", "")`` if unknown).

    The SOURCE, not the rendered HTML: a ``{{type:Field}}`` or a ``pycmd`` call in template
    script reads there verbatim, whatever the note's fields hold.
    """
    try:
        template = card.template()
    except (AttributeError, KeyError, TypeError):
        return ("", "")
    return (str(template.get("qfmt", "") or ""), str(template.get("afmt", "") or ""))


def card_has_typing_box(card: Any) -> bool:
    """Whether ``card``'s front, as RENDERED, asks for a typed answer (``[[type:…]]``).

    Read from the rendered question (ADR-092), so a typing box a feature added to the card's
    in-memory template copy counts, on either side of the card (the render is cached by the
    card). Falls back to the template source (``{{type:…}}``) when the card cannot render.
    """
    try:
        return "[[type:" in str(card.render_output().question_text)
    except (
        Exception
    ):  # any render failure: the source still says what the template asks
        front, _back = anki_compat.card_template_sources(card)
        return "{{type:" in front


def render_card_with(card: Any, qfmt: str, afmt: str) -> Any:
    """``card`` rendered from ``qfmt`` / ``afmt`` instead of its stored template.

    The stored note type is never written: this is the card-layout renderer, given an
    in-memory copy of the card's template (``TemplateRenderContext.from_card_layout``). It
    fires ``card_did_render`` like any render, so a caller hooking it must guard against
    re-entry.

    Raises:
        AttributeError, TypeError: The running Anki has no such renderer, or another
            signature; the caller keeps the output Anki rendered.
    """
    from anki.template import TemplateRenderContext

    template = {**card.template(), "qfmt": qfmt, "afmt": afmt}
    context = TemplateRenderContext.from_card_layout(
        card.note(), card, card.note_type(), template, False
    )
    return context.render()


def reviewer_shows(card: Any) -> bool:
    """``card`` is the very object the reviewer shows (identity, not id).

    The Previewer, Card Layout and the Browser render their own card objects, even for the
    card under review, so a render of one of them is never mistaken for the reviewer's.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    return card is not None and getattr(reviewer, "card", None) is card


def card_note_type_name(card: Any) -> str:
    """The name of ``card``'s note type."""
    return str(card.note_type()["name"])


def card_note_type_id(card: Any) -> Optional[int]:
    """The id of ``card``'s note type, or None when it cannot be read (no note, a stub)."""
    try:
        return int(card.note_type()["id"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


def note_note_type_name(note: Any) -> str:
    """The name of ``note``'s note type."""
    return str(note.note_type()["name"])


def sibling_cards(card: Any) -> list[Any]:
    """Every card of ``card``'s note, ``card`` itself included (freshly loaded)."""
    return list(card.note().cards())


def note_template_card(
    note_id: int, template: str, col: Optional[Any] = None
) -> Optional[Any]:
    """The card of note ``note_id`` made from the card template named ``template``, or None."""
    if col is None:
        col = anki_compat.main_window().col
    for card in col.get_note(note_id).cards():
        if str(card.template()["name"]) == template:
            return card
    return None


def card_custom_data(card: Any) -> dict[str, Any]:
    """The card's custom data as a dict (``{}`` when empty or unreadable).

    Anki keeps it as a JSON object string; the v3 scheduler's custom scheduling code reads and
    writes the same object, so callers own one key each and must keep the others.
    """
    import json

    raw = getattr(card, "custom_data", "") or ""
    try:
        data = json.loads(raw) if raw else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def set_card_custom_data(card: Any, data: dict[str, Any]) -> bool:
    """Set ``card.custom_data`` from ``data`` in memory; the caller saves the card.

    Returns:
        False, changing nothing, when the serialized object would reach
        :data:`CUSTOM_DATA_MAX_BYTES` — the backend rejects such a card, and inside a batch
        ``update_cards`` that one card would fail every other card's write with it.
    """
    import json

    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data else ""
    if len(text.encode("utf-8")) >= anki_compat.CUSTOM_DATA_MAX_BYTES:
        return False
    card.custom_data = text
    return True


def apply_card_changes(
    col: Any,
    *,
    undo_label: str,
    updated: Sequence[Any] = (),
    suspend: Sequence[int] = (),
    unsuspend: Sequence[int] = (),
    bury: Sequence[int] = (),
    to_front: Sequence[int] = (),
    join_step: Optional[int] = None,
) -> Any:
    """Write a batch of card changes as ONE undo step, or as nothing at all when empty.

    Each backend call below would otherwise be its own undo entry, and a background job that
    writes four of them after every answer buries the user's own last action under steps they
    never took. Merging into one named custom entry keeps Ctrl+Z honest: one press undoes the
    whole batch. An empty batch returns an empty ``OpChanges`` without opening an entry.

    ``join_step`` merges the batch into that undo step instead — for a write that is a
    CONSEQUENCE of it (cards an answer unlocked or held back): a separate entry on top would
    make the user's next Ctrl+Z silently undo Omnia's follow-up instead of the answer they
    meant. Only while that step is still on top of the stack: if anything happened since, the
    batch gets its own named entry rather than being folded into someone else's action.

    ``updated`` (cards whose fields were changed in memory) is saved FIRST: the queue changes
    that follow are made by id in the backend, and saving a card object loaded before them
    would write its old queue back over them.

    ``to_front`` moves NEW cards to the front of the new-card queue: positions 0, 1, 2, … in
    the order given, and no other card is shifted (shifting would rewrite, and re-sync, every
    new card behind them). The backend leaves a card that is not new where it is but still
    gives it a slot, so pass new cards only, or the positions get gaps.

    Returns:
        The ``OpChanges`` of the merged step, for a ``CollectionOp``.
    """
    if not (updated or suspend or unsuspend or bury or to_front):
        from anki.collection import OpChanges

        return OpChanges()
    entry = 0
    if join_step and int(col.undo_status().last_step or 0) == int(join_step):
        entry = int(join_step)
    if not entry:
        entry = col.add_custom_undo_entry(undo_label)
    if updated:
        col.update_cards(list(updated))
    if suspend:
        col.sched.suspend_cards(list(suspend))
    if unsuspend:
        col.sched.unsuspend_cards(list(unsuspend))
    if to_front:
        col.sched.reposition_new_cards(
            list(to_front),
            starting_from=0,
            step_size=1,
            randomize=False,
            shift_existing=False,
        )
    if bury:
        col.sched.bury_cards(list(bury), manual=True)
    return anki_compat.merge_into_step(col, entry)


def effective_deck_id(card: Any) -> Optional[int]:
    """Return the deck whose options apply to ``card`` (``card.odid or card.did``).

    For cards pulled into a filtered/cram deck, ``did`` is the temporary filtered deck and
    ``odid`` is the card's *original* (home) deck — whose options the user actually
    configured. Anki resolves per-deck config the same way (see
    ``decks.config_dict_for_deck_id``), so per-deck overrides must key off the home deck.
    """
    odid = getattr(card, "odid", 0)
    return odid or getattr(card, "did", None)


def card_side_av_text(card: Any, side: str) -> str:
    """Return the rendered text of ``card``'s ``side`` ('question' | 'answer'), or ''.

    The reference auto-flip add-on scans the rendered question/answer HTML for its external
    "myview.mpv" clip-player command (which carries a ``--range=`` clip duration). We
    replicate that by returning the rendered side text; the feature that needs the range
    parses it.
    """
    method = getattr(card, side, None)  # card.question() / card.answer()
    if not callable(method):
        return ""
    try:
        return str(method())
    except Exception:
        from omnia.core.components.logs import get_logger

        get_logger().exception("card_side_av_text: failed to render %s", side)
        return ""


def card_note_fields(card: Any) -> dict[str, str]:
    """The fields of ``card``'s note, by name (stored values, markup included)."""
    return {str(name): str(value) for name, value in card.note().items()}


#: A card's ``type``, as a word.
_CARD_TYPES = {0: "new", 1: "learning", 2: "review", 3: "relearning"}


def card_schedule(card: Any, col: Optional[Any] = None) -> dict[str, Any]:
    """Where ``card`` stands in its schedule, as plain values (read-only; the Assistant's tools).

    ``{id, template, deck, state, suspended, buried, due_in_days, interval_days, ease,
    stability_days, elapsed_days, decay, reps, lapses}``. ``due_in_days`` is days from today
    (negative: overdue) for a review or day-learning card, ``None`` for a new or intraday
    learning card; ``ease`` is the SM-2 factor (2.5 for 250 %), ``0`` under FSRS or when new.
    Memory values are ``None`` when the card has none (no FSRS, or never reviewed).
    """
    if col is None:
        col = anki_compat.main_window().col
    queue = int(getattr(card, "queue", 0))
    due_in_days: Optional[int] = None
    if queue in _QUEUES_DUE_BY_DAY or (queue < 0 and int(card.type) == _TYPE_REVIEW):
        due = card.odue if getattr(card, "odid", 0) else card.due
        due_in_days = int(due) - int(col.sched.today)
    deck_id = anki_compat.effective_deck_id(card) or 0
    return {
        "id": int(card.id),
        "template": anki_compat.card_template_name(card),
        "deck": anki_compat.deck_name(int(deck_id), col),
        "state": _CARD_TYPES.get(int(card.type), "new"),
        "suspended": anki_compat.card_is_suspended(card),
        "buried": anki_compat.card_is_buried(card),
        "due_in_days": due_in_days,
        "interval_days": max(0, int(card.ivl)),
        "ease": int(getattr(card, "factor", 0) or 0) / 1000,
        "stability_days": anki_compat.card_stability_days(card),
        "elapsed_days": anki_compat.card_elapsed_days(card, col),
        "decay": anki_compat.card_decay(card),
        "reps": int(card.reps),
        "lapses": int(card.lapses),
    }


def note_card_schedules(
    note_id: int, col: Optional[Any] = None
) -> list[dict[str, Any]]:
    """:func:`card_schedule` of every card of note ``note_id``, in template order."""
    if col is None:
        col = anki_compat.main_window().col
    note = anki_compat.get_note_or_none(note_id, col)
    if note is None:
        return []
    cards = sorted(note.cards(), key=lambda card: int(card.ord))
    return [anki_compat.card_schedule(card, col) for card in cards]


def review_pass_counts(
    deck_ids: Sequence[int], days: int, col: Optional[Any] = None
) -> tuple[int, int]:
    """``(passed, answered)`` of the review answers in ``deck_ids`` over the last ``days``.

    Review answers only (``revlog.type = 1``; learning steps excluded), home decks included (a
    card in a filtered deck counts for its own). ``passed`` is every answer but Again: the
    share is the deck's true retention.
    """
    if col is None:
        col = anki_compat.main_window().col
    ids = ",".join(str(int(deck_id)) for deck_id in deck_ids)
    if not ids:
        return (0, 0)
    import time

    since = int((time.time() - days * _SECS_PER_DAY) * 1000)
    row = col.db.first(
        "select count(), sum(case when r.ease > 1 then 1 else 0 end) from revlog r "
        f"join cards c on c.id = r.cid where (c.did in ({ids}) or c.odid in ({ids})) "
        "and r.type = 1 and r.id > ?",
        since,
    )
    answered, passed = (row or (0, 0))[:2]
    return (int(passed or 0), int(answered or 0))

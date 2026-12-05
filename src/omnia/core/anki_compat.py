"""Thin shims over Anki APIs that differ across versions.

All Anki imports are **lazy** (inside functions) so this module imports cleanly headless;
the functions only do real work inside a running Anki. Centralising the version quirks
here keeps features free of ``hasattr`` checks.
"""

from __future__ import annotations

import contextlib
import random
from collections.abc import Callable, Sequence
from typing import Any, Optional, TypeVar

from omnia.core.i18n import Text, tr

T = TypeVar("T")


def main_window() -> Any:
    """Return Anki's main window ``mw`` (raises if Anki isn't loaded)."""
    from aqt import mw

    return mw


def gui_hooks() -> Any:
    """Return the ``aqt.gui_hooks`` module."""
    from aqt import gui_hooks

    return gui_hooks


def anki_ui_language() -> str:
    """Anki's own interface language (``"vi_VN"``, ``"en"``…), or ``""`` when unknown.

    Read at call time: ``anki.lang.current_lang`` is rebound whenever the user changes Anki's
    language, so importing the name once would freeze the first value.
    """
    try:
        from anki.lang import current_lang
    # Headless, or a build that moved it: Omnia falls back to English.
    except ImportError:
        return ""
    return str(current_lang or "")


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
        col = main_window().col
    sched = col.sched
    for attr in ("nextIvl", "next_ivl"):
        method = getattr(sched, attr, None)
        if callable(method):
            return int(method(card, ease))
    return None


def card_last_review_ms(card: Any, col: Optional[Any] = None) -> Optional[int]:
    """Return the epoch-ms timestamp of the card's most recent review, or None.

    Reads the newest ``revlog`` row for the card; falls back to ``card.mod`` (seconds).
    """
    if col is None:
        col = main_window().col
    row = col.db.scalar("select max(id) from revlog where cid = ?", card.id)
    if row:
        return int(row)  # a revlog id IS the review epoch in milliseconds
    mod = getattr(card, "mod", None)
    return int(mod) * 1000 if mod else None


# --- card memory, queue and custom data ------------------------------------------------
_SECS_PER_DAY = 86_400
# card.type / card.queue values (stable across Anki versions).
_TYPE_REVIEW = 2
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
        col = main_window().col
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
        col = main_window().col
    due = card.odue if getattr(card, "odid", 0) else card.due
    return float(max(0, int(col.sched.today) - (int(due) - int(card.ivl))))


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
        col = main_window().col
    return int(card.due) <= int(col.sched.today)


def undo_last_step(col: Optional[Any] = None) -> int:
    """The id of the step on top of the undo stack (0 when empty), to join a follow-up write to.

    Read it at the moment of the action being followed up — on the main thread, right after it —
    and hand it to :func:`apply_card_changes` later.
    """
    if col is None:
        col = main_window().col
    return int(col.undo_status().last_step or 0)


def collection_today(col: Optional[Any] = None) -> int:
    """The collection's day number (``sched.today``) — what "today" means to the scheduler."""
    if col is None:
        col = main_window().col
    return int(col.sched.today)


def card_template_name(card: Any) -> str:
    """The name of the card template ``card`` was generated from."""
    return str(card.template()["name"])


def answer_button_count(card: Any) -> int:
    """How many answer buttons ``card`` shows: 3 while (re)learning, 4 in review.

    Falls back to 4 when the scheduler is unreachable (not reviewing, or in tests).
    """
    try:
        return int(main_window().col.sched.answerButtons(card))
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
    """Whether ``card``'s front template asks for a typed answer (``{{type:…}}``).

    Read from the template SOURCE, so it is the same answer on either side of the card.
    """
    front, _back = card_template_sources(card)
    return "{{type:" in front


def card_note_type_name(card: Any) -> str:
    """The name of ``card``'s note type."""
    return str(card.note_type()["name"])


def note_note_type_name(note: Any) -> str:
    """The name of ``note``'s note type."""
    return str(note.note_type()["name"])


def sibling_cards(card: Any) -> list[Any]:
    """Every card of ``card``'s note, ``card`` itself included (freshly loaded)."""
    return list(card.note().cards())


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
    if len(text.encode("utf-8")) >= CUSTOM_DATA_MAX_BYTES:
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
    return col.merge_undo_entries(entry)


# --- threading / scheduling (keep network & heavy work off the Qt main thread) ---------
def run_in_background(
    op: Callable[[], T],
    *,
    on_success: Callable[[T], None],
    on_failure: Optional[Callable[[Exception], None]] = None,
    parent: Optional[Any] = None,
    label: Optional[str] = None,
    uses_collection: bool = True,
) -> None:
    """Run ``op`` off the Qt main thread, then call ``on_success`` back on the main thread.

    Wraps ``aqt.operations.QueryOp`` so features never import ``aqt`` for async work. ``op``
    takes no arguments (do pure compute/network in it); apply results to the collection in
    ``on_success`` (which runs on the main thread).

    Args:
        op: The background callable returning a result.
        on_success: Main-thread callback receiving the result.
        on_failure: Optional main-thread callback receiving an exception.
        parent: Qt parent for the operation (defaults to ``mw``).
        label: Optional progress-dialog label (a :class:`~omnia.core.i18n.Text` is shown in
            Omnia's current language).
        uses_collection: Whether ``op`` touches the collection. **False takes Anki's word for
            it**: ``TaskManager`` owns exactly one collection thread
            (``ThreadPoolExecutor(max_workers=1)``), so every collection operation in the whole
            app is serialised through it, and an op that holds it for minutes makes everything
            else queue behind it. Anki shows a modal "Processing…" for anything pending more
            than half a second (``ProgressManager._maybeShow``), so a long op does not merely
            delay the next collection operation — it puts a window over the app that stays
            until the op finishes.

            Pass False ONLY for an op that is genuinely network or compute, and marshal any
            collection access inside it to the main thread (see :func:`call_on_main_and_wait`).
            The flag is not a performance hint; getting it wrong means two threads in the
            backend at once.
    """
    from aqt.operations import QueryOp

    mw = main_window()
    query = QueryOp(parent=parent or mw, op=lambda _col: op(), success=on_success)
    if not uses_collection and hasattr(query, "without_collection"):
        # hasattr: `without_collection` arrived after some versions this add-on supports, and
        # its absence costs latency rather than correctness — the op simply keeps the old
        # behaviour of running on the collection thread.
        query = query.without_collection()
    if label:
        query = query.with_progress(tr(label))
    if on_failure is not None and hasattr(query, "failure"):
        query = query.failure(on_failure)
    query.run_in_background()


def run_collection_op(
    op: Callable[[Any], Any],
    *,
    on_success: Optional[Callable[[Any], None]] = None,
    on_failure: Optional[Callable[[Exception], None]] = None,
    parent: Optional[Any] = None,
    initiator: Optional[Any] = None,
) -> None:
    """Run a collection WRITE ``op(col) -> OpChanges`` on the collection thread.

    Wraps ``aqt.operations.CollectionOp``, which, unlike :func:`run_in_background`, tells the
    rest of Anki what changed when it finishes, so the deck list, the Browser and the reviewer's
    queue refresh themselves.

    Args:
        op: Receives the collection; returns the ``OpChanges`` it produced.
        on_success: Main-thread callback receiving that ``OpChanges``.
        on_failure: Main-thread callback receiving the exception. Without one, Anki shows its
            own error dialog.
        parent: Qt parent (defaults to ``mw``).
        initiator: The screen the change came from. That screen is NOT asked to refresh — pass
            the reviewer for a write made while it is on screen, or it reloads the card being
            studied (its audio replays, an auto-flip timer restarts).
    """
    from aqt.operations import CollectionOp

    collection_op = CollectionOp(parent=parent or main_window(), op=op)
    if on_success is not None:
        collection_op = collection_op.success(on_success)
    if on_failure is not None:
        collection_op = collection_op.failure(on_failure)
    collection_op.run_in_background(initiator=initiator)


def update_progress(label: str) -> None:
    """Retitle the progress dialog a :func:`run_in_background` label put up. Main thread only.

    ``QueryOp.with_progress`` takes ONE label and shows it for the whole run, so a job that
    takes minutes sits behind a single unchanging line — which reads as hung, not as working.
    Every long job already produces step-by-step progress; this is what lets that progress
    reach the modal covering the page it would otherwise be written to.

    Safe when no progress dialog is up (Anki's manager no-ops) and when Anki's API differs —
    a cosmetic label must never be able to fail an operation that is otherwise succeeding.
    """
    # Cosmetic only: never worth failing an operation that is otherwise succeeding.
    with contextlib.suppress(Exception):
        main_window().progress.update(label=tr(label))


def run_after(ms: int, callback: Callable[[], None]) -> Any:
    """Schedule ``callback`` on the Qt main thread after ``ms`` ms (one-shot). Returns the timer."""
    return main_window().progress.timer(ms, callback, False)


# --- reviewer controls (used by auto_flip) ---------------------------------------------
def reviewer_side() -> Optional[str]:
    """Return the reviewer's side ('question' | 'answer'), or None if not reviewing."""
    reviewer = getattr(main_window(), "reviewer", None)
    return getattr(reviewer, "state", None) if reviewer is not None else None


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
    replicate that by returning the rendered side text; the pure
    :func:`~omnia.plugins.auto_flip.logic.parse_mpv_range_extra_seconds` parses it.
    """
    method = getattr(card, side, None)  # card.question() / card.answer()
    if not callable(method):
        return ""
    try:
        return str(method())
    except Exception:
        from omnia.core.logging import get_logger

        get_logger().exception("card_side_av_text: failed to render %s", side)
        return ""


def current_card() -> Any:
    """Return the card currently shown in the reviewer, or None."""
    reviewer = getattr(main_window(), "reviewer", None)
    return getattr(reviewer, "card", None) if reviewer is not None else None


def audio_still_playing() -> bool:
    """Return True if Anki's ``av_player`` still has queued/playing audio.

    Used to arm auto-flip only once the audio queue drains: the
    ``av_player_did_end_playing`` hook fires per clip, so a card with several sounds reports
    a non-empty queue until the last one ends.
    """
    from aqt.sound import av_player

    return bool(getattr(av_player, "_enqueued", ()))


def set_mpv_speed(rate: float) -> bool:
    """Set the playback speed of every ``[sound:]`` clip Anki plays from now on.

    Anki plays ``[sound:...]`` tags through ONE long-lived mpv process
    (``aqt.sound.mpvManager``) and never touches its ``speed`` property itself — ``sound.py``
    and ``mpv.py`` contain no reference to it — so a single ``set_property`` persists across
    clips and across the question/answer flip. Card templates that play audio through their
    own HTML ``<audio>`` element never reach mpv at all; that half is the web injector's job.

    Returns False, and sets nothing, when mpv is not the active player: ``mpvManager`` is None
    when the user picked the Qt player or when mpv is absent (a stripped Windows install), and
    a feature that crashed the reviewer over that would be worse than one that merely covers
    the HTML players. Callers use the return value only to decide what to tell the user.
    """
    try:
        from aqt import sound
    except Exception:  # not running inside Anki
        return False
    manager = getattr(sound, "mpvManager", None)
    if manager is None:
        return False
    try:
        manager.command("set_property", "speed", float(rate))
    except Exception:  # mpv gone away mid-session; the next play will re-create it
        return False
    return True


def show_tooltip(text: str, period_ms: Optional[int] = None) -> None:
    """Show Anki's transient tooltip; a no-op outside Anki or if Qt is not up yet.

    ``period_ms`` is how long it stays up; ``None`` keeps Anki's own default (about 3 s), which
    is too short for a summary that names fields and reasons. A :class:`~omnia.core.i18n.Text`
    is shown in Omnia's current language.
    """
    with contextlib.suppress(Exception):
        from aqt.utils import tooltip

        if period_ms is None:
            tooltip(tr(text))
        else:
            tooltip(tr(text), period=period_ms)


def reviewer_show_answer() -> None:
    """Flip the current card to its answer side."""
    main_window().reviewer._showAnswer()


def reviewer_reveal_answer() -> None:
    """Turn the current card over as Anki's own Show Answer does.

    Through ``_getTypedAnswer`` when the reviewer has it: that reads the card's ``{{type:}}``
    box first, so the answer side compares what was typed (``_showAnswer`` alone skips it).
    """
    reviewer = main_window().reviewer
    reveal = getattr(reviewer, "_getTypedAnswer", None)
    if callable(reveal):
        reveal()
    else:
        reviewer._showAnswer()


def reviewer_answer_card(ease: int) -> None:
    """Grade the current card at ``ease`` (routes through the ease pipeline)."""
    main_window().reviewer._answerCard(ease)


def reviewer_eval(js: str) -> None:
    """Evaluate ``js`` in the reviewer webview (no-op if not currently reviewing).

    For pushing dynamic JS into the card webview *after* it has rendered (e.g. an
    auto-flip countdown that ticks). Static per-card JS should go through the web
    injector instead; use this only for imperative updates between renders.
    """
    reviewer = getattr(main_window(), "reviewer", None)
    web = getattr(reviewer, "web", None) if reviewer is not None else None
    if web is not None:
        web.eval(js)


def reviewer_bottom_eval(js: str) -> None:
    """Evaluate ``js`` in the reviewer's bottom-bar (grading) webview; no-op if not reviewing.

    Mirrors :func:`reviewer_eval` but targets ``mw.reviewer.bottom.web`` — the PERSISTENT
    webview that renders the Again/Hard/Good/Easy grading buttons. Per-card updates only touch
    an inner element of that bar, never ``document.body``, so a ``<div>`` appended to its body
    survives across cards; display_interval uses this to pin its next-interval label there.
    """
    reviewer = getattr(main_window(), "reviewer", None)
    bottom = getattr(reviewer, "bottom", None)
    web = getattr(bottom, "web", None)
    if web is not None:
        web.eval(js)


def is_reviewer_bottom_bar(context: Any) -> bool:
    """Whether a ``pycmd`` came from the live reviewer's bottom bar.

    Anki bridges that webview with ``ReviewerBottomBar(reviewer)`` as its context (the card
    webview's context is the ``Reviewer`` itself), so a message from it is recognised by the
    reviewer it carries: the one on screen, not a previewer or a reviewer from an earlier
    session.
    """
    reviewer = getattr(main_window(), "reviewer", None)
    return reviewer is not None and getattr(context, "reviewer", None) is reviewer


def main_web_eval(js: str) -> None:
    """Evaluate ``js`` in Anki's main webview (the deck list / overview / stats screen).

    Used by features that decorate the non-reviewer screens (e.g. a typed-accuracy
    stats card on the deck overview). No-op if the main webview isn't available.
    """
    web = getattr(main_window(), "web", None)
    if web is not None:
        web.eval(js)


# --- collection writes (call on the main thread / inside on_success) ---
# EXCEPTION: add_media_file is also called from a QueryOp's background thread, by
# smart_notes' generation, so a tool reading a media field sees the reference the note will
# hold rather than a blank. What makes that safe is NOT the backend: it is that
# TaskManager._collection_executor is a ThreadPoolExecutor(max_workers=1), so every QueryOp
# body — and therefore every media write from one — runs on that ONE thread.
# This is not a licence to call add_media_file from a worker pool. smart_notes' concurrent
# generation keeps the invariant explicitly: pool workers only run a field's tool chain, and
# every materialize() (hence every add_media_file) happens on the QueryOp's own driver thread,
# at commit. The rest of the calls below still belong on the main thread.
# ----------------
def add_media_file(filename: str, data: bytes, col: Optional[Any] = None) -> str:
    """Write ``data`` as ``filename`` into the collection media folder; return the real name.

    Marshalled to the Qt main thread when called from a worker, because this is the ONE piece of
    collection access inside smart_notes' generation op — and that op now runs off the
    collection thread so it cannot make the rest of Anki queue behind it. Borrowing the main
    thread for the length of one file write is what keeps that trade honest: Anki's rule is one
    thread on the collection at a time, and this obeys it without holding the collection thread
    for the minutes a batch takes.

    An explicit ``col`` is used as given — the caller has said which collection and, by passing
    one, that it is already on a thread entitled to touch it.
    """
    if col is not None:
        return str(col.media.write_data(filename, data))
    return str(
        call_on_main_and_wait(
            lambda: main_window().col.media.write_data(filename, data)
        )
    )


def media_still_referenced(filenames: list[str], col: Optional[Any] = None) -> set[str]:
    """Which of ``filenames`` any note still points at — the ones that must NOT be trashed.

    A filename is not owned by the note that created it. Duplicate a note in the Browser
    (*Notes → Create Copy*) and both copies carry the same ``[sound:omnia-….mp3]``; regenerate
    the original and the file it stops referencing is one the copy still plays. Trashing on the
    strength of "this field used to point at it" silences the copy — recoverable from Check
    Media, but silent at the time, which is the worst kind of data loss.

    Asked AFTER the write, about EVERY note — including the ones just rewritten. There is
    deliberately no "ignore these notes" argument: a note can reference its own old file from a
    SECOND field, and Anki's ``add_data_to_folder_uniquely`` hashes before it renames, returning
    the SAME filename when the new bytes are identical. So the note just written is frequently
    the very referent that has to be found, and excluding it would trash a live file.

    One query for the whole list rather than one per file: the search scans every note, so asking
    25 times per slice would scan the collection 25 times. Only when the group matches anything —
    rare, since most media has exactly one referent — is it narrowed file by file.
    """
    if not filenames:
        return set()
    col = main_window().col if col is None else col
    query = "(" + " OR ".join(f'"*{_search_escape(n)}*"' for n in filenames) + ")"
    try:
        if not col.find_notes(query):
            return set()
        return {
            name for name in filenames if col.find_notes(f'"*{_search_escape(name)}*"')
        }
    except Exception:
        # A search that will not run must not become a deletion. Treating everything as still
        # referenced skips the cleanup, which costs disk; the other default costs audio.
        from omnia.core.logging import get_logger

        get_logger().exception(
            "omnia: could not check media references; trashing nothing"
        )
        return set(filenames)


def _search_escape(text: str) -> str:
    """Escape ``text`` for use inside a quoted Anki search term.

    Field names reach here (media is named ``omnia-<nid>-<field>.<ext>``) and real ones contain
    spaces, brackets and parentheses — ``Example 1 (audio)``. Only the five characters Anki's
    parser actually gives meaning to are escaped: unescaped, a name holding ``*`` or ``_`` would
    match files it does not name, and one holding ``"`` would end the term early and turn the
    rest of the filename into search syntax. Nothing else is touched, because Anki rejects an
    UNRECOGNISED escape outright — ``\\(`` is a search error, not a literal bracket, so
    escaping "to be safe" is what breaks the query.
    """
    for char in ("\\", '"', "*", "_", ":"):
        text = text.replace(char, "\\" + char)
    return text


def trash_media_files(filenames: list[str], col: Optional[Any] = None) -> None:
    """Move ``filenames`` to Anki's media trash (recoverable), never to oblivion.

    Anki's own trash rather than ``os.remove`` on purpose: it is undoable from Check Media, it
    is what the user already knows, and deleting somebody's audio outright on the strength of a
    filename pattern is not a risk worth taking for disk space.
    """
    if not filenames:
        return
    if col is not None:
        col.media.trash_files(list(filenames))
        return
    call_on_main_and_wait(lambda: main_window().col.media.trash_files(list(filenames)))


def media_dir(col: Optional[Any] = None) -> str:
    """Return the collection's media folder — where ``[sound:x.mp3]`` and ``<img>`` resolve.

    A user tool that CONVERTS a file (pull the audio out of a video, resize a picture) has to
    find the file the note refers to, and a note stores only the bare name. Handing the folder
    over is what makes the reference resolvable without every tool re-deriving it from the
    profile path — which is per-platform and would be guessed wrong on the first machine that
    is not the author's.
    """
    if col is None:
        col = main_window().col
    return str(col.media.dir())


def update_note(note: Any, col: Optional[Any] = None) -> None:
    """Persist edits to ``note`` (must run on the main thread)."""
    if col is None:
        col = main_window().col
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
        col = main_window().col
    return col.update_notes(notes)


# --- collection reads (note types, decks, notes) ---------------------------------------
def note_type_names(col: Optional[Any] = None) -> list[str]:
    """Return every note-type (model) name in the collection."""
    if col is None:
        col = main_window().col
    return [model["name"] for model in col.models.all()]


def note_type_field_names(note_type: str, col: Optional[Any] = None) -> list[str]:
    """Return the field names of ``note_type`` (empty if the note type is unknown)."""
    if col is None:
        col = main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    return [field["name"] for field in model["flds"]]


def note_type_template_names(note_type: str, col: Optional[Any] = None) -> list[str]:
    """Return the card-template names of ``note_type`` (empty if the note type is unknown)."""
    if col is None:
        col = main_window().col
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
        col = main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    from omnia.core.lang.card_template import asks_typing

    return [t["name"] for t in model["tmpls"] if asks_typing(str(t.get("qfmt", "")))]


def note_type_template_sources(
    note_type: str, col: Optional[Any] = None
) -> list[tuple[str, str, str]]:
    """Return ``(template name, front source, back source)`` per template, in order."""
    if col is None:
        col = main_window().col
    model = col.models.by_name(note_type)
    if model is None:
        return []
    return [
        (t["name"], str(t.get("qfmt", "") or ""), str(t.get("afmt", "") or ""))
        for t in model["tmpls"]
    ]


def note_type_is_cloze(note_type: str, col: Optional[Any] = None) -> bool:
    """Whether ``note_type`` is a cloze note type (False when unknown)."""
    if col is None:
        col = main_window().col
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
        col = main_window().col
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
        col = main_window().col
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


def card_note_fields(card: Any) -> dict[str, str]:
    """The fields of ``card``'s note, by name (stored values, markup included)."""
    return {str(name): str(value) for name, value in card.note().items()}


def note_type_id(note_type: str, col: Optional[Any] = None) -> Optional[int]:
    """Return the id of the note type NAMED exactly ``note_type``, or None.

    For searches: ``note:"<name>"`` is a GLOB in Anki's search grammar (``_`` and ``*`` are
    wildcards), so ``note:"Vocab_EN"`` also matches a note type named ``Vocab EN``. ``mid:<id>``
    matches one note type only.
    """
    if col is None:
        col = main_window().col
    model = col.models.by_name(note_type)
    return int(model["id"]) if model is not None else None


def find_card_ids(query: str, col: Optional[Any] = None) -> list[int]:
    """Return the ids of the cards matching a search ``query``."""
    if col is None:
        col = main_window().col
    return [int(cid) for cid in col.find_cards(query)]


def get_card(cid: int, col: Optional[Any] = None) -> Any:
    """Return the card with id ``cid``."""
    if col is None:
        col = main_window().col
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
        col = main_window().col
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
        changes, done = add_field_to_note_types_now(col, note_types, field_name)
        added.extend(done)
        return changes

    def success(_changes: Any) -> None:
        if on_done is not None:
            on_done(list(added))

    CollectionOp(parent=main_window(), op=op).success(success).run_in_background()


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
        col = main_window().col
    return [(int(deck.id), deck.name) for deck in col.decks.all_names_and_ids()]


# --- read-only collection facts (the Assistant's collection context, ADR-057) -----------
def deck_tree_rows(col: Optional[Any] = None) -> list[dict[str, Any]]:
    """Every deck with what is due in it today, flattened from the scheduler's deck tree.

    One row per deck, parents before their children: ``{id, name, new, learning, review,
    cards, filtered}``. ``name`` is the full ``Parent::Child`` name, ``new``/``learning``/
    ``review`` are today's counts as the deck list shows them (limits applied, children
    included), ``cards`` the cards in the deck and its subdecks.
    """
    if col is None:
        col = main_window().col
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
        col = main_window().col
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
        col = main_window().col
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
        col = main_window().col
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
        col = main_window().col
    from omnia.core.lang.card_template import asks_typing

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


def selected_deck_id(col: Optional[Any] = None) -> int:
    """The deck selected in Anki's deck list (the one Study opens)."""
    if col is None:
        col = main_window().col
    return int(col.decks.get_current_id())


def deck_name(deck_id: int, col: Optional[Any] = None) -> str:
    """The full name of deck ``deck_id`` (``""`` when it is gone)."""
    if col is None:
        col = main_window().col
    return str(col.decks.name_if_exists(deck_id) or "")


def query_collection_and_wait(op: Callable[[Any], T], timeout: float = 15.0) -> T:
    """Run a read-only ``op(col)`` on the collection thread from a worker, and wait for it.

    For a worker that is not a collection operation (the Assistant's answer runs on a thread of
    its own) but needs a short read: the read goes through ``QueryOp`` on Anki's ONE collection
    thread, like every other collection operation, and the Qt main thread only starts it — it
    never runs the query. Called on the main thread it runs ``op`` there directly (waiting for
    the main thread from the main thread would deadlock).

    Raises:
        TimeoutError: The read did not finish within ``timeout`` seconds.
        Exception: Whatever ``op`` raised.
    """
    window = main_window()
    if window is None or window.inMainThread():
        return op(window.col if window is not None else None)

    import threading

    box: dict[str, Any] = {}
    done = threading.Event()

    def finish(key: str, value: Any) -> None:
        box[key] = value
        done.set()

    def start() -> None:
        try:
            run_in_background(
                lambda: op(main_window().col),
                on_success=lambda value: finish("value", value),
                on_failure=lambda exc: finish("error", exc),
            )
        except BaseException as exc:  # carried back to the waiting worker
            finish("error", exc)

    window.taskman.run_on_main(start)
    if not done.wait(timeout):
        raise TimeoutError("the collection read did not finish in time")
    if "error" in box:
        raise box["error"]
    return box["value"]  # type: ignore[no-any-return]


def open_browser(search: str) -> None:
    """Open Anki's Browse window on ``search`` (a read-only view of the cards it finds)."""
    from aqt import dialogs

    dialogs.open("Browser", main_window(), search=(search,))


def find_note_ids(query: str, col: Optional[Any] = None) -> list[int]:
    """Return the note ids matching a search ``query`` (e.g. ``'note:"Basic"'``)."""
    if col is None:
        col = main_window().col
    return [int(nid) for nid in col.find_notes(query)]


def find_card_note_ids(query: str, col: Optional[Any] = None) -> list[int]:
    """Return the note ids of the cards matching a search ``query``."""
    if col is None:
        col = main_window().col
    return [int(col.get_card(cid).nid) for cid in col.find_cards(query)]


def get_note(nid: int, col: Optional[Any] = None) -> Any:
    """Return the note with id ``nid``."""
    if col is None:
        col = main_window().col
    return col.get_note(nid)


def get_note_or_none(nid: int, col: Optional[Any] = None) -> Optional[Any]:
    """Return the note with id ``nid``, or None when the collection no longer has it.

    Anki raises ``NotFoundError`` for a note that was deleted; a caller working from a
    snapshot taken earlier (a preview, a queued batch) needs "gone" as a value it can skip,
    not an exception that aborts everything else it was going to write.
    """
    from anki.errors import NotFoundError

    if col is None:
        col = main_window().col
    try:
        return col.get_note(nid)
    except NotFoundError:
        return None


def note_deck_ids(note: Any, col: Optional[Any] = None) -> list[int]:
    """Return the deck ids of a note's cards (for deck-scoped batch generation)."""
    if col is None:
        col = main_window().col
    return [int(c.did) for c in note.cards()]


def escape_search_term(text: str) -> str:
    """Escape a value for interpolation into a quoted Anki search term (``note:"..."``).

    Escapes ``\\`` then ``"`` so a note-type / deck name containing either character can't break
    out of the quotes or corrupt the query (Anki's search grammar escapes a double-quote inside a
    quoted term with a backslash). Order matters: escape the backslash first.
    """
    return text.replace("\\", "\\\\").replace('"', '\\"')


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
        col = main_window().col
    query = f'note:"{escape_search_term(note_type)}"'
    if deck_id is not None:
        deck_name = col.decks.name(deck_id)
        if deck_name:
            safe_deck = escape_search_term(deck_name)
            query = f'{query} (deck:"{safe_deck}" or deck:"{safe_deck}::*")'
    note_ids = col.find_notes(query)
    return col.get_note(random.choice(list(note_ids))) if note_ids else None


def pick_file(
    *,
    title: str = Text("Select a file", "Chọn một tệp"),
    file_filter: str = Text("All files (*)", "Mọi tệp (*)"),
    parent: Optional[Any] = None,
    start_dir: str = "",
) -> str:
    """Open a native file picker and return the chosen path ("" if cancelled).

    Main-thread only (called from a pycmd handler).

    Args:
        title: The dialog title.
        file_filter: Qt filter string.
        parent: Parent widget.
        start_dir: Where the picker opens. Defaulting this to the collection's media folder is
            what makes "test my tool against a file already in my collection" one click instead
            of a hunt through a per-platform profile path the user has never had to know.
    """
    from aqt.qt import QFileDialog

    path, _ = QFileDialog.getOpenFileName(
        parent or main_window(), tr(title), start_dir, tr(file_filter)
    )
    return str(path or "")


def open_external_url(url: str) -> None:
    """Open ``url`` in the user's default browser (for 'manage credit/quota' links)."""
    from aqt.utils import openLink

    openLink(url)


def open_local_path(path: Any) -> None:
    """Open a local file or folder with the OS's default handler.

    A folder opens in the file manager. A file opens with its default handler, which LAUNCHES
    it when it is an installer (``ShellExecute`` on a Windows ``.exe``, Installer.app on a macOS
    ``.pkg``) or an app bundle — the Sync pane's Tailscale row relies on exactly that.

    Qt's ``QDesktopServices`` handles the platform difference (Finder, Explorer, the desktop's
    default handler), so no caller has to branch on ``sys.platform`` — which is exactly the
    kind of branch that ships working on the machine it was written on and broken elsewhere.
    Anki already depends on Qt, so this adds nothing to vendor.
    """
    from aqt.qt import QDesktopServices, QUrl

    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def play_audio(data: bytes, ext: str) -> str:
    """Play raw audio ``data`` through Anki's av player (writes a temp clip first).

    Used by the prompt/custom dialogs to preview a generated TTS clip without saving a rule.
    Each preview gets a UNIQUE filename (so two quick previews never race on one path), and
    prior previews are cleared first so unique-named clips don't accumulate. Returns the temp
    clip path so the caller can replay it via :func:`replay_audio_file`.
    """
    import contextlib
    import tempfile
    import uuid
    from pathlib import Path

    from aqt.sound import av_player

    tmp_dir = Path(tempfile.gettempdir())
    # Best-effort sweep of earlier previews; a clip still playing on Windows can't be unlinked —
    # ignore that (it will be cleared on the next preview).
    for stale in tmp_dir.glob("omnia-preview*"):
        with contextlib.suppress(OSError):
            stale.unlink()
    tmp = tmp_dir / f"omnia-preview-{uuid.uuid4().hex}.{ext or 'mp3'}"
    tmp.write_bytes(data)
    av_player.play_file(str(tmp))
    return str(tmp)


def replay_audio_file(path: str) -> None:
    """Replay a previously-written audio clip (the playground "Play again" button)."""
    from aqt.sound import av_player

    av_player.play_file(path)


def redraw_reviewer_current_card() -> None:
    """Re-render the reviewer's current card (best-effort; no-op if not reviewing).

    Used by review-time generation to refresh a card whose fields were just filled in the
    background. The private ``_redraw_current_card`` exists across the 25.09 line; falls back
    to re-showing the question.
    """
    reviewer = getattr(main_window(), "reviewer", None)
    if reviewer is None:
        return
    for attr in ("_redraw_current_card", "_showQuestion"):
        method = getattr(reviewer, attr, None)
        if callable(method):
            method()
            return


def redraw_reviewer_if_showing(note_id: int) -> bool:
    """Redraw the reviewer when its current card belongs to ``note_id``; return whether it did.

    For a background job that has just written a note directly. Such a write raises no
    operation-changed event, so the reviewer keeps drawing the card from its CACHED note, and a
    later edit from that screen would start from the stale fields. ``_redraw_current_card``
    reloads the card (``Card.load`` drops the cached note) before drawing it again. A card of
    another note is left alone: redrawing it would flicker the screen and discard whatever the
    user was typing.
    """
    current = current_card()
    if current is None or int(getattr(current, "nid", 0)) != int(note_id):
        return False
    redraw_reviewer_current_card()
    return True


# --- progress dialog (cancellable counted batch) ---------------------------------------
def progress_start(label: str, maximum: int) -> None:
    """Open Anki's progress dialog with a cancel button (call on the main thread)."""
    main_window().progress.start(label=tr(label), min=0, max=maximum, immediate=True)


def progress_update(label: str, value: int, maximum: int) -> None:
    """Update the progress dialog's label/value (call on the main thread)."""
    main_window().progress.update(label=tr(label), value=value, max=maximum)


def progress_finish() -> None:
    """Close the progress dialog (call on the main thread)."""
    main_window().progress.finish()


def progress_was_cancelled() -> bool:
    """Return whether the user clicked Cancel in the progress dialog."""
    return bool(main_window().progress.want_cancel())


def progress_label(label: str) -> None:
    """Retitle the CURRENTLY-OPEN progress dialog — safe to call from a background thread.

    A long background op already runs under ``run_in_background(..., label=…)``'s spinner, which
    is indeterminate: its label is the only channel the op has to report what it is doing (e.g.
    how far a voice-model download has got). Marshalled onto the Qt main thread because touching
    Qt from a worker thread is a native crash, not a catchable exception.

    The guard lives INSIDE the closure, not around this call: the closure runs later, on the
    main thread, where Anki's ``_on_closures_pending`` has no try/except of its own. A user who
    quits mid-download clears ``aqt.mw``, and an unguarded ``None.progress`` there would raise a
    traceback dialog for a background op they never asked about. A cosmetic label is not worth
    that, so a vanished main window simply drops the update.
    """

    # Resolved now, in the caller's thread: the language is whatever Omnia speaks as it reports.
    text = tr(label)

    def _apply() -> None:
        window = main_window()
        if window is None:
            return
        window.progress.update(label=text)

    run_on_main(_apply)


#: How long a worker waits for the Qt main thread before giving up on a collection call.
#:
#: Generous on purpose. The hop only fails when the main thread is wedged for longer than this,
#: and the cost of being impatient is a dropped media file — where the cost of waiting is a
#: background job that is slow for a moment. Not unbounded, because a worker blocked forever on
#: a main thread that will never answer (a modal the user left open, a profile being closed)
#: would keep the whole batch alive with nothing to show for it.
_MAIN_THREAD_WAIT_SECONDS = 30.0


def call_on_main_and_wait(work: Callable[[], T]) -> T:
    """Run ``work`` on the Qt main thread from a worker, and return what it produced.

    For the one kind of caller that has no alternative: an op running OFF the collection thread
    (``run_in_background(..., uses_collection=False)``) that nevertheless has to touch the
    collection for a moment. Anki's rule is that the collection belongs to one thread at a time;
    this borrows the main thread for the length of one call rather than holding the collection
    thread for the length of a whole job.

    Called ON the main thread it simply runs the work — posting to the queue and then waiting
    for it would deadlock, since the thread that must run the closure is the one waiting.

    Raises:
        TimeoutError: The main thread did not get to it within
            :data:`_MAIN_THREAD_WAIT_SECONDS`.
    """
    window = main_window()
    if window is None or window.inMainThread():
        return work()

    import threading

    box: dict[str, Any] = {}
    done = threading.Event()

    def runner() -> None:
        try:
            box["value"] = work()
        except BaseException as exc:  # carried back to the calling thread
            box["error"] = exc
        finally:
            done.set()

    window.taskman.run_on_main(runner)
    if not done.wait(_MAIN_THREAD_WAIT_SECONDS):
        raise TimeoutError("Anki's main thread did not answer in time")
    if "error" in box:
        raise box["error"]
    return box["value"]  # type: ignore[no-any-return]


def reviewing() -> bool:
    """Whether Anki is currently showing a card in the reviewer.

    Asked before writing to notes from a background job. Any note write at all makes the
    reviewer redraw the card on screen — ``Reviewer.op_executed`` keys on ``changes.note_text``
    with no check of WHICH note changed, and ``_redraw_current_card`` re-runs ``_showQuestion``,
    which rebuilds the webview including the type-in box. So a batch writing while someone is
    reviewing flickers their card and throws away whatever answer they were typing.
    """
    window = main_window()
    return bool(window is not None and getattr(window, "state", "") == "review")


def single_shot(milliseconds: int, callback: Callable[[], None]) -> None:
    """Run ``callback`` on the Qt main thread once, after ``milliseconds``.

    Anki's own timer rather than a thread: it is cancelled with the profile, so a pending
    callback cannot fire into a collection that has closed underneath it.
    """
    window = main_window()
    if window is None:
        return
    window.progress.single_shot(milliseconds, callback)


def run_on_main(callback: Callable[[], None]) -> None:
    """Schedule ``callback`` to run on the Qt main thread (from a background thread)."""
    main_window().taskman.run_on_main(callback)


# --- hook subscription (so features stay free of direct gui_hooks access) --------------
# EVERY hook callback — filter and notify alike — is wrapped in ONE logging guard so a single
# feature's bug logs to omnia.log instead of crashing Anki. On an exception the guard re-returns
# its first positional arg: for a FILTER hook that is the value threaded through the chain, so the
# chain stays intact (grading / pycmd routing keep working); NOTIFY hooks ignore the return, so
# they are unaffected. One guard for all hooks means no return-critical hook is left unprotected.
# Each (hook_name, callback) maps to the LIST of wrappers registered for it: a re-subscribe after a
# failed teardown does not orphan the earlier wrapper — unsubscribe removes every wrapper for the
# callback, so no ghost wrapper is left firing.
_GUARDED: dict[tuple[str, Any], list[Callable[..., Any]]] = {}


def _guard(hook_name: str, callback: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # A hook bug must not break Anki — log it and pass the threaded value through.
        try:
            return callback(*args, **kwargs)
        except Exception:
            from omnia.core.logging import get_logger

            get_logger().exception("hook %s callback failed", hook_name)
            # Re-return the pass-through arg so a filter chain keeps its threaded value; a notify
            # hook ignores the return, so returning the first arg (or None) is harmless there.
            return args[0] if args else None

    return wrapper


def _register_guarded(hook: Any, hook_name: str, callback: Callable[..., Any]) -> None:
    """Append a guarded wrapper for ``callback`` to ``hook`` and track it for clean removal."""
    wrapper = _guard(hook_name, callback)
    _GUARDED.setdefault((hook_name, callback), []).append(wrapper)
    hook.append(wrapper)


def _unregister_guarded(
    hook: Any, hook_name: str, callback: Callable[..., Any]
) -> None:
    """Remove EVERY guarded wrapper registered for ``callback`` from ``hook`` (safe if gone)."""
    import contextlib

    for wrapper in _GUARDED.pop((hook_name, callback), []):
        with contextlib.suppress(ValueError):
            hook.remove(wrapper)


def subscribe_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Append ``callback`` to ``aqt.gui_hooks.<hook_name>`` behind the shared logging guard."""
    _register_guarded(getattr(gui_hooks(), hook_name), hook_name, callback)


def unsubscribe_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Remove ``callback`` from ``aqt.gui_hooks.<hook_name>`` (safe if already gone)."""
    _unregister_guarded(getattr(gui_hooks(), hook_name), hook_name, callback)


def anki_hooks() -> Any:
    """Return the ``anki.hooks`` module (backend hooks, distinct from ``aqt.gui_hooks``)."""
    from anki import hooks

    return hooks


def subscribe_anki_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Append ``callback`` to ``anki.hooks.<hook_name>`` behind the shared logging guard.

    Backend (``anki.hooks``) hooks fire from the collection during note adds/edits, off the
    ``aqt.gui_hooks`` surface (e.g. ``note_will_be_added``). They share the same guard + removal
    bookkeeping as the GUI hooks — an exception in a feature callback must never break a note add.
    """
    _register_guarded(getattr(anki_hooks(), hook_name), hook_name, callback)


def unsubscribe_anki_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Remove ``callback`` from ``anki.hooks.<hook_name>`` (safe if already gone)."""
    _unregister_guarded(getattr(anki_hooks(), hook_name), hook_name, callback)


# --- Tools-menu action + shortcut (used by auto_flip's Ctrl+J toggle) ------------------
#: Omnia's live Tools-menu actions and the label each was made with (a ``Text`` pair), so a
#: language switch reaches them: the menu relabels them every time it opens.
_tools_labels: dict[Any, str] = {}
#: The Tools menu whose ``aboutToShow`` already relabels them (connected once per menu).
_relabelling_menu: Any = None


def relabel_tools_menu_actions() -> None:
    """Show every Omnia Tools-menu action in the current language."""
    for action, label in list(_tools_labels.items()):
        try:
            action.setText(tr(label))
        except (
            RuntimeError
        ):  # its C++ object is gone (a plugin left without removing it)
            _tools_labels.pop(action, None)


def _relabel_when_shown(menu: Any) -> None:
    global _relabelling_menu
    signal = getattr(menu, "aboutToShow", None)
    if menu is _relabelling_menu or signal is None:
        return
    signal.connect(relabel_tools_menu_actions)
    _relabelling_menu = menu


def add_tools_menu_action(
    label: str,
    callback: Callable[[bool], None],
    *,
    checkable: bool = False,
    checked: bool = False,
    shortcut: Optional[str] = None,
) -> Any:
    """Add a ``QAction`` to Anki's Tools menu and return it (for later removal).

    Args:
        label: The menu item text; a ``Text`` pair follows the interface language (the menu
            relabels its actions as it opens).
        callback: Invoked on trigger with the action's checked state (always ``False`` for
            a non-checkable action).
        checkable: Whether the action is a toggle.
        checked: Initial checked state when ``checkable``.
        shortcut: Optional key sequence (e.g. ``"Ctrl+J"``).

    Returns:
        The created ``QAction`` (pass it to :func:`remove_tools_menu_action` to tear down).
    """
    from aqt.qt import QAction, QKeySequence

    mw = main_window()
    action = QAction(tr(label), mw)
    if checkable:
        action.setCheckable(True)
        action.setChecked(checked)
    if shortcut:
        action.setShortcut(QKeySequence(shortcut))
    action.triggered.connect(lambda *_a: callback(action.isChecked()))
    mw.form.menuTools.addAction(action)
    _tools_labels[action] = label
    _relabel_when_shown(mw.form.menuTools)
    return action


def shortcut_already_taken(shortcut: str) -> list[str]:
    """Return the labels of the main window's actions already bound to ``shortcut``.

    Qt does not resolve a collision, it refuses one: two actions carrying the same key
    sequence in overlapping contexts make the shortcut *ambiguous*, and Qt then fires
    NEITHER. To the user that is not a conflict, it is a dead key — no menu entry reacts, no
    message appears, and nothing in either add-on has said anything. Silence is the worst
    failure a keyboard shortcut can have, so a caller that binds one can ask first and say
    something instead.

    Only ``QAction`` shortcuts are visible here. An add-on that registers its keys through
    ``state_shortcuts_will_change`` — the reviewer's own list of plain key/callable pairs —
    is invisible to this, and its clash is still a dead key with no explanation. The add-on
    that motivated this check happens to do both, which is why it is caught.

    Args:
        shortcut: The key sequence to look for, in Qt's own spelling.

    Returns:
        The other actions' texts, empty when the sequence is free. Never raises: a diagnostic
        that breaks the feature it is diagnosing is worse than no diagnostic.
    """
    try:
        from aqt.qt import QAction, QKeySequence

        wanted = QKeySequence(shortcut)
        if wanted.isEmpty():
            return []
        clashes = []
        for action in main_window().findChildren(QAction):
            if action.shortcut() != wanted:
                continue
            text = str(action.text() or "").replace("&", "").strip()
            clashes.append(text or "an unnamed action")
        return clashes
    except Exception:
        from omnia.core.logging import get_logger

        get_logger().debug("could not check whether %r is already bound", shortcut)
        return []


def remove_tools_menu_action(action: Any) -> None:
    """Remove an action created by :func:`add_tools_menu_action`, and dispose of it.

    ``QWidget.removeAction`` detaches an action from the MENU; it does not reparent or destroy
    it. Every action here was created with ``mw`` as its parent, so without the disposal below
    each one outlives its plugin as a child of the main window — a plugin toggled or
    reconfigured ten times leaves seventy of them behind. They hold no active shortcut, so
    nothing misbehaves, but anything that ASKS the window what it contains sees them: the
    clash check in :func:`shortcut_already_taken` reported a plugin's own retired actions as
    the thing holding its keys, and told the user to uninstall the add-on it is part of.
    """
    if action is None:
        return
    _tools_labels.pop(action, None)
    main_window().form.menuTools.removeAction(action)
    action.setParent(None)
    action.deleteLater()


# --- Reviewer.onEnterKey wrap (used by auto_flip's two-stage Enter cancel) --------------
# (Reviewer class, original onEnterKey) so we can restore exactly what we replaced and never
# double-wrap if two callers (or a reload) install over each other.
_ENTER_KEY_ORIG: Optional[tuple[Any, Callable[..., Any]]] = None


def wrap_reviewer_enter_key(
    handler: Callable[[Any, Callable[[Any], None]], None],
) -> None:
    """Wrap ``Reviewer.onEnterKey`` so ``handler`` decides whether to act.

    ``handler`` is called as ``handler(reviewer, original)`` where ``original`` is a
    zero-extra-arg callable that performs Anki's real Enter action for that reviewer. This
    lets a feature intercept Enter (e.g. a first press cancels a pending timer, a second
    press calls ``original``) without the feature importing ``aqt`` or knowing the wrap
    mechanics. Idempotent: re-wrapping restores the original first so only one wrap is live.

    Args:
        handler: Receives ``(reviewer, original_enter_action)`` on each Enter press.
    """
    global _ENTER_KEY_ORIG
    from aqt.reviewer import Reviewer

    if _ENTER_KEY_ORIG is not None:
        restore_reviewer_enter_key()
    orig = Reviewer.onEnterKey
    _ENTER_KEY_ORIG = (Reviewer, orig)

    def onEnterKey(reviewer: Any) -> None:  # noqa: N802 (mirrors Anki's method name)
        handler(reviewer, lambda: orig(reviewer))

    Reviewer.onEnterKey = onEnterKey  # type: ignore[method-assign]


def restore_reviewer_enter_key() -> None:
    """Restore the original ``Reviewer.onEnterKey`` (safe if never wrapped)."""
    global _ENTER_KEY_ORIG
    if _ENTER_KEY_ORIG is None:
        return
    reviewer_cls, orig = _ENTER_KEY_ORIG
    reviewer_cls.onEnterKey = orig  # type: ignore[method-assign]
    _ENTER_KEY_ORIG = None

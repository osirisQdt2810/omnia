"""The reviewer on screen: its side, card, webviews, audio, redraws, and the Enter-key and
``play_tags`` wraps."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.system import anki_compat


# --- reviewer controls (used by auto_flip) ---------------------------------------------
def reviewer_side() -> Optional[str]:
    """Return the reviewer's side ('question' | 'answer'), or None if not reviewing."""
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    return getattr(reviewer, "state", None) if reviewer is not None else None


def current_card() -> Any:
    """Return the card currently shown in the reviewer, or None."""
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    return getattr(reviewer, "card", None) if reviewer is not None else None


def audio_still_playing() -> bool:
    """Return True if Anki's ``av_player`` still has queued/playing audio.

    Used to arm auto-flip only once the audio queue drains: the
    ``av_player_did_end_playing`` hook fires per clip, so a card with several sounds reports
    a non-empty queue until the last one ends.
    """
    from aqt.sound import av_player

    return bool(getattr(av_player, "_enqueued", ()))


def replace_audio_queue(tags: list) -> None:
    """Replace the clips ``av_player`` will play after the current one (the current keeps playing)."""
    from aqt.sound import av_player

    av_player._enqueued = list(tags)


def drop_audio(tag: Any, playing: bool = False) -> None:
    """Take ``tag`` out of what ``av_player`` plays: out of its queue, and stopped when it is
    the clip ``playing`` now, so the next one starts (its ``av_player_did_end_playing`` fires
    as for any clip that ends)."""
    from aqt.sound import av_player

    queued = getattr(av_player, "_enqueued", None)
    if isinstance(queued, list):
        queued[:] = [each for each in queued if each is not tag]
    current = getattr(av_player, "current_player", None)
    if playing and current is not None:
        current.stop()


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


def reviewer_show_answer() -> None:
    """Flip the current card to its answer side."""
    anki_compat.main_window().reviewer._showAnswer()


def reviewer_reveal_answer() -> None:
    """Turn the current card over as Anki's own Show Answer does.

    Through ``_getTypedAnswer`` when the reviewer has it: that reads the card's ``{{type:}}``
    box first, so the answer side compares what was typed (``_showAnswer`` alone skips it).
    """
    reviewer = anki_compat.main_window().reviewer
    reveal = getattr(reviewer, "_getTypedAnswer", None)
    if callable(reveal):
        reveal()
    else:
        reviewer._showAnswer()


def reviewer_answer_card(ease: int) -> None:
    """Grade the current card at ``ease`` (routes through the ease pipeline)."""
    anki_compat.main_window().reviewer._answerCard(ease)


#: What Enter / Space grade on the answer side when the reviewer cannot say (Good).
_GOOD = 3


#: The answer's scheduling state per ease, on the v3 scheduler's states.
_STATE_BY_EASE = {1: "again", 2: "hard", 3: "good", 4: "easy"}


def stage_answer_custom_data(reviewer: Any, ease: int, key: str, value: str) -> bool:
    """Write ``key = value`` into the custom data the answer at ``ease`` saves, now.

    Called while the reviewer answers (``reviewer_will_answer_card``), before Anki builds the
    answer: the v3 scheduler saves the chosen state's ``custom_data`` with the answer itself, so
    the value is written in the same step as the review and undone with it. The state's own
    custom data (a deck's custom scheduling may have set it) is kept, else the card's; every
    other key stays.

    Returns:
        False, changing nothing, when the reviewer has no v3 states, or the custom data would
        reach :data:`~.cards.CUSTOM_DATA_MAX_BYTES` (the backend would refuse the answer).
    """
    import json

    states = getattr(getattr(reviewer, "_v3", None), "states", None)
    name = _STATE_BY_EASE.get(int(ease))
    state = getattr(states, name, None) if states is not None and name else None
    if state is None:
        return False
    raw = state.custom_data or getattr(states.current, "custom_data", "") or ""
    try:
        data = json.loads(raw) if raw else {}
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    data[key] = value
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    if len(text.encode("utf-8")) >= anki_compat.CUSTOM_DATA_MAX_BYTES:
        return False
    state.custom_data = text
    return True


def reviewer_default_ease() -> int:
    """The ease Enter / Space grade the answer side with: the reviewer's default (Good)."""
    reviewer = anki_compat.main_window().reviewer
    default = getattr(reviewer, "_defaultEase", None)
    return int(default()) if callable(default) else _GOOD


def reviewer_eval(js: str) -> None:
    """Evaluate ``js`` in the reviewer webview (no-op if not currently reviewing).

    For pushing dynamic JS into the card webview *after* it has rendered (e.g. an
    auto-flip countdown that ticks). Static per-card JS should go through the web
    injector instead; use this only for imperative updates between renders.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    web = getattr(reviewer, "web", None) if reviewer is not None else None
    if web is not None:
        web.eval(js)


def set_forced_dark(on: bool) -> bool:
    """Switch Chromium's forced dark mode of the reviewer's webview; whether that changed it.

    Anki turns it on when the theme changes to dark while it runs. False too where this Qt has none.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    web = getattr(reviewer, "web", None)
    try:
        from aqt.qt import QWebEngineSettings

        forced = QWebEngineSettings.WebAttribute.ForceDarkMode
        settings = web.page().settings()
        if settings.testAttribute(forced) == on:
            return False
        settings.setAttribute(forced, on)
    except (AttributeError, ImportError, RuntimeError):
        return False  # no reviewer yet, one already closed, or an older Qt
    return True


def focus_reviewer_card() -> None:
    """Give the card webview the keyboard, as a click in it does (nothing outside the reviewer).

    For a panel opened in it from the bottom bar, which is a webview of its own: the keys
    pressed next must reach the panel.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    focus = getattr(getattr(reviewer, "web", None), "setFocus", None)
    if callable(focus):
        focus()


def pause_auto_advance() -> bool:
    """Stop Anki's own Auto Advance on the card on screen; return whether it was running.

    :func:`resume_auto_advance` starts it again, the side on screen timed anew. False on an Anki
    without one.
    """
    reviewer: Any = getattr(anki_compat.main_window(), "reviewer", None)
    if not getattr(reviewer, "auto_advance_enabled", False):
        return False
    reviewer.auto_advance_enabled = False
    clear = getattr(reviewer, "_clear_auto_advance_timers", None)
    if callable(clear):  # else its timer finds the switch off, and does nothing
        clear()
    return True


def resume_auto_advance() -> None:
    """Start Anki's Auto Advance again after :func:`pause_auto_advance`."""
    reviewer: Any = getattr(anki_compat.main_window(), "reviewer", None)
    if getattr(reviewer, "card", None) is None:
        return
    reviewer.auto_advance_enabled = True
    start = getattr(reviewer, "auto_advance_if_enabled", None)
    if callable(start):
        start()


def card_web_eval(context: Any, js: str) -> None:
    """Evaluate ``js`` in the page a card's ``pycmd`` came from; in the reviewer's once that
    page is gone.

    ``context`` is what Anki's message hook hands over: the ``Reviewer`` (its page is ``web``),
    a Browser previewer (``_web``, None once closed) or the card layout (``preview_web``, the
    same).
    """
    for name in ("web", "_web", "preview_web"):
        web = getattr(context, name, None)
        if web is None:
            continue
        # A page Qt has already deleted raises RuntimeError: it is gone.
        with contextlib.suppress(RuntimeError):
            web.eval(js)
            return
    anki_compat.reviewer_eval(js)


def reviewer_bottom_eval(js: str) -> None:
    """Evaluate ``js`` in the reviewer's bottom-bar (grading) webview; no-op if not reviewing.

    Mirrors :func:`reviewer_eval` but targets ``mw.reviewer.bottom.web`` — the PERSISTENT
    webview that renders the Again/Hard/Good/Easy grading buttons. Per-card updates only touch
    an inner element of that bar, never ``document.body``, so a ``<div>`` appended to its body
    survives across cards; display_interval uses this to pin its next-interval label there.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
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
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    return reviewer is not None and getattr(context, "reviewer", None) is reviewer


def main_web_eval(js: str) -> None:
    """Evaluate ``js`` in Anki's main webview (the deck list / overview / stats screen).

    Used by features that decorate the non-reviewer screens (e.g. an Answer Grading
    stats card on the deck overview). No-op if the main webview isn't available.
    """
    web = getattr(anki_compat.main_window(), "web", None)
    if web is not None:
        web.eval(js)


def play_audio(data: bytes, ext: str) -> str:
    """Play raw audio ``data`` through Anki's av player (writes a temp clip first).

    Used by the prompt/custom dialogs to preview a generated TTS clip without saving a rule.
    Each preview gets a UNIQUE filename (so two quick previews never race on one path), and
    prior previews are cleared first so unique-named clips don't accumulate. Returns the temp
    clip path so the caller can replay it via :func:`replay_audio_file`.
    """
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


def play_audio_files(paths: list[str]) -> None:
    """Play the audio files at absolute ``paths`` one after another through Anki's player,
    in place of what it was playing (its ``av_player_did_end_playing`` fires after each).
    """
    play_audio_tags([sound_tag(path) for path in paths])


def play_audio_tags(tags: list[Any]) -> None:
    """Play what :func:`sound_tag` made, one after another, in place of what was playing."""
    from aqt.sound import av_player

    av_player.play_tags(tags)


def sound_tag(path: str) -> Any:
    """What Anki's player queues for the audio file at absolute ``path`` (a
    ``SoundOrVideoTag``), e.g. to put in front of the sounds a side is about to play."""
    from anki.sound import SoundOrVideoTag

    return SoundOrVideoTag(filename=path)


def redraw_reviewer_current_card() -> None:
    """Re-render the reviewer's current card (best-effort; no-op if not reviewing).

    Used by review-time generation to refresh a card whose fields were just filled in the
    background. The private ``_redraw_current_card`` exists across the 25.09 line; falls back
    to re-showing the question.
    """
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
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
    current = anki_compat.current_card()
    if current is None or int(getattr(current, "nid", 0)) != int(note_id):
        return False
    anki_compat.redraw_reviewer_current_card()
    return True


def reviewing() -> bool:
    """Whether Anki is currently showing a card in the reviewer.

    Asked before writing to notes from a background job. Any note write at all makes the
    reviewer redraw the card on screen — ``Reviewer.op_executed`` keys on ``changes.note_text``
    with no check of WHICH note changed, and ``_redraw_current_card`` re-runs ``_showQuestion``,
    which rebuilds the webview including the type-in box. So a batch writing while someone is
    reviewing flickers their card and throws away whatever answer they were typing.
    """
    window = anki_compat.main_window()
    return bool(window is not None and getattr(window, "state", "") == "review")


# --- a text box Omnia draws in the card: Anki's typing keys and its comparison -------------
#: A key held with one of these is a command, never a typed character (Qt's portable text).
_COMMAND_MODIFIERS = ("ctrl+", "alt+", "meta+")
#: The reviewer's keys switched off while a box in the card has the keyboard, to switch back.
_HELD_TYPING_KEYS: list[Any] = []
#: Who holds them: they come back once nobody does.
_TYPING_KEY_OWNERS: set[str] = set()


def types_a_character(sequence: str) -> bool:
    """Whether the key ``sequence`` (Qt's portable text, ``"Shift+A"``, ``"Space"``) types
    into a focused text box: any key held with no Ctrl, Alt or Meta (Space, Enter, a digit, a
    letter, Shift and a letter)."""
    text = str(sequence).casefold()
    return bool(text) and not any(mod in text for mod in _COMMAND_MODIFIERS)


def hold_reviewer_typing_keys(held: bool, owner: str = "") -> None:
    """While ``held``, switch off the reviewer's own keys that type a character, so a text box
    in the card gets them; ``False`` switches back on exactly those it switched off, once every
    ``owner`` that held them has let go (two features may each draw a box).

    Anki binds its reviewer keys (Space and Enter answer, the digits grade, letters edit,
    replay, bury…) as window shortcuts, and a shortcut fires before the focused web page sees
    the key. A switched-off ``QShortcut`` is not matched at all, so the key reaches the box;
    keys with Ctrl, Alt or Meta (Omnia's own shortcuts among them) stay on. A key list Anki
    rebuilds meanwhile (another state) is new and on; a shortcut it deleted is skipped.
    Idempotent both ways.
    """
    if not held:
        _TYPING_KEY_OWNERS.discard(owner)
        if _TYPING_KEY_OWNERS:
            return
        for shortcut in _HELD_TYPING_KEYS:
            with contextlib.suppress(RuntimeError):  # deleted with an earlier key list
                shortcut.setEnabled(True)
        _HELD_TYPING_KEYS.clear()
        if _LETTERS_OFF:
            turn_off_letter_shortcuts(True)  # a letter let go of just now
        return
    _TYPING_KEY_OWNERS.add(owner)
    window = anki_compat.main_window()
    for shortcut in list(getattr(window, "stateShortcuts", None) or ()):
        with contextlib.suppress(RuntimeError):
            if shortcut.isEnabled() and types_a_character(shortcut.key().toString()):
                shortcut.setEnabled(False)
                _HELD_TYPING_KEYS.append(shortcut)


#: The window's letter shortcuts switched off for a whole review, to switch back.
_LETTERS_OFF: list[Any] = []


def writes_a_sign(sequence: str) -> bool:
    """Whether the key ``sequence`` (Qt's portable text) is a letter or a punctuation mark, with
    Shift or without: not a digit, Space, Enter or a named key."""
    key = str(sequence)
    key = key[len("Shift+") :] if key.startswith("Shift+") else key
    return len(key) == 1 and not key.isdigit()


#: The letters Anki's main window answers to in every state (``aqt.main.AnkiQt.setupKeys``).
_WINDOW_LETTERS = frozenset({"d", "s", "a", "b", "t", "shift+t", "y"})


def turn_off_letter_shortcuts(off: bool) -> None:
    """While ``off``, no letter or punctuation key alone that Anki itself uses is a shortcut of its
    main window; False switches back on exactly those it switched off. A letter only another
    add-on gave the window stays on (ADR-172).

    Anki opens Add with "a", the browser with "b", syncs with "y" and buries with "-" from
    anywhere in its window, so a word typed before its box shows does all of it. The keys that
    grade the card stay on, also where the learner made them letters. A key another holder
    (:func:`hold_reviewer_typing_keys`) switched off is that one's to give back: it asks here
    again then. Idempotent both ways; a shortcut Anki deleted meanwhile is skipped.
    """
    if not off:
        for shortcut in _LETTERS_OFF:
            with contextlib.suppress(RuntimeError):
                shortcut.setEnabled(True)
        _LETTERS_OFF.clear()
        return
    window = anki_compat.main_window()
    grades = {key.casefold() for key in _grading_keys(window)}
    ankis = _ankis_letters(window)
    for shortcut in _window_shortcuts(window):
        with contextlib.suppress(RuntimeError):
            key = shortcut.key().toString()
            if (
                shortcut.isEnabled()
                and writes_a_sign(key)
                and key.casefold() not in grades
                and (ankis is None or key.casefold() in ankis)
            ):
                shortcut.setEnabled(False)
                _LETTERS_OFF.append(shortcut)


def _window_shortcuts(window: Any) -> list[Any]:
    """The shortcuts of Anki's main window itself: the ones of the state it is in, and its own."""
    children = getattr(window, "children", None)
    own = [each for each in (children() if callable(children) else ()) if _is_key(each)]
    listed = list(getattr(window, "stateShortcuts", None) or ())
    return own + [each for each in listed if each not in own]


def _ankis_letters(window: Any) -> Optional[frozenset[str]]:
    """The keys Anki itself has, its window's and its reviewer's, in lower case: the reviewer's own
    list, before add-ons add to it. None when this Anki does not say (then no key is let off).
    """
    listed = getattr(getattr(window, "reviewer", None), "_shortcutKeys", None)
    if not callable(listed):
        return None
    try:
        keys = [entry[0] for entry in listed()]
    except Exception:  # an add-on's wrapper, or another Anki's way to list them
        return None
    return _WINDOW_LETTERS | {key.casefold() for key in keys if isinstance(key, str)}


def _is_key(child: Any) -> bool:
    """Whether a child of the window is a ``QShortcut`` (a ``QAction`` has no ``key``)."""
    return all(callable(getattr(child, name, None)) for name in ("key", "setEnabled"))


def _grading_keys(window: Any) -> list[str]:
    """The keys that grade a card, as the learner has them in Anki's preferences."""
    profile = getattr(window, "pm", None)
    read = getattr(profile, "get_answer_key", None)
    if not callable(read):
        return []
    return [str(key) for ease in (1, 2, 3, 4) if (key := read(ease))]


def compare_typed_answer(expected: str, typed: str) -> str:
    """Anki's own comparison of ``typed`` with ``expected``, as the back of a typing card
    shows it: HTML whose characters are marked ``typeGood``, ``typeBad`` and ``typeMissed``
    (Anki's reviewer stylesheet colours them). ``""`` without a collection."""
    collection = getattr(anki_compat.main_window(), "col", None)
    if collection is None:
        return ""
    return str(collection.compare_answer(expected, typed))


# --- Reviewer.onEnterKey wrap (Auto Flip's two-stage Enter, the step-through's next part) -----
#: The features that decide what Enter does, by owner, in the order they were added; while any
#: is set, ``Reviewer.onEnterKey`` is wrapped once (the class and its original are kept here, so
#: the wrap is undone exactly and never doubled).
EnterKeyHandler = Callable[[Any, Callable[[], None]], None]
_ENTER_KEY_HANDLERS: dict[str, EnterKeyHandler] = {}
_ENTER_KEY_ORIG: Optional[tuple[Any, Callable[..., Any]]] = None


def wrap_reviewer_enter_key(handler: EnterKeyHandler, owner: str = "") -> None:
    """Let ``handler`` decide what ``Reviewer.onEnterKey`` does, for ``owner``.

    ``handler`` is called as ``handler(reviewer, original)``: ``original`` is a no-argument
    callable that does what Enter would do without it. A feature intercepts Enter (a first
    press cancels a pending timer, a press reveals the next part) without importing ``aqt`` or
    knowing the wrap. Several owners chain, the first added asked first: its ``original`` asks
    the next one, and the last one's is Anki's own Enter. Adding again for the same owner
    replaces its handler in place.

    Args:
        handler: Receives ``(reviewer, original_enter_action)`` on each Enter press.
        owner: Who adds it (its feature id); ``""`` for a single unnamed owner.
    """
    global _ENTER_KEY_ORIG
    _ENTER_KEY_HANDLERS[owner] = handler
    if _ENTER_KEY_ORIG is not None:
        return
    from aqt.reviewer import Reviewer

    orig = Reviewer.onEnterKey
    _ENTER_KEY_ORIG = (Reviewer, orig)

    def onEnterKey(reviewer: Any) -> None:  # noqa: N802 (mirrors Anki's method name)
        handlers = list(_ENTER_KEY_HANDLERS.values())

        def ask(index: int) -> None:
            if index >= len(handlers):
                orig(reviewer)
                return
            handlers[index](reviewer, lambda: ask(index + 1))

        ask(0)

    Reviewer.onEnterKey = onEnterKey  # type: ignore[method-assign]


def restore_reviewer_enter_key(owner: str = "") -> None:
    """Take ``owner``'s handler off; Anki's own Enter comes back once none is left.

    Safe when ``owner`` never added one.
    """
    global _ENTER_KEY_ORIG
    _ENTER_KEY_HANDLERS.pop(owner, None)
    if _ENTER_KEY_HANDLERS or _ENTER_KEY_ORIG is None:
        return
    reviewer_cls, orig = _ENTER_KEY_ORIG
    reviewer_cls.onEnterKey = orig  # type: ignore[method-assign]
    _ENTER_KEY_ORIG = None


# --- the player's play_tags wrap (the audio held while a Bluetooth headset switches back) --
#: What reshapes the clips Anki's player is asked to play, by owner, in the order added; while
#: any is set, the player's ``play_tags`` is wrapped once, on the player itself, so every caller
#: goes through it: the reviewer's sides, ``play_file``, a feature's own clips. The player, its
#: own ``play_tags`` (when it had one of its own) and the wrap are kept here, so the wrap is
#: undone exactly and never doubled.
AudioPlayTransform = Callable[[list[Any]], list[Any]]
_AUDIO_PLAY_TRANSFORMS: dict[str, AudioPlayTransform] = {}
_AUDIO_PLAY_ORIG: Optional[tuple[Any, Optional[Callable[..., Any]], Any]] = None


def wrap_audio_play(transform: AudioPlayTransform, owner: str = "") -> None:
    """Let ``transform`` reshape every list of clips Anki's player plays, for ``owner``.

    ``transform(tags)`` returns the list to play instead (a new list: the caller's, often a
    card's own cached tags, is never changed). Several owners chain, the first added first.
    Adding again for the same owner replaces its transform in place.
    """
    global _AUDIO_PLAY_ORIG
    _AUDIO_PLAY_TRANSFORMS[owner] = transform
    if _AUDIO_PLAY_ORIG is not None:
        return
    from aqt.sound import av_player

    own = vars(av_player).get("play_tags")
    orig = av_player.play_tags

    def play_tags(tags: list[Any]) -> None:
        played = tags
        for owner, each in list(_AUDIO_PLAY_TRANSFORMS.items()):
            # A transform's bug must not silence Anki: it costs its own change, logged.
            try:
                played = each(played)
            except Exception:
                from omnia.core.components.logs import get_logger

                get_logger().exception("audio play transform %r failed", owner)
        orig(played)

    _AUDIO_PLAY_ORIG = (av_player, own, play_tags)
    av_player.play_tags = play_tags


def restore_audio_play(owner: str = "") -> None:
    """Take ``owner``'s transform off; Anki's own ``play_tags`` comes back once none is left.

    Safe when ``owner`` never added one. A wrap another add-on has put over this one since is
    left in place (this one then passes the clips through unchanged).
    """
    global _AUDIO_PLAY_ORIG
    _AUDIO_PLAY_TRANSFORMS.pop(owner, None)
    if _AUDIO_PLAY_TRANSFORMS or _AUDIO_PLAY_ORIG is None:
        return
    player, own, wrapped = _AUDIO_PLAY_ORIG
    _AUDIO_PLAY_ORIG = None
    if vars(player).get("play_tags") is not wrapped:
        return
    if own is None:
        del player.play_tags
    else:
        player.play_tags = own

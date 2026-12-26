"""The collection's media folder: add, find references to, and trash media files."""

from __future__ import annotations

import html
import re
from typing import Any, Optional
from urllib.parse import unquote

from omnia.core.system import anki_compat

#: More names than this are looked for by reading the notes once, not by searching.
_SEARCH_AT_MOST = 50
#: What Anki never leaves in a media file's name, and the field separator.
_NOT_IN_A_FILENAME = re.compile(r'[\[\]<>:"/?*^\\|\x1f]')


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

    Raises:
        CollectionClosedError: No collection is open (Anki is closing): nothing is written.
    """
    if col is not None:
        return str(col.media.write_data(filename, data))

    def write() -> str:
        open_col = getattr(anki_compat.main_window(), "col", None)
        if open_col is None:
            raise anki_compat.CollectionClosedError("the collection is closed")
        return str(open_col.media.write_data(filename, data))

    return str(anki_compat.call_on_main_and_wait(write))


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

    A long list (a refresh of a whole note type replaces thousands) is looked for in ONE pass
    over every note's text instead: a search has a cost per name.
    """
    if not filenames:
        return set()
    col = anki_compat.main_window().col if col is None else col
    if len(filenames) > _SEARCH_AT_MOST:
        return _named_in_notes(set(filenames), col)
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
        from omnia.core.components.logs import get_logger

        get_logger().exception(
            "omnia: could not check media references; trashing nothing"
        )
        return set(filenames)


def _named_in_notes(names: set[str], col: Any) -> set[str]:
    """Which of ``names`` stand anywhere in the notes, read in one pass (every one, on error)."""
    try:
        found: set[str] = set()
        for (fields,) in col.db.execute("select flds from notes"):
            for part in _NOT_IN_A_FILENAME.split(fields):
                # An apostrophe may quote an attribute or belong to the name.
                for name in {part, *part.split("'")}:
                    if name in names:
                        found.add(name)
                    elif "&" in name or "%" in name:
                        plain = {html.unescape(name), unquote(html.unescape(name))}
                        found |= plain & names
        return found
    except Exception:
        from omnia.core.components.logs import get_logger

        get_logger().exception("omnia: could not read the notes; trashing nothing")
        return set(names)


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
    anki_compat.call_on_main_and_wait(
        lambda: anki_compat.main_window().col.media.trash_files(list(filenames))
    )


def media_dir(col: Optional[Any] = None) -> str:
    """Return the collection's media folder — where ``[sound:x.mp3]`` and ``<img>`` resolve.

    A user tool that CONVERTS a file (pull the audio out of a video, resize a picture) has to
    find the file the note refers to, and a note stores only the bare name. Handing the folder
    over is what makes the reference resolvable without every tool re-deriving it from the
    profile path — which is per-platform and would be guessed wrong on the first machine that
    is not the author's.
    """
    if col is None:
        col = anki_compat.main_window().col
    return str(col.media.dir())

"""A setting's title says what it sets, in three words or more (TODO 43).

"Grace" or "Slow score" alone makes the learner open the ⓘ to find out what the row is; "Grace
period before speed counts" and "Score for a slow answer" do not. This walks every persisted
model's form, as the deck-settings check does, the entries of per-note-type maps included, and
fails on a title shown in the interface (a pair with its Vietnamese) of fewer than three words,
unless :data:`CLEAR_AS_IS` names it with the reason. Not checked: group headings ("Grading",
"Spoken score"), the handles and chips of a grade-band track (drawn as "Again below 0.4", "Good
80–99%", under the track's own title, which is checked), and a setting only an older build
reads (:data:`~omnia.core.language.i18n.LEGACY_FIELD_NOTE`).
"""

from __future__ import annotations

from collections.abc import Iterator

from omnia.core.components.config.fields import ConfigField
from omnia.core.language.i18n import LEGACY_FIELD_NOTE, Text
from tests.architecture.test_group_titles import _forms

#: The fewest words a title has.
_MIN_WORDS = 3
#: ``{"Model.key": why}``: short titles that are clear as they are.
CLEAR_AS_IS: dict[str, str] = {
    "VoiceAnswerSettings.microphone": "one device, named as the system names it",
    "VoiceAnswerSettings.bluetooth_headset": (
        "the device it acts on, under Microphone; its three tabs say what it does"
    ),
    "VoiceAnswerSettings.answer_panel": (
        "the panel drawn on the back, named as the learner asked; its three tabs (Full, "
        "Compact, Off) say how much of it shows"
    ),
    "VoiceAnswerSettings.done2_hide_items": "the same tick, on round 2's items",
    "VoiceAnswerSettings.done_hide_items": (
        "a tick on the row of the items it hides, read with its seconds: Hide 3 s to recall "
        "them"
    ),
    "VoiceAnswerSettings.own_sound_model": (
        "stands in for the feature's Sound model row on a note type's page, so it keeps "
        "that row's name"
    ),
    "VoiceAnswerSettings.own_speech_model": (
        "stands in for the feature's Speech model row on a note type's page, so it keeps "
        "that row's name"
    ),
}


def _band_members(fields: tuple[ConfigField, ...]) -> set[str]:
    """The keys drawn as a grade-band track's handles and chips, not as rows."""
    members: set[str] = set()
    for field in fields:
        if field.bands is not None:
            members |= set(field.bands.cutoffs)
            members |= {band.key for band in field.bands.bands if band.key}
    return members


def _titles() -> Iterator[tuple[str, str]]:
    """Every title a form shows: ``(where, title)``."""
    for name, fields in _forms():
        model = name.split(".")[0]
        members = _band_members(tuple(fields))
        for field in fields:
            where = f"{model}.{field.key}"
            if field.bands is not None:
                yield f"{where} (track)", str(field.bands.title)
            if field.key in members or field.help == LEGACY_FIELD_NOTE:
                continue
            if isinstance(field.label, Text) and field.label.vi:
                yield where, str(field.label)


def _short(titles: Iterator[tuple[str, str]]) -> dict[str, str]:
    return {
        where: title
        for where, title in titles
        if len(title.split()) < _MIN_WORDS and where not in CLEAR_AS_IS
    }


class TestEveryTitleSaysWhatItSets:
    def test_the_walk_finds_the_forms_titles(self):
        assert len(dict(_titles())) > 150

    def test_no_title_is_under_three_words_unless_clear_as_is(self):
        assert _short(_titles()) == {}, (
            'name what the row sets ("Score for a slow answer", not "Slow score"), or '
            "add it to CLEAR_AS_IS with the reason"
        )

    def test_every_clear_as_is_entry_is_still_a_short_title(self):
        titles = dict(_titles())
        stale = {
            where
            for where in CLEAR_AS_IS
            if where not in titles or len(titles[where].split()) >= _MIN_WORDS
        }
        assert stale == set()

    def test_the_check_bites(self):
        assert _short(
            iter([("M.grace", "Grace"), ("M.ok", "Score for a slow answer")])
        ) == {"M.grace": "Grace"}

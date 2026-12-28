"""When the marks are written, and how carefully (:class:`ItemMarkKeeper`)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.cards.item_marks.keeper import (
    SETTLE_MS,
    START_DELAY_MS,
    ItemMarkKeeper,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

_SECTION = {
    "note_type_overrides": {
        "7": {"name": "Vocab", "values": {"done_items": [{"field": "Syn"}]}}
    }
}
_BACK = "<p>{{Syn}}</p>"
_MARKED = '<p data-omnia-field="Syn">{{Syn}}</p>'


class _Anki:
    """One note type, and what was asked of Anki, in order."""

    def __init__(self) -> None:
        self.back = _BACK
        self.timers: list[tuple[int, Any]] = []
        self.done: list[str] = []
        self.redo = False
        self.backed_up = True
        self.told: Any = None

    def pass_time(self) -> None:
        waiting, self.timers = self.timers, []
        for _ms, callback in waiting:
            callback()


@pytest.fixture
def anki(monkeypatch) -> _Anki:
    rig = _Anki()

    def backup(_reason: str) -> bool:
        rig.done.append("backup")
        return rig.backed_up

    def run(op, *, on_failure, initiator) -> None:
        rig.told = op("col")

    def join(col, label, write) -> Any:
        rig.done.append("join")
        return write()

    def save(col, name, backs) -> str:
        rig.done.append(f"save {name}")
        [rig.back] = backs.values()
        return "note type saved"

    for name, fake in {
        "single_shot": lambda ms, callback: rig.timers.append((ms, callback)),
        "can_redo": lambda col=None: rig.redo,
        "note_type_id_names": lambda col=None: [(7, "Vocab"), (8, "Basic")],
        "note_type_template_sources": lambda name, col=None: [("Card 1", "", rig.back)],
        "backup_collection": backup,
        "run_collection_op": run,
        "join_last_step": join,
        "set_template_backs": save,
        "main_window": lambda: SimpleNamespace(reviewer=object()),
    }.items():
        monkeypatch.setattr(anki_compat, name, fake)
    return rig


@pytest.fixture
def keeper(anki) -> ItemMarkKeeper:
    return ItemMarkKeeper(NoteTypeSettings(VoiceAnswerSettings, _SECTION))


def _operation(keeper: ItemMarkKeeper, notetype: bool) -> None:
    hook = dict(keeper.hooks())["operation_did_execute"]
    hook(SimpleNamespace(notetype=notetype), None)


def test_it_marks_once_the_window_has_settled_after_a_backup(anki, keeper):
    keeper.start()
    assert [ms for ms, _ in anki.timers] == [START_DELAY_MS] and anki.done == []

    anki.pass_time()

    assert anki.done == ["backup", "join", "save Vocab"]
    assert anki.back == _MARKED
    assert (
        anki.told == "note type saved"
    )  # what Anki hears when the step to join is gone


def test_marked_already_it_only_reads(anki, keeper):
    anki.back = _MARKED
    keeper.start()
    anki.pass_time()

    assert anki.done == []


def test_a_template_that_lost_its_marks_gets_them_back(anki, keeper):
    _operation(keeper, notetype=True)  # a sample update wrote its own template
    assert [ms for ms, _ in anki.timers] == [SETTLE_MS]
    anki.pass_time()

    assert anki.back == _MARKED


def test_an_operation_that_changed_no_note_type_is_not_looked_at(anki, keeper):
    _operation(keeper, notetype=False)

    assert anki.timers == []


def test_a_sync_is_looked_at(anki, keeper):
    dict(keeper.hooks())["sync_did_finish"]()
    anki.pass_time()

    assert anki.back == _MARKED


def test_several_changes_at_once_are_one_look(anki, keeper):
    for _ in range(3):
        _operation(keeper, notetype=True)
    anki.pass_time()

    assert anki.done.count("backup") == 1


@pytest.mark.parametrize("why", ["redo", "no backup", "closed"])
def test_nothing_is_written(anki, keeper, why):
    anki.redo = why == "redo"
    anki.backed_up = why != "no backup"
    keeper.start()
    if why == "closed":
        keeper.close()
    anki.pass_time()

    assert anki.back == _BACK and "join" not in anki.done

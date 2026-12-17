"""Carrying out the merge on a collection: one undo step, nothing deleted."""

from __future__ import annotations

from typing import Any

import pytest

from omnia.plugins.samples.sample.interview_speaking.merge import (
    MERGED_TAG,
    InterviewMerge,
    InterviewMergeError,
)

_PROMPT = "Tell me about a project you are proud of."


class _Note(dict):
    def __init__(self, nid: int, fields: dict[str, str], tags: list[str]) -> None:
        super().__init__(fields)
        self.id = nid
        self.tags = tags


class _Models:
    def __init__(self, fields: list[str], notes: dict[int, _Note]) -> None:
        self._model = {"id": 5, "flds": [{"name": f} for f in fields]}
        self._notes = notes

    def by_name(self, name: str) -> Any:
        return self._model if name == "Interview Speaking" else None

    def nids(self, mid: int) -> list[int]:
        return list(self._notes)


class _Collection:
    def __init__(self, fields: list[str]) -> None:
        self.log: list[str] = []
        self.notes = {
            1: _Note(1, {"Prompt": _PROMPT, "Answer": "A.", "AskCard": "x"}, []),
            2: _Note(2, {"Prompt": _PROMPT, "Options": "a || b", "OrderCard": "x"}, []),
        }
        self.models = _Models(fields, self.notes)
        self.sched = self
        self.tags = self

    def get_note(self, nid: int) -> _Note:
        return self.notes[nid]

    def add_custom_undo_entry(self, name: str) -> int:
        self.log.append(f"undo_entry:{name}")
        return 3

    def update_notes(self, notes: list[_Note]) -> None:
        self.log.append(f"update:{[n.id for n in notes]}")

    def card_ids_of_note(self, nid: int) -> list[int]:
        return [nid * 10]

    def suspend_cards(self, ids: list[int]) -> None:
        self.log.append(f"suspend:{ids}")

    def bulk_add(self, nids: list[int], tags: str) -> None:
        self.log.append(f"tag:{nids}:{tags}")

    def merge_undo_entries(self, step: int) -> None:
        self.log.append(f"merge_undo:{step}")


_FIELDS = ["Prompt", "Answer", "Options", "AskCard", "OrderCard", "Parts"]


def test_the_dry_run_writes_nothing():
    col = _Collection(_FIELDS)

    report = InterviewMerge(col).dry_run()

    assert report.splitlines()[0] == "Ask 1 (-) <- Order 2; cards: Ask + Order"
    assert col.log == []


def test_apply_is_one_undo_step_that_suspends_and_tags_the_old_notes():
    col = _Collection(_FIELDS)

    InterviewMerge(col).apply()

    assert col.log == [
        "undo_entry:Merge Interview Speaking notes",
        "update:[1]",
        "suspend:[20]",
        f"tag:[2]:{MERGED_TAG}",
        "merge_undo:3",
    ]
    assert (col.notes[1]["Parts"], col.notes[1]["AskCard"]) == ("a || b", "")
    assert col.notes[2]["OrderCard"] == "x"  # the old note keeps every field


def test_nothing_to_merge_writes_nothing():
    col = _Collection(_FIELDS)
    del col.notes[2]

    InterviewMerge(col).apply()

    assert col.log == []


def test_a_note_type_without_parts_is_refused():
    with pytest.raises(InterviewMergeError, match="update the sample first"):
        InterviewMerge(_Collection(_FIELDS[:-1])).plan()


def test_a_missing_note_type_is_refused():
    with pytest.raises(InterviewMergeError, match="no note type"):
        InterviewMerge(_Collection(_FIELDS), "Other").plan()

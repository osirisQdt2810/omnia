"""Tests for what a model is told for one chunk (:class:`ReviewPrompt`)."""

from __future__ import annotations

import datetime

from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch
from review_gate.sources.models.prompt import ReviewContext, ReviewPrompt

from tests.scripts.ci.review_gate.fakes import HEAD_TEXT, PATCH, PATH

TODAY = datetime.date(2026, 12, 14)


def messages(files=None, room=10_000):
    (chunk,) = ChunkPlanner(10_000).plan([FilePatch(PATH, "modified", PATCH)])
    prompt = ReviewPrompt(ReviewContext("Add helpers"), TODAY)
    return prompt.messages(chunk, (), files, room)


class TestThePreamble:
    def test_it_states_the_date_and_the_released_pythons(self):
        system = messages()[0]["content"]
        assert system.startswith("Facts: today is 2026-12-14.")
        assert "Python 3.10 to 3.13; every one of these\nversions is released" in system
        assert "Never claim that a Python version or a library is unreleased" in system
        # A real compatibility problem is still a finding.
        assert (
            "missing from Python 3.10 (the oldest supported version) IS a real"
            in system
        )
        assert "unless you checked the files you are given" in system

    def test_every_finding_must_quote_the_code(self):
        system = messages()[0]["content"]
        assert '"quote": "<the exact code criticised>"' in system


class TestTheCurrentFile:
    def test_the_file_around_the_hunks_goes_with_the_diff(self):
        user = messages({PATH: HEAD_TEXT})[1]["content"]
        assert f"### Current file: {PATH}" in user
        assert "    1   import sqlite3" in user

    def test_it_never_exceeds_its_room(self):
        user = messages({PATH: HEAD_TEXT}, room=10)[1]["content"]
        assert "### Current file" not in user

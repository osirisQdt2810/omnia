"""Add Tapes started, stopped, and asked."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.dictation_notebook.add_tapes import AddTapesFeature
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.config import (
    AddTapesNoteType,
    AddTapesSettings,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.notes import (
    FIELDS,
    TapeNotes,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
    AddTapesService,
)
from omnia.plugins.samples.sample.scope import FeatureScope
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (
    Tool,
    old_tape,
    sounds_in,
)


class _Hub:
    def stt(self, **_choice):
        raise ProviderError("choose a speech model")

    def llm(self, **choice):
        return SimpleNamespace(generate_text=lambda *_a, **_k: "{}", **choice)


@pytest.fixture
def ctx():
    return SimpleNamespace(providers=_Hub())


def _scope(**settings):
    entries = {n: AddTapesNoteType(enabled=True) for n in ("Other", "Tapes")}
    return FeatureScope(AddTapesSettings(**settings), entries)


class TestLifecycle:
    def test_on_it_is_found_and_off_it_is_gone(self, ctx):
        feature = AddTapesFeature()
        feature.attach(ctx, _scope())
        assert AddTapesService.running() is not None
        feature.detach(ctx)
        assert AddTapesService.running() is None
        feature.detach(ctx)  # harmless

    def test_the_panes_button_closes_the_settings_and_opens_the_window(
        self, ctx, monkeypatch
    ):
        done = []
        pane = SimpleNamespace(close=lambda: done.append("closed"))
        monkeypatch.setattr(anki_compat, "single_shot", lambda _ms, run: run())
        monkeypatch.setattr(AddTapesService, "open", lambda _s: done.append("opened"))

        assert not AddTapesFeature.press(pane)
        AddTapesFeature().attach(ctx, _scope())
        assert AddTapesFeature.press(pane) and done == ["closed", "opened"]
        AddTapesFeature().detach(ctx)


class TestWhatTheWindowAsks:
    def test_the_note_type_that_holds_a_tape(self, ctx, monkeypatch):
        fields = {"Other": ["Front"], "Tapes": [*FIELDS, "Notes"]}
        monkeypatch.setattr(anki_compat, "note_type_field_names", fields.get)
        assert AddTapesService(ctx, _scope()).note_type == "Tapes"

    def test_a_missing_model_is_nobody(self, ctx):
        models = AddTapesService(ctx, _scope(compare=False, text_model="m")).models()
        assert models.stt is None and models.llm.model == "m" and not models.compare

    def test_what_is_made_already_is_counted_and_not_made_again(self, ctx, monkeypatch):
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _n: FIELDS)
        monkeypatch.setattr(TapeNotes, "old", lambda *_a: [old_tape(1), old_tape(2)])
        monkeypatch.setattr(TapeNotes, "made", lambda *_a: {old_tape(1).slug})

        new, made = AddTapesService(ctx, _scope()).found("Set 9")
        assert ([t.note_id for t in new], made) == ([2], 1)


class TestMake:
    @pytest.fixture
    def make(self, ctx, monkeypatch, tmp_path):
        media = sounds_in(tmp_path / "media", 1)
        monkeypatch.setattr(anki_compat, "media_dir", lambda: str(media))
        monkeypatch.setattr(anki_compat, "run_on_main", lambda run: run())

        def in_background(work, *, on_success, on_failure, uses_collection):
            assert not uses_collection
            try:
                made = work()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(made)

        monkeypatch.setattr(anki_compat, "run_in_background", in_background)

        def make(tool):
            done, failed = [], []
            AddTapesService(ctx, _scope(), lambda _stop: tool).make(
                [old_tape()],
                on_progress=lambda *_a: None,
                on_done=done.append,
                on_failed=failed.append,
            )
            return done, failed

        return make

    def test_the_draft_comes_back_with_its_sounds(self, make):
        (draft,), failed = make(Tool())
        assert failed == [] and draft.sound_of(draft.ready[0]).is_file()
        draft.discard()

    def test_a_failure_leaves_no_folder_behind(self, make):
        folders = []

        class _Broken(Tool):
            def sounds(self, requests, on_done=lambda _n: None):
                folders.append(requests[0].wav.parent)
                raise ProviderError("broken")

        done, (exc,) = make(_Broken())
        assert done == [] and str(exc) == "broken" and not folders[0].exists()

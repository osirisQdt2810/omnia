"""The answer overlay's glue: what the web injector draws, the typed check, the lifecycle."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings
from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    REMOVE_JS,
)
from omnia.plugins.samples.sample_library.domain.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.reviewing.word_mastery.mastery_fakes import NOW, FakeCollection

_ENTRY = {
    "enabled": True,
    "relation_templates": ["Synonym"],
    "truth_templates": ["Typed"],
    "answer_field": "Phrasal",
    "cue_field": "Meaning",
}
# Every note's answer, by note id: the pool the distractors come from.
_ANSWERS = {1: "give up", 2: "give in", 3: "give out", 4: "give away", 5: "take up"}
_RENDER = "window.omniaOverlay && window.omniaOverlay.render("


class _Config:
    def __init__(self) -> None:
        self.section: dict = {}

    def is_enabled(self, _plugin_id: str) -> bool:
        return True

    def raw_section(self, _plugin_id: str) -> dict:
        return dict(self.section)

    def update_section(self, _plugin_id: str, values: dict) -> None:
        self.section.update(values)


def _ctx(entry: dict) -> types.SimpleNamespace:
    web = WebInjector()
    return types.SimpleNamespace(
        settings=WordMasterySettings.parse_obj({"note_types": {"Vocab": entry}}),
        log=__import__("logging").getLogger("test"),
        ease=EasePipeline(),
        web=web,
        voice=VoiceInput(web),
        config=_Config(),
    )


@pytest.fixture
def col(monkeypatch) -> FakeCollection:
    collection = FakeCollection()
    window = types.SimpleNamespace(
        col=collection,
        reviewer=types.SimpleNamespace(
            card=None,
            web=None,
            state="question",
            _getTypedAnswer=lambda: collection.revealed.append(True),
        ),
    )
    collection.window = window
    collection.reads = []  # (note type, fields) per pool read
    collection.front = "{{Meaning}}"
    collection.back = "{{FrontSide}}<hr id=answer>{{Phrasal}}"
    collection.revealed = []  # the reviewer was asked to turn its card over
    monkeypatch.setattr("time.time", lambda: NOW)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(
        anki_compat, "note_type_typed_template_names", lambda _name: ["Typed"]
    )
    monkeypatch.setattr(
        anki_compat,
        "card_note_fields",
        lambda card: {"Phrasal": _ANSWERS[card.nid], "Meaning": "<b>từ bỏ</b>"},
    )

    def field_values(note_type, fields, **_kw):
        collection.reads.append((note_type, list(fields)))
        return [(nid, {"Phrasal": text}) for nid, text in _ANSWERS.items()]

    monkeypatch.setattr(anki_compat, "note_type_field_values", field_values)
    monkeypatch.setattr(
        anki_compat,
        "card_template_sources",
        lambda _card: (collection.front, collection.back),
    )
    monkeypatch.setattr(anki_compat, "run_collection_op", lambda *a, **k: None)
    monkeypatch.setattr(anki_compat, "single_shot", lambda *_a: None)
    return collection


def _enable(entry: dict = _ENTRY) -> WordMasteryPlugin:
    plugin = WordMasteryPlugin()
    plugin.on_enable(_ctx(entry))
    return plugin


@pytest.fixture
def plugin(gui_hooks, col):
    instance = _enable()
    yield instance
    if instance._ctx is not None:
        instance.on_disable(instance._ctx)


def _question_js(plugin, card) -> str:
    return plugin._ctx.web._dynamic_js("question", card)


def _drawn(js: str) -> dict:
    assert js.startswith(_RENDER), js
    return json.loads(js[len(_RENDER) : -2])


def _new_card(col, cid=1, nid=1, template="Typed"):
    return col.add(cid, nid, template, ctype=0)


def _known_card(col, cid=1, nid=1, template="Typed", days=1):
    """A review card with S = 30 days, ``days`` after its review: R decides the format."""
    return col.add(
        cid, nid, template, ctype=2, ivl=30, stability=30.0, days_since_review=days
    )


class TestRegistration:
    def test_no_answer_field_registers_nothing(self, gui_hooks, col):
        plugin = _enable({"enabled": True, "truth_templates": ["Typed"]})
        assert "word_mastery" not in plugin._ctx.web._assets
        assert "word_mastery" not in plugin._ctx.web._dynamic
        handled, _ = plugin._ctx.web._router.dispatch(
            'omnia:{"plugin": "word_mastery", "op": "check", "data": {}}', None
        )
        assert not handled

    def test_switched_off_registers_nothing(self, gui_hooks, col):
        plugin = _enable({**_ENTRY, "overlay": False})
        assert "word_mastery" not in plugin._ctx.web._assets

    def test_the_stylesheet_and_library_are_injected_on_both_sides(self, plugin):
        for side in ("question", "answer"):
            js = plugin._ctx.web.collect_js(side)
            assert "omnia-style-word_mastery" in js
            assert "window.omniaOverlay = {" in js


class TestQuestionSide:
    def test_a_new_card_gets_a_choice_from_the_other_notes(self, plugin, col):
        payload = _drawn(_question_js(plugin, _new_card(col)))
        assert payload["kind"] == "choice" and payload["card_id"] == 1
        assert payload["options"][payload["correct"]] == "give up"
        assert sorted(payload["options"]) == [
            "give away",
            "give in",
            "give out",
            "give up",
        ]

    def test_a_choice_drawn_declares_its_options_to_the_voice(self, plugin, col):
        card = _new_card(col)
        payload = _drawn(_question_js(plugin, card))

        expected = plugin._ctx.voice.expected(card.id)
        assert (expected.kind, list(expected.options)) == ("choice", payload["options"])

    def test_a_box_drawn_declares_words(self, plugin, col):
        card = _known_card(col, days=1)
        _question_js(plugin, card)

        assert plugin._ctx.voice.expected(card.id).kind == "text"

    def test_a_card_due_for_cued_shows_the_cue_field_as_plain_text(self, plugin, col):
        # S = 30 days, 60 days later: R about 0.83, between cued (0.75) and produce (0.90).
        payload = _drawn(_question_js(plugin, _known_card(col, days=60)))
        assert payload == {**payload, "kind": "cued", "cue": "từ bỏ"}

    def test_a_card_due_for_produce_gets_a_box(self, plugin, col):
        payload = _drawn(_question_js(plugin, _known_card(col, days=1)))
        assert payload["kind"] == "produce"

    def test_no_second_box_on_a_card_with_its_own(self, plugin, col):
        col.front = "{{Meaning}} {{type:Phrasal}}"
        assert _question_js(plugin, _known_card(col, days=1)) == CLEAR_JS

    def test_relation_cards_get_no_panel(self, plugin, col):
        assert _question_js(plugin, _new_card(col, template="Synonym")) == CLEAR_JS

    def test_a_card_type_switched_off_gets_no_panel(self, gui_hooks, col):
        plugin = _enable({**_ENTRY, "overlay_templates": {"Typed": False}})
        assert _question_js(plugin, _new_card(col)) == CLEAR_JS

    def test_the_answer_side_clears_the_panel(self, plugin, col):
        assert plugin._ctx.web._dynamic_js("answer", _new_card(col)) == CLEAR_JS

    def test_a_failure_clears_the_panel_and_is_logged(
        self, plugin, col, monkeypatch, caplog
    ):
        def broken(_card):
            raise RuntimeError("boom")

        monkeypatch.setattr(anki_compat, "card_note_fields", broken)
        assert _question_js(plugin, _new_card(col)) == CLEAR_JS
        assert "answer overlay" in caplog.text

    def test_the_pool_is_warmed_in_the_background_on_enable(
        self, gui_hooks, col, monkeypatch
    ):
        background: list = []
        monkeypatch.setattr(
            anki_compat,
            "run_in_background",
            lambda op, **kw: background.append((op, kw["on_success"])),
        )
        plugin = _enable()
        assert col.reads == []  # nothing read on the main thread
        [(op, done)] = background
        done(op())  # the collection thread reads; the main thread stores
        assert col.reads == [("Vocab", ["Phrasal"])]

        payload = _drawn(_question_js(plugin, _new_card(col, cid=2, nid=2)))
        assert col.reads == [("Vocab", ["Phrasal"])]  # the choice used the warmed pool
        assert payload["options"][payload["correct"]] == "give in"
        assert sorted(payload["options"]).count("give in") == 1

    def test_a_pool_not_warmed_yet_is_built_on_the_spot(
        self, gui_hooks, col, monkeypatch
    ):
        monkeypatch.setattr(anki_compat, "run_in_background", lambda *a, **k: None)
        plugin = _enable()
        assert _drawn(_question_js(plugin, _new_card(col)))["kind"] == "choice"
        assert col.reads == [("Vocab", ["Phrasal"])]

    def test_each_session_reads_the_answers_again(self, plugin, col, gui_hooks):
        reads = len(col.reads)
        gui_hooks.reviewer_will_end.fire()
        assert len(col.reads) == reads + 1  # re-warmed for the next session


class TestTypedCheck:
    def _check(self, plugin, col, typed, sender="reviewer", card_id=1, show=True):
        card = _known_card(col, days=1)
        if show:
            _question_js(plugin, card)
        col.window.reviewer.card = card
        message = "omnia:" + json.dumps(
            {
                "plugin": "word_mastery",
                "op": "check",
                "data": {"typed": typed, "card_id": card_id, "elapsed_ms": 4000},
            }
        )
        context = col.window.reviewer if sender == "reviewer" else sender
        handled, result = plugin._ctx.web._router.dispatch(message, context)
        assert handled
        return card, result

    def test_a_right_answer_is_staged_as_good(self, plugin, col):
        card, result = self._check(plugin, col, " Give UP! ")
        assert result == {"ok": True, "ease": 3, "correct": True, "answer": "give up"}
        assert plugin._ctx.ease.compute_ease(card, 1) == 3

    def test_a_wrong_answer_is_staged_as_again(self, plugin, col):
        card, result = self._check(plugin, col, "give in")
        assert result["ok"] and result["correct"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 1

    def test_refused_from_the_previewer(self, plugin, col):
        card, result = self._check(plugin, col, "give up", sender=object())
        assert result["ok"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_refused_for_another_card(self, plugin, col):
        _card, result = self._check(plugin, col, "give up", card_id=999)
        assert result == {"ok": False, "error": "score is for another card"}

    def test_an_empty_attempt_is_i_dont_know(self, plugin, col):
        card, result = self._check(plugin, col, "")
        assert result == {"ok": True, "ease": 1, "correct": False, "answer": "give up"}
        assert plugin._ctx.ease.compute_ease(card, 3) == 1

    def test_refused_when_no_typed_question_was_drawn(self, plugin, col):
        _card, result = self._check(plugin, col, "give up", show=False)
        assert result["ok"] is False

    def test_a_drawn_quiz_is_described_as_awaiting_its_answer(self, plugin, col):
        card = _new_card(col)
        _question_js(plugin, card)
        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "waiting for a quiz answer"

    def test_a_cued_panel_is_not_a_quiz(self, plugin, col):
        card = _known_card(col, days=60)
        _question_js(plugin, card)
        assert plugin._ctx.ease.describe_all(card) == []


class TestChoiceScore:
    def test_the_choice_click_reports_through_the_score_seam(self, plugin, col):
        card = _new_card(col)
        _question_js(plugin, card)
        col.window.reviewer.card = card
        handled, result = plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:1:1:2500:1", col.window.reviewer
        )
        assert handled and result == {"ok": True, "ease": 3}


class _Runtime:
    """Auto Flip's published runtime, as word_mastery sees it: by name, never by import."""

    def __init__(self) -> None:
        self.held: list[int] = []

    def grades(self, _card) -> bool:
        return True

    def hold_question(self, card_id: int) -> None:
        self.held.append(card_id)


@pytest.fixture
def auto_flip():
    runtime = _Runtime()
    services.provide("auto_flip.runtime", runtime)
    yield runtime
    services.revoke("auto_flip.runtime")


class TestAutoFlipHold:
    def test_a_choice_holds_the_question_timer(self, plugin, col, auto_flip):
        _question_js(plugin, _new_card(col, cid=5))
        assert auto_flip.held == [5]

    def test_a_typing_box_holds_it_too(self, plugin, col, auto_flip):
        _question_js(plugin, _known_card(col, cid=6, days=1))
        assert auto_flip.held == [6]

    def test_a_cued_panel_lets_the_timer_run(self, plugin, col, auto_flip):
        _question_js(plugin, _known_card(col, days=60))
        assert auto_flip.held == []

    def test_no_panel_no_hold(self, plugin, col, auto_flip):
        _question_js(plugin, _new_card(col, template="Synonym"))
        assert auto_flip.held == []

    def test_without_auto_flip_nothing_breaks(self, plugin, col):
        assert _drawn(_question_js(plugin, _new_card(col)))["kind"] == "choice"


class _PausedRuntime(_Runtime):
    """Auto Flip enabled but paused (Ctrl+J), or off for this deck: it grades nothing."""

    def grades(self, _card) -> bool:
        return False


class _SemiAutoRuntime(_Runtime):
    """Semi-auto: the answer side is graded by timer, the learner flips the question."""

    def flips_question(self, _card) -> bool:
        return False


class _AutoRuntime(_Runtime):
    """Auto mode: a timer turns the question over, then grades the answer."""

    def flips_question(self, _card) -> bool:
        return True


@pytest.fixture
def paused_auto_flip():
    runtime = _PausedRuntime()
    services.provide("auto_flip.runtime", runtime)
    yield runtime
    services.revoke("auto_flip.runtime")


_SPOKEN_ENTRY = {**_ENTRY, "answer_mode": "say"}


@pytest.fixture
def spoken(gui_hooks, col):
    instance = _enable(_SPOKEN_ENTRY)
    yield instance
    if instance._ctx is not None:
        instance.on_disable(instance._ctx)


class TestSpokenAnswers:
    """``answer_mode = "say"``: a self-marked cue when Auto Flip is not grading; no box."""

    def _score(self, plugin, col, card, message):
        col.window.reviewer.card = card
        handled, result = plugin._ctx.web._router.dispatch(message, col.window.reviewer)
        assert handled
        return result

    def test_a_self_marked_cue_holds_the_timer_while_auto_flip_waits(
        self, spoken, col, paused_auto_flip
    ):
        payload = _drawn(_question_js(spoken, _known_card(col, cid=7, days=60)))
        assert payload["kind"] == "cued" and payload["panel"] == "self_mark"
        assert paused_auto_flip.held == [7]

    def test_while_auto_flip_grades_the_cue_is_hands_free(self, spoken, col, auto_flip):
        card = _known_card(col, cid=8, days=60)
        payload = _drawn(_question_js(spoken, card))
        assert payload["kind"] == "cued" and payload["panel"] == "hint"
        assert auto_flip.held == []
        assert spoken._ctx.ease.describe_all(card) == []

    @pytest.mark.parametrize(
        ("runtime", "self_mark", "held"),
        [
            (_SemiAutoRuntime, True, [11]),  # the learner flips: marks are asked for
            (_AutoRuntime, False, []),  # the timer flips: a plain hint
            (_Runtime, False, []),  # an Auto Flip without flips_question: grades()
        ],
    )
    def test_the_marks_follow_whether_a_timer_flips_the_question(
        self, spoken, col, runtime, self_mark, held
    ):
        instance = runtime()
        services.provide("auto_flip.runtime", instance)
        try:
            payload = _drawn(_question_js(spoken, _known_card(col, cid=11, days=60)))
        finally:
            services.revoke("auto_flip.runtime")
        assert payload["kind"] == "cued"
        assert payload["panel"] == ("self_mark" if self_mark else "hint")
        assert instance.held == held

    def test_a_choice_is_held_in_either_mode(self, spoken, col, auto_flip):
        _question_js(spoken, _new_card(col, cid=9))
        assert auto_flip.held == [9]

    def test_a_spoken_produce_is_never_held_and_draws_no_box(
        self, spoken, col, paused_auto_flip
    ):
        card = _known_card(col, cid=10, days=1)
        payload = _drawn(_question_js(spoken, card))
        assert payload["kind"] == "produce" and payload["panel"] == "say"
        assert paused_auto_flip.held == []
        assert spoken._ctx.ease.describe_all(card) == []

    @pytest.mark.parametrize(
        ("ticked", "total", "ease"), [(2, 3, 2), (0, 3, 1), (3, 3, 3), (0, 1, 1)]
    )
    def test_the_marks_are_staged_as_a_score(self, spoken, col, ticked, total, ease):
        card = _known_card(col, days=60)
        _question_js(spoken, card)
        [status] = spoken._ctx.ease.describe_all(card)
        assert status.state == "waiting for a quiz answer"
        result = self._score(
            spoken,
            col,
            card,
            f"omnia:word_mastery:score:{ticked}:{total}:4000:{int(card.id)}",
        )
        assert result == {"ok": True, "ease": ease}
        assert spoken._ctx.ease.compute_ease(card, 3) == ease

    def test_the_typed_check_is_refused(self, spoken, col):
        card = _known_card(col, days=1)
        _question_js(spoken, card)
        message = "omnia:" + json.dumps(
            {
                "plugin": "word_mastery",
                "op": "check",
                "data": {"typed": "give up", "card_id": 1, "elapsed_ms": 10},
            }
        )
        result = self._score(spoken, col, card, message)
        assert result["ok"] is False
        assert spoken._ctx.ease.compute_ease(card, 3) == 3

    def test_the_pool_reads_the_group_and_distinct_fields(
        self, gui_hooks, col, monkeypatch
    ):
        monkeypatch.setattr(anki_compat, "run_in_background", lambda *a, **k: None)
        entry = {**_SPOKEN_ENTRY, "group_field": "Section", "distinct_field": "Topic"}
        plugin = _enable(entry)
        assert _drawn(_question_js(plugin, _new_card(col)))["kind"] == "choice"
        assert col.reads == [("Vocab", ["Phrasal", "Section", "Topic"])]
        plugin.on_disable(plugin._ctx)


class TestWarmedScopedPool:
    def test_the_background_warm_builds_every_group(self, gui_hooks, col, monkeypatch):
        background: list = []
        monkeypatch.setattr(
            anki_compat,
            "run_in_background",
            lambda op, **kw: background.append((op, kw["on_success"])),
        )
        sections = {1: "A", 2: "A", 3: "B", 4: "B", 5: ""}
        monkeypatch.setattr(
            anki_compat,
            "note_type_field_values",
            lambda _nt, fields, **_kw: [
                (nid, {"Phrasal": text, "Section": sections[nid]})
                for nid, text in _ANSWERS.items()
            ],
        )
        plugin = _enable({**_ENTRY, "group_field": "Section"})
        [(op, done)] = background
        done(op())  # read and indexed on the collection thread
        [pool] = plugin._overlay.overlay._pools.values()
        assert set(pool.groups) == {"a", "b"}
        plugin.on_disable(plugin._ctx)


class TestFlip:
    def _flip(self, plugin, col, card_id, sender="reviewer"):
        context = col.window.reviewer if sender == "reviewer" else sender
        handled, result = plugin._ctx.web._router.dispatch(
            f"omnia:word_mastery:flip:{card_id}", context
        )
        assert handled
        return result

    def _shown(self, plugin, col, cid=1):
        card = _new_card(col, cid=cid)
        _question_js(plugin, card)
        col.window.reviewer.card = card
        return card

    def test_the_card_on_screen_is_turned_over_as_anki_does(self, plugin, col):
        self._shown(plugin, col)
        assert self._flip(plugin, col, 1) == {"ok": True}
        assert col.revealed == [True]

    def test_a_late_flip_after_the_answer_shows_does_nothing(self, plugin, col):
        self._shown(plugin, col)
        col.window.reviewer.state = "answer"
        assert self._flip(plugin, col, 1)["ok"] is False
        assert col.revealed == []

    def test_a_flip_for_another_card_does_nothing(self, plugin, col):
        self._shown(plugin, col)
        assert self._flip(plugin, col, 2)["ok"] is False
        assert col.revealed == []

    def test_refused_from_the_previewer(self, plugin, col):
        self._shown(plugin, col)
        assert self._flip(plugin, col, 1, sender=object())["ok"] is False
        assert col.revealed == []


class TestTemplatesWithTheirOwnQuiz:
    def test_a_template_reporting_its_own_score_gets_no_panel(
        self, plugin, col, auto_flip
    ):
        col.back = 'pycmd("omnia:word_mastery:score:1:1")'
        assert _question_js(plugin, _new_card(col)) == CLEAR_JS
        assert auto_flip.held == []

    def test_ankivocabulary_is_untouched(self, gui_hooks, col, monkeypatch):
        # The sample's own Memory Stages entry names no answer field: no overlay at all.
        sample = REPO_ROOT / "docs" / "samples" / "ankivocabulary"
        document = SampleDocument.read(sample / DOCUMENT_FILE)
        manifest = document.manifest
        plugin = _enable({"enabled": True, **manifest["word_mastery"]})
        assert "word_mastery" not in plugin._ctx.web._dynamic

        # Even pointed at its Word field, its quizzing card types are left to their own quiz.
        templates = {t["name"]: t for t in document.note_type["templates"]}
        plugin = _enable(
            {"enabled": True, **manifest["word_mastery"], "answer_field": "Phrasal"}
        )
        for name, template in templates.items():
            col.front, col.back = template["front"], template["back"]
            card = _new_card(col, cid=len(col.cards) + 1, template=name)
            js = _question_js(plugin, card)
            reports = "omnia:word_mastery:score" in template["front"] + template["back"]
            if reports or name == "wordweb":
                assert js == CLEAR_JS, name


class TestLifecycle:
    def test_disable_removes_the_panel_and_every_handler(
        self, gui_hooks, col, monkeypatch
    ):
        evaluated: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evaluated.append)
        plugin = _enable()
        ctx = plugin._ctx

        plugin.on_disable(ctx)

        assert evaluated == [REMOVE_JS]
        assert "word_mastery" not in ctx.web._assets
        assert "word_mastery" not in ctx.web._dynamic
        handled, _ = ctx.web._router.dispatch(
            'omnia:{"plugin": "word_mastery", "op": "check", "data": {}}', None
        )
        assert not handled


class TestWithTheRealAutoFlip:
    """The two plugins together: the overlay's quiz holds Auto Flip's question timer."""

    @pytest.fixture
    def flipper(self, gui_hooks, col, monkeypatch):
        from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        timers: list = []

        def timer(ms, callback, _repeat, *, parent=None):
            handle = types.SimpleNamespace(stopped=False, ms=ms, fire=callback)
            handle.stop = lambda: setattr(handle, "stopped", True)
            handle.deleteLater = lambda: None
            timers.append(handle)
            return handle

        col.window.progress = types.SimpleNamespace(timer=timer)
        for name in ("wrap_reviewer_enter_key", "restore_reviewer_enter_key"):
            monkeypatch.setattr(anki_compat, name, lambda *_a: None)
        monkeypatch.setattr(anki_compat, "add_tools_menu_action", lambda *a, **k: None)
        monkeypatch.setattr(anki_compat, "remove_tools_menu_action", lambda *_a: None)
        monkeypatch.setattr(anki_compat, "reviewer_eval", lambda _js: None)
        ctx = types.SimpleNamespace(
            ease=EasePipeline(),
            web=WebInjector(),
            settings=AutoFlipSettings(
                delay_question_seconds=3, wait_for_audio=False, show_timer=False
            ),
        )
        auto = AutoFlipPlugin()
        auto.on_enable(ctx)
        auto._on_toggle(True)  # Ctrl+J
        yield auto, timers
        auto.on_disable(ctx)

    def _show(self, plugin, col, gui_hooks, card, *, draw_first: bool):
        col.window.reviewer.card = card
        if draw_first:
            _question_js(plugin, card)
            gui_hooks.reviewer_did_show_question.fire(card)
        else:
            gui_hooks.reviewer_did_show_question.fire(card)
            _question_js(plugin, card)

    @pytest.mark.parametrize("draw_first", [True, False])
    def test_a_choice_is_never_flipped_by_the_timer(
        self, plugin, col, gui_hooks, flipper, draw_first
    ):
        auto, timers = flipper
        self._show(plugin, col, gui_hooks, _new_card(col), draw_first=draw_first)
        assert auto._timer.timer is None
        assert all(t.stopped for t in timers)  # armed first: stopped by the hold

    def test_a_cued_card_keeps_its_timer(self, plugin, col, gui_hooks, flipper):
        auto, timers = flipper
        card = _known_card(col, days=60)
        self._show(plugin, col, gui_hooks, card, draw_first=False)
        assert auto._timer.timer is not None and timers[-1].ms == 3000

    @pytest.mark.parametrize(
        ("mode", "self_mark"), [("auto", False), ("semi_auto", True)]
    )
    def test_a_spoken_cue_is_marked_only_when_the_learner_flips(
        self, gui_hooks, col, flipper, mode, self_mark
    ):
        auto, _timers = flipper
        auto._ctx.settings.mode = mode
        plugin = _enable(_SPOKEN_ENTRY)
        card = _known_card(col, days=60)
        self._show(plugin, col, gui_hooks, card, draw_first=True)
        panel = _drawn(_question_js(plugin, card))["panel"]
        assert panel == ("self_mark" if self_mark else "hint")
        plugin.on_disable(plugin._ctx)

    def test_the_answer_releases_the_hold(self, plugin, col, gui_hooks, flipper):
        auto, _timers = flipper
        self._show(plugin, col, gui_hooks, _new_card(col), draw_first=True)
        auto._on_will_answer(3)
        assert auto._held_question is None

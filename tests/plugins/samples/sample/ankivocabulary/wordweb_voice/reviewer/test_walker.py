"""Answer wordweb by voice on the reviewer: the claim, the start, each blank asked through the
core seam (right, wrong, skipped), the mean graded by the provider's bands, an early flip, a
turn that cannot listen, Voice Answer off, and the wordweb card taken from Voice Answer.

Against the real web injector, ease pipeline and answer events, with the card on a fake
reviewer. The spoken answers' provider is a fake published under its name, as Voice Answer's is
(ADR-124); Auto Flip too.
"""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from omnia.core.components import services
from omnia.core.components.services import TakenCards
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline, GradeSource
from omnia.core.reviewer.spoken_answer import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    SpokenAnswers,
    SpokenOutcome,
)
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    PromptClips,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.config import (
    WordwebVoiceNoteType,
    WordwebVoiceSettings,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer import (
    WordwebReviewer,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.page import (
    EVENT,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.walker import (
    AUTO_FLIP,
    FLIP_AFTER_MS,
    RUNNING,
)
from omnia.plugins.samples.sample.scope import FeatureScope

_VOCAB = "AnkiVocabulary"
_FRONT = '<div class="wwPanel" id="wwPanel" data-side="front" data-omnia-wordweb></div>'
_BLANKS = [
    {"kind": "syn", "answer": "sturdy"},
    {"kind": "ant", "answer": "fragile"},
    {"kind": "fam", "answer": "robustness"},
]


class _Voice(SpokenAnswers):
    """Holds each ask until the test answers it; grades by fixed bands. A cancelled ask's
    answer is dropped, as the real one drops it, and kept in ``late``."""

    def __init__(self, answers_wordweb: bool = False) -> None:
        self.asked: list = []
        self.cancels = 0
        self.late: list[str] = []
        self._dropped: set[int] = set()
        self.answers_wordweb = answers_wordweb

    def ask(self, card, expected, done) -> None:
        self.asked.append((expected, done))

    def answer(self, heard: str, score: float, verdict: str = CORRECT) -> None:
        if len(self.asked) - 1 in self._dropped:
            self.late.append(heard)
            return
        _expected, done = self.asked[-1]
        done(SpokenOutcome(heard, score, verdict))

    def fail(self, error: str) -> None:
        self.asked[-1][1](SpokenOutcome.failed(error))

    def cancel(self) -> None:
        self.cancels += 1
        if self.asked:
            self._dropped.add(len(self.asked) - 1)

    def ease_for(self, card, score):
        return 4 if score >= 0.95 else 3 if score >= 0.8 else 2 if score >= 0.5 else 1

    def bands(self, card) -> str:
        return "Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy"

    def answers_card(self, note_type: str, card: str) -> bool:
        return self.answers_wordweb and (note_type, card) == (_VOCAB, "wordweb")


class _AutoFlip:
    def __init__(self) -> None:
        self.held: list[int] = []

    def hold_question(self, card_id: int) -> None:
        self.held.append(card_id)


@pytest.fixture
def env(monkeypatch, gui_hooks, tmp_path):
    card = types.SimpleNamespace(id=7, nid=70, reps=3)
    reviewer = types.SimpleNamespace(card=card, state="question")
    evals: list[str] = []
    tips: list[str] = []
    timers: list = []
    flips: list[int] = []
    fields = {"Word": "robust", "Relation (family cloze audio)": "[sound:fam.mp3]"}
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
    )
    monkeypatch.setattr(anki_compat, "current_card", lambda: reviewer.card)
    monkeypatch.setattr(anki_compat, "reviewer_side", lambda: reviewer.state)
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: _VOCAB)
    monkeypatch.setattr(anki_compat, "card_template_sources", lambda _c: (_FRONT, ""))
    monkeypatch.setattr(anki_compat, "card_note_fields", lambda _c: fields)
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, *_a: tips.append(text)
    )
    monkeypatch.setattr(
        anki_compat, "single_shot", lambda ms, cb: timers.append((ms, cb))
    )
    monkeypatch.setattr(
        anki_compat, "reviewer_show_answer", lambda: flips.append(reviewer.card.id)
    )
    folder = tmp_path / "prompts"
    folder.mkdir()
    for name in ("synonym-s.mp3", "opposite-f.mp3", "word-family.mp3"):
        (folder / name).write_bytes(b"mp3")
    media = tmp_path / "media"
    media.mkdir()
    (media / "fam.mp3").write_bytes(b"mp3")
    web = WebInjector()
    ctx = types.SimpleNamespace(web=web, ease=EasePipeline(), answers=AnswerEvents(web))
    flip = _AutoFlip()
    services.provide(AUTO_FLIP, flip)
    voice = _Voice()
    voice.publish()
    space = types.SimpleNamespace(
        card=card,
        reviewer=reviewer,
        fields=fields,
        evals=evals,
        tips=tips,
        timers=timers,
        flips=flips,
        ctx=ctx,
        flip=flip,
        voice=voice,
        prompts=PromptClips(folder),
        media=media,
    )
    yield space
    voice.withdraw()
    for name in (AUTO_FLIP, RUNNING):
        services.revoke(name)
    WordwebReviewer.detach(ctx, "wordweb_voice")


def _attach(env, **entry) -> WordwebReviewer:
    scope = FeatureScope(
        WordwebVoiceSettings(),
        {_VOCAB: WordwebVoiceNoteType(enabled=True, **entry)},
        None,
    )
    walker = WordwebReviewer(
        "wordweb_voice", scope, env.prompts, media=lambda: str(env.media)
    )
    walker.attach(env.ctx)
    return walker


def _start(env, walker, blanks=_BLANKS) -> dict:
    js = walker.question_js(env.card)
    assert js is not None and EVENT in js
    return walker.on_start({"card_id": env.card.id, "blanks": blanks}, env.reviewer)


def _marks(env) -> list[list]:
    return [
        json.loads("[" + js.split("mark(", 1)[1].split(");", 1)[0] + "]")
        for js in env.evals
        if "wwVoice.mark(" in js
    ]


class TestTheClaim:
    def test_a_wordweb_card_it_is_on_for_is_asked_here(self, env):
        walker = _attach(env)

        assert walker.asks(env.card)
        assert env.ctx.answers.askers.asker_of(env.card) == "wordweb_voice"

    def test_without_voice_answer_the_card_is_left_as_drawn_and_it_says_why(self, env):
        env.voice.withdraw()
        walker = _attach(env)

        assert walker.question_js(env.card) is None
        assert not walker.asks(env.card)
        assert env.tips == ["Answer wordweb by voice needs Voice Answer switched on."]

    def test_another_template_is_not_asked(self, env, monkeypatch):
        monkeypatch.setattr(anki_compat, "card_template_sources", lambda _c: ("x", ""))
        walker = _attach(env)

        assert walker.question_js(env.card) is None and not walker.asks(env.card)

    def test_the_question_holds_auto_flip(self, env):
        walker = _attach(env)

        walker.question_js(env.card)

        assert env.flip.held == [7]


class TestTheBlanks:
    def test_the_synonym_is_asked_first_with_its_prompt(self, env):
        walker = _attach(env)

        answer = _start(env, walker)

        assert answer == {"ok": True, "blanks": 3}
        ((expected, _done),) = env.voice.asked
        assert expected.text == "sturdy"
        assert [Path(p).name for p in expected.prompt] == ["synonym-s.mp3"]
        assert _marks(env) == [["syn", "ask", ""]]

    def test_right_then_wrong_then_family_each_asked_at_once(self, env):
        walker = _attach(env)
        _start(env, walker)

        env.voice.answer("sturdy", 1.0)
        env.voice.answer("weak", 0.0, INCORRECT)

        texts = [expected.text for expected, _done in env.voice.asked]
        assert texts == ["sturdy", "fragile", "robustness"]
        # The word family's own sentence, with its beep, is its prompt.
        assert env.voice.asked[2][0].prompt == (str(env.media / "fam.mp3"),)
        assert _marks(env)[1:] == [
            ["syn", "right", ""],
            ["ant", "ask", ""],
            ["ant", "wrong", "heard “weak”"],
            ["fam", "ask", ""],
        ]

    def test_a_blank_the_note_lacks_is_skipped(self, env):
        walker = _attach(env)
        _start(env, walker, [_BLANKS[0], _BLANKS[2]])

        env.voice.answer("sturdy", 1.0)

        assert [e.text for e, _d in env.voice.asked] == ["sturdy", "robustness"]

    def test_with_prompts_off_only_the_word_family_plays_its_sentence(self, env):
        walker = _attach(env, say_prompts=False)
        _start(env, walker)

        env.voice.answer("sturdy", 1.0)
        env.voice.answer("fragile", 1.0)

        assert [e.prompt for e, _d in env.voice.asked[:2]] == [(), ()]
        assert env.voice.asked[2][0].prompt == (str(env.media / "fam.mp3"),)

    def test_a_report_from_elsewhere_or_twice_is_refused(self, env):
        walker = _attach(env)
        walker.question_js(env.card)

        assert not walker.on_start({"card_id": 7, "blanks": _BLANKS}, object())["ok"]
        assert (
            walker.on_start({"card_id": 8, "blanks": _BLANKS}, env.reviewer)["ok"]
            is False
        )
        assert walker.on_start({"card_id": 7, "blanks": _BLANKS}, env.reviewer)["ok"]
        assert (
            walker.on_start({"card_id": 7, "blanks": _BLANKS}, env.reviewer)["ok"]
            is False
        )


class TestTheEnd:
    def _all_said(self, env, walker, scores=(1.0, 0.0, 0.9)):
        _start(env, walker)
        for score in scores:
            env.voice.answer("x", score, CORRECT if score else INCORRECT)

    def test_the_mean_is_graded_by_the_providers_bands(self, env):
        walker = _attach(env)
        self._all_said(env, walker)
        env.reviewer.state = "answer"

        decision = env.ctx.ease.decide(env.card, 3, ease_max=4)

        assert decision.final == 2  # 63% → Hard
        assert decision.graded.source is GradeSource.SPOKEN
        assert decision.graded.score == pytest.approx(0.6333, abs=1e-3)

    def test_the_card_says_the_scores_and_turns_over(self, env):
        walker = _attach(env)
        self._all_said(env, walker)

        status = [js for js in env.evals if "wwVoice.status(" in js]
        line = json.loads(status[-1].split("status(", 1)[1].split(");", 1)[0])
        assert line == "≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard"
        ((ms, flip),) = env.timers
        flip()
        assert (ms, env.flips) == (FLIP_AFTER_MS, [7])

    def test_grading_status_follows_the_walk(self, env):
        walker = _attach(env)
        _start(env, walker)
        env.voice.answer("sturdy", 1.0)

        (status,) = env.ctx.ease.describe_all(env.card)

        assert status.label == "≈ 100%"
        assert "Good" in status.bands

    def test_with_grading_off_the_press_stands(self, env):
        walker = _attach(env, grade_card=False)
        self._all_said(env, walker, (1.0, 1.0, 1.0))

        assert env.ctx.ease.decide(env.card, 3, ease_max=4).final == 3

    def test_turned_over_early_a_blank_not_said_counts_zero(self, env):
        walker = _attach(env)
        _start(env, walker)
        env.voice.answer("sturdy", 1.0)
        env.reviewer.state = "answer"

        walker.answer_js(env.card)

        assert env.voice.cancels >= 1
        # The turn dropped on the flip never lands: a late answer is not delivered.
        env.voice.answer("fragile", 1.0)
        assert env.voice.late == ["fragile"]
        assert len(env.voice.asked) == 2
        decision = env.ctx.ease.decide(env.card, 3, ease_max=4)
        assert decision.final == 1  # 33% → Again
        assert (
            walker.walk_of(env.card)
            .outcome_of(walker.walk_of(env.card).blanks[1])
            .verdict
            == NO_ANSWER
        )

    def test_a_turn_that_cannot_listen_stops_with_why_and_grades_nothing(self, env):
        walker = _attach(env)
        _start(env, walker)

        env.voice.fail("no microphone")

        assert env.tips == ["no microphone"]
        assert len(env.voice.asked) == 1
        assert env.ctx.ease.decide(env.card, 3, ease_max=4).final == 3

    def test_a_page_with_no_blank_turns_over_ungraded(self, env):
        walker = _attach(env)

        assert _start(env, walker, blanks=[]) == {"ok": True, "blanks": 0}

        assert env.voice.asked == []
        assert not [js for js in env.evals if "wwVoice.status(" in js]
        ((_ms, flip),) = env.timers
        flip()
        assert env.flips == [7]
        assert env.ctx.ease.decide(env.card, 3, ease_max=4).final == 3

    def test_an_answer_for_a_card_no_longer_on_screen_is_dropped(self, env):
        walker = _attach(env)
        _start(env, walker)
        env.reviewer.card = types.SimpleNamespace(id=8, nid=80, reps=0)

        env.voice.answer("sturdy", 1.0)

        assert len(env.voice.asked) == 1


class TestTakingTheWordwebCard:
    def test_while_on_voice_answer_may_not_open_it_and_after_it_may(self, env):
        _attach(env)

        reason = TakenCards.now().reason_for("voice_answer", _VOCAB, "wordweb")
        assert reason == (
            "Voice Answer can't be used here: AnkiVocabulary answers wordweb by voice."
        )

        WordwebReviewer.detach(env.ctx, "wordweb_voice")
        assert TakenCards.now().reason_for("voice_answer", _VOCAB, "wordweb") is None

    def test_switching_on_is_refused_only_while_voice_answer_answers_it(self, env):
        assert WordwebReviewer.refusal(_VOCAB) == ""

        env.voice.answers_wordweb = True
        reason = WordwebReviewer.refusal(_VOCAB)

        assert reason.startswith(
            "Voice Answer answers AnkiVocabulary › wordweb by voice"
        )
        # It names the switch that frees the card: the On/Off icon in Note types / cards.
        assert "On/Off icon in Voice Answer › Note types / cards" in reason
        assert "Answer by voice" not in reason
        assert WordwebReviewer.refusal("Basic") == ""

    def test_with_voice_answer_off_nothing_refuses(self, env):
        env.voice.answers_wordweb = True
        env.voice.withdraw()

        assert WordwebReviewer.refusal(_VOCAB) == ""

    def test_detached_it_leaves_no_seam_behind(self, env):
        _attach(env)

        WordwebReviewer.detach(env.ctx, "wordweb_voice")

        assert not env.ctx.ease.has_transformers()
        assert env.ctx.answers.askers.asker_of(env.card) is None

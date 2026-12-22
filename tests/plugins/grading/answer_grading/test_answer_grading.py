"""Tests for the answer_grading feature (pure logic + the reviewer/bridge seam)."""

from __future__ import annotations

import logging
import sqlite3
import tempfile
import types
from pathlib import Path

import pytest

from omnia.core.intelligence.providers import ProviderHub
from omnia.core.plugin import AddonPaths, PluginContext
from omnia.core.reviewer.answer_events import CHOICE, QUIZ, AnswerEvent, AnswerEvents
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import (
    DifficultyReward,
    EasePipeline,
    GradeSource,
    HelpPenalty,
)
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector, build_message
from omnia.plugins.grading.answer_grading import AnswerGradingPlugin
from omnia.plugins.grading.answer_grading.config import (
    AnswerGradingSettings,
    translate_legacy_grades,
)
from omnia.plugins.grading.answer_grading.scoring.comparison import (
    EASE_AGAIN,
    EASE_EASY,
    EASE_GOOD,
    EASE_HARD,
    GradingBands,
    accuracy_ratio,
    result_code,
)
from omnia.plugins.grading.answer_grading.stats.store import (
    RESULT_BAD,
    RESULT_EMPTY,
    RESULT_GOOD,
    RESULT_MISS,
)
from tests.conftest import SRC_ROOT, FakeCard

# The feature's web assets live in its GUI package's ``web/`` folder; StatsInjector reads from
# that web_dir.
_WEB_DIR = SRC_ROOT / "omnia" / "gui" / "grading" / "answer_grading" / "web"


class _DbAdapter:
    """Wrap a ``sqlite3`` connection to expose Anki's ``.execute`` / ``.scalar`` surface."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, *args: object) -> sqlite3.Cursor:
        return self._conn.execute(sql, args)

    def scalar(self, sql: str, *args: object):
        row = self._conn.execute(sql, args).fetchone()
        return row[0] if row else None


class TestAccuracyLogic:
    def test_accuracy_ratio(self):
        assert accuracy_ratio(0, 0, 0) == 0.0
        assert accuracy_ratio(8, 1, 1) == 0.8

    def test_result_code_precedence(self):
        assert result_code(True, True, True) == RESULT_MISS  # miss wins
        assert result_code(True, True, False) == RESULT_BAD  # bad over good
        assert result_code(True, False, False) == RESULT_GOOD
        assert result_code(False, False, False) == RESULT_EMPTY


class TestGradingBands:
    """Four bands, Again | Hard | Good | Easy, low to high — each grade fixed by position.

    The cutoffs are SYNCED, so every inconsistent combination a device could send is pinned
    here as grading sensibly rather than being refused.
    """

    def _ease(self, ratio, **kw):
        return GradingBands(**kw).ease_for(ratio)

    def _four(self, **kw):
        opts = dict(again_threshold=0.4, threshold=0.7, high_threshold=0.95)
        opts.update(kw)
        return opts

    def test_the_four_bands(self):
        bands = self._four()

        assert self._ease(0.2, **bands) == EASE_AGAIN
        assert self._ease(0.5, **bands) == EASE_HARD
        assert self._ease(0.8, **bands) == EASE_GOOD
        assert self._ease(0.97, **bands) == EASE_EASY

    @pytest.mark.parametrize(
        ("ratio", "expected"),
        [(0.4, EASE_HARD), (0.7, EASE_GOOD), (0.95, EASE_EASY)],
    )
    def test_each_cutoff_is_inclusive_from_below(self, ratio, expected):
        # Every boundary belongs to the band ABOVE it: a mark nobody can hit is set wrong.
        assert self._ease(ratio, **self._four()) == expected

    @pytest.mark.parametrize(
        ("ratio", "expected"),
        [(0.999, EASE_GOOD), (1.0, EASE_EASY), (0.99999999, EASE_EASY)],
    )
    def test_an_easy_mark_at_1_0_is_a_perfect_score_only(self, ratio, expected):
        assert self._ease(ratio, **self._four(high_threshold=1.0)) == expected

    def test_the_defaults_are_hard_below_the_pass_mark_and_good_above(self):
        assert self._ease(0.69) == EASE_HARD
        assert self._ease(0.7) == EASE_GOOD
        assert self._ease(1.0) == EASE_GOOD

    def test_an_again_mark_of_zero_is_no_again_band(self):
        for ratio in (0.0, 0.2, 0.69):
            assert self._ease(ratio, again_threshold=0.0) == EASE_HARD

    def test_an_again_mark_above_the_pass_mark_reads_as_the_pass_mark(self):
        # A synced pair can be inconsistent; a passing answer must never become Again.
        assert self._ease(0.69, again_threshold=0.9) == EASE_AGAIN
        assert self._ease(0.7, again_threshold=0.9) == EASE_GOOD

    @pytest.mark.parametrize("high", [0.0, 0.5, 0.69])
    def test_an_easy_mark_of_zero_or_under_the_pass_mark_is_no_easy_band(self, high):
        assert not GradingBands(high_threshold=high).easy_open
        assert self._ease(1.0, high_threshold=high) == EASE_GOOD

    def test_an_easy_mark_at_the_pass_mark_makes_every_pass_easy(self):
        """The one reading that changed: an older build took this as "no Easy band".

        The old two-handle control could never store it, so nobody has it by accident; the
        translation of a pass graded Easy (ADR-024) is what writes it now.
        """
        bands = GradingBands(threshold=0.7, high_threshold=0.7)

        assert bands.easy_open
        assert bands.ease_for(0.69) == EASE_HARD
        assert bands.ease_for(0.7) == EASE_EASY

    def test_an_easy_mark_of_one_is_a_perfect_answer_only(self):
        assert self._ease(0.99, high_threshold=1.0) == EASE_GOOD
        assert self._ease(1.0, high_threshold=1.0) == EASE_EASY

    @pytest.mark.parametrize(
        ("toggle", "ratio"),
        [
            ("again_ease", 0.2),
            ("fail_ease", 0.5),
            ("pass_ease", 0.8),
            ("high_ease", 0.97),
        ],
    )
    def test_a_band_switched_to_no_stages_nothing(self, toggle, ratio):
        bands = self._four(**{toggle: "no"})

        assert self._ease(ratio, **bands) is None

    @pytest.mark.parametrize(
        ("toggle", "ratio", "expected"),
        [
            ("again_ease", 0.2, EASE_AGAIN),
            ("fail_ease", 0.5, EASE_HARD),
            ("pass_ease", 0.8, EASE_GOOD),
            ("high_ease", 0.97, EASE_EASY),
        ],
    )
    def test_an_unknown_toggle_grades_with_the_bands_own_ease(
        self, toggle, ratio, expected
    ):
        # A hand-edited config, or one from a newer build. A grader that quietly stops grading
        # is harder to notice than one that grades plainly.
        assert self._ease(ratio, **self._four(**{toggle: "sideways"})) == expected

    def test_switching_one_band_off_leaves_the_others_alone(self):
        bands = self._four(fail_ease="no")

        assert self._ease(0.2, **bands) == EASE_AGAIN
        assert self._ease(0.8, **bands) == EASE_GOOD
        assert self._ease(0.97, **bands) == EASE_EASY

    def test_an_empty_answer_is_hard_by_default_and_again_with_an_again_band(self):
        assert self._ease(0.0) == EASE_HARD
        assert self._ease(0.0, again_threshold=0.4) == EASE_AGAIN

    def test_from_settings_reads_every_field(self):
        settings = AnswerGradingSettings(
            threshold=0.9,
            again_threshold=0.4,
            high_threshold=1.0,
            again_ease="no",
            fail_ease="no",
            pass_ease="no",
            high_ease="no",
        )

        assert GradingBands.from_settings(settings) == GradingBands(
            0.9, 0.4, 1.0, "no", "no", "no", "no"
        )

    def test_from_settings_defaults_what_an_older_shape_lacks(self):
        assert GradingBands.from_settings(types.SimpleNamespace()) == GradingBands()

    def test_a_cutoff_stored_as_none_reads_as_closed(self):
        settings = types.SimpleNamespace(threshold=0.7, high_threshold=None)

        assert GradingBands.from_settings(settings).high_threshold == 0.0


def _legacy_decide_ease(
    ratio,
    threshold,
    pass_ease,
    fail_ease="hard",
    high_threshold=0.0,
    high_ease="easy",
    again_threshold=0.0,
):
    """VERBATIM copy of the grader before the four fixed bands (``logic.decide_ease``).

    Frozen here, not imported, so the comparison below keeps meaning something after the
    original is gone: it is the definition of "grades the same as before".
    """
    fail_eases = {"again": EASE_AGAIN, "hard": EASE_HARD, "no": None}
    pass_eases = {"good": EASE_GOOD, "easy": EASE_EASY, "no": None}
    if ratio < min(again_threshold, threshold):
        return EASE_AGAIN
    if ratio < threshold:
        return fail_eases.get(fail_ease, EASE_HARD)
    if high_threshold > threshold and ratio >= high_threshold:
        return pass_eases.get(high_ease, EASE_EASY)
    return pass_eases.get(pass_ease, EASE_GOOD)


def _legacy(ratio, config):
    full = dict(
        threshold=0.7,
        pass_ease="good",
        fail_ease="hard",
        high_threshold=0.0,
        high_ease="easy",
        again_threshold=0.0,
    )
    full.update(config)
    return _legacy_decide_ease(ratio, **full)


def _ratio_grid(config):
    grid = {round(step / 100, 2) for step in range(101)}
    for key in ("threshold", "again_threshold", "high_threshold"):
        if key in config:
            grid.add(config[key])
    return sorted(grid)


def _grid_mismatches(config):
    bands = GradingBands.from_settings(AnswerGradingSettings(**config))
    return [
        (ratio, _legacy(ratio, config), bands.ease_for(ratio))
        for ratio in _ratio_grid(config)
        if _legacy(ratio, config) != bands.ease_for(ratio)
    ]


_ALREADY_IN_THE_NEW_VOCABULARY = [
    dict(
        threshold=threshold,
        fail_ease=fail,
        pass_ease=pass_,
        high_ease=high_ease,
        high_threshold=high,
        again_threshold=again,
    )
    for threshold in (0.7, 0.9)
    for fail in ("hard", "no")
    for pass_ in ("good", "no")
    for high_ease in ("easy", "no")
    for high in (0.0, 0.5, 0.95)
    for again in (0.0, 0.4, 0.9)
]

# Legacy values the translation maps onto an EXACTLY equivalent layout.
_EXACTLY_TRANSLATED = [
    dict(threshold=0.8, fail_ease="again"),
    dict(threshold=0.8, fail_ease="again", again_threshold=0.4),
    dict(threshold=0.8, pass_ease="easy"),
    dict(threshold=0.8, pass_ease="easy", fail_ease="again"),
    dict(threshold=0.8, pass_ease="easy", high_threshold=0.95, high_ease="easy"),
    dict(threshold=0.8, high_threshold=0.95, high_ease="good"),
    dict(threshold=0.8, high_threshold=0.95, high_ease="good", fail_ease="no"),
    dict(threshold=0.7, fail_ease="again", high_threshold=0.95, high_ease="no"),
    dict(threshold=0.9, pass_ease="easy", fail_ease="again", again_threshold=0.4),
]


class TestLegacyGradingIsPreserved:
    """Every grade an existing profile produces, it still produces — over a fine ratio grid.

    Compared against a frozen copy of the old grader rather than against expectations written
    for this change: a test that restates the new rule cannot notice the new rule is wrong.
    """

    def test_the_shipped_defaults(self):
        assert _grid_mismatches({}) == []

    def test_the_live_profile(self):
        # The configuration the settings track was designed against.
        live = dict(
            again_threshold=0.4,
            threshold=0.9,
            high_threshold=1.0,
            fail_ease="hard",
            pass_ease="good",
            high_ease="easy",
        )

        assert _grid_mismatches(live) == []

    def test_the_documented_examples(self):
        assert _grid_mismatches(dict(threshold=0.8, high_threshold=0.95)) == []
        assert _grid_mismatches(dict(threshold=0.7, again_threshold=0.4)) == []

    def test_the_one_intended_difference_an_easy_mark_at_the_pass_mark(self):
        """A stored ``high_threshold == threshold > 0`` now means every pass is Easy.

        An older build reads it as "no Easy band" (ADR-024). It is the only reading that
        changed, it is what translating a pass graded Easy writes, and the old two-handle
        control could never store it — so it is pinned here by name, not hidden by the grids.
        """
        config = dict(threshold=0.8, high_threshold=0.8)
        bands = GradingBands.from_settings(AnswerGradingSettings(**config))

        assert _legacy(0.9, config) == EASE_GOOD
        assert bands.ease_for(0.9) == EASE_EASY
        assert [m[0] for m in _grid_mismatches(config)] == [
            r for r in _ratio_grid(config) if r >= 0.8
        ]

    @pytest.mark.parametrize("config", _ALREADY_IN_THE_NEW_VOCABULARY)
    def test_configs_already_in_the_new_vocabulary(self, config):
        assert _grid_mismatches(config) == []

    @pytest.mark.parametrize("config", _EXACTLY_TRANSLATED)
    def test_translated_configs(self, config):
        assert _grid_mismatches(config) == []


class TestLegacyValuesAreTranslatedOnLoad:
    """ADR-024: a grade the narrowed vocabulary lacks is translated on load, never rejected.

    These settings are synced. A value an older build wrote is normal traffic, and refusing it
    would switch the feature off on this device for as long as the other one keeps writing it.
    """

    def test_a_fail_graded_again_becomes_an_again_band_up_to_the_pass_mark(self):
        loaded = AnswerGradingSettings(threshold=0.8, fail_ease="again")

        assert (loaded.fail_ease, loaded.again_threshold) == ("hard", 0.8)

    def test_it_overrides_an_again_mark_that_used_to_be_shadowed(self):
        # Under the old rule every fail was Again, whatever the Again mark said.
        loaded = AnswerGradingSettings(
            threshold=0.8, fail_ease="again", again_threshold=0.4
        )

        assert loaded.again_threshold == 0.8

    def test_a_pass_graded_easy_becomes_easy_from_the_pass_mark(self):
        loaded = AnswerGradingSettings(threshold=0.8, pass_ease="easy")

        assert (loaded.pass_ease, loaded.high_threshold, loaded.high_ease) == (
            "good",
            0.8,
            "easy",
        )

    def test_a_top_band_graded_good_becomes_no_top_band(self):
        loaded = AnswerGradingSettings(high_threshold=0.95, high_ease="good")

        assert (loaded.high_ease, loaded.high_threshold) == ("easy", 0.0)

    def test_a_pass_of_easy_under_a_top_band_of_good_ends_as_every_pass_easy(self):
        # No fixed layout grades Easy BELOW Good; the top band goes first (R3), then R2.
        loaded = AnswerGradingSettings(
            threshold=0.8, pass_ease="easy", high_threshold=0.95, high_ease="good"
        )
        bands = GradingBands.from_settings(loaded)

        assert (loaded.high_threshold, loaded.high_ease) == (0.8, "easy")
        assert [bands.ease_for(r) for r in (0.79, 0.8, 0.9, 1.0)] == [
            EASE_HARD,
            EASE_EASY,
            EASE_EASY,
            EASE_EASY,
        ]

    def test_a_pass_of_easy_with_a_top_band_of_no_grades_that_band_easy(self):
        # The approved literal reading of R2: the whole pass side becomes Easy.
        loaded = AnswerGradingSettings(
            threshold=0.8, pass_ease="easy", high_threshold=0.95, high_ease="no"
        )

        assert GradingBands.from_settings(loaded).ease_for(0.97) == EASE_EASY

    def test_a_pass_of_easy_at_a_pass_mark_of_zero_grades_good(self):
        # A 0 Easy mark means no Easy band; see the ponytail note in the translation.
        loaded = AnswerGradingSettings(threshold=0.0, pass_ease="easy")

        assert GradingBands.from_settings(loaded).ease_for(0.5) == EASE_GOOD

    def test_a_newer_devices_again_toggle_is_left_alone(self):
        loaded = AnswerGradingSettings(
            threshold=0.8, fail_ease="again", again_ease="no"
        )

        assert loaded.again_ease == "no"
        assert GradingBands.from_settings(loaded).ease_for(0.5) is None

    def test_a_value_no_build_ever_wrote_is_still_rejected(self):
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            AnswerGradingSettings(pass_ease="medium")

    def test_an_unparseable_threshold_is_left_for_validation_to_report(self):
        from pydantic import ValidationError

        assert translate_legacy_grades({"threshold": "soon", "fail_ease": "again"}) == {
            "threshold": "soon",
            "fail_ease": "again",
        }
        with pytest.raises(ValidationError):
            AnswerGradingSettings(threshold="soon", fail_ease="again")

    def test_the_input_is_never_modified(self):
        raw = {"threshold": 0.8, "fail_ease": "again"}

        translate_legacy_grades(raw)

        assert raw == {"threshold": 0.8, "fail_ease": "again"}

    def test_translation_is_idempotent(self):
        once = translate_legacy_grades(
            {"threshold": 0.8, "pass_ease": "easy", "fail_ease": "again"}
        )

        assert translate_legacy_grades(once) == once

    def test_a_blob_in_the_new_vocabulary_round_trips_byte_identical(self):
        blob = {
            "threshold": 0.9,
            "again_threshold": 0.4,
            "high_threshold": 1.0,
            "again_ease": "again",
            "fail_ease": "hard",
            "pass_ease": "good",
            "high_ease": "easy",
            "show_stats": True,
        }

        assert AnswerGradingSettings(**blob).dict() == blob

    @pytest.mark.parametrize("fail", ["again", "hard", "no"])
    @pytest.mark.parametrize("pass_", ["good", "easy", "no"])
    @pytest.mark.parametrize("high", ["good", "easy", "no"])
    def test_every_combination_the_old_vocabulary_accepted_still_loads(
        self, fail, pass_, high
    ):
        loaded = AnswerGradingSettings(
            threshold=0.8,
            fail_ease=fail,
            pass_ease=pass_,
            high_ease=high,
            high_threshold=0.95,
        )

        assert loaded.fail_ease in ("hard", "no")
        assert loaded.pass_ease in ("good", "no")
        assert loaded.high_ease in ("easy", "no")


def _context(settings, user_files: Path | None = None):
    uf = user_files or Path(tempfile.mkdtemp())
    return PluginContext(
        plugin_id="answer_grading",
        settings=settings,
        log=logging.getLogger("omnia.test"),
        ease=EasePipeline(),
        web=WebInjector(),
        bar=BottomBar(WebInjector()),
        voice=VoiceInput(WebInjector()),
        answers=AnswerEvents(WebInjector()),
        providers=ProviderHub(),
        paths=AddonPaths(uf, _WEB_DIR, uf),
        config=None,  # not exercised by these seam tests
        reload_self=lambda: None,
    )


@pytest.fixture
def fake_mw(monkeypatch):
    """A fake ``mw`` with an in-memory collection DB + a reviewer holding one card."""
    import aqt

    card = FakeCard(id=42)
    card.did = 7
    conn = sqlite3.connect(":memory:")
    db = _DbAdapter(conn)
    decks = types.SimpleNamespace(
        get_current_id=lambda: 7,
        all=lambda: [{"id": 7, "name": "Spanish"}],
    )
    col = types.SimpleNamespace(
        db=db, decks=decks, models=types.SimpleNamespace(all=lambda: [])
    )
    mw = types.SimpleNamespace(reviewer=types.SimpleNamespace(card=card), col=col)
    monkeypatch.setattr(aqt, "mw", mw)
    return types.SimpleNamespace(mw=mw, card=card, conn=conn, db=db)


def _logged_rows(conn: sqlite3.Connection):
    return conn.execute(
        "SELECT cid, did, card_did, result FROM answer_grading_typed_log ORDER BY id"
    ).fetchall()


class TestAnswerGradingPlugin:
    def test_pass_grades_good_via_pipeline_and_logs(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)

        handled, result = ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.95, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        assert handled is True and result["ok"] is True
        assert (
            ctx.ease.compute_ease(fake_mw.card, 1) == 3
        )  # staged Good overrides request
        # The result was logged with the study deck and the card's deck.
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_GOOD)]

    def test_show_stats_false_suppresses_injection(self, gui_hooks):
        # Regression (L8): with show_stats off, the stats panel must not be built or wired —
        # no injector and no subscription to the style hook that would inject the donut.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(show_stats=False))
        style_hook = gui_hooks.webview_did_inject_style_into_page
        before = style_hook.count()
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        assert plugin._injector is None
        assert style_hook.count() == before  # style hook not subscribed

    def test_show_stats_true_wires_injection(self, gui_hooks):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(show_stats=True))
        style_hook = gui_hooks.webview_did_inject_style_into_page
        before = style_hook.count()
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        assert plugin._injector is not None
        assert style_hook.count() == before + 1

    def test_staging_announces_the_grade_for_a_redraw(self, fake_mw):
        # The interval label is computed at show-answer, BEFORE this measurement exists, so a
        # mistyped answer left the grading bar showing the interval for an ungraded Good next
        # to a button about to grade the card Hard. It listens on the pipeline's status bus.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        redraws: list[int] = []
        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.ease.add_status_listener("display_interval", lambda: redraws.append(1))
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.1, "hasGood": False, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

        assert redraws == [1], "the staged grade never reached the label"

    def test_no_display_interval_is_not_a_failure(self, fake_mw):
        # Nobody listening is the normal state with that plugin switched off: the grade still
        # stages and the answer still comes back ok.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)

        handled, result = ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.1, "hasGood": False, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

        assert handled is True and result["ok"] is True
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2  # still forced Hard

    def test_preview_peeks_without_consuming_staged_ease(self, fake_mw):
        # A preview (display_interval's label) calls compute_ease(apply=False): it must PEEK
        # the staged ease repeatedly without consuming it, so the real grade still gets it.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.95, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        # Preview twice: the staged Good is peeked, never consumed.
        assert ctx.ease.compute_ease(fake_mw.card, 1, apply=False) == 3
        assert ctx.ease.compute_ease(fake_mw.card, 1, apply=False) == 3
        # The real grade (apply=True) consumes it exactly once.
        assert ctx.ease.compute_ease(fake_mw.card, 1) == 3
        assert ctx.ease.compute_ease(fake_mw.card, 1) == 1  # nothing left staged

    def test_records_home_deck_for_filtered_card(self, fake_mw):
        # In a filtered/cram deck card.did is the temporary deck; card.odid is the home deck.
        # card_did must record the HOME deck so the include-subdecks rollup isn't missed.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        fake_mw.card.odid = 5
        fake_mw.card.did = 99
        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.95, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        # study deck (get_current_id) = 7; card home deck (odid) = 5.
        assert _logged_rows(fake_mw.conn) == [(42, 7, 5, RESULT_GOOD)]

    def test_fail_grades_hard(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.4, "hasGood": True, "hasBad": True, "hasMiss": False},
            ),
            None,
        )
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2  # Hard
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_BAD)]

    def test_a_fail_grades_what_the_bands_say(self, fake_mw):
        # The wiring, not the rule: `GradingBands` being right means nothing if the plugin never
        # reads the settings into it. This one failed before the field was threaded through.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        for again_threshold, expected in ((0.5, 1), (0.0, 2)):
            ctx = _context(
                AnswerGradingSettings(
                    threshold=0.7, fail_ease="hard", again_threshold=again_threshold
                )
            )
            AnswerGradingPlugin().on_enable(ctx)
            ctx.web._router.dispatch(
                build_message(
                    "answer_grading",
                    "rated",
                    {"ratio": 0.4, "hasGood": True, "hasBad": True, "hasMiss": False},
                ),
                None,
            )
            assert ctx.ease.compute_ease(fake_mw.card, 3) == expected, again_threshold

    def test_an_again_band_set_to_no_leaves_the_users_own_press_alone(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(
            AnswerGradingSettings(
                threshold=0.7, again_threshold=0.5, again_ease="no", fail_ease="hard"
            )
        )
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.4, "hasGood": True, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

        assert ctx.ease.compute_ease(fake_mw.card, 3) == 3

    def test_a_fail_set_to_no_leaves_the_users_own_press_alone(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(
            AnswerGradingSettings(threshold=0.7, pass_ease="good", fail_ease="no")
        )
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.4, "hasGood": True, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

        # 3 in, 3 out: nothing was staged, so the grade the reviewer asked for stands.
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 3

    def test_settings_stored_without_the_field_still_grade(self, fake_mw):
        # PersistedModel is extra="allow", so a config written before this field exists loads
        # fine — and a plugin that raised on the first review after an upgrade would be a worse
        # bug than a default.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        plugin = AnswerGradingPlugin()
        # Simulate the older shape by removing the attributes the plugin reads with getattr.
        del ctx.settings.__dict__["fail_ease"]
        del ctx.settings.__dict__["again_ease"]
        plugin.on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.4, "hasGood": True, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2  # the old behaviour: Hard

    def test_empty_no_markup_forces_hard_and_logs_empty(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="good"))
        AnswerGradingPlugin().on_enable(ctx)
        # ratio 0 with no markup spans (the JS empty case).
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.0, "hasGood": False, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2  # forced Hard
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_EMPTY)]

    @pytest.mark.parametrize(
        ("case_sensitive", "ease", "logged"),
        [(True, EASE_HARD, RESULT_MISS), (False, EASE_GOOD, RESULT_GOOD)],
    )
    def test_where_case_does_not_count_the_caseless_measure_grades(
        self, fake_mw, case_sensitive, ease, logged
    ):
        # "thursday" for "Thursday" at a pass mark of 1.0: wrong by Anki's marks, right
        # caselessly.
        ctx = _context(
            AnswerGradingSettings(threshold=1.0, case_sensitive=case_sensitive)
        )
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {
                    "ratio": 0.875,
                    "hasGood": True,
                    "hasBad": True,
                    "hasMiss": True,
                    "caseless": {
                        "ratio": 1.0,
                        "hasGood": True,
                        "hasBad": False,
                        "hasMiss": False,
                    },
                },
            ),
            None,
        )

        assert ctx.ease.compute_ease(fake_mw.card, 3) == ease
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, logged)]

    def test_case_counts_by_default(self):
        assert AnswerGradingSettings().case_sensitive
        assert "case_sensitive" not in AnswerGradingSettings().dict()

    def test_auto_answer_no_stages_nothing_but_logs(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7, pass_ease="no"))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.95, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        # Pass with auto_answer=no: nothing staged, the user's press stands.
        assert ctx.ease.compute_ease(fake_mw.card, 4) == 4
        # But the result is still logged.
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_GOOD)]

    def test_other_card_not_affected(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message("answer_grading", "rated", {"ratio": 0.95, "hasGood": True}),
            None,
        )
        other = FakeCard(id=999)
        assert ctx.ease.compute_ease(other, 3) == 3  # no pending ease for this card

    def test_question_clears_stale_pending(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        ctx.web._router.dispatch(
            build_message("answer_grading", "rated", {"ratio": 0.95, "hasGood": True}),
            None,
        )
        plugin._on_question(fake_mw.card)  # showing the question wipes staged ease
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 3

    def test_query_op_returns_attempts_and_unique(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        # Log two attempts for the same card; unique_last should collapse to the latest.
        for ratio, good, bad in ((0.4, True, True), (0.95, True, False)):
            ctx.web._router.dispatch(
                build_message(
                    "answer_grading",
                    "rated",
                    {"ratio": ratio, "hasGood": good, "hasBad": bad, "hasMiss": False},
                ),
                None,
            )

        _, res = ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "query",
                {"did": 7, "includeSubdecks": False, "startMs": 0, "endMs": 10**18},
            ),
            None,
        )
        assert res["ok"] is True
        assert res["data"]["attempts"]["total"] == 2
        assert res["data"]["unique_last"]["total"] == 1
        assert res["data"]["unique_last"]["good"] == 1  # latest was good

    def test_get_current_did_op(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        _, res = ctx.web._router.dispatch(
            build_message("answer_grading", "get_current_did", {}), None
        )
        assert res == {"ok": True, "did": 7}

    def test_session_open_ms_recorded_on_state_change(self, fake_mw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        # No session yet.
        _, before = ctx.web._router.dispatch(
            build_message("answer_grading", "get_session_open_ms", {"did": 7}), None
        )
        assert before == {"ok": True, "openMs": 0}
        # Entering review records the open time.
        plugin._on_state_change("review", "deckBrowser")
        _, after = ctx.web._router.dispatch(
            build_message("answer_grading", "get_session_open_ms", {"did": 7}), None
        )
        assert after["ok"] is True and after["openMs"] > 0

    def test_disable_fully_tears_down(self, fake_mw, gui_hooks):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        ctx.web._router.dispatch(
            build_message("answer_grading", "rated", {"ratio": 0.95, "hasGood": True}),
            None,
        )
        assert plugin._staged  # staged
        plugin.on_disable(ctx)
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 3  # transformer removed
        assert not plugin._staged  # cleared
        assert ctx.web.collect_js("answer") == ""  # asset removed
        # Every handler op removed.
        for op in (
            "rated",
            "query",
            "get_current_did",
            "get_session_open_ms",
            "dbg",
            "choice_query",
        ):
            handled, _ = ctx.web._router.dispatch(
                build_message("answer_grading", op, {}), None
            )
            assert handled is False
        assert ctx.answers._subscribers == {}  # no longer told of answers
        assert gui_hooks.reviewer_did_show_question.count() == 0
        assert gui_hooks.state_did_change.count() == 0
        assert gui_hooks.webview_did_inject_style_into_page.count() == 0


def _choice_rows(conn: sqlite3.Connection):
    conn_rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE name = 'answer_grading_choice_log'"
    ).fetchall()
    if not conn_rows:
        return []
    return conn.execute(
        "SELECT cid, kind, correct, total FROM answer_grading_choice_log ORDER BY id"
    ).fetchall()


class TestTheChoiceSection:
    """A pick or a quiz arrives as a core answer event (ADR-094)."""

    @staticmethod
    def _enabled(**values):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(**values))
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        return ctx, plugin

    @staticmethod
    def _rated(ctx, ratio: float = 1.0):
        return ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": ratio, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )[1]

    def test_a_right_click_grades_good_from_the_choice_and_is_logged(self, fake_mw):
        ctx, _plugin = self._enabled()

        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)

        graded = ctx.ease.decide(fake_mw.card, 1, apply=False, ease_max=4)
        assert graded.final == EASE_GOOD
        assert graded.source is GradeSource.CHOICE
        assert _choice_rows(fake_mw.conn) == []  # a preview logs nothing
        ctx.ease.decide(fake_mw.card, 1, ease_max=4)  # the answer
        assert _choice_rows(fake_mw.conn) == [(42, "choice", 1, 1)]

    def test_a_quiz_reported_again_is_logged_once_and_graded_as_last_said(
        self, fake_mw
    ):
        ctx, _plugin = self._enabled()

        ctx.answers.publish(fake_mw.card, QUIZ, 1, 4, 1000)
        ctx.answers.publish(fake_mw.card, QUIZ, 4, 4, 2000)
        graded = ctx.ease.decide(fake_mw.card, 1, ease_max=4)

        assert graded.final == EASE_GOOD
        assert _choice_rows(fake_mw.conn) == [(42, "quiz", 4, 4)]

    def test_the_grade_goes_back_to_the_reporter(self, fake_mw):
        _ctx, plugin = self._enabled()

        assert plugin._on_answer(fake_mw.card, AnswerEvent(42, QUIZ, 1, 4)) == {
            "ease": EASE_AGAIN
        }
        assert plugin._on_answer(fake_mw.card, AnswerEvent(42, QUIZ, 0, 0)) == {
            "ease": None
        }

    def test_a_click_then_the_box_stages_and_logs_nothing_for_typing(self, fake_mw):
        ctx, plugin = self._enabled()
        ctx.answers.publish(fake_mw.card, CHOICE, 0, 1, 900)

        reply = self._rated(ctx, 1.0)  # the pick typed into the hidden box

        assert reply["skipped"] == "chose"
        tables = {
            row[0] for row in fake_mw.conn.execute("SELECT name FROM sqlite_master")
        }
        assert "answer_grading_typed_log" not in tables  # nothing was logged
        measured = plugin._transform(fake_mw.card, 3, apply=False)
        assert measured == EASE_AGAIN and measured.source is GradeSource.CHOICE

    def test_the_choice_ignores_a_typed_and_spoken_penalty(self, fake_mw):
        ctx, plugin = self._enabled()
        hint = HelpPenalty(0.5, {GradeSource.TYPED, GradeSource.SPOKEN}, "hint")
        ctx.ease.declare("hint", fake_mw.card, hint)

        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)

        assert plugin._transform(fake_mw.card, 3, apply=False).score == 1.0

    def test_a_wrong_choice_takes_a_reward_and_is_hard(self, fake_mw):
        # ADR-112: a Level-2 reward of 50% lifts a wrong pick (0) to 0.5, the Hard mark.
        ctx, plugin = self._enabled()
        reward = DifficultyReward(0.5, {GradeSource.CHOICE}, "Level 2")
        ctx.ease.declare("stages", fake_mw.card, reward)

        ctx.answers.publish(fake_mw.card, CHOICE, 0, 1, 900)

        measured = plugin._transform(fake_mw.card, 3, apply=False)
        assert measured == EASE_HARD and measured.score == 0.5
        assert measured.adjusted.steps == (("Level 2", 0.5),)

    def test_typing_reads_the_help_penalty_and_says_typed(self, fake_mw):
        ctx, plugin = self._enabled()
        hint = HelpPenalty(0.2, {GradeSource.TYPED}, "hint")
        ctx.ease.declare("hint", fake_mw.card, hint)

        self._rated(ctx, 1.0)

        measured = plugin._transform(fake_mw.card, 3, apply=False)
        assert measured.score == pytest.approx(0.8)
        assert measured.source is GradeSource.TYPED
        assert measured.adjusted.raw == 1.0

    def test_a_quiz_that_asked_nothing_leaves_the_press(self, fake_mw):
        ctx, _plugin = self._enabled()

        ctx.answers.publish(fake_mw.card, QUIZ, 0, 0, 0)

        assert ctx.ease.decide(fake_mw.card, 4, apply=False, ease_max=4).final == 4
        assert _choice_rows(fake_mw.conn) == []

    def test_the_choice_bands_follow_the_settings(self, fake_mw):
        ctx, plugin = self._enabled(choice_good_from=1.0, choice_slow_seconds=0)

        ctx.answers.publish(fake_mw.card, QUIZ, 9, 10, 1000)

        assert plugin._transform(fake_mw.card, 3, apply=False) == EASE_HARD

    def test_the_describer_says_the_choice_then_the_quiz(self, fake_mw, monkeypatch):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "question")
        ctx, _plugin = self._enabled()

        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)
        (choice,) = ctx.ease.describe_all(fake_mw.card)
        ctx.answers.publish(fake_mw.card, QUIZ, 1, 2, 900)
        (quiz,) = ctx.ease.describe_all(fake_mw.card)

        assert (choice.label, choice.state) == ("Choice", "measured: Good")
        assert (quiz.label, quiz.state) == ("Quiz", "measured: Hard")

    @pytest.mark.parametrize(
        ("front", "back", "state"),
        [
            ('pycmd("omnia:answer:quiz:1:2")', "{{FrontSide}}", "no quiz score"),
            ("<textarea></textarea>", 'pycmd("omnia:answer:quiz:2:3")', "waiting"),
        ],
    )
    def test_turned_over_it_waits_only_for_a_quiz_on_the_back(
        self, fake_mw, monkeypatch, front, back, state
    ):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "answer")
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda _card: (front, back)
        )
        ctx, _plugin = self._enabled()

        (status,) = ctx.ease.describe_all(fake_mw.card)

        assert status.state.startswith(state)

    def test_a_new_question_forgets_the_choice(self, fake_mw, gui_hooks):
        ctx, plugin = self._enabled()
        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)

        gui_hooks.reviewer_did_show_question.fire(fake_mw.card)

        assert plugin._transform(fake_mw.card, 3, apply=False) is None

    def test_the_choice_tab_reads_the_log(self, fake_mw):
        ctx, _plugin = self._enabled()
        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)
        ctx.ease.decide(fake_mw.card, 3, ease_max=4)

        _, reply = ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "choice_query",
                {"did": 7, "startMs": 0, "endMs": 10**15},
            ),
            None,
        )

        assert reply["ok"] is True
        assert reply["data"]["answers"] == 1 and reply["data"]["accuracy"] == 100.0

    def test_the_choice_tab_refuses_a_query_without_its_window(self, fake_mw):
        ctx, _plugin = self._enabled()

        _, reply = ctx.web._router.dispatch(
            build_message("answer_grading", "choice_query", {"did": 7}), None
        )

        assert reply["ok"] is False


class TestStatsInjector:
    def test_inject_evals_assets_into_webview(self, tmp_path):
        from omnia.gui.grading.answer_grading.stats_injector import StatsInjector

        evals: list[str] = []
        webview = types.SimpleNamespace(eval=evals.append)
        StatsInjector(_WEB_DIR).inject(webview)
        joined = "\n".join(evals)
        assert "__TA_HTML_TEMPLATE" in joined  # template stashed
        assert "ta-card" in joined  # html template content present
        assert "__TA_BOOTED" in joined  # panel JS ran

    def test_missing_assets_logged_not_raised(self, tmp_path):
        from omnia.gui.grading.answer_grading.stats_injector import StatsInjector

        webview = types.SimpleNamespace(eval=lambda _js: None)
        # tmp_path has no assets: inject must swallow the OSError.
        StatsInjector(tmp_path).inject(webview)


class TestTheOptionalBandsAreNotWrittenUntilUsed:
    """These settings live in the SYNCED collection blob, so a new key reaches every device.

    A profile that has not touched the Again or Easy band must serialize byte-identically to
    one from before those keys existed — the same discipline `SmartNotesSettings` applies to its
    own never-set keys.
    """

    def _settings(self, **kw):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        return AnswerGradingSettings(**kw)

    def test_an_untouched_profile_writes_neither_key(self):
        stored = self._settings().dict()

        for key in ("high_threshold", "high_ease", "again_threshold", "again_ease"):
            assert key not in stored, key

    def test_a_pre_feature_blob_round_trips_unchanged(self):
        before = {
            "threshold": 0.8,
            "pass_ease": "no",
            "fail_ease": "hard",
            "show_stats": True,
        }

        after = self._settings(**before).dict()

        assert after == before

    def test_turning_it_on_does_write_it(self):
        stored = self._settings(high_threshold=0.95).dict()

        assert stored["high_threshold"] == 0.95

    def test_choosing_the_default_high_ease_is_still_a_choice(self):
        """Pruned on "never set", not on "equal to the default".

        Keying the prune on the value would delete exactly the choice of a user who picked
        `easy` deliberately, the moment `easy` is the shipped default.
        """
        stored = self._settings(high_ease="easy").dict()

        assert stored["high_ease"] == "easy"

    def test_choosing_the_default_again_ease_is_still_a_choice(self):
        assert self._settings(again_ease="again").dict()["again_ease"] == "again"

    def test_an_again_mark_is_written_once_set(self):
        assert self._settings(again_threshold=0.4).dict()["again_threshold"] == 0.4

    def test_it_survives_the_round_trip_back(self):
        stored = self._settings(
            high_threshold=0.95, high_ease="no", again_ease="no"
        ).dict()
        again = self._settings(**stored)

        assert (again.high_threshold, again.high_ease, again.again_ease) == (
            0.95,
            "no",
            "no",
        )


class TestTheBandsReachTheGrader:
    """End to end through the plugin, because `GradingBands` being right proves nothing alone.

    `on_enable` reads the settings into the plugin and `_on_rated` grades with them. A version
    that never read the optional cutoffs would leave every answer graded by the pass mark, and
    a test that calls `GradingBands` directly cannot tell — the logic would be perfect and the
    feature inert.
    """

    def _graded(self, fake_mw, ratio, **settings):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(**settings))
        AnswerGradingPlugin().on_enable(ctx)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": ratio, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )
        # The ease the grading bar would actually apply for a Good press.
        return ctx.ease.compute_ease(fake_mw.card, 3)

    def _bands(self):
        return dict(
            threshold=0.8,
            again_threshold=0.8,
            pass_ease="good",
            high_threshold=0.95,
            high_ease="easy",
        )

    def test_a_scraped_pass_gets_the_middle_band(self, fake_mw):
        assert self._graded(fake_mw, 0.85, **self._bands()) == EASE_GOOD

    def test_a_nearly_perfect_answer_gets_the_top_band(self, fake_mw):
        assert (
            self._graded(fake_mw, 0.97, **self._bands()) == EASE_EASY
        ), "the second cutoff never reached the grader"

    def test_a_miss_still_gets_the_fail_band(self, fake_mw):
        assert self._graded(fake_mw, 0.4, **self._bands()) == EASE_AGAIN

    def test_the_help_penalty_lowers_the_score_first(self, fake_mw):
        # ADR-094: a hint shown costs its share of the score before it meets the bands; the
        # lowered score is graded and carried by the measured ease.
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(**self._bands()))
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        hint = HelpPenalty(0.1, {GradeSource.TYPED}, "hint")
        ctx.ease.declare("hint", fake_mw.card, hint)
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 1.0, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )

        measured = plugin._transform(fake_mw.card, 3, apply=False)
        assert measured == EASE_GOOD and measured.score == 0.9
        assert measured.source is GradeSource.TYPED

    def test_a_profile_without_the_second_cutoff_is_unchanged(self, fake_mw):
        # The stored shape of every existing profile: the two new keys are simply absent.
        graded = self._graded(fake_mw, 0.97, threshold=0.8, pass_ease="good")

        assert graded == EASE_GOOD


class TestOverdueGuardWeighsATypedGrade:
    """Both plugins on one pipeline, as in Anki: the typed grade carries its accuracy."""

    def _both(self, fake_mw, monkeypatch):
        from omnia.core.system import anki_compat
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
        from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

        # A 10-day card reviewed 30 days late: overdue by any setting.
        day_ms = 86_400_000
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, e: 86_400
        )
        monkeypatch.setattr("time.time", lambda: 40 * day_ms / 1000)
        fake_mw.card.ivl = 10

        ctx = _context(
            AnswerGradingSettings(
                threshold=0.7,
                high_threshold=0.95,
                high_ease="easy",
                again_threshold=0.4,
            )
        )
        AnswerGradingPlugin().on_enable(ctx)
        guard = types.SimpleNamespace(
            settings=OverdueGuardSettings(force_again_after_days=0), ease=ctx.ease
        )
        OverdueGuardPlugin().on_enable(guard)
        return ctx

    def _rate(self, ctx, ratio):
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": ratio, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )

    def test_a_perfect_answer_on_an_overdue_card_stays_easy(self, fake_mw, monkeypatch):
        ctx = self._both(fake_mw, monkeypatch)
        self._rate(ctx, 1.0)
        assert (
            ctx.ease.compute_ease(fake_mw.card, 3, apply=False) == EASE_EASY
        )  # the label
        assert ctx.ease.compute_ease(fake_mw.card, 3) == EASE_EASY

    def test_an_overdue_card_nobody_typed_is_still_capped(self, fake_mw, monkeypatch):
        ctx = self._both(fake_mw, monkeypatch)
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2

    def test_a_typed_answer_stands_even_under_a_perfect_score(
        self, fake_mw, monkeypatch
    ):
        # ADR-094: a typed answer is a trusted source by default, whatever its score.
        ctx = self._both(fake_mw, monkeypatch)
        self._rate(ctx, 0.96)
        assert ctx.ease.compute_ease(fake_mw.card, 3) == EASE_EASY

    def test_a_late_choice_is_lowered_to_hard(self, fake_mw, monkeypatch):
        # A choice is not trusted by default: its Good becomes Hard on a late card.
        ctx = self._both(fake_mw, monkeypatch)
        ctx.answers.publish(fake_mw.card, CHOICE, 1, 1, 900)
        assert ctx.ease.compute_ease(fake_mw.card, 3) == EASE_HARD

    def test_the_measured_grade_carries_the_accuracy(self, fake_mw):
        from omnia.core.reviewer.ease_pipeline import MeasuredEase
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        ctx = _context(AnswerGradingSettings(threshold=0.7))
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        self._rate(ctx, 0.82)

        measured = plugin._transform(fake_mw.card, 3, apply=False)
        assert isinstance(measured, MeasuredEase)
        assert (int(measured), measured.score) == (3, 0.82)
        assert plugin._transform(fake_mw.card, 3).score == 0.82  # the real answer too


class TestTypingStatus:
    """What the bands say about one card, for the grading-status label."""

    def _status(self, *, box=True, ratio=None, **bands):
        return GradingBands(**bands).status(
            "answer_grading", "Answer Grading", has_typing_box=box, ratio=ratio
        )

    def test_a_card_without_a_typing_box_is_not_graded(self):
        status = self._status(box=False)
        assert status.applies is False
        assert status.state == "will not apply"

    def test_before_the_answer_it_is_on(self):
        status = self._status(threshold=0.7)
        assert (status.applies, status.label, status.state) == (True, "Typing", "on")
        assert "pass mark 70%" in status.reason

    def test_once_measured_it_says_the_band(self):
        status = self._status(ratio=0.5)
        assert status.state == "measured: Hard"
        assert status.reason.startswith("50% typed correctly")

    def test_a_band_switched_off_leaves_the_press(self):
        status = self._status(ratio=0.5, fail_ease="no")
        assert status.applies is False
        assert status.state == "band off"


def _typed_card(cid=42, qfmt="{{Front}} {{type:Back}}"):
    return types.SimpleNamespace(id=cid, template=lambda: {"qfmt": qfmt, "afmt": ""})


class TestTypedAccuracyDescriber:
    def _rate(self, ctx, ratio):
        ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": ratio, "hasGood": True, "hasBad": True, "hasMiss": False},
            ),
            None,
        )

    def test_the_status_follows_the_measurement(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        card = _typed_card()

        assert ctx.ease.describe_all(card)[0].state == "on"
        self._rate(ctx, 0.5)
        assert ctx.ease.describe_all(card)[0].state == "measured: Hard"

    def test_a_card_without_a_typing_box(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        [status] = ctx.ease.describe_all(_typed_card(qfmt="{{Front}}"))
        assert status.applies is False

    def test_a_measurement_is_announced(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        heard: list = []
        ctx.ease.add_status_listener("probe", lambda: heard.append(True))

        self._rate(ctx, 0.9)
        assert heard == [True]

    def test_the_answer_consumes_the_explanation_with_the_grade(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        card = _typed_card()
        self._rate(ctx, 0.5)

        ctx.ease.compute_ease(card, 3)  # the real answer
        assert ctx.ease.describe_all(card)[0].state == "on"

    def test_disable_removes_the_describer(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        plugin.on_disable(ctx)
        assert ctx.ease.describe_all(_typed_card()) == []

    def test_a_new_question_clears_a_stale_measurement_and_says_so(
        self, fake_mw, gui_hooks
    ):
        # The web injector describes the question BEFORE this hook clears, so the clear is
        # announced for a redraw.
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        heard: list = []
        ctx.ease.add_status_listener("probe", lambda: heard.append(True))
        self._rate(ctx, 0.5)  # measured, never answered through the pipeline
        heard.clear()

        gui_hooks.reviewer_did_show_question.fire(_typed_card())

        assert ctx.ease.describe_all(_typed_card())[0].state == "on"
        assert heard == [True]
        gui_hooks.reviewer_did_show_question.fire(_typed_card())
        assert heard == [True]  # nothing cleared, nothing to say

    def test_leaving_the_reviewer_drops_the_measurement(self, fake_mw, gui_hooks):
        ctx = _context(AnswerGradingSettings())
        AnswerGradingPlugin().on_enable(ctx)
        self._rate(ctx, 0.5)

        gui_hooks.reviewer_will_end.fire()

        assert ctx.ease.describe_all(_typed_card())[0].state == "on"
        assert ctx.ease.compute_ease(fake_mw.card, 3) == 3  # nothing staged either


class TestPerNoteType:
    """A note type's own pass mark grades its cards (ADR-090)."""

    @staticmethod
    def _enabled():
        import dataclasses

        from omnia.core.components.config.note_types import OVERRIDES_KEY
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        section = {
            "threshold": 0.7,
            OVERRIDES_KEY: {
                "42": {
                    "name": "Spelling",
                    "values": {"threshold": 0.9},
                    "cards": {"Easy one": {"values": {"threshold": 0.5}}},
                }
            },
        }
        ctx = dataclasses.replace(
            _context(AnswerGradingSettings(threshold=0.7)),
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        return plugin, ctx

    @staticmethod
    def _card(note_type_id: int, template: str = "Card 1"):
        return types.SimpleNamespace(
            id=1,
            note_type=lambda: {"id": note_type_id},
            template=lambda: {"name": template},
        )

    def test_a_cards_own_pass_mark_wins(self):
        plugin, _ctx = self._enabled()

        assert plugin._bands_for(self._card(42, "Easy one")).ease_for(0.6) == 3
        assert plugin._bands_for(self._card(42)).ease_for(0.6) == 2

    def test_ease_for_uses_the_note_types_pass_mark(self):
        plugin, _ctx = self._enabled()

        assert plugin._bands_for(self._card(42)).ease_for(0.8) == 2  # under 90%: Hard
        assert plugin._bands_for(self._card(7)).ease_for(0.8) == 3  # over 70%: Good

    def test_a_typed_answer_is_staged_with_the_note_types_grade(self, fake_mw):
        _plugin, ctx = self._enabled()
        fake_mw.card.note_type = lambda: {"id": 42}

        ctx.web._router.dispatch(
            build_message("answer_grading", "rated", {"ratio": 0.8, "hasGood": True}),
            None,
        )

        assert ctx.ease.compute_ease(fake_mw.card, 3) == 2


class TestSwitchedOff:
    """A note type or card switched off grades and logs nothing; its settings are kept."""

    _OFF = {"5": {"name": "Quiz", "values": {}, "enabled": False}}

    @staticmethod
    def _enabled(overrides):
        import dataclasses

        from omnia.core.components.config.note_types import OVERRIDES_KEY
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        section = {OVERRIDES_KEY: overrides}
        config = types.SimpleNamespace(raw_section=lambda _id: section)
        ctx = dataclasses.replace(
            _context(AnswerGradingSettings(threshold=0.7, pass_ease="good")),
            config=config,
        )
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        return ctx, plugin

    @staticmethod
    def _of(card, note_type_id: int):
        card.note_type = lambda: {"id": note_type_id}
        return card

    @staticmethod
    def _rated(ctx):
        return ctx.web._router.dispatch(
            build_message(
                "answer_grading",
                "rated",
                {"ratio": 0.95, "hasGood": True, "hasBad": False, "hasMiss": False},
            ),
            None,
        )[1]

    def test_a_typed_answer_there_stages_and_logs_nothing(self, fake_mw):
        ctx, plugin = self._enabled(self._OFF)
        card = self._of(fake_mw.card, 5)

        assert self._rated(ctx) == {"ok": True, "skipped": "off"}
        assert ctx.ease.compute_ease(card, 1) == 1  # the learner's own press stands
        tables = {
            row[0] for row in fake_mw.conn.execute("SELECT name FROM sqlite_master")
        }
        assert "answer_grading_typed_log" not in tables
        plugin.on_disable(ctx)

    def test_a_choice_there_grades_nothing(self, fake_mw):
        ctx, plugin = self._enabled(self._OFF)
        card = self._of(fake_mw.card, 5)

        assert plugin._on_answer(card, AnswerEvent(42, QUIZ, 4, 4)) == {"ease": None}
        ctx.answers.publish(card, CHOICE, 1, 1, 900)
        assert ctx.ease.decide(card, 1, ease_max=4).final == 1
        assert _choice_rows(fake_mw.conn) == []
        plugin.on_disable(ctx)

    def test_its_status_is_off_here(self, fake_mw):
        ctx, plugin = self._enabled(self._OFF)

        status = plugin._status(self._of(fake_mw.card, 5))
        assert (status.applies, status.state) == (False, "off here")
        plugin.on_disable(ctx)

    def test_another_note_type_grades_as_before(self, fake_mw):
        ctx, plugin = self._enabled(self._OFF)
        card = self._of(fake_mw.card, 6)

        assert self._rated(ctx) == {"ok": True}
        assert ctx.ease.compute_ease(card, 1) == 3
        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_GOOD)]
        plugin.on_disable(ctx)

    def test_a_card_switched_off_under_an_on_note_type(self, fake_mw):
        overrides = {
            "5": {
                "name": "Quiz",
                "values": {},
                "cards": {"Reverse": {"values": {}, "enabled": False}},
            }
        }
        ctx, plugin = self._enabled(overrides)
        card = self._of(fake_mw.card, 5)
        card.template = lambda: {"name": "Reverse"}

        assert self._rated(ctx) == {"ok": True, "skipped": "off"}
        card.template = lambda: {"name": "Forward"}
        assert self._rated(ctx) == {"ok": True}
        plugin.on_disable(ctx)

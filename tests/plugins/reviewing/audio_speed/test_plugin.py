"""The plugin's glue: what enable registers, what a shortcut does, what disable leaves.

Anki is stubbed (``conftest``), so ``anki_compat`` is monkeypatched at the seam and the web
injector is a recorder. What these pin is the CONTRACT the reported bug was about: the rate is
pushed on every render of BOTH sides, it reaches mpv AND the webview, it is remembered, and a
machine where mpv is not the player still gets the HTML half without a crash.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.audio_speed import (
    AudioSpeedPlugin,
)
from omnia.plugins.reviewing.audio_speed.config import AudioSpeedSettings


class _Web:
    """Records the injector calls a plugin makes; nothing is rendered."""

    def __init__(self) -> None:
        self.assets: dict[str, WebAsset] = {}
        self.dynamic: dict[str, dict] = {}
        self.removed: list[str] = []

    def add_asset(self, plugin_id, asset):
        self.assets[plugin_id] = asset

    def add_dynamic(self, plugin_id, *, on_question=None, on_answer=None):
        self.dynamic[plugin_id] = {"question": on_question, "answer": on_answer}

    def add_handler(self, *_a, **_k):
        pass

    def remove(self, plugin_id):
        self.removed.append(plugin_id)
        self.assets.pop(plugin_id, None)
        self.dynamic.pop(plugin_id, None)


class _Config:
    def __init__(self) -> None:
        self.writes: list[tuple[str, dict]] = []
        self.section: dict = {}

    def raw_section(self, _section):
        return self.section

    def update_section(self, section, values):
        self.writes.append((section, dict(values)))
        self.section = {**self.section, **values}


def _ctx(web=None, config=None, **overrides):
    settings = AudioSpeedSettings(**overrides)
    return SimpleNamespace(
        plugin_id="audio_speed",
        settings=settings,
        web=web if web is not None else _Web(),
        config=config if config is not None else _Config(),
        log=None,
    )


@pytest.fixture
def anki(monkeypatch):
    """Stub the four anki_compat seams and record every call."""
    rec = SimpleNamespace(
        mpv=[], evals=[], tooltips=[], actions=[], removed=[], mpv_ok=True
    )

    def set_mpv_speed(rate):
        rec.mpv.append(rate)
        return rec.mpv_ok

    def add_action(label, callback, *, shortcut=None, listed=True):
        # Keys only: the Tools menu never lists them.
        assert listed is False
        action = SimpleNamespace(label=label, callback=callback, shortcut=shortcut)
        rec.actions.append(action)
        return action

    monkeypatch.setattr(anki_compat, "set_mpv_speed", set_mpv_speed)
    monkeypatch.setattr(anki_compat, "reviewer_eval", rec.evals.append)
    monkeypatch.setattr(anki_compat, "show_tooltip", rec.tooltips.append)
    monkeypatch.setattr(anki_compat, "add_tools_menu_action", add_action)
    monkeypatch.setattr(anki_compat, "remove_tools_menu_action", rec.removed.append)
    # A card is on screen unless a test closes the reviewer (``rec.card = None``).
    rec.card = object()
    monkeypatch.setattr(anki_compat, "current_card", lambda: rec.card)
    # Nothing else holds a shortcut unless a test says so.
    rec.taken = {}
    monkeypatch.setattr(
        anki_compat, "shortcut_already_taken", lambda s, **_k: rec.taken.get(s, [])
    )
    return rec


def _action(rec, label):
    return next(a for a in rec.actions if a.label == label)


class TestEnable:
    def test_injects_the_applier_on_both_sides(self, anki):
        web = _Web()
        AudioSpeedPlugin().on_enable(_ctx(web=web))

        asset = web.assets["audio_speed"]
        assert asset.question_js == asset.answer_js == AudioSpeedPlugin.build_speed_js()
        assert "__omniaAudioSpeed" in asset.question_js

    def test_pushes_the_current_rate_on_every_render_of_both_sides(self, anki):
        """The half the old add-on lacked: the answer side's fresh elements get the rate."""
        web = _Web()
        AudioSpeedPlugin().on_enable(_ctx(web=web, rate=1.7))

        providers = web.dynamic["audio_speed"]
        assert providers["question"](None) == AudioSpeedPlugin.push_rate_js(1.7)
        assert providers["answer"](None) == AudioSpeedPlugin.push_rate_js(1.7)

    def test_sets_mpv_once_on_enable_to_the_remembered_rate(self, anki):
        AudioSpeedPlugin().on_enable(_ctx(rate=1.7))
        assert anki.mpv == [1.7]

    def test_registers_every_action_with_the_configured_shortcuts(self, anki):
        AudioSpeedPlugin().on_enable(_ctx())
        by_label = {a.label: a.shortcut for a in anki.actions}
        assert by_label == {
            "Omnia · Audio: speed up": "]",
            "Omnia · Audio: slow down": "[",
            "Omnia · Audio: reset speed": "Ctrl+]",
            "Omnia · Audio: speed up (front side)": "Alt+]",
            "Omnia · Audio: slow down (front side)": "Alt+[",
            "Omnia · Audio: speed up (back side)": "Shift+]",
            "Omnia · Audio: slow down (back side)": "Shift+[",
        }

    def test_remember_off_still_starts_at_the_rates_as_set(self, anki):
        # "Remember" decides whether a shortcut writes back, not where a session starts.
        web = _Web()
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, rate=2.5, answer_rate=0.8, remember_rate=False)
        )
        assert anki.mpv == [2.5]
        assert web.dynamic["audio_speed"]["answer"](None) == (
            AudioSpeedPlugin.push_rate_js(0.8)
        )

    def test_a_stored_rate_outside_the_bounds_is_clamped_on_start(self, anki):
        AudioSpeedPlugin().on_enable(_ctx(rate=4.0, max_rate=2.0))
        assert anki.mpv == [2.0]


class TestShortcuts:
    def test_speed_up_reaches_mpv_the_webview_the_tooltip_and_the_config(self, anki):
        web, config = _Web(), _Config()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(web=web, config=config, rate=1.0, step=0.25))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert anki.mpv[-1] == 1.25
        assert anki.evals[-1] == AudioSpeedPlugin.push_rate_js(1.25)
        assert anki.tooltips[-1] == "Audio speed 1.25×"
        assert config.writes[-1] == (
            "audio_speed",
            {"rate": 1.25, "answer_rate": 1.25},
        )
        # and the NEXT render of either side carries the new rate
        assert web.dynamic["audio_speed"]["answer"](
            None
        ) == AudioSpeedPlugin.push_rate_js(1.25)

    def test_slow_down_and_reset(self, anki):
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(rate=1.0, step=0.5))

        _action(anki, "Omnia · Audio: slow down").callback(False)
        assert anki.mpv[-1] == 0.5
        _action(anki, "Omnia · Audio: reset speed").callback(False)
        assert anki.mpv[-1] == 1.0
        assert anki.tooltips[-1] == "Audio speed 1×"

    def test_remember_off_never_writes_the_config(self, anki):
        config = _Config()
        AudioSpeedPlugin().on_enable(_ctx(config=config, remember_rate=False))
        _action(anki, "Omnia · Audio: speed up").callback(False)
        assert config.writes == []

    def test_tooltip_can_be_silenced(self, anki):
        AudioSpeedPlugin().on_enable(_ctx(show_tooltip=False))
        _action(anki, "Omnia · Audio: speed up").callback(False)
        assert anki.tooltips == []

    def test_the_persisted_write_carries_only_the_two_rates(self, anki):
        """ADR-010: write only what changed, never the whole section."""
        config = _Config()
        AudioSpeedPlugin().on_enable(_ctx(config=config, answer_rate=1.0))
        _action(anki, "Omnia · Audio: speed up").callback(False)
        section, values = config.writes[-1]
        assert section == "audio_speed" and set(values) == {"rate", "answer_rate"}


class TestWithoutMpv:
    """Qt player chosen, or a Windows install without mpv: the HTML half must still work."""

    def test_no_crash_and_the_webview_still_gets_the_rate(self, anki):
        anki.mpv_ok = False
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(rate=1.0, step=0.5))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert anki.evals[-1] == AudioSpeedPlugin.push_rate_js(1.5)

    def test_the_tooltip_says_why_only_html_audio_changed(self, anki):
        anki.mpv_ok = False
        AudioSpeedPlugin().on_enable(_ctx(step=0.5))
        _action(anki, "Omnia · Audio: speed up").callback(False)
        assert "mpv is not the active player" in anki.tooltips[-1]

    def test_a_reviewer_eval_failure_is_swallowed(self, anki, monkeypatch):
        """Pressing ] before any card is up must not raise out of the Tools menu."""

        def boom(_js):
            raise RuntimeError("no reviewer")

        monkeypatch.setattr(anki_compat, "reviewer_eval", boom)
        AudioSpeedPlugin().on_enable(_ctx())
        _action(anki, "Omnia · Audio: speed up").callback(False)  # does not raise


class TestDisable:
    def test_removes_the_injector_entry_and_the_actions_and_resets_mpv(self, anki):
        web = _Web()
        plugin = AudioSpeedPlugin()
        ctx = _ctx(web=web, rate=2.0)
        plugin.on_enable(ctx)

        plugin.on_disable(ctx)

        assert web.removed == ["audio_speed"]
        assert "audio_speed" not in web.assets and "audio_speed" not in web.dynamic
        assert anki.removed == anki.actions
        assert anki.mpv[-1] == 1.0

    def test_it_hands_the_live_page_back_at_normal_speed(self, anki):
        # Dropping the injector entry only stops FUTURE renders from carrying a rate. The
        # applier already installed in the page on screen keeps forcing the old rate onto every
        # <audio> the template creates — the exact answer-side case this plugin exists to fix —
        # until the reviewer webview is rebuilt. Zero resets it to 1.0 and stands it down, so a
        # template that sets a rate of its own is not overridden by a disabled plugin either.
        plugin = AudioSpeedPlugin()
        ctx = _ctx(rate=2.0)
        plugin.on_enable(ctx)

        plugin.on_disable(ctx)

        assert anki.evals[-1] == AudioSpeedPlugin.push_rate_js(0.0)

    def test_a_shortcut_fired_after_disable_is_a_no_op(self, anki):
        plugin = AudioSpeedPlugin()
        ctx = _ctx()
        plugin.on_enable(ctx)
        up = _action(anki, "Omnia · Audio: speed up")
        plugin.on_disable(ctx)
        before = list(anki.mpv)

        up.callback(False)

        assert anki.mpv == before


class TestPersistence:
    def test_a_press_that_actually_moves_the_rate_is_saved(self, anki):
        config = _Config()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(
            _ctx(config=config, rate=1.0, answer_rate=1.0, step=0.1, max_rate=3.0)
        )

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert config.writes == [("audio_speed", {"rate": 1.1, "answer_rate": 1.1})]

    def test_a_press_at_the_ceiling_writes_nothing(self, anki):
        # Auto-repeat: holding the key at a bound clamps to the same rate over and over, and
        # every save is a collection-backed write that syncs. Nothing changed, so nothing is
        # written.
        config = _Config()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(
            _ctx(config=config, rate=3.0, answer_rate=3.0, step=0.1, max_rate=3.0)
        )

        for _ in range(5):
            _action(anki, "Omnia · Audio: speed up").callback(False)

        assert config.writes == []

    def test_rates_equal_to_the_stored_ones_are_not_written_again(self, anki):
        config = _Config()
        config.section = {"rate": 1.1, "answer_rate": 1.1}
        plugin = AudioSpeedPlugin()
        plugin.on_enable(
            _ctx(config=config, rate=1.0, answer_rate=1.0, step=0.1, max_rate=3.0)
        )

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert config.writes == []


class TestPushJs:
    def test_applies_when_the_applier_exists_and_parks_the_rate_when_it_does_not(self):
        js = AudioSpeedPlugin.push_rate_js(1.5)
        assert "S.apply(r)" in js
        assert "__omniaAudioSpeedPending=r" in js
        assert js.endswith("(1.5);")


#: One <audio> on the page that records every rate it is given (the fake DOM's selectors take
#: no comma lists, so the applier's ``audio,video`` query is answered by hand).
_MEDIA = """
var player = make(document.body, "audio");
var rates = [];
Object.defineProperty(player, "playbackRate", {
  get: function () { return this._rate || 1; },
  set: function (v) { rates.push(v); this._rate = v; },
});
document.querySelectorAll = function () { return [player]; };
"""


class TestTheApplierInThePage:
    """``speed.js`` and the per-render snippet, run in node in the injector's order."""

    @staticmethod
    def _render(rate: float) -> str:
        # The injector evals every static asset first, then the dynamic providers' snippets.
        return (
            AudioSpeedPlugin.build_speed_js()
            + "\n"
            + AudioSpeedPlugin.push_rate_js(rate)
        )

    def test_a_switched_off_card_never_hears_the_last_cards_rate(self, run_in_page):
        out = run_in_page(
            _MEDIA,
            self._render(1.5),
            "rates.length = 0;",
            self._render(0.0),
            "out.push(rates, window.__omniaAudioSpeed.off);",
        )
        assert out == [[1.0], True]

    def test_the_next_card_that_is_on_plays_its_rate_again(self, run_in_page):
        out = run_in_page(
            _MEDIA,
            self._render(0.0),
            self._render(1.5),
            "out.push(player.playbackRate, window.__omniaAudioSpeed.off);",
        )
        assert out == [1.5, False]

    def test_a_snippet_that_runs_first_is_parked_and_kept_off(self, run_in_page):
        out = run_in_page(
            _MEDIA,
            self._render(1.5),
            AudioSpeedPlugin.push_rate_js(0.0),
            AudioSpeedPlugin.build_speed_js(),
            "out.push(player.playbackRate, window.__omniaAudioSpeed.off);",
        )
        assert out == [1.0, True]


class TestPerSideSpeeds:
    """The two rates only become two speeds because each render adopts its own side's."""

    def test_each_side_renders_with_its_own_rate(self, anki):
        web = _Web()
        AudioSpeedPlugin().on_enable(_ctx(web=web, rate=1.5, answer_rate=2.0))
        dynamic = web.dynamic["audio_speed"]

        assert dynamic["question"](None) == AudioSpeedPlugin.push_rate_js(1.5)
        assert dynamic["answer"](None) == AudioSpeedPlugin.push_rate_js(2.0)

    def test_a_render_hands_its_side_rate_to_mpv_too(self, anki):
        web = _Web()
        AudioSpeedPlugin().on_enable(_ctx(web=web, rate=1.5, answer_rate=2.0))
        dynamic = web.dynamic["audio_speed"]

        dynamic["answer"](None)
        assert anki.mpv[-1] == 2.0
        dynamic["question"](None)
        assert anki.mpv[-1] == 1.5

    def test_a_front_only_press_leaves_the_back_alone(self, anki):
        web, config = _Web(), _Config()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.5)
        )

        _action(anki, "Omnia · Audio: speed up (front side)").callback(False)

        assert config.writes[-1] == ("audio_speed", {"rate": 1.5, "answer_rate": 1.0})
        assert web.dynamic["audio_speed"]["question"](
            None
        ) == AudioSpeedPlugin.push_rate_js(1.5)
        assert web.dynamic["audio_speed"]["answer"](
            None
        ) == AudioSpeedPlugin.push_rate_js(1.0)

    def test_a_back_only_press_while_the_question_shows_changes_nothing_audible_yet(
        self, anki
    ):
        # The stored rate moves, but only the side on screen can be made to sound different
        # now; the back side's new speed arrives with the flip.
        web = _Web()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(web=web, rate=1.0, answer_rate=1.0, step=0.5))
        web.dynamic["audio_speed"]["question"](None)

        _action(anki, "Omnia · Audio: speed up (back side)").callback(False)

        assert anki.mpv[-1] == 1.0
        assert anki.evals[-1] == AudioSpeedPlugin.push_rate_js(1.0)
        assert anki.tooltips[-1] == "Audio speed 1.5× (back)"
        assert web.dynamic["audio_speed"]["answer"](
            None
        ) == AudioSpeedPlugin.push_rate_js(1.5)

    def test_a_back_only_press_while_the_answer_shows_takes_effect_at_once(self, anki):
        web = _Web()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(web=web, rate=1.0, answer_rate=1.0, step=0.5))
        web.dynamic["audio_speed"]["answer"](None)

        _action(anki, "Omnia · Audio: speed up (back side)").callback(False)

        assert anki.mpv[-1] == 1.5
        assert anki.evals[-1] == AudioSpeedPlugin.push_rate_js(1.5)

    def test_the_plain_shortcut_keeps_a_gap_the_user_set(self, anki):
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(rate=1.0, answer_rate=2.0, step=0.5))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert anki.tooltips[-1] == "Audio speed — front 1.5×, back 2.5×"

    def test_reset_returns_both_sides(self, anki):
        config = _Config()
        plugin = AudioSpeedPlugin()
        plugin.on_enable(_ctx(config=config, rate=2.0, answer_rate=0.75))

        _action(anki, "Omnia · Audio: reset speed").callback(False)

        assert config.writes[-1] == ("audio_speed", {"rate": 1.0, "answer_rate": 1.0})


class TestUpgradeFromASingleRate:
    """A stored section written before the back side existed must not go quiet."""

    def test_a_stored_rate_with_no_answer_rate_is_adopted_by_both_sides(self, anki):
        web = _Web()
        # `_ctx(rate=...)` leaves answer_rate unset, which is exactly the pre-upgrade section.
        AudioSpeedPlugin().on_enable(_ctx(web=web, rate=1.75))
        dynamic = web.dynamic["audio_speed"]

        assert dynamic["question"](None) == AudioSpeedPlugin.push_rate_js(1.75)
        assert dynamic["answer"](None) == AudioSpeedPlugin.push_rate_js(1.75)

    def test_the_adopted_rate_is_written_out_immediately(self, anki):
        # Until the key exists the generic settings form shows the field's 1.0 default, and
        # saving that form would write the default over the speed the user is hearing.
        config = _Config()
        AudioSpeedPlugin().on_enable(_ctx(config=config, rate=1.75))
        assert config.writes == [("audio_speed", {"rate": 1.75, "answer_rate": 1.75})]

    def test_a_section_that_already_has_both_is_left_alone(self, anki):
        config = _Config()
        AudioSpeedPlugin().on_enable(_ctx(config=config, rate=1.75, answer_rate=1.0))
        assert config.writes == []

    def test_nothing_is_written_when_the_speed_is_not_remembered(self, anki):
        config = _Config()
        AudioSpeedPlugin().on_enable(
            _ctx(config=config, rate=1.75, remember_rate=False)
        )
        assert config.writes == []


class TestAShortcutSomethingElseAlreadyHolds:
    """Qt refuses a duplicate rather than resolving it, and the user hears nothing at all.

    Two actions carrying the same key sequence make it ambiguous, so NEITHER fires. There is
    no error, no menu reaction, no log — just a key that does nothing. The add-on this plugin
    replaces ships `]` and `[` as its own defaults, so anyone who enables this before removing
    it lands here, and enable time is the only moment there is to say so.
    """

    def test_it_names_the_key_and_who_holds_it(self, anki):
        anki.taken = {"]": ["Speed Up Audio"]}

        AudioSpeedPlugin().on_enable(_ctx())

        assert any("] is already used by Speed Up Audio" in t for t in anki.tooltips)

    def test_it_says_where_to_go(self, anki):
        anki.taken = {"[": ["Slow Down Audio"]}

        AudioSpeedPlugin().on_enable(_ctx())

        assert any("Tools → Add-ons" in t for t in anki.tooltips)

    def test_several_clashes_are_reported_together(self, anki):
        # One tooltip, not one per key: three in a row is a stack of popups over the deck list.
        anki.taken = {"]": ["Speed Up Audio"], "[": ["Slow Down Audio"]}

        AudioSpeedPlugin().on_enable(_ctx())

        clash = [t for t in anki.tooltips if "already used by" in t]
        assert len(clash) == 1
        assert "]" in clash[0] and "[" in clash[0]

    def test_nothing_is_said_when_the_keys_are_free(self, anki):
        AudioSpeedPlugin().on_enable(_ctx())

        assert not [t for t in anki.tooltips if "already used by" in t]

    def test_the_actions_are_registered_either_way(self, anki):
        # The plugin still binds them: the other add-on may be removed next, and a feature that
        # refused to install itself over a clash would then need a reload nobody would guess at.
        anki.taken = {"]": ["Speed Up Audio"]}

        AudioSpeedPlugin().on_enable(_ctx())

        assert len(anki.actions) == 7


class _StoredConfig(_Config):
    """A config whose section is stored, with a note type that has its own rates."""

    def __init__(self, section: dict) -> None:
        super().__init__()
        self.section = section


class TestPerNoteType:
    """A note type's or a card's own speeds (ADR-090, ADR-098): played there, kept there."""

    @staticmethod
    def _section() -> dict:
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        return {
            "rate": 1.0,
            "answer_rate": 1.0,
            "step": 0.25,
            OVERRIDES_KEY: {"42": {"name": "Listening", "values": {"rate": 1.5}}},
        }

    @staticmethod
    def _card(note_type_id: int):
        return SimpleNamespace(note_type=lambda: {"id": note_type_id})

    def test_the_question_rate_on_that_note_type_is_its_own(self, anki):
        web = _Web()
        config = _StoredConfig(self._section())
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0)
        )

        question = web.dynamic["audio_speed"]["question"]
        assert question(self._card(42)) == AudioSpeedPlugin.push_rate_js(1.5)
        assert question(self._card(7)) == AudioSpeedPlugin.push_rate_js(1.0)

    def test_a_shortcut_there_is_kept_in_the_note_types_entry(self, anki):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        web = _Web()
        config = _StoredConfig(self._section())
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.25)
        )
        web.dynamic["audio_speed"]["question"](self._card(42))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert config.writes[-1] == (
            "audio_speed",
            {
                OVERRIDES_KEY: {
                    "42": {
                        "name": "Listening",
                        "values": {"rate": 1.75, "answer_rate": 1.25},
                    }
                }
            },
        )

    def test_an_auto_repeat_at_the_stored_rates_writes_nothing(self, anki):
        # Held keys auto-repeat: a press that leaves the copy's rates where they are stored
        # (the maximum reached) must not rewrite it.
        web = _Web()
        section = self._section()
        config = _StoredConfig(section)
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.25)
        )
        web.dynamic["audio_speed"]["question"](self._card(42))
        for _ in range(30):
            _action(anki, "Omnia · Audio: speed up").callback(False)
        writes = len(config.writes)
        _action(anki, "Omnia · Audio: speed up").callback(False)
        assert len(config.writes) == writes

    @staticmethod
    def _carded_card(template: str):
        return SimpleNamespace(
            note_type=lambda: {"id": 42}, template=lambda: {"name": template}
        )

    def _carded_section(self) -> dict:
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        section = self._section()
        section[OVERRIDES_KEY]["42"]["cards"] = {
            "word2mean": {"values": {"rate": 0.75, "answer_rate": 1.0}}
        }
        return section

    def test_a_card_of_its_own_plays_its_rate(self, anki):
        web = _Web()
        config = _StoredConfig(self._carded_section())
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0)
        )
        question = web.dynamic["audio_speed"]["question"]
        assert question(self._carded_card("word2mean")) == (
            AudioSpeedPlugin.push_rate_js(0.75)
        )
        assert question(self._carded_card("mean2word")) == (
            AudioSpeedPlugin.push_rate_js(1.5)
        )

    def test_a_shortcut_on_a_card_of_its_own_is_kept_in_the_cards_copy(self, anki):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        web = _Web()
        config = _StoredConfig(self._carded_section())
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.25)
        )
        web.dynamic["audio_speed"]["question"](self._carded_card("word2mean"))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        entry = config.writes[-1][1][OVERRIDES_KEY]["42"]
        assert entry["cards"]["word2mean"]["values"] == {
            "rate": 1.0,
            "answer_rate": 1.25,
        }
        assert entry["values"] == {"rate": 1.5}

    def test_a_note_type_overriding_both_keeps_both(self, anki):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        web = _Web()
        section = self._section()
        section[OVERRIDES_KEY]["42"]["values"]["answer_rate"] = 0.5
        config = _StoredConfig(section)
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.25)
        )
        web.dynamic["audio_speed"]["question"](self._card(42))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        stored = config.writes[-1][1][OVERRIDES_KEY]["42"]["values"]
        assert stored == {"rate": 1.75, "answer_rate": 0.75}

    def test_with_remember_off_each_note_type_starts_at_its_rates_as_set(self, anki):
        web = _Web()
        config = _StoredConfig(self._section())
        AudioSpeedPlugin().on_enable(
            _ctx(
                web=web, config=config, rate=1.25, answer_rate=0.8, remember_rate=False
            )
        )
        question = web.dynamic["audio_speed"]["question"]
        answer = web.dynamic["audio_speed"]["answer"]

        assert question(self._card(42)) == AudioSpeedPlugin.push_rate_js(1.5)
        assert question(self._card(7)) == AudioSpeedPlugin.push_rate_js(1.25)
        assert answer(self._card(7)) == AudioSpeedPlugin.push_rate_js(0.8)

    def test_a_shortcut_on_another_note_type_is_kept_in_the_section(self, anki):
        web = _Web()
        config = _StoredConfig(self._section())
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.0, answer_rate=1.0, step=0.25)
        )
        web.dynamic["audio_speed"]["question"](self._card(7))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert config.writes[-1] == ("audio_speed", {"rate": 1.25, "answer_rate": 1.25})


class TestSwitchedOff:
    """A note type or card switched off plays at 1×, its shortcuts do nothing; kept rates."""

    @staticmethod
    def _section(enabled: bool = False) -> dict:
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        return {
            "rate": 1.25,
            "answer_rate": 1.25,
            OVERRIDES_KEY: {
                "42": {"name": "Listening", "values": {"rate": 1.5}, "enabled": enabled}
            },
        }

    _card = staticmethod(TestPerNoteType._card)

    def _enabled(self, anki, section):
        web = _Web()
        config = _StoredConfig(section)
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.25, answer_rate=1.25)
        )
        return web.dynamic["audio_speed"], config

    def test_an_off_card_plays_at_one_and_stands_the_page_down(self, anki):
        providers, _config = self._enabled(anki, self._section())
        anki.mpv.clear()

        assert providers["question"](self._card(42)) == (
            AudioSpeedPlugin.push_rate_js(0.0)
        )
        assert providers["answer"](self._card(42)) == (
            AudioSpeedPlugin.push_rate_js(0.0)
        )
        assert anki.mpv == [1.0, 1.0]

    def test_its_shortcuts_say_so_and_write_nothing(self, anki):
        providers, config = self._enabled(anki, self._section())
        providers["question"](self._card(42))
        anki.mpv.clear()
        anki.evals.clear()

        _action(anki, "Omnia · Audio: speed up").callback(False)
        _action(anki, "Omnia · Audio: reset speed").callback(False)

        assert anki.tooltips[-2:] == ["Audio Speed is off for this card"] * 2
        assert (config.writes, anki.mpv, anki.evals) == ([], [], [])

    def test_its_tooltip_follows_the_show_tooltip_setting(self, anki):
        config = _StoredConfig(self._section())
        web = _Web()
        AudioSpeedPlugin().on_enable(
            _ctx(web=web, config=config, rate=1.25, show_tooltip=False)
        )
        web.dynamic["audio_speed"]["question"](self._card(42))

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert anki.tooltips == [] and config.writes == []

    def test_once_the_reviewer_closes_its_shortcuts_work_again(self, anki):
        providers, config = self._enabled(anki, self._section())
        providers["question"](self._card(42))
        anki.card = None  # back on the deck list: no card is switched off on screen

        _action(anki, "Omnia · Audio: speed up").callback(False)

        assert "Audio Speed is off for this card" not in anki.tooltips
        assert config.writes[-1][1]["rate"] == pytest.approx(1.35)

    def test_the_next_on_card_reapplies_its_rate(self, anki):
        providers, config = self._enabled(anki, self._section())
        providers["question"](self._card(42))
        anki.mpv.clear()

        assert providers["question"](self._card(7)) == (
            AudioSpeedPlugin.push_rate_js(1.25)
        )
        assert anki.mpv == [1.25]
        _action(anki, "Omnia · Audio: speed up").callback(False)
        assert config.writes[-1][1]["rate"] == pytest.approx(1.35)

    def test_switched_on_it_plays_its_own_rate(self, anki):
        providers, _config = self._enabled(anki, self._section(enabled=True))

        assert providers["question"](self._card(42)) == (
            AudioSpeedPlugin.push_rate_js(1.5)
        )

    def test_a_card_switched_off_under_an_on_note_type(self, anki):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        section = self._section(enabled=True)
        section[OVERRIDES_KEY]["42"]["cards"] = {
            "back": {"values": {}, "enabled": False}
        }
        providers, _config = self._enabled(anki, section)

        def card(template):
            return SimpleNamespace(
                note_type=lambda: {"id": 42}, template=lambda: {"name": template}
            )

        assert providers["question"](card("back")) == AudioSpeedPlugin.push_rate_js(0.0)
        assert providers["question"](card("front")) == (
            AudioSpeedPlugin.push_rate_js(1.5)
        )

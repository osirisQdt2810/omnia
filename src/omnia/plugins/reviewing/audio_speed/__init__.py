"""Audio speed: play card audio faster or slower with a shortcut, on BOTH sides, and keep it.

Why this is an Omnia plugin and not a shortcut on top of the third-party "Audio Playback
Controls" add-on: that add-on sets mpv's speed (which persists) and then patches
``playbackRate`` on whatever ``<audio>`` elements exist at the moment a key is pressed. A
template that plays its answer-side audio through its own ``<audio>`` element — which is how
the reporting deck does it — renders fresh elements on the flip, so the question side sped up
and the answer side did not. The rate has to be re-applied on every render, to every player,
from a value that survives the flip. The web-injector seam already runs JS on both sides, so
the persistent half lives here and the per-render half is one injected script.

Two players, two paths, one rate:

* ``[sound:...]`` tags → Anki's mpv process → :func:`anki_compat.set_mpv_speed`. mpv keeps its
  ``speed`` property across clips, so this is set on enable and on every change, not per card.
* ``<audio>``/``<video>`` a template plays itself → ``speed.js``, injected on both sides and
  fed the current rate on every render by a dynamic provider.

Degrades cleanly where mpv is not the player (Qt player chosen, or a Windows install without
mpv): the mpv call reports False, the HTML path still works, and nothing raises in the reviewer.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    NoteTypeSettings,
)
from omnia.core.language.i18n import Text, shortcut_label, t
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.reviewing import audio_speed as _audio_speed_gui
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.audio_speed.config import AudioSpeedSettings
from omnia.plugins.reviewing.audio_speed.playback.rates import (
    ANSWER,
    BOTH,
    QUESTION,
    SideSpeeds,
    SpeedBounds,
    SpeedController,
    describe,
)

logger = logging.getLogger(__name__)

# Every entry this plugin puts in Anki's Tools menu carries the add-on's name, because that
# menu belongs to Anki and to every add-on the user has installed: seven bare "Audio: …" lines
# in it say nothing about where they came from or which settings screen turns them off. Matches
# the shape Auto-Flip already uses. Each entry is written out whole, in both languages.
_ACTION_SPEED_UP = Text("Omnia · Audio: speed up", "Omnia · Âm thanh: tăng tốc")
_ACTION_SLOW_DOWN = Text("Omnia · Audio: slow down", "Omnia · Âm thanh: giảm tốc")
_ACTION_RESET = Text("Omnia · Audio: reset speed", "Omnia · Âm thanh: đặt lại tốc độ")
_ACTION_FRONT_UP = Text(
    "Omnia · Audio: speed up (front side)", "Omnia · Âm thanh: tăng tốc (mặt trước)"
)
_ACTION_FRONT_DOWN = Text(
    "Omnia · Audio: slow down (front side)", "Omnia · Âm thanh: giảm tốc (mặt trước)"
)
_ACTION_BACK_UP = Text(
    "Omnia · Audio: speed up (back side)", "Omnia · Âm thanh: tăng tốc (mặt sau)"
)
_ACTION_BACK_DOWN = Text(
    "Omnia · Audio: slow down (back side)", "Omnia · Âm thanh: giảm tốc (mặt sau)"
)
# Its line on the settings overview (``status_summary``).
_SUMMARY = Text("Front {front}×, back {back}×", "Mặt trước {front}×, mặt sau {back}×")


@register("audio_speed")
class AudioSpeedPlugin(FeaturePlugin):
    """Speed up / slow down / reset card audio with shortcuts; the speed persists."""

    id = "audio_speed"
    name = "Audio Speed"
    description = Text(
        "Play card audio faster or slower with a shortcut — for [sound:] clips and for audio "
        "the template plays itself — with a separate speed for the front and the back.",
        "Phát âm thanh của thẻ nhanh hơn hoặc chậm hơn bằng phím tắt — cho đoạn [sound:] và "
        "cả âm thanh template tự phát — với tốc độ riêng cho mặt trước và mặt sau.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- Shortcuts that play card audio faster or slower, with separate speeds "
        "for the front and the back.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Works on [sound:] clips and on audio the template plays itself.\n"
        "- ] faster, [ slower (0.1× a step), Ctrl+] back to 1× — both sides "
        "together, keeping any difference between them.\n"
        "- Alt+] / Alt+[ change only the front; Shift+] / Shift+[ only the back.\n"
        "- The speeds are kept between sessions.\n"
        "\n"
        "**Example**\n"
        "- A one-word prompt on the front, a long sentence on the back: press "
        "Shift+[ twice and only the back plays at 0.8×.\n"
        "\n"
        "**Tips**\n"
        "- Every shortcut can be changed in Configure.",
        "**Đây là gì**\n"
        "- Phím tắt để phát âm thanh của thẻ nhanh hơn hoặc chậm hơn, với tốc độ riêng cho "
        "mặt trước và mặt sau.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Dùng được cho đoạn [sound:] và cho âm thanh template tự phát.\n"
        "- ] nhanh hơn, [ chậm hơn (mỗi bước 0.1×), Ctrl+] về lại 1× — cả hai mặt cùng "
        "lúc, giữ nguyên chênh lệch giữa chúng.\n"
        "- Alt+] / Alt+[ chỉ đổi mặt trước; Shift+] / Shift+[ chỉ đổi mặt sau.\n"
        "- Tốc độ được giữ qua các phiên học.\n"
        "\n"
        "**Ví dụ**\n"
        "- Mặt trước là một từ, mặt sau là một câu dài: nhấn Shift+[ hai lần và chỉ mặt "
        "sau phát ở 0.8×.\n"
        "\n"
        "**Mẹo**\n"
        "- Mọi phím tắt đều đổi được trong Thiết lập.",
    )
    usage = Text(
        "Press ] or [ while reviewing to change audio speed; Alt+] / Alt+[ change only "
        "the front, Shift+] / Shift+[ the back.",
        "Nhấn ] hoặc [ khi ôn để đổi tốc độ âm thanh; Alt+] / Alt+[ chỉ đổi mặt trước, "
        "Shift+] / Shift+[ chỉ đổi mặt sau.",
    )
    guide = "audio-speed"
    order = 45
    config_model = AudioSpeedSettings

    def __init__(self) -> None:
        super().__init__()
        self._ctx: Optional[PluginContext] = None
        # The speeds of the scope on screen: the feature's own (key "") unless the card or its
        # note type has rates of its own (ADR-090, ADR-098), each kept for the session once
        # heard. ``_scope`` is that scope's (note type id, card): written back by _persist.
        self._speeds: Optional[SideSpeeds] = None
        self._by_type: dict[str, SideSpeeds] = {}
        self._key = ""
        self._scope: tuple[str, str] = ("", "")
        self._per_type: Optional[NoteTypeSettings[AudioSpeedSettings]] = None
        self._actions: list[Any] = []
        self._show_tooltip = True
        self._remember = True
        # Which side is on screen. A shortcut changes a stored rate; only the side being
        # rendered can be made to sound different right now, so this decides what mpv and the
        # live page are told. Starts on the question side because that is what a card opens on.
        self._side = QUESTION
        # The card on screen is in a scope switched off: its audio plays at 1× and the
        # shortcuts do nothing, until a card of a scope that is on is shown.
        self._off_here = False

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """``"Front 1.25×, back 1×"``: both sides' speeds, on the settings overview."""
        settings = AudioSpeedSettings.parse_obj(values)
        return _SUMMARY.format(
            front=f"{settings.rate:g}", back=f"{settings.answer_rate:g}"
        )

    # -- lifecycle ------------------------------------------------------------------------

    def on_enable(self, ctx: PluginContext) -> None:
        settings = ctx.settings
        self._ctx = ctx
        self._show_tooltip = bool(getattr(settings, "show_tooltip", True))
        self._remember = bool(getattr(settings, "remember_rate", True))
        bounds = self._bounds_of(settings)
        self._per_type = NoteTypeSettings.of(ctx, AudioSpeedSettings)
        self._key, self._scope = "", ("", "")

        # Upgrading from the single-rate version: the stored section has `rate` and no
        # `answer_rate`, and defaulting the answer side to 1.0 would silently halve the speed
        # of every back side the user had been listening to. Adopt the old rate for both.
        # Every note type starts at its rates as set: the feature's own here, a note type's own
        # in _speeds_for. "Remember rate" decides only whether a shortcut writes back.
        inherited = "answer_rate" not in getattr(settings, "__fields_set__", set())
        question_start = float(settings.rate)
        answer_start = question_start if inherited else float(settings.answer_rate)
        self._speeds = SideSpeeds(
            SpeedController(question_start, bounds),
            SpeedController(answer_start, bounds),
        )
        self._by_type = {"": self._speeds}
        if inherited and self._remember:
            # Write the adopted value out NOW rather than waiting for a shortcut. Until the key
            # exists, the generic settings form shows the field's 1.0 default, and saving that
            # form would write the default over the speed the user is actually hearing.
            self._persist()

        web = getattr(ctx, "web", None)
        if web is not None:
            js = self.build_speed_js()
            web.add_asset(self.id, WebAsset(question_js=js, answer_js=js))
            # The CURRENT rate on every render — this is the half the old add-on lacked.
            # One provider per side: each records which side is now on screen and returns the
            # rate for that side, so the flip itself is what switches speeds.
            web.add_dynamic(
                self.id,
                on_question=self._question_js,
                on_answer=self._answer_js,
            )

        # Seven actions: the three that move both sides, and two per side. Every one is the
        # same handler shape — a target and a direction — so they stay a table.
        moves: list[tuple[str, str, str, str]] = [
            (_ACTION_SPEED_UP, BOTH, "up", settings.speed_up_shortcut),
            (_ACTION_SLOW_DOWN, BOTH, "down", settings.slow_down_shortcut),
            (_ACTION_RESET, BOTH, "reset", settings.reset_shortcut),
            (_ACTION_FRONT_UP, QUESTION, "up", settings.question_up_shortcut),
            (_ACTION_FRONT_DOWN, QUESTION, "down", settings.question_down_shortcut),
            (_ACTION_BACK_UP, ANSWER, "up", settings.answer_up_shortcut),
            (_ACTION_BACK_DOWN, ANSWER, "down", settings.answer_down_shortcut),
        ]
        # Ask BEFORE binding: a sequence another add-on already holds is not a conflict Qt
        # resolves, it is one Qt refuses — both actions go ambiguous and neither fires. The
        # user then has a dead key and nothing anywhere says why. The add-on this plugin
        # replaces ships `]` and `[` as its own defaults, so anyone who has not removed it yet
        # lands exactly here.
        taken = {
            shortcut: anki_compat.shortcut_already_taken(shortcut)
            for _label, _target, _move, shortcut in moves
            if shortcut
        }
        self._actions = [
            anki_compat.add_tools_menu_action(
                label,
                self._make_handler(target, move),
                shortcut=shortcut or None,
                # Keys, not commands to look for: seven lines would fill the Tools menu.
                listed=False,
            )
            for label, target, move, shortcut in moves
        ]
        self._warn_about_taken_shortcuts(taken)
        # mpv keeps this until told otherwise; set once here, then per render and per change.
        self._apply(BOTH, announce=False)

    def on_disable(self, ctx: PluginContext) -> None:
        web = getattr(ctx, "web", None)
        if web is not None:
            web.remove(
                self.id
            )  # drops the asset, the dynamic provider and any handlers
        for action in self._actions:
            anki_compat.remove_tools_menu_action(action)
        self._actions = []
        # Both players have to be handed back, not just mpv. Dropping the injector entry only
        # stops FUTURE renders from carrying a rate; the applier installed in the page that is
        # on screen right now keeps forcing the old rate on every <audio> the template creates,
        # until the reviewer webview is rebuilt. Zero resets everything to 1.0 and then stands
        # the applier down — the prototype wrap cannot be removed, but it can be made inert, so
        # a template that sets its own rate is left alone.
        self._push_rate(0.0)
        # Leave mpv the way Anki expects it; a disabled speed plugin must not keep 1.7×.
        anki_compat.set_mpv_speed(1.0)
        self._speeds = None
        self._by_type = {}
        self._key = ""
        self._per_type = None
        self._side = QUESTION
        self._off_here = False
        self._ctx = None

    @staticmethod
    def _warn_about_taken_shortcuts(taken: dict[str, list[str]]) -> None:
        """Tell the user which shortcuts will not work, and who is holding them.

        Said once, at enable, because there is no later moment: pressing the key produces
        nothing at all, so a user who has not been told has no thread to pull. The message
        names the other action rather than guessing at an add-on, since that is the only thing
        Qt actually knows.
        """
        clashes = {key: names for key, names in taken.items() if names}
        if not clashes:
            return
        logger.warning(
            "audio_speed: shortcut(s) already bound — %s",
            "; ".join(
                f"{key} is already used by {' and '.join(names)}"
                for key, names in sorted(clashes.items())
            ),
        )
        detail = "; ".join(
            t(
                "{key} is already used by {holders}",
                "{key} đã được dùng cho {holders}",
                key=shortcut_label(key),
                holders=", ".join(names),
            )
            for key, names in sorted(clashes.items())
        )
        # No guard: show_tooltip already swallows everything it can raise.
        anki_compat.show_tooltip(
            t(
                "Audio Speed: {detail}. Those keys will do nothing until the other add-on "
                "is removed — Tools → Add-ons.",
                "Audio Speed: {detail}. Các phím này sẽ không có tác dụng cho tới khi bạn "
                "gỡ add-on kia — Tools → Add-ons.",
                detail=detail,
            )
        )

    # -- the one write path --------------------------------------------------------------

    def _make_handler(self, target: str, move: str) -> Callable[[bool], None]:
        """Wrap one menu action — a target side and a direction — as a Qt callback.

        Args:
            target: :data:`QUESTION`, :data:`ANSWER`, or :data:`BOTH`.
            move: ``"up"``, ``"down"`` or ``"reset"``.
        """

        def handler(_checked: bool = False) -> None:
            speeds = self._speeds
            if speeds is None:
                return
            if self._off_here and anki_compat.current_card() is None:
                # The reviewer closed on a switched-off card: no card is on screen to be
                # off for, so the shortcut moves the last scope's rates as it would anywhere.
                self._off_here = False
            if self._off_here:
                if self._show_tooltip:
                    anki_compat.show_tooltip(
                        t(
                            "Audio Speed is off for this card",
                            "Audio Speed đang tắt cho thẻ này",
                        )
                    )
                return
            before = speeds.rates()
            getattr(speeds, move)(target)
            self._apply(target, announce=True)
            # Holding the key auto-repeats; at a bound every repeat clamps to the same rate,
            # and each save is a collection-backed write that syncs. Only save a real change.
            if speeds.rates() != before:
                self._persist()

        return handler

    def _apply(self, target: str, *, announce: bool) -> None:
        """Make the side on screen sound right, then say what changed.

        Only the rendered side can be made audible now — a press that moved the other side is
        stored and takes effect at the flip — so mpv and the live page always get
        ``self._side``'s rate, while the tooltip reports ``target``, which is what the user
        actually pressed.
        """
        speeds = self._speeds
        if speeds is None:
            return
        mpv_ok = anki_compat.set_mpv_speed(speeds.rate_for(self._side))
        self._push_rate(speeds.rate_for(self._side))
        if announce and self._show_tooltip:
            said = describe(speeds, target)
            if not mpv_ok:
                said = t(
                    "{speed} (HTML audio only — mpv is not the active player)",
                    "{speed} (chỉ âm thanh HTML — mpv không phải trình phát đang dùng)",
                    speed=said,
                )
            anki_compat.show_tooltip(said)

    def _push_rate(self, rate: float) -> None:
        """Feed a rate to the applier in the page that is on screen, if there is one."""
        try:
            anki_compat.reviewer_eval(self.push_rate_js(rate))
        except Exception:  # no reviewer up yet; the next render's dynamic JS carries it
            logger.debug("audio_speed: no reviewer webview to push %s× into", rate)

    def _persist(self) -> None:
        """Write the rates back so the next session starts here; a shallow two-key merge.

        Into the most specific stored scope on screen (ADR-098): the card's own copy, else its
        note type's, merged onto the stored map; both rates, now that every copy is full. Else
        both rates into the feature's section. Nothing is written when the values are already
        the stored ones: held keys auto-repeat, and each write is one that syncs.
        """
        if not self._remember or self._ctx is None or self._speeds is None:
            return
        config = getattr(self._ctx, "config", None)
        if config is None:
            return
        rates = self._speeds.rates() if self._speeds else {}
        values = {"rate": rates[QUESTION], "answer_rate": rates[ANSWER]}
        try:
            section = config.raw_section(self.id)
            if self._key:
                note_type, card = self._scope
                overrides = NoteTypeOverrides.of_section(section)
                name = next(
                    (
                        e.name
                        for e in overrides.entries()
                        if e.note_type_id == note_type
                    ),
                    "",
                )
                own = overrides.values_for(note_type, card)
                if all(own.get(key) == rate for key, rate in values.items()):
                    return
                known = NoteTypeSettings.overridable_keys(AudioSpeedSettings)
                stored = overrides.with_entry(
                    note_type, name, {**own, **values}, known=known, card=card
                )
                config.update_section(self.id, {OVERRIDES_KEY: stored})
            elif any(section.get(key) != rate for key, rate in values.items()):
                config.update_section(self.id, values)
        except (
            Exception
        ):  # a failed save must never break the shortcut that triggered it
            logger.exception("audio_speed: could not persist rate")

    def _question_js(self, card: Any) -> str:
        """Dynamic-JS provider for the question side."""
        return self._enter_side(QUESTION, card)

    def _answer_js(self, card: Any) -> str:
        """Dynamic-JS provider for the answer side."""
        return self._enter_side(ANSWER, card)

    @staticmethod
    def _bounds_of(settings: Any) -> SpeedBounds:
        """The window and the step of ``settings``' shortcuts.

        Sorted, not trusted in order: the settings form has no cross-field validation, so a
        user who raises min_rate before max_rate writes a crossed pair. Sorting turns that
        into the window they meant; rejecting it would make the section unreadable and take
        the panel down with it, leaving no way to correct the mistake in the UI.
        """
        low, high = sorted((float(settings.min_rate), float(settings.max_rate)))
        return SpeedBounds(minimum=low, maximum=high, step=float(settings.step))

    def _speeds_for(self, card: Any, current: SideSpeeds) -> SideSpeeds:
        """The speeds of ``card``'s scope (card, note type), made from its rates the first time."""
        per_type = self._per_type
        if per_type is None:
            return current
        note_type, template = per_type.scope_of(card)
        stored = bool(template) or bool(per_type.own(note_type))
        self._key = per_type.scope_key(note_type, template) if stored else ""
        self._scope = (str(note_type), template) if stored else ("", "")
        settings = per_type.for_note_type(note_type, template)
        self._show_tooltip = settings.show_tooltip
        self._remember = settings.remember_rate
        if self._key not in self._by_type:
            bounds = self._bounds_of(settings)
            self._by_type[self._key] = SideSpeeds(
                SpeedController(float(settings.rate), bounds),
                SpeedController(float(settings.answer_rate), bounds),
            )
        return self._by_type[self._key]

    def _enter_side(self, side: str, card: Any = None) -> str:
        """Adopt ``side``'s rate for this render and return the snippet that carries it.

        This is where the two rates actually become two speeds: the flip re-renders, this runs,
        and both players are handed the rate belonging to the side now on screen.

        It also re-asserts the rate on mpv every render. ``speed`` is per-process state and
        Anki restarts mpv when it dies (``MpvManager.on_init`` exists for exactly that), so a
        rate set once at enable time can quietly go back to 1× mid-session. Re-setting it here
        is one local IPC call on a hop Anki already makes.

        On a card whose scope is switched off, both players play at 1× instead.
        """
        if self._speeds is None:
            return ""
        self._side = side
        per_type = self._per_type
        self._off_here = per_type is not None and not per_type.enabled_on(card)
        if self._off_here:
            # Switched off here: both players back to 1×, the page's applier stood down (a
            # later positive rate re-arms it). Its rates stay stored for when it is on again.
            anki_compat.set_mpv_speed(1.0)
            return self.push_rate_js(0.0)
        self._speeds = self._speeds_for(card, self._speeds)
        rate = self._speeds.rate_for(side)
        anki_compat.set_mpv_speed(rate)
        return self.push_rate_js(rate)

    @staticmethod
    def build_speed_js() -> str:
        """The idempotent applier script, injected on both reviewer sides."""
        return read_asset(_audio_speed_gui.__file__, "web", "speed.js").strip()

    @staticmethod
    def push_rate_js(rate: float) -> str:
        """One-liner that hands ``rate`` to the applier, whichever of the two ran first.

        The static asset and this dynamic snippet are both injected per render and their relative
        order is the injector's business, not ours. If the applier exists, apply now; if not, park
        the rate where the applier's installer will find it.
        """
        return (
            "(function(r){var S=window.__omniaAudioSpeed;"
            "if(S&&S.apply){S.apply(r);}else{window.__omniaAudioSpeedPending=r;}"
            f"}})({rate!r});"
        )

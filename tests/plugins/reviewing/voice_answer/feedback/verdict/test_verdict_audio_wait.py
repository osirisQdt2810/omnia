"""TODO 44: the card's own answer audio must still play (and Auto Flip must still wait for all
of it) once a spoken verdict is prepended to the answer side's sounds.

``av_player`` pops a clip off its queue the instant it starts playing, so the queue
(``aqt.sound.av_player._enqueued``, what :func:`anki_compat.audio_still_playing` reads) is
already empty while the LAST clip of a side — here, the card's own final answer clip, after the
verdict and its pause — is still audibly playing. Auto Flip's own ``av_player_did_end_playing``
handler reads that queue at the right moment (a clip just truly ended) and is unaffected; its
``on_media_idle`` (fired by the unrelated HTML5 watcher, :mod:`...auto_flip.reviewer.audio_wait`)
is not, and used to arm the side one clip early if an HTML5-media event landed while the queue
had just emptied under the still-playing clip.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from omnia.plugins.reviewing.auto_flip.reviewer.audio_wait import AudioWait
from omnia.plugins.reviewing.auto_flip.reviewer.timer import FlipTimer
from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import SpokenVerdictSetup
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    VerdictAnnouncer,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.audio_gate import QuestionAudioGate
from tests.plugins.reviewing.voice_answer.feedback.verdict.test_clips import _FOLDER

_CARD = SimpleNamespace(id=1)


def _tag(path: str) -> SimpleNamespace:
    return SimpleNamespace(filename=path)


def _setup(
    tmp_path: Path, verdict: str
) -> tuple[VerdictAnnouncer, QuestionAudioGate, AudioWait]:
    announcer = VerdictAnnouncer(
        result_for=lambda card: object(),
        setup_for=lambda card: SpokenVerdictSetup(
            say=True, pause_s=1.0, when_correct=True
        ),
        clips=VerdictClips(_FOLDER, tmp_path),
        tag=_tag,
    )
    announcer._judge.judge = lambda result: verdict  # type: ignore[assignment]

    gate = QuestionAudioGate()
    timer = FlipTimer()
    timer.pending_side = "answer"
    audio_wait = AudioWait(timer, {"answer": lambda card: None})
    return announcer, gate, audio_wait


def _fire_hooks_in_anki_order(announcer, gate, audio_wait, card, sounds) -> None:
    """Exactly ``_showAnswer``'s order: Auto Flip (registered first) sees the hook, then the
    verdict (prepends its clip), then Voice Answer's own gate (TODO 42) -- then, after every
    ``reviewer_will_play_answer_sounds`` handler, Anki's ``av_player_will_play_tags`` with the
    FINAL list (TODO 45), which is what both seams actually arm/busy off."""
    audio_wait.on_answer_sounds(card, sounds)
    announcer.answer_sounds(card, sounds)
    gate.answer_sounds(card, sounds)
    audio_wait.on_will_play_tags(sounds, "answer", None)
    gate.on_will_play_tags(sounds, "answer", None)


def _play_queue_and_end_each_clip(aqt_sound, gate, audio_wait, sounds) -> None:
    """Mirrors ``av_player``: pop a clip off the queue, "start" it (busies both seams), then
    end it (``_enqueued`` already reflects only what's left, as Anki's real queue would).
    """
    remaining = list(sounds)
    while remaining:
        remaining.pop(0)
        aqt_sound.av_player._enqueued = list(remaining)
        gate.clip_started()
        audio_wait.on_clip_started()
        # An unrelated HTML5-media idle report could land here, between a clip starting and
        # ending, on any side with a template that also plays HTML5 media (TODO 44's bug).
        audio_wait.on_media_idle({}, None)
        gate.clip_ended()
        audio_wait.on_audio_end()


@pytest.mark.parametrize("verdict", [CORRECT, INCORRECT, NO_ANSWER])
class TestTheCardsOwnAudioIsNeverSkipped:
    def test_autoplay_on_waits_for_the_verdict_the_pause_and_both_of_the_cards_clips(
        self, tmp_path, monkeypatch, verdict
    ):
        import aqt.sound

        announcer, gate, audio_wait = _setup(tmp_path, verdict)
        sounds = [_tag("tag1.mp3"), _tag("tag2.mp3")]  # the card's own 2 [sound:] tags

        _fire_hooks_in_anki_order(announcer, gate, audio_wait, _CARD, sounds)
        assert len(sounds) == 4, "the verdict clip and its pause must be in front"

        # av_player.play_tags(sounds): the whole queue is loaded, nothing played yet.
        aqt.sound.av_player._enqueued = list(sounds)
        assert audio_wait.playing(), "still busy before anything has been played"
        _play_queue_and_end_each_clip(aqt.sound, gate, audio_wait, sounds)

        assert (
            gate.quiet
        ), "Voice Answer's gate must be quiet only once every clip has ended"
        assert (
            not audio_wait.playing()
        ), "Auto Flip must only consider the side done once the card's own audio has played"

    def test_autoplay_off_the_verdict_and_its_pause_are_still_prepended(
        self, tmp_path, monkeypatch, verdict
    ):
        """The deck not autoplaying must not silence the verdict (ADR-121): it is still
        prepended to the (empty) list Anki hands the hook, whatever the deck's autoplay. The
        gate reads busy from ``av_player_will_play_tags``'s FINAL list (TODO 45), not the
        (per-plugin, still-empty-looking) list ``reviewer_will_play_answer_sounds`` hands each
        handler in turn.
        """
        _audio_wait = AudioWait(FlipTimer(), {"answer": lambda card: None})
        announcer, gate, _ = _setup(tmp_path, verdict)
        sounds: list = []

        announcer.answer_sounds(_CARD, sounds)
        gate.answer_sounds(_CARD, sounds)
        gate.on_will_play_tags(sounds, "answer", None)

        assert (
            len(sounds) == 2
        ), "the verdict clip and its pause are still handed to Anki"
        assert not gate.quiet


def test_auto_flip_paused_never_arms_regardless(tmp_path):
    """Ctrl+J paused, or the plugin disabled: Auto Flip's own hooks are simply never subscribed
    (the plugin only wires ``on_answer_sounds``/``on_clip_started``/``on_audio_end`` to
    ``reviewer_will_play_answer_sounds``/``av_player_will_play``/``av_player_did_end_playing``
    while ``wait_for_audio`` is on and it is unpaused), so the verdict plays and nothing of
    Auto Flip's ever reacts to it -- there is nothing for this fix to regress here."""
    announcer, gate, _audio_wait = _setup(tmp_path, CORRECT)
    sounds = [_tag("tag1.mp3")]
    announcer.answer_sounds(_CARD, sounds)
    gate.answer_sounds(_CARD, sounds)
    assert len(sounds) == 3


def test_the_done_listener_also_waits_through_every_clip(tmp_path):
    """Voice Answer's own "done" (:mod:`...listening.answer_side`) reads the same gate: it must not
    start listening until the verdict, its pause and the card's own clips have all ended.
    """
    import aqt.sound

    announcer, gate, _audio_wait = _setup(tmp_path, INCORRECT)
    quiet_events: list = []
    gate.subscribe(lambda: quiet_events.append(True), lambda: None)

    sounds = [_tag("tag1.mp3"), _tag("tag2.mp3")]
    announcer.answer_sounds(_CARD, sounds)
    gate.answer_sounds(_CARD, sounds)
    assert len(sounds) == 4

    remaining = list(sounds)
    while remaining:
        remaining.pop(0)
        aqt.sound.av_player._enqueued = list(remaining)
        gate.clip_started()
        assert not gate.quiet, "busy while any of the 4 clips is still playing"
        gate.clip_ended()

    assert (
        quiet_events
    ), "the done listener is only told to start once every clip has ended"


class TestAutoplayOffReadsTheFinalList:
    """TODO 45 (follow-up to 44): with the deck's autoplay OFF, Anki hands every
    ``reviewer_will_play_answer_sounds`` handler an EMPTY list -- including Auto Flip's and the
    gate's, which used to arm/go quiet right off that list and so could flip/grade, or let a
    hands-free "done" start, while the verdict was still being said. Reading
    ``av_player_will_play_tags``'s FINAL list instead fixes that, whatever order the plugins
    subscribed their ``reviewer_will_play_answer_sounds`` handlers in.
    """

    def test_autoplay_off_with_a_verdict_arms_only_after_it_and_its_pause_end(
        self, tmp_path
    ):
        import aqt.sound

        armed: list = []
        announcer, gate, _ = _setup(tmp_path, CORRECT)
        timer = FlipTimer()
        timer.pending_side = "answer"
        audio_wait = AudioWait(timer, {"answer": lambda card: armed.append(card)})
        sounds: list = []  # autoplay off: Anki hands every handler an empty list

        _fire_hooks_in_anki_order(announcer, gate, audio_wait, _CARD, sounds)
        assert (
            not armed
        ), "must not arm while the verdict and its pause are still queued"
        assert not gate.quiet, "the gate must not go quiet either"

        # av_player.play_tags(sounds): the whole queue is loaded, nothing played yet.
        aqt.sound.av_player._enqueued = list(sounds)
        assert audio_wait.playing(), "still busy before anything has been played"
        _play_queue_and_end_each_clip(aqt.sound, gate, audio_wait, sounds)
        assert (
            not audio_wait.playing()
        ), "only once the verdict, its pause and the card's own audio have all ended"
        assert gate.quiet

    def test_autoplay_off_without_a_verdict_arms_at_once(self, tmp_path):
        announcer = VerdictAnnouncer(
            result_for=lambda card: object(),
            setup_for=lambda card: SpokenVerdictSetup(
                say=False, pause_s=1.0, when_correct=True
            ),
            clips=VerdictClips(_FOLDER, tmp_path),
            tag=_tag,
        )
        gate = QuestionAudioGate()
        timer = FlipTimer()
        timer.pending_side = "answer"
        armed: list = []
        audio_wait = AudioWait(timer, {"answer": lambda card: armed.append(card)})
        sounds: list = []  # nothing said, autoplay off -> stays empty

        _fire_hooks_in_anki_order(announcer, gate, audio_wait, _CARD, sounds)

        assert armed == [_CARD], "no verdict to wait for -> arms right away"
        assert gate.quiet

    def _assert_does_not_arm_yet(
        self, tmp_path, *, auto_flip_subscribed_first: bool
    ) -> None:
        announcer, gate, _ = _setup(tmp_path, CORRECT)
        timer = FlipTimer()
        timer.pending_side = "answer"
        armed: list = []
        audio_wait = AudioWait(timer, {"answer": lambda card: armed.append(card)})
        sounds: list = []

        if auto_flip_subscribed_first:
            audio_wait.on_answer_sounds(_CARD, sounds)
            announcer.answer_sounds(_CARD, sounds)
        else:
            announcer.answer_sounds(_CARD, sounds)
            audio_wait.on_answer_sounds(_CARD, sounds)
        gate.answer_sounds(_CARD, sounds)
        audio_wait.on_will_play_tags(sounds, "answer", None)
        gate.on_will_play_tags(sounds, "answer", None)

        assert not armed, (
            f"must not arm before the verdict plays "
            f"(auto_flip_subscribed_first={auto_flip_subscribed_first})"
        )
        assert not gate.quiet

    def test_order_of_early_hook_subscription_does_not_matter(self, tmp_path):
        """Whichever of Auto Flip's and the verdict's own ``reviewer_will_play_answer_sounds``
        handlers Anki happens to call first, the FINAL list is what arming reads -- the bug
        this fix addresses cannot return by luck of plugin registration order."""
        self._assert_does_not_arm_yet(tmp_path, auto_flip_subscribed_first=True)
        self._assert_does_not_arm_yet(tmp_path, auto_flip_subscribed_first=False)

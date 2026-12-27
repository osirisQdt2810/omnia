"""What Scene Chat's settings come to."""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.chat.config import SceneChatNoteType


def test_the_choices_and_what_the_page_is_told():
    entry = SceneChatNoteType(
        provider="p", model="m", voice_provider="v", voice="ann", help_in="vi"
    )

    assert (entry.text_choice.provider, entry.text_choice.model) == ("p", "m")
    assert (entry.sound_choice.provider, entry.sound_choice.voice) == ("v", "ann")
    assert entry.help_language == "Vietnamese"
    assert entry.on_page() == {"starts": "assistant"}


def test_what_another_build_wrote_reads_as_the_default():
    entry = SceneChatNoteType(help_in="fr", starts="nobody")

    assert entry.help_language == "English"
    assert entry.on_page() == {"starts": "assistant"}

"""What the partner is told of a scene."""

from __future__ import annotations

from omnia.core.language.i18n import tr
from omnia.plugins.samples.sample.movie_listening.chat.config import SceneChatNoteType
from omnia.plugins.samples.sample.movie_listening.chat.talk import ChatSubject
from omnia.plugins.samples.sample.movie_listening.chat.talk.subject import OPENING

FIELDS = {
    "Film": "Harbour Light",
    "Scene": "4 / 18 | The lamp stays here | Nora &amp; Theo pack.",
    "Lines": "0:02.0 - 0:03.2 | You're packing the lamp? | Anh gói cái đèn à?",
    "Talk": "What happened to their father? | I think he …",
}


def talk(entry=None, **fields):
    """The talk about the scene, with ``fields`` in it."""
    return ChatSubject(9, {**FIELDS, **fields}).talk(
        entry or SceneChatNoteType(),
        play=lambda: None,
        heard=lambda _reply: None,
        ended=lambda: None,
    )


class TestTheScene:
    def test_its_question_its_title_and_its_lines(self):
        made = talk()

        assert made.note_id == 9 and made.opening == "What happened to their father?"
        assert "The lamp stays here" in tr(made.title)
        assert "Situation: Nora & Theo pack." in made.about
        assert "0:02 You're packing the lamp?" in made.about
        assert "An answer may begin: I think he …" in made.about
        assert "Anh gói" not in made.about

    def test_a_scene_with_only_a_number_and_no_question(self):
        made = talk(Scene="4 / 18", Talk="")

        assert made.opening == OPENING and "4 / 18" in tr(made.title)


class TestTheSettings:
    def test_the_learner_starts(self):
        made = talk(SceneChatNoteType(starts="learner"))

        assert made.opening == "" and "may begin" not in made.about

    def test_corrections_and_hints(self):
        made = talk(SceneChatNoteType(corrects="asked", help_in="vi"))

        assert made.corrects is False and made.help_in == "Vietnamese"

    def test_the_last_button_plays_a_line_and_the_others_say_something(self):
        *say, play = talk().asks

        assert play.act is not None and all(ask.text for ask in say)

"""One card's conversation: opened, asked, kept, and over when the card changes."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage import TomlConfigLoader
from omnia.core.intelligence.assistant import AssistantReply, Citation, ReplyKind
from omnia.core.intelligence.assistant.answering.quick_asks import (
    AskScope,
    QuickAsk,
    QuickAskBook,
)
from omnia.core.intelligence.assistant.knowledge import SourceRef
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.plugins.intelligence.assistant_panel.asking import (
    CardConversation,
    RememberedAnswers,
)
from tests.plugins.intelligence.assistant_panel.asking.panel_fakes import (
    FakeMic,
    FakeSession,
    FakeSurface,
    answer,
    card,
)

_ASKS = (
    QuickAsk("syn", "Compare synonyms", "Compare {{Synonyms}}."),
    QuickAsk("sel", "Explain", "Explain {{Selection}}."),
    QuickAsk("gone", "Old", "{{Nowhere}}?"),
)


@pytest.fixture
def rig(tmp_path):
    repo = ConfigRepository(TomlConfigLoader(tmp_path))
    book = QuickAskBook(repo)
    book.save([ask.to_value() for ask in _ASKS])
    space = SimpleNamespace(
        on_screen=card(),
        session=FakeSession(),
        surface=FakeSurface(),
        mic=FakeMic(),
        reading=ReadingPause(),
        held=[],
        told=[],
        language="en",
        book=book,
        ids={ask.name: ask.id for ask in book.all()},
        path=tmp_path / "assistant" / "card_answers.json",
    )
    space.talk = CardConversation(
        session=lambda: space.session,
        mic=lambda _session, _push: space.mic,
        card=lambda: space.on_screen,
        read=lambda found: found,
        book=book,
        remembered=RememberedAnswers(space.path),
        reading=space.reading,
        surface=space.surface,
        draw=lambda reply: {"drawn": reply.markdown},
        hold_keys=space.held.append,
        tell=space.told.append,
        language=lambda: space.language,
    )
    return space


def _shown(card_on_screen):
    """The card as Anki's hook hands it over."""
    return SimpleNamespace(id=card_on_screen.card_id)


class TestOpening:
    def test_it_draws_the_cards_asks_and_holds_the_card(self, rig):
        rig.talk.open()

        [payload] = rig.surface.opened
        assert [ask["name"] for ask in payload["asks"]] == [
            "Compare synonyms",
            "Explain",
            "Old",
        ]
        assert [bool(ask["problem"]) for ask in payload["asks"]] == [False, False, True]
        assert payload["asks"][1]["selection"] is True
        assert payload["fields"] == ["Word", "Synonyms"]
        assert rig.reading.held(701) and rig.session.warmed == 1

    def test_an_ask_for_other_cards_is_not_drawn_and_its_key_says_why(self, rig):
        rig.book.save(
            [QuickAsk("x", "Quiz", "Quiz", where=(AskScope("99", "Z"),)).to_value()],
            set(rig.ids.values()),
        )
        [ask] = rig.book.all()

        rig.talk.open(run=ask.id)
        assert rig.surface.opened == [] and "Quiz" in rig.told[0]

        rig.talk.open()
        assert rig.surface.opened[0]["asks"] == []

    def test_with_no_card_nothing_opens(self, rig):
        rig.on_screen = None

        rig.talk.toggle()

        assert rig.surface.opened == [] and not rig.talk.is_open

    def test_an_asks_own_key_opens_it_asked_or_asks_in_the_open_panel(self, rig):
        syn = rig.ids["Compare synonyms"]

        rig.talk.open(run=syn)
        assert rig.surface.opened[0]["run"] == syn

        rig.talk.open(run=syn)
        assert rig.surface.calls == [("run", {"id": syn})]


class TestAsking:
    def test_the_guard_gets_the_prompt_and_the_model_its_fields(self, rig):
        rig.talk.open()

        started = rig.talk.ask(rig.ids["Compare synonyms"], "  tough \n one ")

        assert started["request"] == 1
        [(shown, question)] = rig.session.asked
        assert shown == "Compare synonyms"
        assert question.asked == "Compare {{Synonyms}}."
        assert question.text == "Compare tough, hardy."
        assert question.selection == "tough one"

    def test_a_question_that_names_the_selection_holds_it_once(self, rig):
        rig.talk.open()

        assert "Select a word" in rig.talk.ask(rig.ids["Explain"], "")["error"]
        rig.talk.ask(rig.ids["Explain"], "tough")

        [(_shown_as, question)] = rig.session.asked
        assert question.text == "Explain tough." and question.selection == ""

    def test_one_the_card_cannot_answer_says_why(self, rig):
        rig.talk.open()

        assert "“Nowhere”" in rig.talk.ask(rig.ids["Old"], "")["error"]
        assert "error" in rig.talk.ask("unknown", "")

    def test_two_at_once_the_second_is_refused(self, rig):
        rig.talk.open()
        rig.talk.send("Why?", "")

        assert "press Stop" in rig.talk.send("And?", "")["error"]
        assert len(rig.session.asked) == 1

    def test_a_closed_panel_asks_nothing(self, rig):
        assert "error" in rig.talk.send("Why?", "")
        assert rig.session.asked == []

    def test_a_long_note_is_said(self, rig):
        rig.on_screen = card(Word="word " * 2000)
        rig.talk.open()

        assert "only its first part" in rig.talk.send("Why?", "")["note"]


class TestWhatIsKept:
    def _asked_once(self, rig):
        rig.talk.open()
        rig.talk.ask(rig.ids["Compare synonyms"], "")
        rig.session.finish(answer("Kept."))

    def test_the_same_question_days_later_asks_no_model(self, rig):
        self._asked_once(rig)
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        found = rig.talk.ask(rig.ids["Compare synonyms"], "")

        assert found["reply"] == {"drawn": "Kept."} and found["remembered"]
        assert len(rig.session.asked) == 1
        # What the model had been asked: a follow-up is read with it.
        assert rig.session.recalled[0][2] == "Compare tough, hardy."
        assert found["again"]["data"]["again"] is True

    def test_ask_again_asks_the_model_and_keeps_the_new_answer(self, rig):
        self._asked_once(rig)
        syn = rig.ids["Compare synonyms"]
        rig.talk.ask(syn, "", again=True)
        rig.session.finish(answer("Newer."))
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        assert len(rig.session.asked) == 2
        assert rig.talk.ask(syn, "")["reply"] == {"drawn": "Newer."}

    def test_an_edited_note_and_another_language_ask_anew(self, rig):
        self._asked_once(rig)
        rig.talk.on_card(_shown(card(702)))
        rig.on_screen = card(Word="resilient", Synonyms="tough")
        rig.talk.open()
        assert "request" in rig.talk.ask(rig.ids["Compare synonyms"], "")

        rig.session.busy = False
        rig.on_screen, rig.language = card(), "vi"
        assert "request" in rig.talk.ask(rig.ids["Compare synonyms"], "")

    def test_a_follow_up_and_a_failure_are_not_kept(self, rig):
        self._asked_once(rig)
        rig.talk.send("why?", "")
        rig.session.finish(answer("Because."))
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        rig.talk.send("why?", "")
        rig.session.finish(AssistantReply(ReplyKind.OFFLINE))
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        assert "request" in rig.talk.send("why?", "")

    def _again(self, rig, reply):
        rig.talk.open()
        rig.talk.send("Is Auto Flip on?", "")
        rig.session.finish(reply)
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()
        return rig.talk.send("Is Auto Flip on?", "")

    @pytest.mark.parametrize(
        ("kind", "path", "changes"),
        [
            ("facts", "", {}),
            ("collection", "", {}),
            ("note", "602", {}),
            ("note", "601", {"steps": 1}),
            ("note", "601", {"own_knowledge": False}),
        ],
    )
    def test_what_may_change_by_tomorrow_is_not_kept(self, rig, kind, path, changes):
        cited = Citation("S1", SourceRef(kind, "k", path, 0, "t", "d"), "en")

        found = self._again(rig, replace(answer(), citations=(cited,), **changes))

        assert "request" in found

    def test_one_from_the_cards_own_note_is(self, rig):
        cited = Citation("S1", SourceRef("note", "V", "601", 0, "resilient", "V"), "en")

        assert self._again(rig, replace(answer(), citations=(cited,)))["remembered"]

    def test_after_a_stop_the_next_is_looked_up_and_kept(self, rig):
        self._asked_once(rig)
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()
        rig.talk.send("why?", "")
        rig.session.finish(AssistantReply(ReplyKind.CANCELLED))

        found = rig.talk.ask(rig.ids["Compare synonyms"], "")
        assert found["remembered"] and found["turn"] == 1

    def test_and_a_new_answer_after_a_stop_is_kept(self, rig):
        rig.talk.open()
        rig.talk.send("why?", "")
        rig.session.finish(AssistantReply(ReplyKind.CANCELLED))
        rig.talk.send("how?", "")
        rig.session.finish(answer())
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        assert rig.talk.send("how?", "")["remembered"]

    def test_a_quick_ask_pressed_later_shows_its_kept_answer(self, rig):
        self._asked_once(rig)
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()
        rig.talk.send("why?", "")
        rig.session.finish(answer("Because."))

        found = rig.talk.ask(rig.ids["Compare synonyms"], "")

        assert found["remembered"] and found["turn"] == 1
        # Typed words there are a follow-up: "why?" again is asked.
        assert "request" in rig.talk.send("why?", "")

    def test_a_quick_ask_answered_after_another_is_not_kept(self, rig):
        rig.talk.open()
        rig.talk.send("why?", "")
        rig.session.finish(answer())
        rig.talk.ask(rig.ids["Compare synonyms"], "")
        rig.session.finish(answer("In context."))
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()

        assert "request" in rig.talk.ask(rig.ids["Compare synonyms"], "")

    def test_ask_again_in_a_conversation_keeps_it_and_drops_the_old_answer(self, rig):
        self._asked_once(rig)
        rig.talk.send("why?", "")
        rig.session.finish(answer("Because."))
        started = rig.session.conversations

        assert "request" in rig.talk.ask(rig.ids["Compare synonyms"], "", again=True)
        assert rig.session.conversations == started

        rig.session.finish(answer("Newer."))
        rig.talk.on_card(_shown(card(702)))
        rig.talk.open()
        assert "request" in rig.talk.ask(rig.ids["Compare synonyms"], "")

    def test_an_ask_not_to_remember_is_asked_every_time(self, rig):
        quiz = QuickAsk("quiz", "Quiz me", "Quiz me on {{Word}}.", remember=False)
        rig.book.save([quiz.to_value()])
        for _day in range(2):
            rig.talk.open()
            assert "request" in rig.talk.ask("quiz", "")
            rig.session.finish(answer())
            rig.talk.on_card(_shown(card(702)))


class TestSavingAnAnswer:
    def _answered(self, rig):
        rig.talk.open()
        rig.talk.send("Why?", "")
        rig.session.finish(answer())

    def test_it_goes_to_the_note_it_was_asked_about(self, rig):
        self._answered(rig)

        assert rig.talk.note_to_save() == 601 and rig.talk.reply(0) is not None

    def test_never_to_the_note_of_the_card_that_came_next(self, rig):
        self._answered(rig)
        # The next card is there, and the panel has not been told yet.
        rig.on_screen = replace(card(702), note_id=602)
        assert rig.talk.note_to_save() == 0

        rig.talk.on_card(_shown(rig.on_screen))
        assert rig.talk.note_to_save() == 0 and rig.talk.reply(0) is None


class TestTheCardChanges:
    def test_turning_it_over_or_drawing_it_again_changes_nothing(self, rig):
        rig.talk.open()
        rig.talk.send("Why?", "")

        rig.talk.on_card(_shown(rig.on_screen))

        assert rig.talk.is_open and rig.session.busy

    def test_another_card_stops_closes_and_forgets(self, rig):
        rig.talk.open()
        rig.talk.send("Why?", "")

        rig.on_screen = card(702)
        rig.talk.on_card(_shown(rig.on_screen))

        assert not rig.talk.is_open and rig.session.stops == 1
        assert rig.surface.calls[-1][0] == "close" and rig.mic.cancels == 1
        assert not rig.reading.held(701) and rig.held == [False]
        rig.talk.open()
        assert rig.session.conversations == 2

    def test_closed_and_opened_on_the_same_card_the_thread_is_there(self, rig):
        rig.talk.open()
        rig.talk.send("Why?", "")
        rig.session.finish(answer())

        rig.talk.toggle()
        rig.talk.toggle()

        assert rig.session.conversations == 1
        assert len(rig.surface.opened[1]["thread"]) == 1

    def test_a_late_event_reaches_no_closed_panel(self, rig):
        rig.talk.open()
        rig.talk.close()
        before = len(rig.surface.calls)

        rig.session.listener("chunk", {"request": 1, "text": "x"})

        assert len(rig.surface.calls) == before

    def test_the_profile_closing_lets_go_of_everything(self, rig):
        rig.talk.open()

        rig.talk.shut()

        assert rig.session.closed and rig.surface.removed == 1
        assert not rig.reading.held(701)


class TestTheKeyboard:
    def test_ankis_keys_are_held_only_while_it_is_in_the_open_panel(self, rig):
        rig.talk.open()
        rig.talk.focus(True)
        rig.talk.focus(False)
        rig.talk.close()
        rig.talk.focus(True)

        assert rig.held == [True, False, False, False]

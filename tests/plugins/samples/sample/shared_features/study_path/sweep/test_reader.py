"""The reader against a fake collection: one SQL read, the secure searches, strays, days."""

from __future__ import annotations

import pytest

from omnia.core.components.services import CardHolds, HoldMark
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role, RoleMap
from omnia.plugins.samples.sample.shared_features.study_path.sweep import PathReader
from omnia.plugins.samples.sample.shared_features.study_path.sweep.reader import (
    custom_data,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicParser
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    CUTOFF,
    RAG,
    RULES,
    TODAY,
    FakePathCollection,
)

_MEMORY_STAGE = HoldMark("memory_stage", "omwl", "locked")


@pytest.fixture
def col() -> FakePathCollection:
    col = FakePathCollection()
    col.add_model("Quiz", ["Quiz"])
    col.add_model("Speak", ["Ask", "Mock"])
    return col


_HOLDS = CardHolds([_MEMORY_STAGE])


def _reader(col, holds=_HOLDS) -> PathReader:
    entries = {"Quiz": ("learn", {}), "Speak": ("practice", {"Mock": "mock"})}
    roles = RoleMap.of(entries, PathReader.note_types(col, entries))
    return PathReader(roles, TopicParser(), RULES, holds)


class TestCards:
    def test_reads_roles_topics_and_custom_data(self, col):
        col.add(1, 1, "Quiz", tags="topic::llm::rag leech")
        col.add(2, 2, "Speak", 1, custom={"omsp": "l"}, queue=-1, due=7, sfld="Q")

        snapshot = _reader(col).read(col)

        quiz, mock = sorted(snapshot.cards, key=lambda c: c.card_id)
        assert (quiz.role, quiz.topics) == (Role.LEARN, frozenset({RAG}))
        assert (mock.role, mock.mark, mock.suspended) == (Role.MOCK, "l", True)
        assert (mock.position, mock.sort_text) == (7, "Q")

    def test_each_card_knows_its_template(self, col):
        col.add(2, 2, "Speak", 1)

        (mock,) = _reader(col).read(col).cards

        assert mock.template == "Mock"

    @pytest.mark.parametrize(
        ("queue", "due", "expected"),
        [
            (2, TODAY, True),
            (2, TODAY + 1, False),
            (3, TODAY - 2, True),
            (1, CUTOFF - 60, True),
            (1, CUTOFF + 60, False),
            (-1, TODAY, False),
            (0, 0, False),
        ],
    )
    def test_due_today_reads_the_queue_and_the_due_column(
        self, col, queue, due, expected
    ):
        col.add(1, 1, "Quiz", ctype=2 if queue else 0, queue=queue, due=due)

        (card,) = _reader(col).read(col).cards

        assert card.due_today is expected

    def test_the_home_deck_of_a_card_in_a_filtered_deck(self, col):
        col.add(1, 1, "Quiz", did=900, odid=12)

        (quiz,) = _reader(col).read(col).cards

        assert quiz.home_deck_id == 12 and quiz.filtered

    def test_secure_only_for_a_review_card_the_search_found(self, col):
        col.add(1, 1, "Quiz", ctype=2)
        col.add(
            2, 2, "Quiz", ctype=1
        )  # learning: never secure, whatever the search says
        col.add(3, 3, "Quiz", ctype=2)
        col.secure = {1, 2}

        by_id = {c.card_id: c for c in _reader(col).read(col).cards}

        assert (by_id[1].secure, by_id[2].secure, by_id[3].secure) == (
            True,
            False,
            False,
        )
        searches = [call[1] for call in col.calls if call[0] == "search"]
        assert searches[0].endswith("prop:s>=3 prop:r>=0.85")
        assert searches[1].endswith("prop:s>=7 prop:r>=0.85")

    def test_without_fsrs_the_interval_search(self):
        col = FakePathCollection(fsrs=False)
        col.add_model("Quiz", ["Quiz"])
        col.add(1, 1, "Quiz")

        snapshot = _reader(col).read(col)

        assert not snapshot.fsrs
        assert any(
            "prop:ivl>=3" in call[1] for call in col.calls if call[0] == "search"
        )

    def test_held_elsewhere_from_the_holds_given(self, col):
        col.add(1, 1, "Speak", custom={"omwl": "locked"}, queue=-1)

        (ask,) = _reader(col).read(col).cards

        assert ask.held_elsewhere and not ask.set_aside_by_user


class TestTheRest:
    def test_strays_are_our_marks_outside_the_note_types_in_play(self, col):
        col.add_model("Old", ["Card"])
        col.add(1, 1, "Quiz")
        col.add(9, 9, "Old", custom={"omsp": "l"}, queue=-1)

        snapshot = _reader(col).read(col)

        assert [s.card_id for s in snapshot.strays] == [9]
        assert snapshot.strays[0].mark == "l"

    def test_decks_filtered_decks_and_presets(self, col):
        learn = col.add_deck("Prep::T::1 Learn", preset="Slow")
        col.add_deck("Cram", filtered=True)
        col.add(1, 1, "Quiz", did=learn)

        snapshot = _reader(col).read(col)

        assert snapshot.decks[learn] == "Prep::T::1 Learn"
        assert snapshot.presets[learn] == "Slow"
        assert len(snapshot.filtered_decks) == 1

    def test_review_days_and_today(self, col):
        col.add(1, 1, "Quiz")
        col.review_days_ago = [0, 1, 3]
        col.reviews_today = 4

        snapshot = _reader(col).read(col)

        assert snapshot.review_days == {TODAY, TODAY - 1, TODAY - 3}
        assert snapshot.reviews_today == 4

    def test_no_role_reads_nothing_but_strays(self, col):
        roles = RoleMap({}, {})
        reader = PathReader(roles, TopicParser(), RULES, CardHolds([]))

        snapshot = reader.read(col)

        assert snapshot.cards == () and snapshot.today == TODAY

    def test_note_types_by_name_with_templates_by_ord(self, col):
        found = PathReader.note_types(col, ["Speak", "Gone"])

        assert list(found) == ["Speak"]
        assert found["Speak"][1] == ["Ask", "Mock"]


class TestCustomData:
    @pytest.mark.parametrize(
        ("data", "expected"),
        [
            ('{"cd":"{\\"omsp\\":\\"l\\"}"}', {"omsp": "l"}),
            ("{}", {}),
            ("", {}),
            (None, {}),
            ("not json", {}),
            ('{"cd":"[1]"}', {}),
        ],
    )
    def test_reads_the_cd_string(self, data, expected):
        assert custom_data(data) == expected

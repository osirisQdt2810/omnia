"""A choice between this note's part and other notes' (:class:`PartChoices`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    PartChoices,
    PoolNote,
)

OWN = ["Without a cache, reads hit the db. More detail.", "The catch is staleness."]


def _pool():
    return [
        PoolNote(2, "caching", ("Shard by user id. Then more.", "Replicas lag.")),
        PoolNote(3, "caching", ("Use a CDN for images.", "TTLs bound staleness.")),
        PoolNote(4, "queues", ("A queue absorbs spikes.", "Consumers scale out.")),
        PoolNote(5, "queues", ("Batch the writes.", "Retries need idempotency.")),
        PoolNote(1, "caching", tuple(OWN)),
    ]


def _choice(pool, index=0, seed="7:3"):
    return PartChoices(pool).choice(
        note_id=1, group="caching", index=index, parts=OWN, seed=seed
    )


class TestPartChoices:
    def test_four_first_sentences_the_right_one_among_them(self):
        choice = _choice(_pool())

        assert len(choice.options) == 4
        assert choice.options[choice.correct] == "Without a cache, reads hit the db."
        # The same group comes first: both caching notes' part 1 are offered.
        assert "Shard by user id." in choice.options
        assert "Use a CDN for images." in choice.options

    def test_the_same_showing_draws_the_same_choice(self):
        assert _choice(_pool()) == _choice(_pool())

    def test_part_k_draws_other_notes_part_k(self):
        choice = _choice(_pool(), index=1)

        assert choice.options[choice.correct] == "The catch is staleness."
        assert "Replicas lag." in choice.options

    def test_too_few_others_fall_back_to_the_notes_own_parts_then_none(self):
        lonely = [PoolNote(2, "", ("Shard by user id.",))]
        own_only = PartChoices(lonely).choice(
            note_id=1,
            group="",
            index=0,
            parts=[*OWN, "Finally, measure."],
            seed="s",
        )

        assert sorted(own_only.options) == sorted(
            [
                "Without a cache, reads hit the db.",
                "Shard by user id.",
                "The catch is staleness.",
                "Finally, measure.",
            ]
        )
        assert _choice([]) is None

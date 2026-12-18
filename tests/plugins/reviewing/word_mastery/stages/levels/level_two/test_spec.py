"""A card template's Level 2, read leniently from its table (ADR-010, ADR-024)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction import ExtractionRule
from omnia.plugins.reviewing.word_mastery.stages.forms import FormTicks
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    MAX_TARGETS,
    MISS_AGAIN,
    MISS_HARD,
    LevelTwoSpec,
)


class TestReading:
    def test_absent_is_off(self):
        spec = LevelTwoSpec.of(None)
        assert not spec.active and spec.entry_stability_days == 30.0
        assert spec.entry_retrievability == 0.90 and spec.miss_grade == MISS_HARD

    def test_a_full_table(self):
        spec = LevelTwoSpec.of(
            {
                "entry_stability_days": 45,
                "entry_retrievability": 0.92,
                "move_up_after": 2,
                "move_down_after": 3,
                "choice_miss_to_level_one": False,  # an earlier build's: ignored
                "miss_grade": MISS_AGAIN,
                "targets": [
                    {
                        "id": "b",
                        "label": "Synonym",
                        "field": "Synonyms",
                        "items": {"mode": "regex", "pattern": r"\w+"},
                        "sound_field": "Synonyms (audio)",
                        "no_clip": "none",
                    }
                ],
            }
        )
        (target,) = spec.targets
        assert (target.id, target.label, target.field) == ("b", "Synonym", "Synonyms")
        assert target.items == ExtractionRule("regex", pattern=r"\w+")
        assert target.answer_part == ExtractionRule() and not target.no_clip.speaks
        assert spec.ladder().up_after == 2 and spec.ladder().down_after == 3
        assert spec.miss_grade == MISS_AGAIN
        assert "choice_miss_to_level_one" not in spec.stored()

    def test_bad_values_are_defaults_and_numbers_are_clamped(self):
        spec = LevelTwoSpec.of(
            {
                "entry_retrievability": 3,
                "move_up_after": 0,
                "move_down_after": 40,
                "miss_grade": "easy",
                "targets": "Synonyms",
            }
        )
        assert spec.entry_retrievability == 1.0 and spec.move_up_after == 1
        assert spec.move_down_after == 9 and spec.miss_grade == MISS_HARD
        assert spec.targets == ()

    def test_targets_without_a_field_are_skipped_and_ids_kept_unique(self):
        stored = [{"label": "x"}, {"field": "A", "id": "a"}, {"field": "B", "id": "a"}]
        stored += [{"field": f"F{i}"} for i in range(10)]
        targets = LevelTwoSpec.read_targets(stored)
        assert len(targets) == MAX_TARGETS
        ids = [t.id for t in targets]
        assert len(set(ids)) == len(ids) and ids[:2] == ["a", "b"]
        assert targets[0].label == "A"

    def test_a_target_round_trips(self):
        (target,) = LevelTwoSpec.read_targets([{"field": "Synonyms", "label": "Syn"}])
        assert LevelTwoSpec.read_targets([target.stored()]) == (target,)

    def test_the_whole_spec_round_trips(self):
        spec = LevelTwoSpec.of(
            {
                "entry_stability_days": 40,
                "move_up_after": 2,
                "miss_grade": MISS_AGAIN,
                "targets": [
                    {"field": "Synonyms", "items": {"mode": "regex", "pattern": "x"}}
                ],
            }
        )
        assert LevelTwoSpec.of(spec.stored()) == spec


class TestItsOwnTicks:
    def test_absent_ticks_read_as_none_and_are_not_stored(self):
        spec = LevelTwoSpec.of({"targets": [{"field": "Synonyms"}]})
        assert spec.forms is None and "forms" not in spec.stored()

    def test_stored_ticks_are_read_and_written_back(self):
        spec = LevelTwoSpec.of({"forms": {"choice": False, "cue": True}})
        assert spec.forms == FormTicks(choice=False)
        assert spec.stored()["forms"] == {"choice": False, "cue": True, "type": True}

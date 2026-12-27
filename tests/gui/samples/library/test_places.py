"""Where each sample feature is drawn: in one place, with whoever owns it (ADR-158)."""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.gui.samples.library.places import FeaturePlaces
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import (
    BandEstimateFeature,
    LessonWalkFeature,
    StudyPathFeature,
    registered_sample_features,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import write_bundle, write_member


@pytest.fixture(scope="module")
def catalog() -> SampleCatalog:
    return SampleCatalog(REPO_ROOT / "docs" / "samples")


class TestTheShippedSamples:
    def test_the_features_pane_draws_only_what_samples_share(self, catalog):
        assert [f.id for f in FeaturePlaces(catalog).shared()] == [
            "thread_view",
            "step_through",
            "lesson_walk",
            "teacher_note",
        ]

    @pytest.mark.parametrize(
        ("sample_id", "owned"),
        [
            ("ankivocabulary", ["wordweb_voice"]),
            ("ielts", ["study_path", "band_estimate", "target_band"]),
            ("ielts-writing", []),
            ("interview-prep", ["study_path"]),
            ("interview-speaking", []),
            ("learning-quiz", []),
            (
                "movie-listening",
                [
                    "add_film",
                    "scene_player",
                    "scene_shadowing",
                    "scene_quiz",
                    "scene_chat",
                ],
            ),
        ],
    )
    def test_each_page_draws_what_is_its_own(self, catalog, sample_id, owned):
        places = FeaturePlaces(catalog)

        assert [f.id for f in places.owned(catalog.get(sample_id))] == owned

    def test_every_feature_has_one_place_and_a_course_its_own_path(self, catalog):
        places = FeaturePlaces(catalog)
        drawn = [f.id for f in places.shared()] + [
            f.id
            for sample in catalog.samples(include_hidden=True)
            for f in places.owned(sample)
        ]

        assert set(drawn) == set(registered_sample_features())
        twice = {feature_id for feature_id in drawn if drawn.count(feature_id) > 1}
        # Each course runs a Study Path of its own (ADR-128); one of them keeps the settings
        # the feature had before, and what was set for other note types.
        assert twice == {"study_path"}
        assert places.keeper(StudyPathFeature).id == "interview-prep"


def _member(root: Path, sample_id: str, *features: str) -> None:
    """A plain sample declaring ``features``."""
    write_member(root, sample_id, sample_id.title(), *features)


class TestTheRule:
    def test_one_samples_feature_is_its_own(self, tmp_path):
        _member(tmp_path, "vocab", "lesson_walk")
        catalog = SampleCatalog(tmp_path)
        places = FeaturePlaces(catalog)

        assert places.home(LessonWalkFeature, catalog.get("vocab")).id == "vocab"
        assert LessonWalkFeature not in places.shared()

    def test_two_equal_samples_share_it(self, tmp_path):
        _member(tmp_path, "vocab", "lesson_walk")
        _member(tmp_path, "speak", "lesson_walk")
        catalog = SampleCatalog(tmp_path)
        places = FeaturePlaces(catalog)

        assert places.home(LessonWalkFeature, catalog.get("vocab")) is None
        assert LessonWalkFeature in places.shared()
        assert places.owned(catalog.get("vocab")) == []

    def test_two_members_of_one_bundle_leave_it_to_the_bundle(self, tmp_path):
        _member(tmp_path, "vocab", "band_estimate")
        _member(tmp_path, "speak", "band_estimate")
        write_bundle(tmp_path, "course", ("vocab", "speak"))
        catalog = SampleCatalog(tmp_path)
        places = FeaturePlaces(catalog)

        assert places.home(BandEstimateFeature, catalog.get("speak")).id == "course"
        assert places.owned(catalog.get("course")) == [BandEstimateFeature]
        assert BandEstimateFeature not in places.shared()

    def test_one_member_alone_keeps_it(self, tmp_path):
        _member(tmp_path, "vocab", "band_estimate")
        _member(tmp_path, "speak")
        write_bundle(tmp_path, "course", ("vocab", "speak"))
        catalog = SampleCatalog(tmp_path)

        owned = FeaturePlaces(catalog).owned(catalog.get("vocab"))

        assert owned == [BandEstimateFeature]

    def test_a_bundle_that_declares_it_draws_it_for_its_members(self, catalog):
        places = FeaturePlaces(catalog)

        for page in ("ielts", "ielts-reading"):
            assert places.home(StudyPathFeature, catalog.get(page)).id == "ielts"
        assert (
            places.home(StudyPathFeature, catalog.get("learning-quiz")).id
            == "interview-prep"
        )
        # From anywhere else it is with the one that keeps the feature's own settings.
        other = places.home(StudyPathFeature, catalog.get("ankivocabulary"))
        assert other.id == "interview-prep"

    def test_two_bundles_on_the_features_own_settings_share_it(self, tmp_path):
        write_member(tmp_path, "vocab", "Vocab")
        write_member(tmp_path, "speak", "Speak")
        for bundle, member in (("one", "vocab"), ("two", "speak")):
            features = {"study_path": {"members": {member: {"role": "learn"}}}}
            write_bundle(tmp_path, bundle, (member,), manifest={"features": features})
        catalog = SampleCatalog(tmp_path)
        places = FeaturePlaces(catalog)

        assert StudyPathFeature in places.shared()
        assert places.home(StudyPathFeature, catalog.get("one")) is None
        assert places.owned(catalog.get("two")) == []

    def test_bundles_that_all_run_their_own_need_no_common_place(self, tmp_path):
        write_member(tmp_path, "vocab", "Vocab")
        write_member(tmp_path, "speak", "Speak")
        for bundle, member in (("one", "vocab"), ("two", "speak")):
            features = {
                "study_path": {
                    "defaults": {"learned_share": 0.8},
                    "members": {member: {"role": "learn"}},
                }
            }
            write_bundle(tmp_path, bundle, (member,), manifest={"features": features})
        catalog = SampleCatalog(tmp_path)
        places = FeaturePlaces(catalog)

        assert StudyPathFeature not in places.shared()
        for bundle in ("one", "two"):
            assert places.owned(catalog.get(bundle)) == [StudyPathFeature]
        # What is set for a note type of neither stays in reach.
        assert places.keeper(StudyPathFeature) in catalog.samples()

    def test_a_feature_no_sample_declares_is_on_the_features_pane(self, tmp_path):
        _member(tmp_path, "vocab")

        shared = FeaturePlaces(SampleCatalog(tmp_path)).shared()

        assert shared == list(registered_sample_features().values())

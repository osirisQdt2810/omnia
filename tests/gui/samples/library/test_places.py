"""Where each sample feature is drawn: in one place, with whoever owns it (ADR-157)."""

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
            "study_path",
            "step_through",
            "lesson_walk",
        ]

    @pytest.mark.parametrize(
        ("sample_id", "owned"),
        [
            ("ankivocabulary", ["wordweb_voice"]),
            ("ielts", ["study_path", "band_estimate"]),
            ("ielts-writing", []),
            ("interview-prep", ["study_path"]),
            ("interview-speaking", []),
            ("learning-quiz", []),
            ("movie-listening", ["add_film"]),
        ],
    )
    def test_each_page_draws_what_is_its_own(self, catalog, sample_id, owned):
        places = FeaturePlaces(catalog)

        assert [f.id for f in places.owned(catalog.get(sample_id))] == owned

    def test_every_feature_has_a_place_and_only_a_bundles_own_path_a_second(
        self, catalog
    ):
        places = FeaturePlaces(catalog)
        drawn = [f.id for f in places.shared()] + [
            f.id
            for sample in catalog.samples(include_hidden=True)
            for f in places.owned(sample)
        ]

        assert set(drawn) == set(registered_sample_features())
        twice = {feature_id for feature_id in drawn if drawn.count(feature_id) > 1}
        # Study Path runs once per bundle that declares it (ADR-128).
        assert twice == {"study_path"}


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
        # Anywhere else it is the shared one.
        assert places.home(StudyPathFeature, catalog.get("ankivocabulary")) is None

    def test_a_feature_no_sample_declares_is_on_the_features_pane(self, tmp_path):
        _member(tmp_path, "vocab")

        shared = FeaturePlaces(SampleCatalog(tmp_path)).shared()

        assert shared == list(registered_sample_features().values())

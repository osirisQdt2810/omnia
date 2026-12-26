"""No sample depends on another (ADR-108): a feature two samples declare is in
``shared_features``, one sample's own is in its folder, and no folder imports another one.
"""

from __future__ import annotations

from collections import defaultdict

import pytest

from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import registered_sample_features
from omnia.plugins.samples.sample.declarations import FeatureDeclarations
from omnia.plugins.samples.sample.shared_features.study_path import StudyPathFeature
from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

_ROOTS = ("omnia.plugins.samples.sample", "omnia.gui.samples.sample")
_SHARED = "shared_features"
#: Shared features one sample declares today, with the one that declares them next: IELTS Writing
#: is IELTS's own, Interview Prep's free answers are the second sample's.
_NEXT = {"teacher_note": "interview-prep"}


@pytest.fixture(scope="module")
def catalog() -> SampleCatalog:
    return SampleCatalog(REPO_ROOT / "docs" / "samples")


def _owner(module: str) -> str:
    """The folder under a samples root that ``module`` sits in (``""``: none)."""
    for root in _ROOTS:
        if module.startswith(root + "."):
            return module[len(root) + 1 :].split(".")[0]
    return ""


def _families(catalog: SampleCatalog) -> dict[str, set[str]]:
    """``{feature id: the samples declaring it}``, a bundle and its members being one."""
    family = {}
    samples = catalog.samples(include_hidden=True)
    for sample in samples:
        family.setdefault(sample.id, sample.id)
        for member in catalog.members(sample) if sample.is_bundle else ():
            family[member.id] = sample.id
    found = defaultdict(set)
    for sample in samples:
        for feature in sample.manifest.features:
            found[feature.feature_id].add(family[sample.id])
    return found


def test_a_feature_of_two_samples_is_shared_and_of_one_is_its_own(catalog):
    declared = _families(catalog)
    misplaced = {
        feature_id: (_owner(cls.__module__), sorted(declared[feature_id]))
        for feature_id, cls in registered_sample_features().items()
        if (_owner(cls.__module__) == _SHARED)
        != (len(declared[feature_id] | {_NEXT.get(feature_id, "")} - {""}) > 1)
    }

    assert misplaced == {}


def test_a_feature_waiting_for_its_second_sample_is_off_the_list_once_it_has_it(
    catalog,
):
    declared = _families(catalog)

    assert {f for f, sample in _NEXT.items() if sample in declared[f]} == set()


def test_no_samples_folder_imports_another():
    tree = SourceTree(REPO_ROOT)
    folders = {
        path.name
        for path in (REPO_ROOT / "src/omnia/plugins/samples/sample").iterdir()
        if (path / "__init__.py").is_file()
    }
    crossing = set()
    for module in tree.modules.values():
        owner = _owner(module.name)
        if owner not in folders:
            continue
        for ref in module.imports():
            other = _owner(ref.module)
            if other in folders - {owner, _SHARED}:
                crossing.add(f"{module.name} -> {ref.module}")

    assert sorted(crossing) == []


def test_the_shared_path_is_drawn_where_the_manifests_say(catalog):
    class _Config:
        def raw_section(self, _section):
            return {}

        def stored_enabled(self, _plugin_id):
            return None

    declared = FeatureDeclarations(catalog, _Config(), ())

    assert declared.resolver(StudyPathFeature).scope().home == "interview-prep"

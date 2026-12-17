"""Installing a bundle (ADR-107): its status, each member's step, the record, and adoption."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.install.coordinator import (
    MemberStep,
    SampleLibrary,
)
from omnia.plugins.samples.sample_library.install.installer import InstallMode
from omnia.plugins.samples.sample_library.install.ledger import (
    InstallLedger,
    SampleStatus,
)
from omnia.plugins.samples.sample_library.install.tools import UserToolFolder
from tests.plugins.samples.sample_library.library_fakes import (
    FakeCollection,
    FakeRepo,
    write_bundle,
    write_member,
)

S = SampleStatus


@pytest.fixture
def catalog(tmp_path) -> SampleCatalog:
    root = tmp_path / "samples"
    write_member(root, "vocab", "Vocab")
    write_member(root, "speak", "Speak")
    write_bundle(root, "prep", ("vocab", "speak"))
    return SampleCatalog(root)


@pytest.fixture
def bundle(catalog):
    return catalog.get("prep")


def _record(version: str = "1.0.0", note_type: str = "") -> dict:
    return {"version": version, "note_type": note_type, "tools": {}}


class TestBundleStatus:
    def _status(self, bundle, members, installed=None):
        repo = FakeRepo({"sample_library": {"installed": installed or {}}})
        return InstallLedger(repo).bundle_status(bundle, members)

    def test_nothing_here_is_not_installed(self, bundle):
        assert self._status(
            bundle, {"vocab": S.NOT_INSTALLED, "speak": S.NOT_INSTALLED}
        ) is (S.NOT_INSTALLED)

    def test_members_installed_alone_are_adopted_by_an_update(self, bundle):
        members = {"vocab": S.INSTALLED, "speak": S.OUTDATED}

        assert self._status(bundle, members) is S.OUTDATED

    def test_one_member_installed_alone_is_enough_to_offer_the_update(self, bundle):
        members = {"vocab": S.INSTALLED, "speak": S.NOT_INSTALLED}

        assert self._status(bundle, members) is S.OUTDATED

    def test_recorded_and_every_member_current_is_installed(self, bundle):
        members = {"vocab": S.INSTALLED, "speak": S.INSTALLED}

        assert self._status(bundle, members, {"prep": _record()}) is S.INSTALLED

    def test_a_newer_bundle_is_an_update(self, bundle):
        members = {"vocab": S.INSTALLED, "speak": S.INSTALLED}

        assert self._status(bundle, members, {"prep": _record("0.9")}) is S.OUTDATED

    @pytest.mark.parametrize("member", [S.OUTDATED, S.NOT_INSTALLED, S.NAME_TAKEN])
    def test_a_member_behind_or_gone_is_an_update(self, bundle, member):
        members = {"vocab": S.INSTALLED, "speak": member}

        assert self._status(bundle, members, {"prep": _record()}) is S.OUTDATED

    def test_missing_tools_are_said(self, bundle):
        members = {"vocab": S.INSTALLED, "speak": S.TOOLS_MISSING}

        assert self._status(bundle, members, {"prep": _record()}) is S.TOOLS_MISSING

    def test_note_types_already_here_are_in_the_collection(self, bundle):
        members = {"vocab": S.IN_COLLECTION, "speak": S.NOT_INSTALLED}

        assert self._status(bundle, members) is S.IN_COLLECTION

    def test_a_name_clash_is_said(self, bundle):
        members = {"vocab": S.NAME_TAKEN, "speak": S.NOT_INSTALLED}

        assert self._status(bundle, members) is S.NAME_TAKEN


@pytest.fixture
def library(catalog, tmp_path):
    repo = FakeRepo()
    return SampleLibrary.build(repo, catalog, UserToolFolder(tmp_path / "tools")), repo


class TestMemberSteps:
    def test_each_member_goes_in_as_its_status_says(self, library, bundle, catalog):
        lib, repo = library
        repo.sections["sample_library"] = {
            "installed": {"vocab": _record(note_type="Vocab (copy)")}
        }

        steps = lib.member_steps(
            bundle, {"vocab": S.OUTDATED, "speak": S.NOT_INSTALLED}
        )

        assert steps == [
            MemberStep(catalog.get("vocab"), InstallMode.UPDATE, "Vocab (copy)"),
            MemberStep(catalog.get("speak"), InstallMode.CREATE, ""),
        ]

    def test_a_note_type_already_here_is_updated_by_its_name(self, library, bundle):
        lib, _repo = library

        step, _ = lib.member_steps(
            bundle, {"vocab": S.IN_COLLECTION, "speak": S.NOT_INSTALLED}
        )

        assert (step.mode, step.target_name) == (InstallMode.UPDATE, "")

    def test_a_name_clash_is_the_learners_choice(self, library, bundle):
        lib, _repo = library

        step, _ = lib.member_steps(
            bundle, {"vocab": S.NAME_TAKEN, "speak": S.NOT_INSTALLED}
        )

        assert step.mode is None


def _install(lib, member, col, mode, target=""):
    installer = lib.installer(member)
    plan = installer.plan(col, mode, target_name=target)
    installer.apply(col, plan)
    return lib.finish(member, plan, lib.tool_plan(member))


class TestAdoption:
    def test_members_installed_alone_are_updated_in_place_and_the_bundle_recorded(
        self, library, bundle, catalog
    ):
        lib, repo = library
        col = FakeCollection()
        for member in catalog.members(bundle):
            _install(lib, member, col, InstallMode.CREATE)
        vocab = col.models.by_name("Vocab")
        col.add_notes(vocab, {"Word": "keep me"})
        names = col.models.names()
        statuses = {m.id: lib.status(m, names) for m in catalog.members(bundle)}
        assert lib.bundle_status(bundle, statuses) is S.OUTDATED

        reports = [
            _install(lib, step.sample, col, step.mode, step.target_name)
            for step in lib.member_steps(bundle, statuses)
        ]
        report = lib.finish_bundle(bundle, reports)

        assert sorted(col.models.names()) == ["Speak", "Vocab"]  # nothing re-created
        assert col.notes[1]["Word"] == "keep me"
        assert (
            repo.sections["sample_library"]["installed"]["prep"]["version"] == "1.0.0"
        )
        statuses = {
            m.id: lib.status(m, col.models.names()) for m in catalog.members(bundle)
        }
        assert lib.bundle_status(bundle, statuses) is S.INSTALLED
        assert report.lines()[0] == "“Prep” is ready: Vocab, Speak."

    def test_a_summary_says_each_line_once(self, library, bundle, catalog):
        lib, _repo = library
        col = FakeCollection()
        reports = [
            _install(lib, member, col, InstallMode.CREATE)
            for member in catalog.members(bundle)
        ]

        lines = lib.finish_bundle(bundle, reports).lines()

        assert len(lines) == len(set(lines))

    def test_a_bundles_tools_are_its_members(self, library, bundle):
        lib, _repo = library

        assert lib.missing_tools(bundle) == ["say-it"]

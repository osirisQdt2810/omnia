"""The sample library as the dialog sees it: one object owning the catalog and every writer.

The dialog is Qt glue; everything it decides goes through :class:`SampleLibrary`, so the
whole install — status, tool plan, the post-collection steps and the summary the user reads —
is exercised by headless tests with a fake repository and a ``tmp_path`` tools folder.

An install runs in two halves because the halves need different threads. The collection half
(:class:`~omnia.plugins.samples.library.install.installer.SampleInstaller`) runs inside a
``CollectionOp``, off the main thread, as one undo step. :meth:`SampleLibrary.finish` runs after
it succeeds, on the main thread: it copies the tools, hands the card templates' setup to Memory Stages
and what the sample presets per note type or card to each feature that reads it (ADR-129), and
records the install. None of that is part of the undo step — files and add-on config are
not the collection's to undo — which the guide states.

A bundle (ADR-107) is installed member by member, each exactly as above: :meth:`SampleLibrary.
member_steps` says how each member goes in (created, updated in place, or the learner asked
about a name clash), and once every member is finished :meth:`SampleLibrary.finish_bundle`
records the bundle. A member the library installed before its bundle existed is simply updated
in place: its notes, cards and review history stay, and the bundle adopts it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.language import i18n
from omnia.core.registry import get_registered
from omnia.plugins.samples.library.catalog import (
    PRESET_KEYS,
    FieldRenameSeed,
    Sample,
    SampleCatalog,
)
from omnia.plugins.samples.library.install.installer import (
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.samples.library.install.ledger import (
    MEMORY_STAGE_SECTION,
    ConfigSections,
    InstalledRecord,
    InstallLedger,
    NoteTypeEntryLink,
    NoteTypeLookup,
    NoteTypeScopeLink,
    QuickAskLink,
    SampleStatus,
)
from omnia.plugins.samples.library.install.note_type import NoteTypeNames
from omnia.plugins.samples.library.install.smart_notes_entry import (
    DERIVED_REFRESH_SERVICE,
)
from omnia.plugins.samples.library.install.tools import (
    ToolAction,
    ToolChange,
    ToolCopyResult,
    UserToolFolder,
    fingerprint,
)


@dataclass(frozen=True)
class InstallReport:
    """What a finished install did, for the closing message."""

    headline: str
    tools: ToolCopyResult
    memory_stage_written: bool = False
    #: The features (by name) whose settings for the note type or its cards the install
    #: preset, in the manifest's order.
    presets_written: tuple[str, ...] = ()
    #: How many quick asks were added to the learner's.
    quick_asks_added: int = 0
    #: Lines said right under the headline: a bundle's, what each member's install said.
    details: tuple[str, ...] = ()

    @property
    def loads_tools(self) -> bool:
        """New tools were written: Smart Notes loads them when it starts (the settings window
        starts it again when it runs, or it loads them once it is turned on)."""
        return bool(self.tools.written)

    def lines(self) -> list[str]:
        """The summary, as short lines, in Omnia's language."""
        lines = [self.headline, *self.details]
        if self.tools.written:
            lines.append(
                i18n.t(
                    "Tools installed: {names}.",  # i18n: keep (the sample's tools)
                    "Đã cài công cụ: {names}.",
                    names=", ".join(self.tools.written),
                )
            )
        if self.tools.kept:
            lines.append(
                i18n.t(
                    "Your own versions kept: {names}.",
                    "Đã giữ phiên bản của riêng bạn: {names}.",
                    names=", ".join(self.tools.kept),
                )
            )
        for slug, path in self.tools.backups.items():
            lines.append(
                i18n.t(
                    "Your previous {slug} is saved as {file}.",
                    "Bản {slug} trước đây của bạn được lưu thành {file}.",
                    slug=slug,
                    file=path.name,
                )
            )
        for slug, reason in self.tools.failed.items():
            lines.append(
                i18n.t(
                    "Could not write the tool {slug}: {reason}",
                    "Không ghi được công cụ {slug}: {reason}",
                    slug=slug,
                    reason=reason,
                )
            )
        if self.memory_stage_written:
            lines.append(
                i18n.t(
                    "Its card templates were set up for Memory Stages.",
                    "Đã thiết lập các card template cho Memory Stages.",
                )
            )
        if self.presets_written:
            lines.append(
                i18n.t(
                    "Set up for this note type and its cards: {features}.",
                    "Đã thiết lập cho note type này và các thẻ của nó: {features}.",
                    features=", ".join(self.presets_written),
                )
            )
        if self.quick_asks_added:
            lines.append(
                i18n.t(
                    "Quick asks added to the Assistant: {count}. Press 💬 while reviewing.",
                    "Số câu hỏi nhanh đã thêm vào Trợ lý: {count}. Nhấn 💬 khi đang ôn.",
                    count=self.quick_asks_added,
                )
            )
        if self.loads_tools:
            lines.append(
                i18n.t(
                    "Smart Notes uses the new tools as soon as it is on.",
                    "Smart Notes dùng các công cụ mới ngay khi được bật.",
                )
            )
        return lines


@dataclass(frozen=True)
class MemberStep:
    """How one member of a bundle goes in (ADR-107).

    Attributes:
        sample: The member.
        mode: Create, or update in place; None when a note type of its name is someone
            else's, and the learner chooses (update it, or install a copy).
        target_name: The note type an update rewrites (``""``: the member's own name).
    """

    sample: Sample
    mode: Optional[InstallMode]
    target_name: str = ""


#: How a member's status says it goes in: updated where the library (or the learner) already
#: has it, created where nothing of it is here.
_MEMBER_MODES = {
    SampleStatus.INSTALLED: InstallMode.UPDATE,
    SampleStatus.OUTDATED: InstallMode.UPDATE,
    SampleStatus.TOOLS_MISSING: InstallMode.UPDATE,
    SampleStatus.IN_COLLECTION: InstallMode.UPDATE,
    SampleStatus.NOT_INSTALLED: InstallMode.CREATE,
}


class SampleLibrary:
    """The catalog plus the install record, the feature links and the tools folder.

    Args:
        catalog: The samples.
        ledger: The install record.
        memory_stage: Memory Stages' link (its ``note_types`` entries).
        presets: One link per feature a sample may preset (:data:`~..catalog.PRESET_KEYS`),
            by section.
        tools: The user tools folder.
        quick_asks: Adds the questions a sample ships to the learner's own.
    """

    def __init__(
        self,
        catalog: SampleCatalog,
        ledger: InstallLedger,
        memory_stage: NoteTypeEntryLink,
        presets: Mapping[str, NoteTypeScopeLink],
        tools: UserToolFolder,
        quick_asks: QuickAskLink,
    ) -> None:
        self._catalog = catalog
        self._ledger = ledger
        self._memory_stage = memory_stage
        self._presets = dict(presets)
        self._quick_asks = quick_asks
        self._tools = tools

    @classmethod
    def build(
        cls,
        repo: ConfigSections,
        catalog: SampleCatalog,
        tools: UserToolFolder,
        col: Any = None,
    ) -> SampleLibrary:
        """The library over ``repo`` (the config seam) — what the glue constructs.

        ``col``: the collection it installs into, for a run without Anki's window (None: the
        one open in Anki).
        """
        note_types = NoteTypeLookup(col)
        return cls(
            catalog,
            InstallLedger(repo),
            NoteTypeEntryLink(repo, MEMORY_STAGE_SECTION),
            {
                section: NoteTypeScopeLink(repo, section, note_types.id_of)
                for section in PRESET_KEYS
            },
            tools,
            QuickAskLink(repo, note_types.id_of, note_types.has),
        )

    def samples(self, *, include_hidden: bool = False) -> list[Sample]:
        """The samples to list."""
        return self._catalog.samples(include_hidden=include_hidden)

    def status(
        self,
        sample: Sample,
        note_type_names: Collection[str],
        same_name: Optional[NoteTypeNames] = None,
    ) -> SampleStatus:
        """Where ``sample`` stands in this collection AND on this computer.

        Args:
            sample: The sample.
            note_type_names: The collection's note types.
            same_name: The names inside the note type called like the sample, if any.
        """
        return self._ledger.status(
            sample, note_type_names, self.missing_tools(sample), same_name
        )

    def members(self, bundle: Sample) -> list[Sample]:
        """The samples ``bundle`` installs, in its order (none for a sample that is no bundle)."""
        return self._catalog.members(bundle)

    def bundle_of(self, sample: Sample) -> Optional[Sample]:
        """The bundle ``sample`` is installed with, or None."""
        return self._catalog.bundle_of(sample)

    def bundle_status(
        self, bundle: Sample, members: Mapping[str, SampleStatus]
    ) -> SampleStatus:
        """Where ``bundle`` stands, given each member's own status (see the ledger)."""
        return self._ledger.bundle_status(bundle, members)

    def member_steps(
        self, bundle: Sample, members: Mapping[str, SampleStatus]
    ) -> list[MemberStep]:
        """How each member of ``bundle`` goes in, in its order, from its own status.

        A member that has nothing to install (a placeholder) is left out.
        """
        steps = []
        for member in self.members(bundle):
            status = members.get(member.id, SampleStatus.NOT_INSTALLED)
            if status is SampleStatus.COMING_SOON:
                continue
            mode = _MEMBER_MODES.get(status)
            target = ""
            if mode is InstallMode.UPDATE and status is not SampleStatus.IN_COLLECTION:
                target = self.installed_as(member) or ""
            steps.append(MemberStep(member, mode, target))
        return steps

    def finish_bundle(
        self, bundle: Sample, reports: Collection[InstallReport]
    ) -> InstallReport:
        """Record ``bundle`` once every member is in, and say it all in one summary.

        Args:
            bundle: The bundle.
            reports: What finishing each member said, in order.
        """
        self.record_bundle(bundle)
        lines: list[str] = []
        for report in reports:
            lines.extend(line for line in report.lines() if line not in lines)
        names = ", ".join(member.title for member in self.members(bundle))
        headline = i18n.t(
            "“{title}” is ready: {names}.",
            "“{title}” đã sẵn sàng: {names}.",
            title=bundle.title,
            names=names,
        )
        return InstallReport(
            headline=headline, tools=ToolCopyResult(), details=tuple(lines)
        )

    def record_bundle(self, bundle: Sample) -> InstalledRecord:
        """Record ``bundle`` as installed at its version (its members keep their own records)."""
        record = InstalledRecord(version=bundle.manifest.version, note_type="")
        self._ledger.save(bundle.id, record)
        return record

    @property
    def guide_language(self) -> str:
        """The language the guides are read in: Omnia's interface language (its one EN | VI
        switch is the settings window's)."""
        return i18n.language()

    def missing_tools(self, sample: Sample) -> list[str]:
        """The sample's tools with no file on this computer (tools never sync); a bundle's are
        its members'."""
        samples = self.members(sample) if sample.is_bundle else [sample]
        slugs = dict.fromkeys(slug for each in samples for slug in each.tools)
        return [slug for slug in slugs if self._tools.read(slug) is None]

    def installed_as(self, sample: Sample) -> Optional[str]:
        """The note type ``sample`` was last installed as, if the library installed it."""
        record = self._ledger.record(sample.id)
        return record.note_type if record else None

    def installed_version(self, sample: Sample) -> Optional[str]:
        """The version of ``sample`` last installed, if the library installed it."""
        record = self._ledger.record(sample.id)
        return record.version if record else None

    def installed_note_types(
        self, note_type_names: Collection[str]
    ) -> dict[str, Sample]:
        """``{note type: sample}`` for every sample installed in this collection.

        Installed as the status says it (Installed, Update available, Tools missing on this
        computer): the install record names a note type the collection has. A sample that is
        only *In your collection* is not: the library did not install it. Samples still being
        prepared count too: one can be installed all the same.
        """
        found: dict[str, Sample] = {}
        for sample in self.samples(include_hidden=True):
            record = self._ledger.record(sample.id)
            if record is not None and record.note_type in note_type_names:
                found.setdefault(record.note_type, sample)
        return found

    @staticmethod
    def installer(sample: Sample) -> SampleInstaller:
        """The collection-side installer for ``sample``."""
        return SampleInstaller(sample)

    def tool_plan(self, sample: Sample) -> list[ToolAction]:
        """How each of ``sample``'s tools relates to the file already here."""
        record = self._ledger.record(sample.id)
        return self._tools.plan(sample.tools, record.tools if record else {})

    @staticmethod
    def conflicts(actions: list[ToolAction]) -> list[str]:
        """The slugs that need the user's say before they are replaced."""
        return [a.slug for a in actions if a.change is ToolChange.CONFLICT]

    def finish(
        self,
        sample: Sample,
        plan: InstallPlan,
        actions: list[ToolAction],
        *,
        replace: Collection[str] = (),
    ) -> InstallReport:
        """The steps after the collection op succeeded: tools, Memory Stages, presets, the record.

        Args:
            sample: The sample just installed.
            plan: The plan the collection op carried out.
            actions: The tool plan from :meth:`tool_plan`.
            replace: The conflicting tools the user agreed to replace.
        """
        copied = self._tools.apply(actions, sample.tools, replace=replace)
        renames = FieldRenameSeed(sample.manifest.retired_fields.successors())
        if not renames.is_empty and self._memory_stage.has_entry(plan.target_name):
            # Before the sample's preset: a stored swap naming a retired field would keep the
            # sample's new swap out (``merged_into`` keeps what the learner has).
            self._memory_stage.write(plan.target_name, renames)
        memory_stage_written = self._memory_stage.write(
            plan.target_name, sample.manifest.memory_stage
        )
        presets_written = self._write_presets(sample, plan.target_name)
        asks_added = self._quick_asks.write(
            sample.id, plan.target_name, sample.manifest.quick_asks
        )
        self._ledger.save(
            sample.id,
            InstalledRecord(
                version=sample.manifest.version,
                note_type=plan.target_name,
                tools=copied.installed_fingerprints(sample.tools),
            ),
        )
        if plan.mode is InstallMode.UPDATE:
            headline = i18n.t(
                "“{title}” is updated as the note type “{name}”.",
                "Đã cập nhật “{title}” thành note type “{name}”.",
                title=sample.title,
                name=plan.target_name,
            )
        else:
            headline = i18n.t(
                "“{title}” is installed as the note type “{name}”.",
                "Đã cài “{title}” thành note type “{name}”.",
                title=sample.title,
                name=plan.target_name,
            )
        return InstallReport(
            headline=headline,
            tools=copied,
            memory_stage_written=memory_stage_written,
            presets_written=presets_written,
            quick_asks_added=asks_added,
        )

    def _write_presets(self, sample: Sample, note_type: str) -> tuple[str, ...]:
        """Write what ``sample`` presets in each feature for ``note_type``; return the names of
        the features it wrote into (the component's name, else its section)."""
        written = []
        for section, preset in sample.manifest.settings.by_section.items():
            if self._presets[section].write(note_type, preset):
                component = get_registered().get(section)
                written.append(
                    component.name if component and component.name else section
                )
        return tuple(written)

    @staticmethod
    def refresh_derived_fields(sample: Sample, plan: InstallPlan) -> bool:
        """After an UPDATE, ask Smart Notes to work the derived fields out again on every note.

        An update can ship a fixed tool or new sources for a derived row (a picker, a filename
        extractor), and the notes already in the collection would keep the values made the old
        way. Smart Notes owns that work and is asked for it BY NAME (ADR-019); when it is off
        there is no one to ask, and nothing happens. Main thread only, and only after Smart
        Notes has loaded the tools the update wrote.

        Returns:
            True when Smart Notes started (or queued) a refresh.
        """
        if plan.mode is not InstallMode.UPDATE or sample.smart_notes_entry is None:
            return False
        refresher: Any = services.lookup(DERIVED_REFRESH_SERVICE)
        if refresher is None:
            return False
        return bool(refresher.refresh_note_type(plan.target_name))

    def mark_installed(self, sample: Sample) -> InstalledRecord:
        """Record ``sample`` as installed as the note type of its own name — and change nothing.

        For a collection that already holds the sample (status ``IN_COLLECTION``). Only a tool
        whose file already holds the sample's exact text is recorded as the library's, so a
        tool the user wrote or edited still counts as theirs at the next update.

        Raises:
            ValueError: The sample has no note type (a placeholder).
        """
        if sample.note_type is None:
            raise ValueError(f"“{sample.title}” has no note type to record.")
        actions = self._tools.plan(sample.tools, {})
        record = InstalledRecord(
            version=sample.manifest.version,
            note_type=sample.note_type.name,
            tools={
                a.slug: fingerprint(sample.tools[a.slug])
                for a in actions
                if a.change is ToolChange.SAME
            },
        )
        self._ledger.save(sample.id, record)
        return record

    def install_tools(
        self,
        sample: Sample,
        actions: list[ToolAction],
        *,
        replace: Collection[str] = (),
    ) -> InstallReport:
        """Write ONLY the tools, on this computer — no collection change.

        For a computer that got the note type and the install record by sync: its collection
        is complete, and running the collection half again there would rewrite a synced note
        type for nothing. The record's fingerprints are refreshed for the tools now on disk.
        """
        copied = self._tools.apply(actions, sample.tools, replace=replace)
        record = self._ledger.record(sample.id)
        kept = {**(record.tools if record else {})}
        for slug in copied.kept:
            kept.pop(slug, None)
        self._ledger.save_tools(
            sample.id, {**kept, **copied.installed_fingerprints(sample.tools)}
        )
        return InstallReport(
            headline=i18n.t(
                "“{title}”: its tools are on this computer now.",
                "“{title}”: công cụ của mẫu đã có trên máy tính này.",
                title=sample.title,
            ),
            tools=copied,
        )

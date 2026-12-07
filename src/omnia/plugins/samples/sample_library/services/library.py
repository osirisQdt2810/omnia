"""The sample library as the dialog sees it: one object owning the catalog and every writer.

The dialog is Qt glue; everything it decides goes through :class:`SampleLibrary`, so the
whole install — status, tool plan, the post-collection steps and the summary the user reads —
is exercised by headless tests with a fake repository and a ``tmp_path`` tools folder.

An install runs in two halves because the halves need different threads. The collection half
(:class:`~omnia.plugins.samples.sample_library.services.installer.SampleInstaller`) runs inside a
``CollectionOp``, off the main thread, as one undo step. :meth:`SampleLibrary.finish` runs after
it succeeds, on the main thread: it copies the tools, hands the template roles to Word Mastery
and the answer fields to Voice Answer, and records the install. None of that is part of the undo step — files and add-on config are
not the collection's to undo — which the guide states.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Optional

from omnia.core.language import i18n
from omnia.plugins.samples.sample_library.domain.catalog import Sample, SampleCatalog
from omnia.plugins.samples.sample_library.domain.note_type import NoteTypeNames
from omnia.plugins.samples.sample_library.services.installer import (
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.samples.sample_library.services.ledger import (
    VOICE_ANSWER_SECTION,
    WORD_MASTERY_SECTION,
    ConfigSections,
    InstalledRecord,
    InstallLedger,
    NoteTypeEntryLink,
    SampleStatus,
)
from omnia.plugins.samples.sample_library.services.tools import (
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
    roles_written: bool = False
    voice_written: bool = False

    @property
    def loads_tools(self) -> bool:
        """New tools were written: Smart Notes loads them when it starts (the settings window
        starts it again when it runs, or it loads them once it is turned on)."""
        return bool(self.tools.written)

    def lines(self) -> list[str]:
        """The summary, as short lines, in Omnia's language."""
        lines = [self.headline]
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
        if self.roles_written:
            lines.append(
                i18n.t(
                    "Card roles were set up for Memory Stages.",
                    "Đã thiết lập vai trò thẻ cho Memory Stages.",
                )
            )
        if self.voice_written:
            lines.append(
                i18n.t(
                    "Voice Answer now knows which fields hold this note type's answer.",
                    "Voice Answer đã biết field nào chứa câu trả lời của note type này.",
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


class SampleLibrary:
    """The catalog plus the install record, the Word Mastery link and the tools folder."""

    def __init__(
        self,
        catalog: SampleCatalog,
        ledger: InstallLedger,
        roles: NoteTypeEntryLink,
        voice: NoteTypeEntryLink,
        tools: UserToolFolder,
    ) -> None:
        self._catalog = catalog
        self._ledger = ledger
        self._roles = roles
        self._voice = voice
        self._tools = tools

    @classmethod
    def build(
        cls, repo: ConfigSections, catalog: SampleCatalog, tools: UserToolFolder
    ) -> SampleLibrary:
        """The library over ``repo`` (the config seam) — what the glue constructs."""
        return cls(
            catalog,
            InstallLedger(repo),
            NoteTypeEntryLink(repo, WORD_MASTERY_SECTION),
            NoteTypeEntryLink(repo, VOICE_ANSWER_SECTION),
            tools,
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

    @property
    def guide_language(self) -> str:
        """The language the guides are read in: Omnia's interface language (its one EN | VI
        switch is the settings window's)."""
        return i18n.language()

    def missing_tools(self, sample: Sample) -> list[str]:
        """The sample's tools with no file on this computer (tools never sync)."""
        return [slug for slug in sample.tools if self._tools.read(slug) is None]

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
        """The steps after the collection op succeeded: tools, roles, fields, the record.

        Args:
            sample: The sample just installed.
            plan: The plan the collection op carried out.
            actions: The tool plan from :meth:`tool_plan`.
            replace: The conflicting tools the user agreed to replace.
        """
        copied = self._tools.apply(actions, sample.tools, replace=replace)
        roles_written = self._roles.write(
            plan.target_name, sample.manifest.word_mastery
        )
        voice_written = self._voice.write(
            plan.target_name, sample.manifest.voice_answer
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
            roles_written=roles_written,
            voice_written=voice_written,
        )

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

    def reconcile_tool_records(self) -> list[str]:
        """Record as the library's every installed sample tool whose file is the shipped text.

        A tool's file can come to hold exactly what a sample ships without the library writing
        it: the one-time import rewrite (ADR-078) turns an untouched copy of an older sample's
        tool into the text the sample now ships. Recording its fingerprint keeps the next update
        from reading that file as the learner's own and asking about a conflict. A file that
        differs from the shipped text keeps the record it had.

        Returns:
            The ids of the samples whose record changed.
        """
        changed = []
        for sample in self.samples(include_hidden=True):
            record = self._ledger.record(sample.id)
            if record is None:
                continue
            tools = dict(record.tools)
            for slug, text in sample.tools.items():
                if self._tools.read(slug) == text:
                    tools[slug] = fingerprint(text)
            if tools != record.tools:
                self._ledger.save_tools(sample.id, tools)
                changed.append(sample.id)
        return changed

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

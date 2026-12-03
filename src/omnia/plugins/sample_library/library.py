"""The sample library as the dialog sees it: one object owning the catalog and every writer.

The dialog is Qt glue; everything it decides goes through :class:`SampleLibrary`, so the
whole install — status, tool plan, the post-collection steps and the summary the user reads —
is exercised by headless tests with a fake repository and a ``tmp_path`` tools folder.

An install runs in two halves because the halves need different threads. The collection half
(:class:`~omnia.plugins.sample_library.installer.SampleInstaller`) runs inside a
``CollectionOp``, off the main thread, as one undo step. :meth:`SampleLibrary.finish` runs after
it succeeds, on the main thread: it copies the tools, hands the template roles to Word Mastery
and records the install. None of that is part of the undo step — files and add-on config are
not the collection's to undo — which the guide states.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Optional

from omnia.core import i18n
from omnia.core.i18n import UiLanguage
from omnia.plugins.sample_library.catalog import Sample, SampleCatalog
from omnia.plugins.sample_library.installer import (
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.sample_library.ledger import (
    ConfigSections,
    InstalledRecord,
    InstallLedger,
    SampleStatus,
    WordMasteryRolesLink,
)
from omnia.plugins.sample_library.note_type import NoteTypeNames
from omnia.plugins.sample_library.tools import (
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

    @property
    def needs_restart(self) -> bool:
        """Smart Notes loads user tools when it starts; a newly written one needs a restart."""
        return bool(self.tools.written)

    def lines(self) -> list[str]:
        """The summary, as short lines."""
        lines = [self.headline]
        if self.tools.written:
            lines.append("Tools installed: " + ", ".join(self.tools.written) + ".")
        if self.tools.kept:
            lines.append("Your own versions kept: " + ", ".join(self.tools.kept) + ".")
        for slug, path in self.tools.backups.items():
            lines.append(f"Your previous {slug} is saved as {path.name}.")
        for slug, reason in self.tools.failed.items():
            lines.append(f"Could not write the tool {slug}: {reason}")
        if self.roles_written:
            lines.append("Card roles were set up for Memory Stages.")
        if self.needs_restart:
            lines.append("Restart Anki so Smart Notes loads the new tools.")
        return lines


class SampleLibrary:
    """The catalog plus the install record, the Word Mastery link and the tools folder."""

    def __init__(
        self,
        catalog: SampleCatalog,
        ledger: InstallLedger,
        roles: WordMasteryRolesLink,
        tools: UserToolFolder,
        language: UiLanguage,
    ) -> None:
        self._catalog = catalog
        self._ledger = ledger
        self._roles = roles
        self._tools = tools
        self._language = language

    @classmethod
    def build(
        cls, repo: ConfigSections, catalog: SampleCatalog, tools: UserToolFolder
    ) -> SampleLibrary:
        """The library over ``repo`` (the config seam) — what the glue constructs."""
        return cls(
            catalog,
            InstallLedger(repo),
            WordMasteryRolesLink(repo),
            tools,
            UiLanguage(repo),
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
        """The language the guides are read in: Omnia's interface language."""
        return i18n.language()

    def choose_guide_language(self, language: str) -> None:
        """Switch Omnia to ``language`` (the library's EN / VI mirrors the settings header's)."""
        self._language.choose(language)

    def missing_tools(self, sample: Sample) -> list[str]:
        """The sample's tools with no file on this computer (tools never sync)."""
        return [slug for slug in sample.tools if self._tools.read(slug) is None]

    def installed_as(self, sample: Sample) -> Optional[str]:
        """The note type ``sample`` was last installed as, if the library installed it."""
        record = self._ledger.record(sample.id)
        return record.note_type if record else None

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
        """The steps after the collection op succeeded: tools, roles, the install record.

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
        self._ledger.save(
            sample.id,
            InstalledRecord(
                version=sample.manifest.version,
                note_type=plan.target_name,
                tools=copied.installed_fingerprints(sample.tools),
            ),
        )
        verb = "updated" if plan.mode is InstallMode.UPDATE else "installed"
        return InstallReport(
            headline=f"“{sample.title}” is {verb} as the note type “{plan.target_name}”.",
            tools=copied,
            roles_written=roles_written,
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
            headline=f"“{sample.title}”: its tools are on this computer now.",
            tools=copied,
        )

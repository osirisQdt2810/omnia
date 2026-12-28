"""The samples as Omnia's settings window shows them: one pane each (decision item 11, ADR-040).

Each sample is a row of the Samples pane (opened from the Samples item of the sidebar), and its
pane says where it stands in this collection, offers the buttons that status calls for (Install,
Update, Install tools, Mark as installed), lists the note type features on its note type, and
reads its study guide in place, one tab per section (decision items 14 and 15). A feature that is
the sample's own is a form there, saved as it changes, with Undo; one drawn elsewhere (samples
share it, or its bundle holds it) is a row that opens the place it is drawn in, the one place it
has (:mod:`.places`).

A bundle (ADR-107) is one pane for its members: its status sums theirs, its buttons install and
update them all, it lists them, and it draws the features its members alone use; a member keeps
its pane (its guide), found by search, which sends the learner to its bundle to install or update
it. A member that ships no
guide of its own reads its bundle's, on its own tab (ADR-130).

:class:`SamplePanes` decides all of that from the catalog, the install record and the collection;
the settings window only routes the page's ops to it. The install flows themselves ask questions
in Qt dialogs (:mod:`~omnia.gui.samples.library.actions`).

No ``aqt`` import: the collection is read through :class:`CollectionReader`, which tests replace.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.guides import GuideCatalog, GuideDocument, SettingValues
from omnia.core.language.i18n import DEFAULT_LANGUAGE, Text, t, tr
from omnia.core.registry import get_registered
from omnia.core.system import anki_compat
from omnia.gui.samples.library.feature_settings import (
    BundleMember,
    FeatureSettings,
)
from omnia.gui.samples.library.features_pane import FeaturesPane
from omnia.gui.samples.library.leads import CardFronts, FeatureLeads, SettingLeads
from omnia.gui.samples.library.places import FeaturePlaces
from omnia.gui.samples.library.update_notes import UpdateNotes
from omnia.gui.shell.guides.tabs import GuideTabs
from omnia.gui.shell.settings.faces import Faces
from omnia.gui.shell.settings.form import ShortcutDescriber
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.page.entries import (
    SAMPLE_PANE_PREFIX,
    SampleAction,
    SampleModel,
)
from omnia.plugins.samples.library.catalog import Sample, SampleCatalog
from omnia.plugins.samples.library.install.coordinator import SampleLibrary
from omnia.plugins.samples.library.install.ledger import SampleStatus
from omnia.plugins.samples.library.install.note_type import NoteTypeNames
from omnia.plugins.samples.library.install.tools import UserToolFolder
from omnia.plugins.samples.sample import (
    FeatureDeclarations,
    SampleFeature,
    registered_sample_features,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

logger = get_logger("sample_library")

#: The hue each status is drawn in (a name from ``gui/shell/kit/web/tokens.css``).
TONES: dict[SampleStatus, str] = {
    SampleStatus.INSTALLED: "green",
    SampleStatus.OUTDATED: "amber",
    SampleStatus.TOOLS_MISSING: "rose",
    SampleStatus.NOT_INSTALLED: "indigo",
    SampleStatus.IN_COLLECTION: "teal",
    SampleStatus.NAME_TAKEN: "violet",
    SampleStatus.COMING_SOON: "slate",
}

#: The ops of a sample's buttons (``sample-action``), in the order they are drawn.
ACTIONS = ("tools", "mark", "install", "update")

#: The op of a button a feature brings: this, then the feature's id.
FEATURE_OP = "feature:"
SECOND_OP = "second:"

#: The sample features whose pane draws a page of its own under the sample's body.
FRAMED_FEATURES = frozenset({"study_path"})

#: Said on a member's pane: where it is installed and updated.
PART_OF = Text(
    "Installed and updated with “{bundle}”: open it to install or update.",
    "Được cài và cập nhật cùng “{bundle}”: hãy mở nó để cài hoặc cập nhật.",
)

#: Said where a sample's features would be, when it brings none and none was added to it.
NONE_DECLARED = Text(
    "This sample brings no note type features. Once it is installed, Features beside "
    "Samples & study can add one to its note type.",
    "Mẫu này không kèm tính năng nào cho note type. Khi đã cài, nút Tính năng cạnh "
    "Mẫu & cách học có thể thêm một tính năng vào note type của nó.",
)


class CollectionReader:
    """The collection's note types, as a sample's pane reads them; nothing read is fatal.

    What the pane shows around an install is decoration: a collection that cannot be read reads
    as having no note types, and the guide and the buttons still open.
    """

    @staticmethod
    def note_types() -> list[str]:
        """The collection's note type names (none when it cannot be read)."""
        try:
            return anki_compat.note_type_names()
        except Exception:
            logger.exception("sample_library: could not read the note types")
            return []

    @classmethod
    def same_name(cls, sample: Sample, names: list[str]) -> Optional[NoteTypeNames]:
        """The fields and card types of the note type called like ``sample``, if any."""
        if sample.note_type is None or sample.note_type.name not in names:
            return None
        return cls.names_of(sample.note_type.name)

    @staticmethod
    def names_of(name: str) -> Optional[NoteTypeNames]:
        """The fields and card types of the note type ``name`` (None when unreadable)."""
        try:
            return NoteTypeNames(
                fields=tuple(anki_compat.note_type_field_names(name)),
                templates=tuple(anki_compat.note_type_template_names(name)),
            )
        # Unreadable reads as "not the sample".
        except Exception:
            logger.exception("sample_library: could not read the note type %r", name)
            return None

    @staticmethod
    def fronts(name: str) -> CardFronts:
        """The note type ``name``'s id and its cards' fronts (none when unreadable)."""
        try:
            sources = anki_compat.note_type_template_sources(name)
            return CardFronts(
                anki_compat.note_type_id(name),
                {card: front for card, front, _back in sources},
            )
        except Exception:
            logger.exception("sample_library: could not read the cards of %r", name)
            return CardFronts()


class SamplePanes:
    """Every sample's pane: its item, its state and buttons, its features, its guide.

    Args:
        repo: The config repository (the install record and the features' sections).
        guides: Omnia's guides, where a feature's guide is looked up.
        catalog: The samples; defaults to the shipped ``samples/`` folder.
        tools_dir: The user tools folder; defaults to ``user_files/tools``.
        reader: How the collection is read; :class:`CollectionReader` by default.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        guides: GuideCatalog,
        *,
        catalog: Optional[SampleCatalog] = None,
        tools_dir: Optional[Path] = None,
        reader: Optional[CollectionReader] = None,
    ) -> None:
        if tools_dir is None:
            from omnia import addon_user_files_dir

            tools_dir = addon_user_files_dir() / "tools"
        self._repo = repo
        self._guides = guides
        self._catalog = catalog or SampleCatalog(SampleCatalog.default_root())
        self._reader = reader or CollectionReader()
        self.library = SampleLibrary.build(
            repo, self._catalog, UserToolFolder(tools_dir)
        )
        self._places = FeaturePlaces(self._catalog)
        self._leads = FeatureLeads(
            repo, get_registered(), self._reader.fronts, self._places
        )
        #: The Features pane: the features samples share, one tab each.
        self.features_pane = FeaturesPane(
            repo, guides, self._catalog, self._reader, self.library, self._places
        )
        #: What the last feature save replaced: ``(feature id, {key: value before})``.
        self._undo: Optional[tuple[str, dict[str, Any]]] = None

    # --- what the page lists -------------------------------------------------------------
    def models(self) -> list[SampleModel]:
        """Every sample, as the page draws it: each with a pane, and an item where it is listed.

        A sample still being prepared (``hidden`` in its manifest) has its pane too; the page
        lists it only in search (:attr:`SampleModel.hidden`). Each carries the button its
        status points at, for its row of the Samples pane, and — with an update available — its
        newest change.
        """
        names = self._reader.note_types()
        return [
            SampleModel(
                id=sample.id,
                title=sample.title,
                summary=sample.manifest.summary,
                intro=sample.manifest.intro or "",
                status=status.label,
                tone=TONES[status],
                has_guide=bool(self._guide_of(sample)[0].guides),
                hidden=sample.manifest.hidden,
                action=self._primary(sample, status),
                news=self._news(sample, status),
                part_of=bundle.title if bundle is not None else "",
                bundle_pane=(
                    SAMPLE_PANE_PREFIX + bundle.id if bundle is not None else ""
                ),
                features=tuple(
                    (feature.id, feature.name) for feature in self._places.owned(sample)
                ),
                framed=self.framed(sample),
                hue=Faces.sample_hue(sample),
                face=Faces.sample(sample),
            )
            for sample in self.library.samples(include_hidden=True)
            for status in (self.status(sample, names),)
            for bundle in (self.library.bundle_of(sample),)
        ]

    def framed(self, sample: Sample) -> bool:
        """Whether ``sample``'s pane draws a page of its own (a feature it brings has one)."""
        return any(
            feature.id in FRAMED_FEATURES
            for feature, _decl in FeatureDeclarations.offered(sample)
        )

    def framed_samples(self) -> list[Sample]:
        """Every sample whose pane draws a page of its own."""
        return [s for s in self.library.samples(include_hidden=True) if self.framed(s)]

    def _primary(self, sample: Sample, status: SampleStatus) -> Optional[SampleAction]:
        """The button ``status`` points at (its pane draws it first), or None."""
        return next(
            (
                SampleAction(op=action["op"], label=action["label"])
                for action in self._actions(sample, status)
                if action["primary"] and action["enabled"]
            ),
            None,
        )

    def _news(self, sample: Sample, status: SampleStatus) -> str:
        """The newest change, as one line, while an update is available; else ``""``."""
        if status is not SampleStatus.OUTDATED:
            return ""
        notes = self.update_notes(sample, with_structure=False)
        return notes.headline if notes else ""

    def update_notes(
        self, sample: Sample, *, with_structure: bool = True
    ) -> Optional[UpdateNotes]:
        """What updating ``sample`` brings since the installed version; None if not installed.

        Args:
            sample: The sample.
            with_structure: Whether to read the installed note type, to tell whether the
                update adds a field or card type, or renames or removes a field (the overview's
                one line does not need it).
        """
        if sample.is_bundle:
            return self._bundle_notes(sample, with_structure=with_structure)
        installed = self.library.installed_version(sample)
        if installed is None:
            return None
        names = (
            self._reader.names_of(self.update_target(sample))
            if with_structure
            else None
        )
        return UpdateNotes(
            changes=sample.manifest.changes.newer_than(installed),
            adds_structure=(
                names is not None
                and sample.note_type is not None
                and (
                    not names.carries(sample.note_type)
                    or sample.manifest.retired_fields.applies_to(names.fields)
                )
            ),
        )

    def _bundle_notes(self, bundle: Sample, *, with_structure: bool) -> UpdateNotes:
        """A bundle's changes since its installed version (all of them before its first
        Update, which adopts members installed alone); structure from any member."""
        installed = self.library.installed_version(bundle) or "0"
        adds = with_structure and any(
            notes.adds_structure
            for member in self.library.members(bundle)
            if (notes := self.update_notes(member)) is not None
        )
        return UpdateNotes(
            changes=bundle.manifest.changes.newer_than(installed), adds_structure=adds
        )

    def member_statuses(
        self, bundle: Sample, names: Optional[list[str]] = None
    ) -> dict[str, SampleStatus]:
        """Each member of ``bundle``'s own status, by sample id."""
        names = self._reader.note_types() if names is None else names
        return {
            member.id: self.library.status(
                member, names, self._reader.same_name(member, names)
            )
            for member in self.library.members(bundle)
        }

    def sample(self, sample_id: str) -> Optional[Sample]:
        """The sample ``sample_id`` (one being prepared included: its pane opens), or None."""
        return next(
            (s for s in self.library.samples(include_hidden=True) if s.id == sample_id),
            None,
        )

    def sample_of_pane(self, pane_id: str) -> Optional[Sample]:
        """The sample whose pane ``pane_id`` is (``sample:<id>``), or None."""
        if not pane_id.startswith(SAMPLE_PANE_PREFIX):
            return None
        return self.sample(pane_id[len(SAMPLE_PANE_PREFIX) :])

    def status(self, sample: Sample, names: Optional[list[str]] = None) -> SampleStatus:
        """Where ``sample`` stands, looking inside a same-name note type to recognise it."""
        names = self._reader.note_types() if names is None else names
        if sample.is_bundle:
            return self.library.bundle_status(
                sample, self.member_statuses(sample, names)
            )
        return self.library.status(sample, names, self._reader.same_name(sample, names))

    def update_target(self, sample: Sample) -> str:
        """The note type Update rewrites: the one installed, else the sample's own name (a
        bundle's: each member's, joined)."""
        if sample.is_bundle:
            return ", ".join(
                self.update_target(member) for member in self.library.members(sample)
            )
        installed = self.library.installed_as(sample)
        if installed:
            return installed
        return sample.note_type.name if sample.note_type else sample.title

    # --- what its pane draws -------------------------------------------------------------
    def payload(
        self,
        sample: Sample,
        *,
        choices: Optional[CollectionChoices] = None,
        describe_shortcut: ShortcutDescriber = str,
    ) -> dict[str, Any]:
        """Everything the sample's pane draws below its header, as it stands now.

        Returns:
            ``{"id", "title", "version", "status": {"label", "explanation", "tone"},
            "actions": [{"op", "label", "tip", "enabled", "primary"}], "whatsNew", "news",
            "features": [...], "used": [...], "setUp": [...], "featuresNote"}``: with an update available, ``whatsNew`` is
            what it brings (:meth:`UpdateNotes.payload`, else None) and ``news`` its newest
            change in one line for the sample's rows; ``used`` is every sample feature it uses
            and ``setUp`` Omnia's own features it sets up, a row each that leads there
            (:class:`FeatureLeads`); ``features`` the form of each one drawn on this page
            (:meth:`FeatureSettings.payload`, with ``guide`` when its guide ships); and the line
            said in their place when there are none or they cannot be read.
        """
        names = self._reader.note_types()
        status = self.status(sample, names)
        features, used, note = self._features(sample, names, choices, describe_shortcut)
        notes = self.update_notes(sample) if status is SampleStatus.OUTDATED else None
        bundle = self.library.bundle_of(sample)
        explanation = (
            tr(PART_OF.format(bundle=bundle.title))
            if bundle is not None
            else tr(status.explanation)
        )
        return {
            "id": sample.id,
            "title": sample.title,
            "version": t(
                "version {version}",
                "phiên bản {version}",
                version=sample.manifest.version,
            ),
            "status": {
                "label": tr(status.label),
                "explanation": explanation,
                "tone": TONES[status],
            },
            "actions": self._actions(sample, status),
            "whatsNew": notes.payload() if notes else None,
            "news": notes.headline if notes else "",
            "features": features,
            "used": used,
            "setUp": self._set_up(sample, names),
            "featuresNote": note,
            "members": self._members(sample, names),
            "partOf": (
                {"id": bundle.id, "title": bundle.title} if bundle is not None else None
            ),
        }

    def _members(self, sample: Sample, names: list[str]) -> list[dict[str, Any]]:
        """A bundle's members as its pane lists them: each with its role (what it is for, and
        the sentence behind its ⓘ; ``""`` when the manifest names none), the note type it is
        (the one installed, else the sample's own), its status and its pane."""
        if not sample.is_bundle:
            return []
        statuses = self.member_statuses(sample, names)
        roles = sample.manifest.member_roles
        return [
            {
                "id": member.id,
                "pane": SAMPLE_PANE_PREFIX + member.id,
                "title": member.title,
                "noteType": self.update_target(member),
                "role": tr(role.title) if role else "",
                "roleHelp": tr(role.help) if role else "",
                "version": member.manifest.version,
                "status": tr(statuses[member.id].label),
                "tone": TONES[statuses[member.id]],
            }
            for member in self.library.members(sample)
            for role in (roles.get(member.id),)
        ]

    def _bundle_members(self, sample: Sample) -> list[BundleMember]:
        """A bundle's members as its feature forms name them: note type, role, its ⓘ."""
        roles = sample.manifest.member_roles
        return [
            BundleMember(
                note_type=self.update_target(member),
                role=tr(role.title) if role else "",
                help=tr(role.help) if role else "",
            )
            for member in self.library.members(sample)
            for role in (roles.get(member.id),)
        ]

    def _actions(self, sample: Sample, status: SampleStatus) -> list[dict[str, Any]]:
        """The buttons ``status`` calls for, in :data:`ACTIONS` order, the one it points at first.

        Install only where the sample is not on this machine yet (``NOT_INSTALLED``, or a name
        clash it can still install as a copy beside, ``NAME_TAKEN``); Update only where a newer
        version is to bring (``OUTDATED``), or where a same-name note type already carries the
        sample's fields and card types but was never recorded installed (``IN_COLLECTION`` — its
        templates and styling may still be old; :attr:`SampleStatus.explanation` says so there).
        An installed, current sample (``INSTALLED``) offers neither. Install tools only where
        it is the answer (a computer that got the sample by sync, so Install is off: it would
        rewrite a synced note type for nothing); Mark as installed only where the collection
        already holds the sample. A button not called for is left out — never drawn disabled
        just to explain itself.
        """
        if self.library.bundle_of(sample) is not None:
            return []  # installed and updated with its bundle
        synced_here = status is SampleStatus.TOOLS_MISSING
        updatable = status in (SampleStatus.OUTDATED, SampleStatus.IN_COLLECTION)
        update_tip = t(
            "Bring “{name}” up to this version's card templates, styling and Smart "
            "Notes rules. Fields and notes are kept.",
            "Đưa card template, giao diện và quy tắc Smart Notes của “{name}” lên "
            "phiên bản này. Field và note được giữ nguyên.",
            name=self.update_target(sample),
        )
        primary = {
            SampleStatus.TOOLS_MISSING: "tools",
            SampleStatus.NOT_INSTALLED: "install",
            SampleStatus.NAME_TAKEN: "install",
            SampleStatus.OUTDATED: "update",
        }.get(status, "")
        buttons = {
            # "Tools" opens a sentence below: the sample's tools, not Anki's Tools menu.
            "tools": (
                t("Install tools", "Cài công cụ"),
                t(  # i18n: keep
                    "Copy this sample's tools to this computer. Tools are files and do not "
                    "sync; your collection already has the note type, so nothing in it "
                    "changes.",
                    "Chép công cụ của mẫu này vào máy tính này. Công cụ là file và không "
                    "đồng bộ; bộ sưu tập của bạn đã có note type, nên không có gì trong đó "
                    "thay đổi.",
                ),
                synced_here,
                synced_here,
            ),
            "mark": (
                t("Mark as installed", "Đánh dấu đã cài"),
                t(
                    "Your note type already is this sample: record it as installed, so the "
                    "library tells you about future updates. Nothing in your collection "
                    "changes.",
                    "Note type của bạn chính là mẫu này: ghi nhận là đã cài, để thư viện báo "
                    "cho bạn các bản cập nhật sau này. Không có gì trong bộ sưu tập thay đổi.",
                ),
                status is SampleStatus.IN_COLLECTION,
                True,
            ),
            "install": (
                t("Install", "Cài"),
                "",
                status in (SampleStatus.NOT_INSTALLED, SampleStatus.NAME_TAKEN),
                True,
            ),
            "update": (t("Update", "Cập nhật"), update_tip, updatable, True),
        }
        return [
            {
                "op": op,
                "label": label,
                "tip": tip,
                "enabled": enabled,
                "primary": op == primary,
            }
            for op in ACTIONS
            for label, tip, shown, enabled in (buttons[op],)
            if shown
        ] + self._feature_buttons(sample, status)

    @staticmethod
    def _feature_buttons(sample: Sample, status: SampleStatus) -> list[dict[str, Any]]:
        """The buttons of the features ``sample`` brings, once it is installed."""
        if status not in (SampleStatus.INSTALLED, SampleStatus.OUTDATED):
            return []
        return [
            {
                "op": op + feature.id,
                "label": tr(label),
                "tip": tr(feature.usage),
                "enabled": True,
                "primary": False,
            }
            for feature, _decl in FeatureDeclarations.offered(sample)
            for op, label in (
                (FEATURE_OP, feature.button),
                (SECOND_OP, feature.second_button),
            )
            if label
        ]

    def _features(
        self,
        sample: Sample,
        names: list[str],
        choices: Optional[CollectionChoices],
        describe_shortcut: ShortcutDescriber,
    ) -> tuple[list[dict[str, Any]], list[Mapping[str, Any]], str]:
        """The forms drawn on ``sample``'s page, a row for every feature it uses, and the line
        said when there is none.

        It uses what it declares, what its bundle runs on it, what was added to the note type it
        is installed as, and what this page alone draws (:meth:`_used`).
        """
        # Decoration like the list: a section that cannot be read must not stop the pane.
        try:
            declarations = FeatureDeclarations(self._catalog, self._repo, names)
            drawing = {
                "choices": choices,
                "describe_shortcut": describe_shortcut,
                "models": ModelChoices.read(self._repo),
            }
            blocks = [
                self._form(sample, feature, declarations, drawing)
                for feature in self._places.owned(sample)
            ]
            rows = self._leads.used(
                sample,
                self._used(sample, names, declarations),
                self._installed(sample, names),
                declarations,
            )
        except Exception:
            logger.exception("sample_library: could not read the sample features")
            return (
                [],
                [],
                t(
                    "The note type features could not be read — see the Omnia log.",
                    "Không đọc được tính năng của note type — xem log của Omnia.",
                ),
            )
        return blocks, rows, "" if rows else tr(NONE_DECLARED)

    def _used(
        self, sample: Sample, names: list[str], declarations: FeatureDeclarations
    ) -> list[type[SampleFeature]]:
        """Every sample feature ``sample`` uses, worked out from the declarations."""
        used = [feature for feature, _decl in FeatureDeclarations.offered(sample)]
        bundle = self.library.bundle_of(sample)
        if bundle is not None:
            used += [
                feature
                for feature, decl in FeatureDeclarations.offered(bundle)
                if sample.id in decl.members
            ]
        for name in self._installed(sample, names) if not sample.is_bundle else ():
            used += declarations.features_on(name)
        return list(dict.fromkeys([*used, *self._places.owned(sample)]))

    def _installed(self, sample: Sample, names: list[str]) -> list[str]:
        """The note types ``sample`` is installed as here: its own, or a bundle's members'."""
        members = self.library.members(sample) if sample.is_bundle else [sample]
        found = [self.library.installed_as(member) for member in members]
        return [name for name in found if name and name in names]

    def _set_up(self, sample: Sample, names: list[str]) -> list[Mapping[str, Any]]:
        """A row for each of Omnia's own features ``sample`` sets up."""
        try:
            installed = self._installed(sample, names)
            return self._leads.set_up(sample, installed[0] if installed else "")
        # Decoration, as the features' forms are.
        except Exception:
            logger.exception("sample_library: could not read what the sample sets up")
            return []

    def _form(
        self,
        sample: Sample,
        feature: type[SampleFeature],
        declarations: FeatureDeclarations,
        drawing: Mapping[str, Any],
    ) -> dict[str, Any]:
        """``feature``'s form on ``sample``'s page, the one place it is drawn in.

        A bundle that declares the feature itself says what each member is for, so its form has
        one switch per member (:meth:`FeatureSettings.members_payload`); one its members declare
        keeps each member's own entry (Band Estimate's skill).
        """
        settings = FeatureSettings(
            feature,
            declarations,
            self._repo,
            sample,
            SettingLeads(
                self._repo, get_registered(), self._reader.fronts, drawing["models"]
            ),
        )
        declaring = self._places.declaring(feature)
        others: list[str] = []
        if self._places.keeper(feature) is sample:
            # A bundle's own page speaks for its members; any other entry is drawn here.
            held = {
                self.update_target(member)
                for bundle in declaring
                for member in self.library.members(bundle)
            }
            others = [name for name in settings.rows() if name not in held]
        if sample.is_bundle and sample in declaring:
            form = settings.members_payload(
                self._bundle_members(sample), others, **drawing
            )
        else:
            form = settings.payload(
                [self.update_target(each) for each in declaring if not each.is_bundle],
                others,
                **drawing,
            )
        guide = bool(feature.guide) and self._guides.has(feature.guide)
        return {**form, "guide": guide, "face": Faces.feature(feature.id)}

    # --- its guide -----------------------------------------------------------------------
    def guide(
        self, sample: Sample, language: str, *, yours: Optional[SettingValues] = None
    ) -> dict[str, Any]:
        """The sample's study guide as tabs, one per section, in ``language`` (else English).

        Nothing is added to it: the guide's first How-to-use step is the one place the
        recommended setup is written. Given the learner's settings (``yours``), a default it
        quotes is followed by their own value where they changed it (``GuideTabs``).

        A member with no guide of its own reads its bundle's, opened on its tab (:meth:`_guide_of`).

        Returns:
            ``{"id", "name", "path", "title", "fallback", "tabs"}`` (``GuideTabs.payload``), or
            ``{}`` for a sample with no guide.
        """
        owner, tab = self._guide_of(sample)
        if not owner.guides:
            return {}
        english = owner.manifest.guide_files.get(DEFAULT_LANGUAGE, "guide.md")
        document = GuideDocument(
            path=f"{owner.id}/{english}",
            directory=owner.directory,
            texts=owner.guides,
        )
        # Its pictures are looked up beside it, never outside the samples.
        tabs = GuideTabs(GuideCatalog(owner.directory.parent), document, yours=yours)
        return {
            "id": SAMPLE_PANE_PREFIX + sample.id,
            "name": owner.title,
            **tabs.payload(language, section=tab),
        }

    def _guide_of(self, sample: Sample) -> tuple[Sample, int]:
        """Whose study guide ``sample``'s pane reads, and the tab it opens on.

        Its own, on its first tab; for a member of a bundle that ships none, the bundle's, on
        the member's place among the bundle's members: a course bundle's guide has one tab per
        member, in their order (ADR-130).
        """
        bundle = None if sample.guides else self.library.bundle_of(sample)
        if bundle is None or not bundle.guides:
            return sample, 0
        return bundle, bundle.manifest.members.index(sample.id)

    # --- its features' forms -------------------------------------------------------------
    def feature(self, feature_id: str) -> Optional[type[SampleFeature]]:
        """The sample feature ``feature_id`` (drawn on the Features pane or a sample's), or None."""
        return registered_sample_features().get(feature_id)

    def feature_refusal(
        self, feature: type[SampleFeature], values: Mapping[str, Any]
    ) -> str:
        """Why the feature's form may not be saved because it switches a note type on that
        the feature refuses now, or ``""`` (:meth:`SampleFeature.refusal`)."""
        declarations = FeatureDeclarations(
            self._catalog, self._repo, self._reader.note_types()
        )
        return FeatureSettings(feature, declarations, self._repo).refusal(values)

    def save_feature(
        self, feature: type[SampleFeature], values: Mapping[str, Any], *, pane: str = ""
    ) -> str:
        """Write what the feature's form posted; return why nothing was, or ``""``.

        The form on a bundle's pane (``pane``) that declares the feature's defaults itself
        writes that bundle's own (ADR-128). What the save replaces is remembered for Undo
        (:meth:`undo_feature`): each key it changed, as stored before — or, for a key not
        stored yet, its default, which reads the same (a write merges and cannot delete).
        """
        declarations = FeatureDeclarations(
            self._catalog, self._repo, self._reader.note_types()
        )
        form = FeatureSettings(
            feature, declarations, self._repo, self.sample_of_pane(pane)
        )
        before = self._repo.raw_section(feature.id)
        error = form.save_posted(values)
        if error:
            return error
        after = self._repo.raw_section(feature.id)
        defaults = feature.config_model().dict()
        changed = {
            key: deepcopy(before[key]) if key in before else defaults.get(key)
            for key, value in after.items()
            if before.get(key, _MISSING) != value
        }
        self._undo = (feature.id, changed) if changed else None
        return ""

    def undo_feature(self) -> Optional[str]:
        """Write back what the last feature save replaced; the feature's id, or None if none."""
        if self._undo is None:
            return None
        feature_id, before = self._undo
        self._repo.update_section(feature_id, before)
        # Only once written: a write that fails leaves the Undo to try again.
        self._undo = None
        return feature_id


#: A key a section did not hold (distinct from one stored as ``None``).
_MISSING = object()

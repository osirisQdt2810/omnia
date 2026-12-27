"""A sample's manifest, read and checked as a whole (:class:`SampleManifest`)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.intelligence.assistant.answering.quick_asks import QuickAsk
from omnia.core.language.i18n import Text
from omnia.plugins.samples.library.catalog.changes import ChangeLog
from omnia.plugins.samples.library.catalog.declarations import (
    MemoryStageEntry,
    RecommendedSetting,
    SampleFeatureDecl,
)
from omnia.plugins.samples.library.catalog.presets import (
    FeaturePresets,
    SampleQuickAsks,
)
from omnia.plugins.samples.library.catalog.validation import (
    DEFAULT_LANGUAGE,
    LANGUAGE_RE,
    MANIFEST_VERSION,
    SAMPLE_ID_RE,
    ManifestError,
    name_list,
    parse_version,
    string_value,
)
from omnia.plugins.samples.library.install.retired_fields import (
    CARRY_HTML5_AUDIO,
    CARRY_KINDS,
    FieldRemoval,
    FieldRename,
    RetiredFields,
)
from omnia.plugins.samples.library.install.smart_notes_entry import (
    TOOL_SLUG_RE,
)


@dataclass(frozen=True)
class MemberRole:
    """What one member of a bundle is for, as the bundle's pane names it (ADR-107).

    Attributes:
        title: The role, in a few words ("Learning", "Interview practice").
        help: One or two sentences with an example, behind the role's ⓘ.
    """

    title: Text
    help: Text


@dataclass(frozen=True)
class SampleManifest:
    """The manifest: what a sample is and which of its files it uses.

    ``smart_notes`` / ``guide`` are file names inside the sample folder. ``tools`` lists the
    document's Tools section (:meth:`~.document.SampleDocument.manifest_data`); a sample with no
    Note type section has nothing to install yet (a guide-only placeholder).

    ``guide_files`` is ``{language: file name}``. ``guide`` is the English guide (what a
    manifest written before translations names); the optional ``guides`` map adds the other
    languages and may restate or replace the English one.

    ``summary`` is a :class:`~omnia.core.language.i18n.Text`: the manifest's English ``summary`` with the
    optional ``summaries`` map's Vietnamese (``{"vi": "…"}``); a manifest without one reads
    English in both languages, as every manifest did before.

    ``intro`` (``{"en", "vi"}``) says the same in two lines, what it is and what the learner does
    with it: the head of its page, where the summary waits behind More.

    ``changes`` is the optional changelog (:class:`~.changes.ChangeLog`): what each version
    changed, in the learner's words.

    ``settings`` presets the sample's note type and cards in the features that read settings
    per note type or card (:class:`~.presets.FeaturePresets`, ADR-129); ``memory_stage`` is
    Memory Stages' entry for it (:class:`~.declarations.MemoryStageEntry`).

    ``quick_asks`` are questions about its cards, added to the learner's own in the Assistant's
    panel, once each (:class:`~.presets.SampleQuickAsks`, ADR-146).

    ``members`` makes the sample a BUNDLE (ADR-107): the ids of other samples it installs and
    updates as one, under its own version, change notes and sample features. A bundle has no
    note type of its own; its members stay ordinary samples (their note types, templates and
    guides), offered through it. ``member_roles`` says what each member is for
    (:class:`MemberRole`, ``{member id: {"title": {"en", "vi"}, "help": {"en", "vi"}}}``), which
    the bundle's pane shows beside the member.

    ``retired_fields`` are the fields a version renamed (``field_renames``:
    ``[{"from": …, "to": …}]``) or dropped (``field_removals``: ``[{"field": …, "into": …,
    "carry": "" | "html5_audio"}]``,
    ``into`` optional), so an update carries an older note type over
    (:mod:`~..install.retired_fields`).
    """

    id: str
    title: str
    summary: Text
    version: str
    hidden: bool = False
    smart_notes_file: str = ""
    guide_files: dict[str, str] = field(
        default_factory=lambda: {DEFAULT_LANGUAGE: "guide.md"}
    )
    tools: tuple[str, ...] = ()
    memory_stage: MemoryStageEntry = field(default_factory=MemoryStageEntry)
    recommended: tuple[RecommendedSetting, ...] = ()
    features: tuple[SampleFeatureDecl, ...] = ()
    settings: FeaturePresets = field(default_factory=FeaturePresets)
    quick_asks: tuple[QuickAsk, ...] = ()
    changes: ChangeLog = field(default_factory=ChangeLog)
    retired_fields: RetiredFields = field(default_factory=RetiredFields)
    members: tuple[str, ...] = ()
    member_roles: dict[str, MemberRole] = field(default_factory=dict)
    intro: Optional[Text] = None

    @classmethod
    def from_dict(cls, data: Any, *, folder_name: str) -> SampleManifest:
        """Parse and validate the manifest.

        Args:
            data: The decoded JSON (:meth:`~.document.SampleDocument.manifest_data`).
            folder_name: The sample folder's name, which the manifest's ``id`` must match —
                the id is what the install record is keyed by, and two folders claiming one id
                would share it.

        Raises:
            ManifestError: Anything is missing, mistyped, or inconsistent.
        """
        if not isinstance(data, Mapping):
            raise ManifestError("the manifest must hold a JSON object")
        schema = data.get("manifest_version", 1)
        if not isinstance(schema, int) or schema > MANIFEST_VERSION:
            raise ManifestError(
                f"manifest_version {schema!r} is newer than this Omnia reads "
                f"({MANIFEST_VERSION}); update Omnia"
            )
        sample_id = string_value(data, "id")
        if not SAMPLE_ID_RE.match(sample_id) or sample_id != folder_name:
            raise ManifestError(
                f"id {sample_id!r} must be the folder's name ({folder_name!r}) in "
                "lowercase letters, digits and dashes"
            )
        version = string_value(data, "version")
        parse_version(version)
        hidden = data.get("hidden", False)
        if not isinstance(hidden, bool):
            raise ManifestError("'hidden' must be true or false")
        tools = name_list(data, "tools")
        bad = [slug for slug in tools if not TOOL_SLUG_RE.match(slug)]
        if bad:
            raise ManifestError(f"not usable tool names: {bad}")
        members = _members(data, sample_id)
        features = SampleFeatureDecl.all_from(data.get("features"))
        strays = sorted(
            {name for decl in features for name in decl.members} - set(members)
        )
        if strays:
            raise ManifestError(
                f"'features' names samples that are not members: {strays}"
            )
        lone = sorted(d.feature_id for d in features if d.defaults and not members)
        if lone:
            raise ManifestError(
                f"'features' {lone}: only a bundle declares 'defaults' (for its members)"
            )
        return cls(
            id=sample_id,
            title=string_value(data, "title"),
            summary=_summary(data),
            intro=_intro(data.get("intro")),
            version=version,
            hidden=hidden,
            smart_notes_file=string_value(data, "smart_notes", required=False),
            guide_files=_guide_files(data),
            tools=tools,
            memory_stage=MemoryStageEntry.from_dict(data.get("memory_stage")),
            recommended=_recommended(data.get("recommended", [])),
            features=features,
            settings=FeaturePresets.from_dict(data.get("settings")),
            quick_asks=SampleQuickAsks.from_value(data.get("quick_asks")),
            changes=ChangeLog.from_value(data.get("changes")),
            retired_fields=RetiredFields(
                renames=_field_renames(data.get("field_renames", [])),
                removals=_field_removals(data.get("field_removals", [])),
            ),
            members=members,
            member_roles=_member_roles(data.get("member_roles", {}), members),
        )

    @property
    def is_bundle(self) -> bool:
        """Whether the sample installs other samples (its :attr:`members`) as one."""
        return bool(self.members)

    def is_newer_than(self, version: str) -> bool:
        """Whether this manifest's version is newer than ``version`` (an unparsable one: yes)."""
        try:
            installed = parse_version(version)
        except ManifestError:
            return True
        return parse_version(self.version) > installed


def _members(data: Mapping[str, Any], sample_id: str) -> tuple[str, ...]:
    """The ``members`` of a bundle: sample ids, each once, never the bundle's own."""
    members = name_list(data, "members")
    bad = [m for m in members if not SAMPLE_ID_RE.match(m) or m == sample_id]
    if bad:
        raise ManifestError(f"'members' must name other samples by id: {bad}")
    if len(set(members)) != len(members):
        raise ManifestError("'members' names a sample twice")
    return members


def _member_roles(value: Any, members: tuple[str, ...]) -> dict[str, MemberRole]:
    """``member_roles``: each named member's title and help, English required."""
    if not isinstance(value, Mapping):
        raise ManifestError("'member_roles' must map a member id to its role")
    strays = sorted(set(value) - set(members))
    if strays:
        raise ManifestError(
            f"'member_roles' names samples that are not members: {strays}"
        )
    return {
        str(member): MemberRole(
            title=_pair(role, "title", member), help=_pair(role, "help", member)
        )
        for member, role in value.items()
    }


def _pair(role: Any, key: str, member: str) -> Text:
    """``role[key]`` as a :class:`Text`: ``{"en": …, "vi": …}``, the Vietnamese optional."""
    words = role.get(key) if isinstance(role, Mapping) else None
    english = words.get("en") if isinstance(words, Mapping) else None
    vietnamese = words.get("vi", "") if isinstance(words, Mapping) else ""
    if not isinstance(english, str) or not english.strip():
        raise ManifestError(f"'member_roles' {member!r} needs {key!r} with 'en' words")
    if not isinstance(vietnamese, str):
        raise ManifestError(f"'member_roles' {member!r}: {key!r} 'vi' must be words")
    return Text(english, vietnamese or english)  # i18n: keep (its own words)


def _summary(data: Mapping[str, Any]) -> Text:
    """The English ``summary`` with the Vietnamese from the optional ``summaries`` map."""
    english = string_value(data, "summary", required=False)
    summaries = data.get("summaries", {})
    if not isinstance(summaries, Mapping):
        raise ManifestError("'summaries' must map a language code to a summary")
    vietnamese = summaries.get("vi", "")
    if not isinstance(vietnamese, str):
        raise ManifestError("'summaries' must map 'vi' to a summary")
    return Text(english, vietnamese or english)  # i18n: keep (its own words)


def _intro(value: Any) -> Optional[Text]:
    """``intro``: ``{"en": …, "vi": …}``, both needed; None when a manifest has none."""
    if value is None:
        return None
    words = value if isinstance(value, Mapping) else {}
    said = [words.get(language) for language in ("en", "vi")]
    if not all(isinstance(line, str) and line.strip() for line in said):
        raise ManifestError("'intro' needs 'en' and 'vi' words")
    return Text(str(said[0]), str(said[1]))  # i18n: keep (its own words)


def _guide_files(data: Mapping[str, Any]) -> dict[str, str]:
    """``{language: file}`` from ``guide`` (English) and the optional ``guides`` map."""
    files = {
        DEFAULT_LANGUAGE: string_value(data, "guide", required=False) or "guide.md"
    }
    guides = data.get("guides", {})
    if not isinstance(guides, Mapping):
        raise ManifestError("'guides' must map a language code to a file name")
    for language, name in guides.items():
        if not isinstance(language, str) or not LANGUAGE_RE.match(language):
            raise ManifestError(
                f"'guides' key {language!r} must be a two-letter language code"
            )
        if not isinstance(name, str) or not name.strip():
            raise ManifestError(f"'guides' must name a file for {language!r}")
        files[language] = name
    return files


def _field_renames(value: Any) -> tuple[FieldRename, ...]:
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise ManifestError("'field_renames' must be a list of objects")
    renames = tuple(
        FieldRename(string_value(item, "from"), string_value(item, "to"))
        for item in value
    )
    if any(r.old == r.new for r in renames):
        raise ManifestError("a field rename must change the name")
    return renames


def _field_removals(value: Any) -> tuple[FieldRemoval, ...]:
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise ManifestError("'field_removals' must be a list of objects")
    removals = tuple(
        FieldRemoval(
            string_value(item, "field"),
            str(item.get("into", "") or ""),
            str(item.get("carry", "") or ""),
        )
        for item in value
    )
    if any(r.field == r.into for r in removals):
        raise ManifestError("a removed field cannot hand its content to itself")
    if any(r.carry not in CARRY_KINDS for r in removals):
        raise ManifestError(f"a removal's 'carry' must be one of {list(CARRY_KINDS)}")
    if any(r.carry == CARRY_HTML5_AUDIO and not r.into for r in removals):
        raise ManifestError("an html5_audio removal must name the audio field 'into'")
    return removals


def _recommended(value: Any) -> tuple[RecommendedSetting, ...]:
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise ManifestError("'recommended' must be a list of objects")
    return tuple(
        RecommendedSetting(
            card=string_value(item, "card"),
            feature=string_value(item, "feature"),
            setting=string_value(item, "setting"),
            why=string_value(item, "why", required=False),
        )
        for item in value
    )

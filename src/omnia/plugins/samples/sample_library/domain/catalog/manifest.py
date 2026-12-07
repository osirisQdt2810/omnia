"""A sample's manifest, read and checked as a whole (:class:`SampleManifest`)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample_library.domain.catalog.changes import ChangeLog
from omnia.plugins.samples.sample_library.domain.catalog.declarations import (
    RecommendedSetting,
    SampleFeatureDecl,
    VoiceAnswerFields,
    WordMasteryRoles,
)
from omnia.plugins.samples.sample_library.domain.catalog.validation import (
    DEFAULT_LANGUAGE,
    LANGUAGE_RE,
    MANIFEST_VERSION,
    SAMPLE_ID_RE,
    ManifestError,
    name_list,
    parse_version,
    string_value,
)
from omnia.plugins.samples.sample_library.domain.smart_notes_entry import (
    TOOL_SLUG_RE,
)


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

    ``changes`` is the optional changelog (:class:`~.changes.ChangeLog`): what each version
    changed, in the learner's words.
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
    word_mastery: WordMasteryRoles = field(default_factory=WordMasteryRoles)
    recommended: tuple[RecommendedSetting, ...] = ()
    features: tuple[SampleFeatureDecl, ...] = ()
    voice_answer: VoiceAnswerFields = field(default_factory=VoiceAnswerFields)
    changes: ChangeLog = field(default_factory=ChangeLog)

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
        return cls(
            id=sample_id,
            title=string_value(data, "title"),
            summary=_summary(data),
            version=version,
            hidden=hidden,
            smart_notes_file=string_value(data, "smart_notes", required=False),
            guide_files=_guide_files(data),
            tools=tools,
            word_mastery=WordMasteryRoles.from_dict(data.get("word_mastery")),
            recommended=_recommended(data.get("recommended", [])),
            features=SampleFeatureDecl.all_from(data.get("features")),
            voice_answer=VoiceAnswerFields.from_dict(data.get("voice_answer")),
            changes=ChangeLog.from_value(data.get("changes")),
        )

    def is_newer_than(self, version: str) -> bool:
        """Whether this manifest's version is newer than ``version`` (an unparsable one: yes)."""
        try:
            installed = parse_version(version)
        except ManifestError:
            return True
        return parse_version(self.version) > installed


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

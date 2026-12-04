"""The built-in sample library: what ships under ``samples/<id>/`` and how it is read.

A sample is a folder of DATA next to the add-on package (like ``models/`` and ``config/``,
assembled in by ``scripts/install_addon.py`` / ``scripts/build_addon.py``)::

    samples/<id>/
        sample.md         the sample as one document (see :mod:`.document`): its manifest —
                          what it is, and which of the files below it uses — the note type's
                          shape (see :mod:`.note_type`), its card templates and styling, and
                          the user tools its Smart Notes chains name (``user:<slug>``)
        smart_notes.json  ONE Smart Notes ``note_types[]`` entry for it
        guide.md          the study guide shown in the library
        guide.<lang>.md   the same guide in another language (listed in ``guides``)

A sample is validated as a whole when the catalog is read, and a broken one is left out of the
list with a log line rather than offered: an install that fails half-way through is worse than
a sample that is not there. In particular a Smart Notes chain naming a ``user:`` tool the
sample does not ship would install cleanly and then fail every generation that reaches it.

Pure logic — no ``aqt``/``anki`` — so every rule here unit-tests headless.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from omnia.core.i18n import t
from omnia.core.logging import get_logger
from omnia.plugins.sample_library.domain.document import (
    DOCUMENT_FILE,
    SampleDocument,
    SampleDocumentError,
)
from omnia.plugins.sample_library.domain.note_type import (
    NoteTypeSpec,
    NoteTypeSpecError,
)
from omnia.plugins.sample_library.domain.smart_notes_entry import (
    TOOL_SLUG_RE,
    referenced_user_tools,
)

#: Bumped when a manifest gains something an older Omnia could not simply ignore. A HIGHER one
#: is refused (the sample is left out) rather than half-understood.
MANIFEST_VERSION = 1

#: A sample id is a folder name and a key in the synced install record: lowercase letters,
#: digits and inner dashes keep it safe as both on every platform.
_SAMPLE_ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
_VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")
#: A guide's language: a two-letter ISO 639-1 code (``en``, ``vi``).
_LANGUAGE_RE = re.compile(r"^[a-z]{2}$")
#: A sample feature's id: snake_case, as a plugin id is, since it names a config section too.
_FEATURE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
#: The language a guide is shown in when the reader's choice has no version of its own.
DEFAULT_LANGUAGE = "en"

logger = get_logger("sample_library")


class ManifestError(ValueError):
    """A sample folder is not a usable sample (the message names what is wrong)."""


def parse_version(text: str) -> tuple[int, ...]:
    """``"1.2.0"`` → ``(1, 2, 0)``, comparable; trailing zeros do not make a version newer.

    Raises:
        ManifestError: ``text`` is not dotted digits.
    """
    if not _VERSION_RE.match(text or ""):
        raise ManifestError(f"version {text!r} must look like 1.0.0")
    parts = [int(p) for p in text.split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


@dataclass(frozen=True)
class RecommendedSetting:
    """One line of a sample's recommended setup (shown in the library, never applied)."""

    card: str
    feature: str
    setting: str
    why: str = ""


_ROLE_KEYS = ("core_templates", "truth_templates", "relation_templates")
#: The answer-overlay keys a sample may set on its Word Mastery entry, restated from
#: ``word_mastery.domain.overlay_settings`` (never imported, ADR-019; pinned by a test,
#: ADR-027). The ``*_field`` keys name fields of the sample's note type.
OVERLAY_FIELD_KEYS = (
    "answer_field",
    "cue_field",
    "cue_phrases_field",
    "choices_field",
    "group_field",
    "distinct_field",
)
OVERLAY_TEXT_KEYS = (*OVERLAY_FIELD_KEYS, "answer_mode")
OVERLAY_SWITCH_KEY = "overlay"
OVERLAY_TEMPLATES_KEY = "overlay_templates"


@dataclass(frozen=True)
class WordMasteryRoles:
    """The sample's Word Mastery entry: its card templates' roles, and its answer overlay.

    The shape is that plugin's ``note_types`` entry (``core_templates`` /
    ``truth_templates`` / ``relation_templates``, plus the optional overlay keys
    :data:`OVERLAY_TEXT_KEYS`, ``overlay`` and ``overlay_templates``); see
    :class:`~omnia.plugins.sample_library.services.ledger.NoteTypeEntryLink` for how it gets
    there without importing that plugin.

    Attributes:
        overlay: The overlay keys the manifest sets, as stored (strings, a bool, a
            ``{card type: bool}`` map).
    """

    core_templates: tuple[str, ...] = ()
    truth_templates: tuple[str, ...] = ()
    relation_templates: tuple[str, ...] = ()
    overlay: Mapping[str, Any] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample declares no roles and no overlay key at all."""
        return not (
            self.core_templates
            or self.truth_templates
            or self.relation_templates
            or self.overlay
        )

    def template_names(self) -> set[str]:
        """Every template the roles and the overlay switches name."""
        switches = self.overlay.get(OVERLAY_TEMPLATES_KEY, {})
        return {
            *self.core_templates,
            *self.truth_templates,
            *self.relation_templates,
            *switches,
        }

    def field_names(self) -> set[str]:
        """Every field the overlay keys name."""
        return {
            value
            for key, value in self.overlay.items()
            if key in OVERLAY_FIELD_KEYS and value
        }

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only what it LACKS filled in.

        A role list the user already has, an overlay key already stored (even an empty field
        name: "(none)" is a choice) and a card type's stored overlay switch are their decisions
        and are kept, as is everything else in the entry (``enabled``, keys a newer Omnia
        added). A stored ``overlay_templates`` that is not a map is left alone. A brand-new
        entry is enabled.
        """
        entry = dict(stored) if isinstance(stored, Mapping) else {"enabled": True}
        for key, names in zip(
            _ROLE_KEYS,
            (self.core_templates, self.truth_templates, self.relation_templates),
            strict=True,
        ):
            if names and not entry.get(key):
                entry[key] = list(names)
        for key, value in self.overlay.items():
            if key == OVERLAY_TEMPLATES_KEY and key in entry:
                switches = entry[key]
                if isinstance(switches, Mapping):
                    entry[key] = {**value, **switches}
            elif key not in entry:
                entry[key] = dict(value) if isinstance(value, Mapping) else value
        return entry

    @classmethod
    def from_dict(cls, data: Any) -> WordMasteryRoles:
        """Parse the manifest's ``word_mastery`` object (absent → nothing to set up)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'word_mastery' must be an object")
        known = {*_ROLE_KEYS, *OVERLAY_TEXT_KEYS, OVERLAY_SWITCH_KEY}
        unknown = sorted(set(data) - known - {OVERLAY_TEMPLATES_KEY})
        if unknown:
            raise ManifestError(f"word_mastery has unknown keys: {unknown}")
        return cls(
            core_templates=_names(data, "core_templates"),
            truth_templates=_names(data, "truth_templates"),
            relation_templates=_names(data, "relation_templates"),
            overlay=_overlay_keys(data),
        )


def _overlay_keys(data: Mapping[str, Any]) -> dict[str, Any]:
    """The overlay keys of a manifest's ``word_mastery`` object, type-checked."""
    overlay: dict[str, Any] = {}
    for key in OVERLAY_TEXT_KEYS:
        if key in data:
            overlay[key] = _string(data, key)
    if OVERLAY_SWITCH_KEY in data:
        if not isinstance(data[OVERLAY_SWITCH_KEY], bool):
            raise ManifestError("word_mastery 'overlay' must be true or false")
        overlay[OVERLAY_SWITCH_KEY] = data[OVERLAY_SWITCH_KEY]
    if OVERLAY_TEMPLATES_KEY in data:
        switches = data[OVERLAY_TEMPLATES_KEY]
        if not isinstance(switches, Mapping) or not all(
            isinstance(k, str) and isinstance(v, bool) for k, v in switches.items()
        ):
            raise ManifestError(
                "word_mastery 'overlay_templates' must map card types to true or false"
            )
        overlay[OVERLAY_TEMPLATES_KEY] = dict(switches)
    return overlay


#: Voice Answer's per-note-type keys a sample may preset, restated from its ``NoteTypeFields``
#: (never imported, ADR-019; pinned by a test, ADR-027). ``answer_fields`` names fields of the
#: sample's note type comma-joined, in order; ``key_phrases_field`` names one.
VOICE_ANSWER_KEYS = ("answer_fields", "key_phrases_field")


@dataclass(frozen=True)
class VoiceAnswerFields:
    """The sample's Voice Answer entry: which of its fields a spoken answer is compared with.

    Voice Answer reads a card's model answer and key phrases from fields; which ones is a
    property of the note type, so the sample presets them for its own (the manifest's
    ``voice_answer`` object). The learner can still change them in Voice Answer's settings: an
    install only fills in what the stored entry lacks.

    Attributes:
        values: ``{key: value}`` for the keys of :data:`VOICE_ANSWER_KEYS` the manifest sets.
    """

    values: Mapping[str, str] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample presets nothing for Voice Answer."""
        return not self.values

    def field_names(self) -> set[str]:
        """Every field the preset names."""
        names = {
            name.strip()
            for name in self.values.get("answer_fields", "").split(",")
            if name.strip()
        }
        key_phrases = self.values.get("key_phrases_field", "")
        return names | ({key_phrases} if key_phrases else set())

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only the keys it LACKS filled in.

        A key the entry already has is the learner's decision, an empty one included
        ("(none)" is a choice), and so is every key this build does not know. An entry that is
        not a table is read by Voice Answer as none, so it is replaced by the preset.
        """
        entry = dict(stored) if isinstance(stored, Mapping) else {}
        for key, value in self.values.items():
            entry.setdefault(key, value)
        return entry

    @classmethod
    def from_dict(cls, data: Any) -> VoiceAnswerFields:
        """Parse the manifest's ``voice_answer`` object (absent → nothing to preset)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'voice_answer' must be an object")
        unknown = sorted(set(data) - set(VOICE_ANSWER_KEYS))
        if unknown:
            raise ManifestError(f"voice_answer has unknown keys: {unknown}")
        return cls({key: _string(data, key, required=False) for key in data})


@dataclass(frozen=True)
class SampleFeatureDecl:
    """One sample feature the sample's note type is meant to run with (ADR-040).

    Read from the manifest's ``features`` object, ``{feature id: {default_on, note_type}}``.
    Only the SHAPE is checked here: whether the id names a feature this build has, and whether
    the field names name the sample's fields, is the library's to check (an unknown feature is
    left unoffered, never a reason to refuse the sample). A key a newer Omnia adds inside one
    declaration is ignored.

    Attributes:
        feature_id: The sample feature's id.
        default_on: Whether the feature runs on the sample's installed note type until the
            learner decides otherwise.
        note_type: The defaults of the feature's per-note-type entry for the sample's note type
            (which of its fields to read), as written.
    """

    feature_id: str
    default_on: bool = True
    note_type: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def all_from(cls, data: Any) -> tuple[SampleFeatureDecl, ...]:
        """Parse the manifest's ``features`` object (absent → the sample declares none)."""
        if data is None:
            return ()
        if not isinstance(data, Mapping):
            raise ManifestError("'features' must map a feature id to an object")
        declared = []
        for feature_id, body in data.items():
            if not isinstance(feature_id, str) or not _FEATURE_ID_RE.match(feature_id):
                raise ManifestError(
                    f"'features' key {feature_id!r} is not a feature id"
                )
            if not isinstance(body, Mapping):
                raise ManifestError(f"feature {feature_id!r} must be an object")
            default_on = body.get("default_on", True)
            if not isinstance(default_on, bool):
                raise ManifestError(
                    f"feature {feature_id!r}: 'default_on' must be true or false"
                )
            note_type = body.get("note_type", {})
            if not isinstance(note_type, Mapping):
                raise ManifestError(
                    f"feature {feature_id!r}: 'note_type' must be an object"
                )
            declared.append(cls(feature_id, default_on, dict(note_type)))
        return tuple(declared)


@dataclass(frozen=True)
class SampleManifest:
    """The manifest: what a sample is and which of its files it uses.

    ``smart_notes`` / ``guide`` are file names inside the sample folder. ``tools`` lists the
    document's Tools section (:meth:`~.document.SampleDocument.manifest_data`); a sample with no
    Note type section has nothing to install yet (a guide-only placeholder).

    ``guide_files`` is ``{language: file name}``. ``guide`` is the English guide (what a
    manifest written before translations names); the optional ``guides`` map adds the other
    languages and may restate or replace the English one.
    """

    id: str
    title: str
    summary: str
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
        sample_id = _string(data, "id")
        if not _SAMPLE_ID_RE.match(sample_id) or sample_id != folder_name:
            raise ManifestError(
                f"id {sample_id!r} must be the folder's name ({folder_name!r}) in "
                "lowercase letters, digits and dashes"
            )
        version = _string(data, "version")
        parse_version(version)
        hidden = data.get("hidden", False)
        if not isinstance(hidden, bool):
            raise ManifestError("'hidden' must be true or false")
        tools = _names(data, "tools")
        bad = [slug for slug in tools if not TOOL_SLUG_RE.match(slug)]
        if bad:
            raise ManifestError(f"not usable tool names: {bad}")
        return cls(
            id=sample_id,
            title=_string(data, "title"),
            summary=_string(data, "summary", required=False),
            version=version,
            hidden=hidden,
            smart_notes_file=_string(data, "smart_notes", required=False),
            guide_files=_guide_files(data),
            tools=tools,
            word_mastery=WordMasteryRoles.from_dict(data.get("word_mastery")),
            recommended=_recommended(data.get("recommended", [])),
            features=SampleFeatureDecl.all_from(data.get("features")),
            voice_answer=VoiceAnswerFields.from_dict(data.get("voice_answer")),
        )

    def recommended_markdown(self) -> str:
        """The recommended setup as a Markdown table ("" when there is none)."""
        if not self.recommended:
            return ""
        rows = [
            t(
                "| Card | Feature | Setting | Why |",
                "| Thẻ | Tính năng | Cài đặt | Vì sao |",
            ),
            "|---|---|---|---|",
            *(
                "| "
                + " | ".join(_cell(v) for v in (r.card, r.feature, r.setting, r.why))
                + " |"
                for r in self.recommended
            ),
        ]
        heading = t("## Recommended setup", "## Thiết lập khuyên dùng")
        return heading + "\n\n" + "\n".join(rows) + "\n"

    def is_newer_than(self, version: str) -> bool:
        """Whether this manifest's version is newer than ``version`` (an unparsable one: yes)."""
        try:
            installed = parse_version(version)
        except ManifestError:
            return True
        return parse_version(self.version) > installed


@dataclass(frozen=True)
class Sample:
    """One validated sample: its manifest and everything it would install, already read."""

    manifest: SampleManifest
    directory: Path
    note_type: Optional[NoteTypeSpec]
    smart_notes_entry: Optional[dict[str, Any]]
    tools: dict[str, str]
    guides: dict[str, str]

    @property
    def guide(self) -> str:
        """The English study guide (the one every sample has)."""
        return self.guide_in(DEFAULT_LANGUAGE)

    @property
    def languages(self) -> tuple[str, ...]:
        """The languages the guide can be read in, English first."""
        return tuple(
            sorted(self.guides, key=lambda lang: (lang != DEFAULT_LANGUAGE, lang))
        )

    def guide_in(self, language: str) -> str:
        """The guide in ``language``; in English when it has no such version ("" for none)."""
        return self.guides.get(language) or self.guides.get(DEFAULT_LANGUAGE, "")

    @property
    def id(self) -> str:
        """The sample's id (its folder name)."""
        return self.manifest.id

    @property
    def title(self) -> str:
        """The title the library lists."""
        return self.manifest.title

    @property
    def installable(self) -> bool:
        """Whether there is a note type to install (a placeholder sample has none)."""
        return self.note_type is not None

    @classmethod
    def load(cls, directory: Path) -> Sample:
        """Read and validate the sample in ``directory``.

        Raises:
            ManifestError: The folder is not a usable sample.
        """
        try:
            document = SampleDocument.read(directory / DOCUMENT_FILE)
        except SampleDocumentError as exc:
            raise ManifestError(f"{DOCUMENT_FILE}: {exc}") from exc
        manifest = SampleManifest.from_dict(
            document.manifest_data(), folder_name=directory.name
        )
        note_type: Optional[NoteTypeSpec] = None
        entry: Optional[dict[str, Any]] = None
        if document.note_type is not None:
            try:
                note_type = NoteTypeSpec.from_dict(document.note_type)
            except NoteTypeSpecError as exc:
                raise ManifestError(f"{DOCUMENT_FILE}: {exc}") from exc
        elif (
            manifest.smart_notes_file
            or manifest.tools
            or not manifest.word_mastery.is_empty
            or not manifest.voice_answer.is_empty
        ):
            raise ManifestError(
                "Smart Notes settings, tools, roles and Voice Answer fields need a note "
                "type"
            )
        if manifest.smart_notes_file and note_type is not None:
            entry = _smart_notes_entry(
                _read_json(_inside(directory, manifest.smart_notes_file)), note_type
            )
        tools = dict(document.tools)
        if entry is not None:
            _require_shipped_tools(entry, manifest.tools)
        if note_type is not None:
            _require_known_templates(manifest.word_mastery, note_type)
            _require_known_fields(manifest.voice_answer, note_type)
        guides = {}
        for language, name in manifest.guide_files.items():
            path = _inside(directory, name)
            # A missing translation is simply not offered; the English guide is optional too
            # (a sample with none shows an empty pane rather than being left out).
            if path.is_file():
                guides[language] = _read_text(path)
        return cls(
            manifest=manifest,
            directory=directory,
            note_type=note_type,
            smart_notes_entry=entry,
            tools=tools,
            guides=guides,
        )


class SampleCatalog:
    """Every sample under one root folder, read and validated once.

    A broken sample is logged and left out of the list (and kept in :attr:`broken` for a
    diagnostic), never offered: the library must not be the thing that half-installs a note
    type.
    """

    def __init__(self, root: Path, log: Optional[logging.Logger] = None) -> None:
        self._root = Path(root)
        self._log = log or logger
        self._samples: list[Sample] = []
        self.broken: dict[str, str] = {}
        self._load()

    @property
    def root(self) -> Path:
        """The folder the samples were read from."""
        return self._root

    def samples(self, *, include_hidden: bool = False) -> list[Sample]:
        """The valid samples, by title; hidden ones only when asked for."""
        return [s for s in self._samples if include_hidden or not s.manifest.hidden]

    def get(self, sample_id: str) -> Optional[Sample]:
        """The sample with ``sample_id`` (hidden or not), or None."""
        return next((s for s in self._samples if s.id == sample_id), None)

    @staticmethod
    def default_root() -> Path:
        """Locate ``samples/`` beside the add-on (deployed) or at the repo root (dev).

        ``samples`` is not inside the source package: deployed, it is a sibling of the package
        items in the add-on folder; in a checkout it is at the repo root. Both are found from
        :func:`omnia.addon_dir`, so this module can move without the lookup changing. The same
        two-layout rule as ``core/providers/tts/local/voice_models.bundled_models_dir``.
        """
        from omnia import addon_dir

        candidates = (addon_dir() / "samples", addon_dir().parents[1] / "samples")
        return next((c for c in candidates if c.is_dir()), candidates[0])

    def _load(self) -> None:
        if not self._root.is_dir():
            self._log.warning("sample_library: no samples folder at %s", self._root)
            return
        for directory in sorted(p for p in self._root.iterdir() if p.is_dir()):
            if not (directory / DOCUMENT_FILE).is_file():
                continue
            try:
                self._samples.append(Sample.load(directory))
            except ManifestError as exc:
                self.broken[directory.name] = str(exc)
                self._log.warning(
                    "sample_library: skipped the sample %r: %s", directory.name, exc
                )
        self._samples.sort(key=lambda s: s.title.casefold())


# --- helpers -----------------------------------------------------------------------------
def _cell(text: str) -> str:
    """``text`` safe inside one Markdown table cell (a pipe or newline would split it)."""
    return text.replace("|", "\\|").replace("\n", " ")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc
    except ValueError as exc:
        raise ManifestError(f"{path.name} is not valid JSON: {exc}") from exc


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc


def _inside(directory: Path, name: str) -> Path:
    """``directory / name``, refusing a name that leaves the sample folder."""
    path = (directory / name).resolve()
    if directory.resolve() not in path.parents:
        raise ManifestError(f"{name!r} is outside the sample folder")
    return path


def _string(data: Mapping[str, Any], key: str, *, required: bool = True) -> str:
    value = data.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise ManifestError(f"{key!r} must be a non-empty string")
    return value


def _names(data: Mapping[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ManifestError(f"{key!r} must be a list of names")
    return tuple(value)


def _guide_files(data: Mapping[str, Any]) -> dict[str, str]:
    """``{language: file}`` from ``guide`` (English) and the optional ``guides`` map."""
    files = {DEFAULT_LANGUAGE: _string(data, "guide", required=False) or "guide.md"}
    guides = data.get("guides", {})
    if not isinstance(guides, Mapping):
        raise ManifestError("'guides' must map a language code to a file name")
    for language, name in guides.items():
        if not isinstance(language, str) or not _LANGUAGE_RE.match(language):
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
            card=_string(item, "card"),
            feature=_string(item, "feature"),
            setting=_string(item, "setting"),
            why=_string(item, "why", required=False),
        )
        for item in value
    )


def _smart_notes_entry(data: Any, note_type: NoteTypeSpec) -> dict[str, Any]:
    """Validate one Smart Notes ``note_types[]`` entry against the sample's note type.

    Only what an install relies on is checked — the rows are a list of objects, each naming a
    real field once, and the base field is real. Everything else in a row is Smart Notes' to
    interpret and is carried through verbatim.
    """
    if not isinstance(data, Mapping):
        raise ManifestError("the Smart Notes file must hold one note type entry")
    rows = data.get("fields", [])
    if not isinstance(rows, list) or not all(isinstance(r, Mapping) for r in rows):
        raise ManifestError(
            "the Smart Notes entry's 'fields' must be a list of objects"
        )
    known = set(note_type.fields)
    seen: set[str] = set()
    for row in rows:
        name = row.get("field")
        if not isinstance(name, str) or name not in known:
            raise ManifestError(f"a Smart Notes row names an unknown field: {name!r}")
        if name in seen:
            raise ManifestError(f"two Smart Notes rows for the field {name!r}")
        seen.add(name)
    base = data.get("base_field", "")
    if base and base not in known:
        raise ManifestError(f"the Smart Notes base field {base!r} is not a field")
    return dict(data)


def _require_shipped_tools(entry: Mapping[str, Any], shipped: Sequence[str]) -> None:
    missing = sorted(set(referenced_user_tools(entry)) - set(shipped))
    if missing:
        raise ManifestError(
            f"Smart Notes chains use user tools the sample does not ship: {missing}"
        )


def _require_known_templates(roles: WordMasteryRoles, note_type: NoteTypeSpec) -> None:
    unknown = sorted(roles.template_names() - {t.name for t in note_type.templates})
    if unknown:
        raise ManifestError(
            f"word_mastery names templates that do not exist: {unknown}"
        )
    missing = sorted(roles.field_names() - set(note_type.fields))
    if missing:
        raise ManifestError(f"word_mastery names fields that do not exist: {missing}")


def _require_known_fields(voice: VoiceAnswerFields, note_type: NoteTypeSpec) -> None:
    missing = sorted(voice.field_names() - set(note_type.fields))
    if missing:
        raise ManifestError(f"voice_answer names fields that do not exist: {missing}")

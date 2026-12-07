"""Where each module a user tool may import used to live, and where it lives now (ADR-078).

A user tool imports Omnia by path (ADR-039), so the paths it may import are a contract with the
tools on learners' computers. They moved once, when the package layout was regrouped; this table
is that move, and :class:`~.rewriter.ImportRewriter` reads it to rewrite a tool's imports.

Each key is a legacy module path; a module below it moved with it, and the longest key that
matches wins. No new path starts with a legacy one, so a rewritten tool is never rewritten again.
The table only grows by an ADR.

Pure: data only.
"""

from __future__ import annotations

#: ``{legacy module path: new module path}``.
LEGACY_PATHS: dict[str, str] = {
    "omnia.core.config": "omnia.core.components.config",
    "omnia.core.lang": "omnia.core.language.notes",
    "omnia.core.audio": "omnia.core.intelligence.speech.audio",
    "omnia.core.audio.sidecar": "omnia.core.system.native_runtimes.audio_codec",
    "omnia.core.audio.sidecar_cli": "omnia.core.system.native_runtimes.audio_codec.cli",
}

#: ``{(legacy module, old name): (new module, new name)}``: names renamed as they moved. A tool
#: imports the new name under its old one, so its body needs no change.
RENAMED_NAMES: dict[tuple[str, str], tuple[str, str]] = {
    ("omnia.core.audio", "AudioSidecar"): (
        "omnia.core.system.native_runtimes.audio_codec",
        "AudioCodecRuntime",
    ),
    ("omnia.core.audio.sidecar", "AudioSidecar"): (
        "omnia.core.system.native_runtimes.audio_codec",
        "AudioCodecRuntime",
    ),
    ("omnia.core.audio", "SPEC"): (
        "omnia.core.system.native_runtimes.audio_codec",
        "SPEC",
    ),
}

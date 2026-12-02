"""Sample-library settings (the plugin's own Pydantic v1 config).

The library has nothing for a user to tune; its section holds the install record
(:class:`~omnia.plugins.sample_library.ledger.InstallLedger`) and the language the study guides
are read in (:class:`~omnia.plugins.sample_library.ledger.GuideLanguage`), both written by the
library dialog — which is also what Configure opens, so the generic form never shows them.
Declared anyway so the section is validated like every other one and round-trips keys a newer
Omnia adds (ADR-010). The value type is ``Any`` for the same reason ``note_maintenance``'s maps
are: an entry that is not a table must not fail the whole section and stop the plugin enabling.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.config.base import PersistedModel


class SampleLibrarySettings(PersistedModel):
    """Settings for the sample library."""

    installed: dict[str, Any] = Field(
        default_factory=dict,
        title="Installed samples",
        description=(
            "``{sample id: {version, note_type, tools}}``, written by the library on install: "
            "which version went in as which note type, and a fingerprint of each tool it wrote "
            "(so an update can tell an untouched tool from one the user edited)."
        ),
    )
    guide_language: str = Field(
        "en",
        title="Study guide language",
        description=(
            "The language the library shows the study guides in, as a two-letter code; set "
            "by the EN / VI switch in the library. A sample without that language shows its "
            "English guide."
        ),
    )

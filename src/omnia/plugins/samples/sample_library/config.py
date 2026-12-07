"""Sample-library settings (the plugin's own Pydantic v1 config).

The library has nothing for a user to tune; its section holds the install record
(:class:`~omnia.plugins.samples.sample_library.services.ledger.InstallLedger`), written when a sample is
installed from its pane — the library is never listed as a feature, so no form shows it — and
the legacy ``guide_language`` (now Omnia's ``[ui] language``,
:class:`~omnia.core.language.i18n.UiLanguage`).
Declared anyway so the section is validated like every other one and round-trips keys a newer
Omnia adds (ADR-010). The value type is ``Any`` for the same reason ``note_maintenance``'s maps
are: an entry that is not a table must not fail the whole section and stop the plugin enabling.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel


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
            "Legacy: read once as Omnia's initial language; no longer written. The guides "
            "follow Omnia's interface language ([ui] language)."
        ),
    )

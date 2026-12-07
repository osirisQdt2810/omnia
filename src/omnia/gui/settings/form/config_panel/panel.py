"""A feature's settings panel over its stored values."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.gui.settings.controls.model_choices import ModelChoices
from omnia.gui.settings.form.config_panel.fields import (
    ShortcutDescriber,
    field_payloads,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository
    from omnia.core.components.config.fields import ConfigField
    from omnia.gui.settings.controls.collection_choices import CollectionChoices


logger = get_logger()


def stored_values(repo: ConfigRepository, plugin_id: str) -> dict[str, Any]:
    """What a plugin's settings form starts from: its typed settings, or the raw section.

    An unparseable section — written by an older build, hand-edited, or carried in by sync —
    makes ``feature_settings`` raise for the WHOLE section. Refusing to open the form then is
    what turns that into a dead button with no message and no way back, so the stored values
    are shown raw instead, and the offending field can be corrected in the form that will then
    refuse to save it wrong again.
    """
    try:
        settings = repo.feature_settings(plugin_id)
    except Exception:
        logger.exception("settings: %s has an unreadable section", plugin_id)
        return repo.raw_section(plugin_id)
    return settings.dict() if settings is not None else {}


def panel_payload(
    *,
    plugin_id: str,
    name: str,
    fields: list[ConfigField],
    values: dict[str, Any],
    describe_shortcut: ShortcutDescriber = str,
    choices: Optional[CollectionChoices] = None,
    models: Optional[ModelChoices] = None,
) -> dict[str, Any]:
    """Everything the page needs to draw one plugin's settings.

    Args:
        plugin_id: The plugin's id, echoed back with the save so the page cannot save into the
            wrong namespace.
        name: The heading.
        fields: The plugin's declared options, in order.
        values: Its current settings. A key the settings do not carry falls back to the field's
            own default rather than to an empty control.
        describe_shortcut: How a stored shortcut reads on this platform. Supplied by the
            host, which has Qt; the default shows it as stored.
        choices: The collection's decks and note types, for the pickers. Supplied by the
            host, which has the collection; without it a picker offers only its stored name.
        models: This computer's endpoints and Omnia's defaults, for the model fields.
            Supplied by the host, which has the settings; without it a model field offers
            the shipped providers only.

    Returns:
        A JSON-serializable dict.
    """
    return {
        "id": plugin_id,
        "name": name,
        "fields": field_payloads(
            fields, values, describe_shortcut, choices, models=models
        ),
    }

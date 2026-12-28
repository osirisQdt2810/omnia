"""The contract of a sample feature: :class:`SampleFeature` (ADR-040).

A plugin applies to every note type. A feature that only makes sense on the note types a sample
designs (Conversation View reads Interview Speaking's threads) is a SAMPLE feature instead: the
sample's manifest declares it, the Sample Library hosts it, and the learner switches it on per
note type, on the sample's own note type by default and on any other one they choose.

Pure: no ``aqt``/``anki``. A feature reaches the reviewer through the seams of the
:class:`~omnia.core.plugin.PluginContext` it is handed (the Sample Library's), under its OWN id.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from omnia.plugins.samples.sample.elsewhere import SettingElsewhere

if TYPE_CHECKING:
    from omnia.core.components.config.base import PersistedModel
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


class SampleFeature(ABC):
    """A reviewer feature that belongs to the note types of a sample.

    Attributes:
        id: Stamped by :func:`~omnia.plugins.samples.sample.registry.
            register_sample_feature`. It is the feature's config section, its card slot id
            (``data-omnia="<id>"``) and its ``pycmd`` namespace (``omnia:<id>:<op>``), so it
            never changes (CONVENTIONS, "Package structure").
        name: Shown as is in every language (a protected term, like a plugin name).
        description: One sentence, a ``Text`` pair.
        usage: How to start using it, one plain sentence (a ``Text`` pair), shown at the top
            of its guide window.
        guide: The folder of its guide under ``docs/guidance``; ``""`` for none.
        config_model: The feature-wide settings: the flat keys of ``[<id>]``, which hold its
            ``note_types`` map too.
        note_type_model: ONE entry of that ``note_types`` map. It has an ``enabled`` field; its
            other fields are what may differ between note types (which fields to read).
        legacy_plugin_id: The plugin id it used to be, whose stored ``[plugins.<id>] enabled``
            is still read as the default of the sample's own note types (ADR-010). ``""`` for
            a feature that never was a plugin.
        brief: What it does, in a few words, where the features of a note type are listed (a
            ``Text`` pair).
        elsewhere: The settings of other features it leans on, in the order a learner looks for
            them; its form lists them and leads to each.
        card_mark: What the front of a card it works on contains; ``""``: any card.
        button: The label of the one button the feature adds to its sample's pane once the
            sample is installed (a ``Text`` pair), which calls :meth:`press`; ``""`` for none.
        second_button: The label of another one, right after it, which calls
            :meth:`press_second`; ``""`` for none.
    """

    id: ClassVar[str] = ""
    name: ClassVar[str] = ""
    description: ClassVar[str] = ""
    usage: ClassVar[str] = ""
    guide: ClassVar[str] = ""
    config_model: ClassVar[type[PersistedModel]]
    note_type_model: ClassVar[type[PersistedModel]]
    legacy_plugin_id: ClassVar[str] = ""
    brief: ClassVar[str] = ""
    elsewhere: ClassVar[tuple[SettingElsewhere, ...]] = ()
    card_mark: ClassVar[str] = ""
    button: ClassVar[str] = ""
    second_button: ClassVar[str] = ""

    @abstractmethod
    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        """Start the feature for the note types in ``scope``, through ``ctx``'s seams."""

    @abstractmethod
    def detach(self, ctx: PluginContext) -> None:
        """Take everything :meth:`attach` added off again; harmless when it never attached.

        Called on every stop of the library: a profile closing, and a restart after a setting
        changed. It must not undo what the feature left in the collection (Study Path's locks):
        that is :meth:`idle`'s to decide.
        """

    @classmethod
    def press(cls, parent: object) -> bool:
        """The learner pressed the feature's :attr:`button`, in the window ``parent``.

        Returns:
            Whether it did something; False while it is on for no note type.
        """
        return False

    @classmethod
    def press_second(cls, parent: object) -> bool:
        """The learner pressed the feature's :attr:`second_button`; as :meth:`press`."""
        return False

    @classmethod
    def refusal(cls, note_type: str) -> str:
        """Why the feature may not be switched on for ``note_type`` now, or ``""``: it may.

        Asked by the settings before a note type's switch is saved on; a reason refuses the
        save (the switch stays off) and is shown. Nothing refuses by default.
        """
        return ""

    def idle(self, ctx: PluginContext) -> None:  # noqa: B027 - optional hook, a no-op
        """The feature is on for no note type at this start: the learner switched it off.

        A feature that leaves state in the collection while it runs (Study Path's suspended
        cards) lets go of it here. Nothing by default.
        """

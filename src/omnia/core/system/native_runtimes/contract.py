"""What every native runtime is (:class:`NativeRuntime`): software Omnia installs and runs
outside Anki's Python (ADR-005, ADR-049, ADR-079).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.venvs.spec import VenvSpec


class NativeRuntime(ABC):
    """One runtime Omnia manages in a venv of its own, registered by its class.

    A subclass names its :attr:`spec`; its identity is read from it, so the registry key, the
    venv folder and the Native-runtimes row can never disagree. Persisted: :attr:`name` is the
    venv folder under ``user_files/native_envs/`` and the registry key (``"audio"``,
    ``"omnia_infer"``), and never changes (ADR-010).

    Attributes:
        spec: What its venv holds and how it is run.
        name: ``spec.name``.
        section: ``spec.section``, the Native-runtimes group it is listed in.
        label: ``spec.label``, the name the row shows.
        size_hint: ``spec.size_hint``, the download the learner is about to fetch.
        own_row: Whether a row of its own draws it, rather than the generic install switch
            (omnia-infer's install also serves, and its row has Restart and Stop).
    """

    spec: ClassVar[VenvSpec]
    name: ClassVar[str] = ""
    section: ClassVar[str] = ""
    label: ClassVar[Text | str] = ""
    size_hint: ClassVar[Text | str] = ""
    own_row: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        spec = cls.__dict__.get("spec")
        if isinstance(spec, VenvSpec):
            cls.name = spec.name
            cls.section = spec.section
            cls.label = spec.label
            cls.size_hint = spec.size_hint

    @abstractmethod
    def is_installed(self) -> bool:
        """Whether the runtime is installed on this computer; never raises."""

"""The Model section of an AI feature's pane: which model it uses for each kind of AI work.

A feature declares the AI work it does (``FeaturePlugin.ai_needs``; the Assistant, which is no
plugin, in ``OMNIA_AI_CONSUMERS``), and its own pane shows one model choice per declared kind, in
the shared two-source control (``gui/web/model-source.js``) with "Omnia's default" first. The
choice is stored where it always was: ``[ai_presets].<owner>.<kind>`` = ``{provider, model}``
(ADR-034, ADR-048), the blank pair being Omnia's default; nothing about the storage changed when
the choice moved from AI settings into each pane.

One payload, three pages: the settings form of a feature (Voice Answer, Phrase Check), Smart
Notes' page and the Assistant's pane all draw :meth:`FeatureModels.payload` with
``gui/web/feature-models.js`` and send one choice back to :meth:`FeatureModels.save`.

Pure until it reads: importing it touches no settings and no ``aqt``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.ai_presets import AIChoice, AIConsumer, AINeed
from omnia.core.i18n import Text, t, tr
from omnia.core.logging import get_logger
from omnia.core.providers.views import ModelSources
from omnia.gui.settings.controls.model_choices import ModelChoices

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.config import ConfigRepository

logger = get_logger()

#: The section's heading.
HEADING = Text("Model", "Model")
#: The line under the heading: where Omnia's default is set, and that the choice syncs.
INTRO = Text(
    "Which model does each kind of AI work here. “Omnia’s default” follows AI → Settings. "
    "Saved with your collection, so it follows you to every computer you sync.",
    "Model làm từng loại việc AI ở đây. “Mặc định của Omnia” theo AI → Cài đặt. Được lưu "
    "cùng bộ sưu tập, nên theo bạn tới mọi máy tính bạn đồng bộ.",
)
#: Said once a choice is stored.
SAVED = Text("Saved", "Đã lưu")
#: Each kind of AI work as AI settings' own tabs name it.
KIND_LABELS = {
    "text": Text("Text", "Văn bản"),
    "image": Text("Image", "Hình ảnh"),
    "stt": Text("Speech recognition", "Nhận dạng giọng nói"),
}


class FeatureModels:
    """One AI consumer's model choices, as its pane draws and saves them.

    Args:
        owner: The plugin id, or the id of one of Omnia's own consumers (``"assistant"``): the
            key its choices are stored under (persisted, ADR-010).
        needs: The kinds of AI work it declares, in its order.
    """

    def __init__(self, owner: str, needs: Sequence[AINeed]) -> None:
        self.owner = owner
        self.needs = tuple(needs)

    @classmethod
    def of(cls, owner: str) -> Optional[FeatureModels]:
        """``owner``'s Model section, or None when it does no AI work (no section to draw).

        One of Omnia's own consumers first, as the repository resolves it, then a registered
        plugin; read through the registry, which lives in ``core``, so no plugin is imported.
        """
        from omnia.core.registry import get_registered

        consumer = AIConsumer.find(owner)
        needs = (
            consumer.needs
            if consumer is not None
            else getattr(get_registered().get(owner), "ai_needs", ())
        )
        return cls(owner, needs) if needs else None

    def payload(
        self, repo: ConfigRepository, models: Optional[ModelChoices] = None
    ) -> dict[str, Any]:
        """The section as ``gui/web/feature-models.js`` draws it, in the current language.

        Each need starts on the feature's effective choice: the stored one, else its older
        setting translated on read (ADR-024), else the blank pair, Omnia's default. Nothing is
        written until the learner picks.

        Args:
            repo: The configuration (the stored choices; the endpoints and defaults when
                ``models`` is not given).
            models: This computer's endpoints and defaults, when the caller has read them.

        Returns:
            ``{owner, heading, intro, saved, labels, needs: [{kind, label, purpose, value:
            {provider, model}, sources}]}``; ``sources`` is the two-source control's payload
            with Omnia's default first, saying what it resolves to now.
        """
        models = models if models is not None else ModelChoices.read(repo)
        preset = repo.ai_preset(self.owner)
        canonical = _canonical(repo)
        return {
            "owner": self.owner,
            "heading": tr(HEADING),
            "intro": tr(INTRO),
            "saved": tr(SAVED),
            "labels": ModelSources.labels(),
            "needs": [
                {
                    "kind": need.kind,
                    "label": tr(KIND_LABELS.get(need.kind, need.kind)),
                    "purpose": tr(need.purpose),
                    # A renamed endpoint's former id (custom:omnia-llm (local)) is shown as the
                    # endpoint it now is, so the picker finds it among this computer's.
                    "value": canonical(preset.choice(need.kind).to_raw()),
                    "sources": models.sources(need.kind, offers_default=True).payload(),
                }
                for need in self.needs
            ],
        }

    def save(self, repo: ConfigRepository, data: Mapping[str, Any]) -> dict[str, Any]:
        """Store the one choice the section sent, and answer with the section as stored now.

        A model belongs to the provider it was picked for, so Omnia's default (a blank
        provider) keeps no model. The provider must be one the kind offers on this computer: a
        payload is input like any other. A kind the owner does not declare is refused by the
        repository. Either way the answer carries a message, never a crash, and the section as
        it is stored, so the page can redraw what is true.

        Args:
            repo: The configuration the choice is written to.
            data: ``{kind, provider, model}`` as the page sent it.

        Returns:
            ``{"models": <payload>}``, plus ``"error"`` when nothing was stored.
        """
        kind = str(data.get("kind") or "")
        provider = _canonical(repo)(
            {"provider": str(data.get("provider") or "").strip()}
        )["provider"]
        model = str(data.get("model") or "").strip() if provider else ""
        models = ModelChoices.read(repo)
        error = ""
        if provider and not models.offers(kind, provider):
            error = t(
                "“{provider}” is not a provider this computer can use for that.",
                "“{provider}” không phải nhà cung cấp mà máy tính này dùng được cho việc đó.",
                provider=provider,
            )
        else:
            try:
                repo.set_ai_choice(self.owner, kind, AIChoice(provider, model))
            # Boundary: a refused or failed write must not crash the page that sent it.
            except Exception:
                logger.exception(
                    "settings: could not save the %s model of %s", kind, self.owner
                )
                error = t(
                    "Could not save that choice — see logs.",
                    "Không lưu được lựa chọn đó — xem log.",
                )
        answer: dict[str, Any] = {"models": self.payload(repo, models)}
        if error:
            answer["error"] = error
        return answer


def _canonical(repo: Any) -> Any:
    """Maps a stored ``{provider, model}`` to the provider id it resolves to now (a renamed
    endpoint's former label, the retired slot), leaving everything else as it is."""
    try:
        llm = repo.llm_settings()
    # Boundary: a configuration that cannot be read keeps the ids as stored.
    except Exception:
        return lambda raw: raw

    def resolve(raw: Mapping[str, Any]) -> dict[str, Any]:
        value = dict(raw)
        provider = str(value.get("provider") or "")
        if provider:
            value["provider"] = llm.canonical_provider(provider)
        return value

    return resolve

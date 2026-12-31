"""An AI feature's model choices in its own pane: which model it uses for each kind of AI work.

A feature declares the AI work it does (``FeaturePlugin.ai_needs``; the Assistant, which is no
plugin, in ``OMNIA_AI_CONSUMERS``), and its own pane shows one model choice per declared kind, in
the shared two-source control (``gui/shell/kit/web/model-source.js``) with "Omnia's default" first. The
choice is stored where it always was: ``[ai_presets].<owner>.<kind>`` = ``{provider, model}``
(ADR-034, ADR-048), the blank pair being Omnia's default; nothing about the storage changed when
the choice moved from AI settings into each pane.

Two shapes, one save:

* On a feature's settings form (Voice Answer, Phrase Check) each choice is a row of the form,
  beside the setting that uses it (:meth:`FeatureModels.place`, from ``AINeed.after`` /
  ``requires``): the dependent row of a switch, shown only while it is on, or a row in the
  group of the field it follows. There is no section of its own, which repeated what the
  form's own rows already said.
* Smart Notes' page and the Assistant's pane, which draw themselves, show
  :meth:`FeatureModels.payload` with ``gui/shell/kit/web/feature-models.js``.

Both send one choice back to :meth:`FeatureModels.save`.

Pure until it reads: importing it touches no settings and no ``aqt``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views import ModelSources
from omnia.core.intelligence.providers.presets import (
    AI_PRESETS_SECTION,
    AIChoice,
    AIConsumer,
    AINeed,
)
from omnia.core.language.i18n import Help, Text, t, tr
from omnia.gui.shell.settings.form.choices.model import ModelChoices

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config import ConfigRepository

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
#: Each kind of AI work as AI settings' own tabs and the 🔑 Keys cards name it: Text, Image,
#: Sound (text-to-speech), Speech (speech recognition) and Sentence embedding, the same
#: everywhere.
KIND_LABELS = {
    "text": Text("Text", "Văn bản"),
    "image": Text("Image", "Hình ảnh"),
    "tts": Text("Sound", "Âm thanh"),
    "stt": Text("Speech", "Giọng nói"),
    "embeddings": Text("Sentence embedding", "Nhúng câu (sentence embedding)"),
    "translate": Text("Translation", "Dịch"),
}

#: The control a model row of a settings form is drawn with (``gui/shell/settings/web/05-form.js``):
#: a model choice saved on its own (``save-ai-choice``), never one of the form's settings.
AI_MODEL_CONTROL = "ai_model"
#: A model row's label on a form whose feature has one kind of AI work: nothing else is meant.
ROW_LABEL = Text("Model", "Model")
#: A model row's label, by kind, on a form whose feature has several.
ROW_LABELS = {
    "text": Text("Text model", "Model văn bản"),
    "image": Text("Image model", "Model ảnh"),
    "tts": Text("Sound model", "Model âm thanh"),
    "stt": Text("Speech model", "Model giọng nói"),
    "embeddings": Text(
        "Sentence embedding model", "Model nhúng câu (sentence embedding)"
    ),
    "translate": Text("Translation model", "Model dịch"),
}
#: What a model row is, the first section of its ⓘ (what the feature does with it follows).
ROW_WHAT = Text(
    "The model this feature uses for this work, from your endpoints.",
    "Model mà tính năng này dùng cho việc này, chọn từ các endpoint của bạn.",
)
#: The rest of a model row's help, after what the feature does with it (behind its ⓘ).
ROW_NOTE = Text(
    "“Omnia’s default” follows AI → Settings. Saved with your collection, so it follows you "
    "to every computer you sync.",
    "“Mặc định của Omnia” theo AI → Cài đặt. Được lưu cùng bộ sưu tập, nên theo bạn tới mọi "
    "máy tính bạn đồng bộ.",
)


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
        """``owner``'s model choices, or None when it does no AI work (nothing to draw).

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
        """The section as ``gui/shell/kit/web/feature-models.js`` draws it, in the current language.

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
                    # endpoint it now is, so the picker finds it among this computer's; a
                    # deleted engine's as what runs it now, else as Omnia's default.
                    "value": models.shown(
                        need.kind, canonical(preset.choice(need.kind).to_raw())
                    ),
                    "sources": models.preset_sources(
                        need.kind, preset.choice(need.kind)
                    ).payload(),
                }
                for need in self.needs
            ],
        }

    def place(
        self,
        fields: Sequence[Mapping[str, Any]],
        repo: ConfigRepository,
        models: Optional[ModelChoices] = None,
    ) -> list[dict[str, Any]]:
        """A settings form's rows with one model row per need, each beside what uses it.

        A need's row follows its ``after`` field (else its ``requires`` switch), in that
        field's group, and after any model row already placed there, so the needs keep their
        order; one with a ``before`` field comes right before that field, in its group. Under
        a ``requires`` that is a switch on this form the row is that switch's dependent row
        (``requires``, ``requiresLabel``) and is hidden while the switch is off, as every
        dependent row is: a model for work that is not done is not a setting anyone needs to
        see. A row placed in one view of a view switch is drawn in that view only (on the sub-tab
        of the row it is placed by). A field the form does not draw (a typo, a hidden field)
        costs the placement, never the choice: the row goes to the end of the form.

        Args:
            fields: The form's field payloads (``form.panel_payload``'s ``fields``).
            repo: The configuration (the stored choices; the endpoints and defaults when
                ``models`` is not given).
            models: This computer's endpoints and defaults, when the caller has read them.

        Returns:
            New rows: ``fields``, with each model row (control :data:`AI_MODEL_CONTROL`:
            ``{key, label, kind, help, section, owner, value, sources, labels}``) inserted.
        """
        models = models if models is not None else ModelChoices.read(repo)
        preset = repo.ai_preset(self.owner)
        canonical = _canonical(repo)
        rows = [dict(field) for field in fields]
        # The model rows placed before a field: they belong to the field after them, so a row
        # placed after the field before them goes ahead of them.
        leading: set[str] = set()
        for need in self.needs:
            value = models.shown(
                need.kind, canonical(preset.choice(need.kind).to_raw())
            )
            row = self._row(need, value, models, preset.choice(need.kind))
            before = _index_of(rows, need.before) if need.before else None
            at = (
                before
                if before is not None
                else _index_of(rows, need.after or need.requires)
            )
            if at is None:
                rows.append(row)
                continue
            row["section"] = rows[at].get("section", "")
            # Leading its group, the row opens it: it carries the group's own words; in a view
            # of a view switch (Voice Answer's "On the answer"), it is shown in that view only.
            row.update({k: rows[at][k] for k in _GROUP_KEYS if k in rows[at]})
            row.update({k: rows[at][k] for k in _VIEW_KEYS if k in rows[at]})
            switch = _index_of(rows, need.requires)
            if switch is not None and rows[switch].get("control") == "switch":
                row["requires"] = need.requires
                row["requiresLabel"] = rows[switch].get("label", "")
            if before is None:
                at += 1
                while (
                    at < len(rows)
                    and rows[at].get("control") == AI_MODEL_CONTROL
                    and rows[at]["key"] not in leading
                ):
                    at += 1
            else:
                leading.add(row["key"])
            rows.insert(at, row)
        return rows

    def _row(
        self,
        need: AINeed,
        value: Mapping[str, str],
        models: ModelChoices,
        choice: AIChoice,
    ) -> dict[str, Any]:
        """One need's model row, as ``gui/shell/settings/web/05-form.js`` draws it."""
        label = ROW_LABEL if len(self.needs) == 1 else ROW_LABELS[need.kind]
        return {
            "key": f"{AI_PRESETS_SECTION}.{need.kind}",
            "label": tr(label),
            "kind": need.kind,
            "control": AI_MODEL_CONTROL,
            # The row's line says what the feature does with the model; its ⓘ says that and
            # where Omnia's default comes from.
            "help": tr(need.purpose),
            "info": tr(self._info(need)),
            "section": "",
            "owner": self.owner,
            "value": dict(value),
            "sources": models.preset_sources(need.kind, choice).payload(),
            "labels": ModelSources.labels(),
        }

    @staticmethod
    def _info(need: Any) -> Text:
        """A model row's ⓘ: what it is, what the feature does with it, where Omnia's default
        comes from."""
        purpose = need.purpose
        if not str(purpose).strip():
            return Help(what=ROW_WHAT, why=ROW_NOTE)
        if not (isinstance(purpose, Text) and purpose.vi):
            # A plain str purpose has no Vietnamese to give: it reads the same in both.
            purpose = Text(str(purpose), str(purpose))  # i18n: keep
        return Help(what=ROW_WHAT, why=purpose, details=ROW_NOTE)

    def save(self, repo: ConfigRepository, data: Mapping[str, Any]) -> dict[str, Any]:
        """Store the one choice the section sent, and answer with the section as stored now.

        A model belongs to the provider it was picked for, so Omnia's default (a blank
        provider) keeps no model. The provider must be one the kind offers on this computer: a
        payload is input like any other. A kind the owner does not declare is refused by the
        repository. Either way the answer carries a message, never a crash, and the section as
        it is stored, so the page can redraw what is true.

        Args:
            repo: The configuration the choice is written to.
            data: ``{kind, provider, model, mode?, voice?}`` as the page sent it; ``mode`` is
                where an endpoint runs the model (ADR-067), kept only beside a model; ``voice``
                a sound choice's voice of that model (Provider → Model → Voice).

        Returns:
            ``{"models": <payload>}``, plus ``"error"`` when nothing was stored.
        """
        kind = str(data.get("kind") or "")
        provider = _canonical(repo)(
            {"provider": str(data.get("provider") or "").strip()}
        )["provider"]
        model = str(data.get("model") or "").strip() if provider else ""
        mode = str(data.get("mode") or "").strip() if model else ""
        voice = str(data.get("voice") or "").strip() if provider else ""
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
                choice = AIChoice.from_raw(
                    {"provider": provider, "model": model, "mode": mode, "voice": voice}
                )
                repo.set_ai_choice(
                    self.owner, kind, choice or AIChoice(provider, model)
                )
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


#: What a row says of the group it opens (``form.fields.field_payload``).
_GROUP_KEYS = ("collapsible", "within", "sectionHelp", "sectionInfo")
#: What a model row takes from the row it is placed by: the view (and its sub-tab) it is drawn
#: in.
_VIEW_KEYS = ("view", "viewValue", "subtab")


def _index_of(rows: Sequence[Mapping[str, Any]], key: str) -> Optional[int]:
    """Where the form's field ``key`` is among ``rows`` (never a model row); None for none."""
    if not key:
        return None
    return next(
        (
            index
            for index, row in enumerate(rows)
            if row.get("key") == key and row.get("control") != AI_MODEL_CONTROL
        ),
        None,
    )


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

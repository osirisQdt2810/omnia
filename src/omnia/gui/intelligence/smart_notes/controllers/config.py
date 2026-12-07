"""The note-type config table controller: load, base-field, field-create, save, cancel.

Owns the per-note-type table the dialog edits — picking the note type, designating its base
(input) field + decks, rendering the per-field rows, and persisting the merged config + the
global option flags into the synced store. The pure row↔config mapping lives in ``html.py``;
this is the thin ``pycmd`` glue over it. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers import available_llm_providers
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.smart_notes.context import (
    SmartNotesContext,
    smart_note_type_fields,
)
from omnia.gui.intelligence.smart_notes.controllers.integrations import (
    ClipperIntegrations,
)
from omnia.gui.intelligence.smart_notes.dependency_graph import DependencyGraphPayload
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec, PagePayload
from omnia.plugins.intelligence.smart_notes.config import (
    MAX_NOTES_PER_CALL,
    MAX_WORKERS,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    STATUS_FIELD,
    note_types_needing_status_field,
    smart_field_names,
)

logger = get_logger("smart_notes")

# The range the Advanced pane's number input offers — the SAME ceilings the runner applies
# (``SmartNotesSettings.workers`` / ``.notes_per_call``), imported rather than restated so the
# dialog cannot start offering a number the runner would silently clamp. NOT a model constraint:
# see SmartNotesSettings.max_concurrent_generations for why a persisted field must not carry one.
_MAX_CONCURRENCY = MAX_WORKERS


def _clamp_int(raw: Any, low: int, high: int, fallback: int) -> int:
    """Coerce ``raw`` to an int inside ``[low, high]``, falling back when it is not a number.

    The page is the untrusted side of a ``pycmd`` boundary and JavaScript will happily send
    ``Infinity`` or ``null`` for a number input (ADR-011's post-mortem: ``Number("1e999")``).
    An unbounded worker count here is an unbounded fan-out at the provider, so the value is
    clamped on BOTH sides of the bridge, not just in the page.
    """
    try:
        value = round(float(raw))
    except (TypeError, ValueError, OverflowError):
        return fallback
    return max(low, min(value, high))


class ConfigController:
    """The note-type table + persistence ops.

    Args:
        ctx: The shared service context.
        reject: What Cancel does, given the note type on screen: the window shell closes its
            dialog; the page in its pane draws itself again, as saved, on that note type.
            Injected rather than placed on the context because only this controller's Cancel op
            needs it.
    """

    def __init__(self, ctx: SmartNotesContext, reject: Callable[[str], None]) -> None:
        self._ctx = ctx
        self._reject = reject
        # The Integrations tab's ops: install, open, check and configure a clipper.
        self._integrations = ClipperIntegrations(ctx)

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "list_note_types": self.on_list_note_types,
            "load": self.on_load,
            "set_base_field": self.on_set_base_field,
            "create_field": self.on_create_field,
            "save": self.on_save,
            "cancel": self.on_cancel,
            "chain_reads_prompt": self.on_chain_reads_prompt,
            **self._integrations.ops(),
        }

    def load_payload_for(self, note_type: str) -> dict[str, Any]:
        """The full load payload for ``note_type`` (base field, fields, rows, providers, options).

        Shared by the shell's initial-state bake and the ``load`` op so the first paint and a
        later note-type switch produce an identical shape.
        """
        payload = PagePayload.load_payload(
            note_type,
            self._stored_config(note_type),
            smart_note_type_fields(note_type),
            available_llm_providers(),
            all_decks=self._ctx.all_decks(),
        )
        payload["options"] = self._options_payload()
        return payload

    def _stored_config(self, note_type: str) -> SmartNotesNoteTypeConfig | None:
        """``note_type``'s saved config as the table should SHOW it: each pin as it resolves.

        A field pinned to the retired ``openai_compatible`` slot is shown as the endpoint the
        slot moved to (ADR-022), so its picker selects something it offers. Nothing is written,
        and ``on_save`` gives such a row its stored id back unless the user picked another
        provider for it, so the synced collection keeps the stored id.
        """
        config: SmartNotesNoteTypeConfig | None = self._ctx.settings().note_type_config(
            note_type
        )
        if config is None:
            return None
        return config.with_llm_providers(
            self._ctx.repo.llm_settings().canonical_provider
        )

    def on_list_note_types(self, _data: dict[str, Any]) -> list[str]:
        return anki_compat.note_type_names()

    def on_load(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.load_payload_for(str(data.get("note_type", "")))

    def on_set_base_field(self, data: dict[str, Any]) -> dict[str, Any]:
        # Re-render the rows for the chosen base field, keeping any saved config for the rest.
        note_type = str(data.get("note_type", ""))
        base_field = str(data.get("base_field", ""))
        config = self._stored_config(note_type)
        all_fields = smart_note_type_fields(note_type)
        rows = FieldRowCodec.rows_for_note_type(config, all_fields, base_field)
        row_payloads = [FieldRowCodec.row_to_payload(row) for row in rows]
        return {
            "note_type": note_type,
            "base_field": base_field,
            "all_fields": all_fields,
            "rows": row_payloads,
            "providers": available_llm_providers(),
            "decks": list(config.decks) if config else [],
            "all_decks": self._ctx.all_decks(),
            "options": self._options_payload(),
            "graph": DependencyGraphPayload.graph_payload(
                FieldRowCodec.note_type_config_from_payload(
                    note_type,
                    base_field,
                    row_payloads,
                    # Carry the saved pinned-node positions through (as load_payload does), so
                    # switching the base field / adding a field doesn't reset node_positions={}
                    # and lose every pinned graph position on the next save.
                    positions=config.node_positions if config else {},
                )
            ),
        }

    def on_create_field(self, data: dict[str, Any]) -> dict[str, Any]:
        note_type = str(data.get("note_type", ""))
        field_name = str(data.get("field_name", "")).strip()
        if not field_name:
            return {
                "error": t(
                    "Field name cannot be empty.", "Tên field không được để trống."
                )
            }
        # Boundary: surface a schema-change failure to the page instead of crashing the dialog.
        try:
            all_fields = anki_compat.add_note_type_field(note_type, field_name)
        except Exception as exc:
            logger.exception("smart_notes: failed to add field %r", field_name)
            return {
                "error": t(
                    "Could not add the field: {error}",
                    "Không thêm được field: {error}",
                    error=exc,
                )
            }
        return {"all_fields": smart_field_names(all_fields)}

    def on_save(self, data: dict[str, Any]) -> dict[str, Any]:
        # Per-note-type rules persist in the COLLECTION (synced), not the TOML config. The
        # global option flags ride along on the same SmartNotesSettings. Load first: the posted
        # rows are rebuilt against the STORED ones so per-row state the table cannot render
        # (a field's tool chain) is carried over instead of deleted.
        settings = self._ctx.store.load()
        note_type = str(data.get("note_type", ""))
        stored = settings.note_type_config(note_type)
        config = FieldRowCodec.note_type_config_from_payload(
            note_type,
            str(data.get("base_field", "")),
            list(data.get("rows", [])),
            list(data.get("decks", [])),
            positions=dict(data.get("positions", {})),
            stored=stored,
        )
        if stored is not None:
            # The rows were SHOWN through `_stored_config`; a row the user did not re-pin
            # goes back to the id the collection holds, which every device can resolve.
            config = config.with_stored_aliases(
                stored, self._ctx.repo.llm_settings().canonical_provider
            )
        if not config.note_type:
            return {
                "error": t("Pick a note type first.", "Hãy chọn một note type trước.")
            }
        # Persistence backstop (W2): never save a config whose field dependencies form a cycle
        # (the client cycle-precheck is complete given a fresh graph, but a stale graph / bug
        # must not slip a cyclic prompt+deps into a row).
        cycle = DependencyGraphPayload.cycle_error_for_config(config)
        if cycle:
            return {"error": cycle}
        merged = FieldRowCodec.merge_note_type_into(list(settings.note_types), config)
        opts = dict(data.get("options", {}))
        self._ctx.store.save(
            settings.copy(
                update={
                    **self._performance_updates(opts, settings),
                    "note_types": merged,
                    "generate_at_review": bool(
                        opts.get("generate_at_review", settings.generate_at_review)
                    ),
                    "refresh_after_review_edit": bool(
                        opts.get(
                            "refresh_after_review_edit",
                            settings.refresh_after_review_edit,
                        )
                    ),
                    "batch_in_background": bool(
                        opts.get("batch_in_background", settings.batch_in_background)
                    ),
                    "overwrite_scope": str(
                        opts.get("overwrite_scope", settings.overwrite_scope)
                    ),
                    "regenerate_when_batching": bool(
                        opts.get(
                            "regenerate_when_batching",
                            settings.regenerate_when_batching,
                        )
                    ),
                    "allow_empty_fields": bool(
                        opts.get("allow_empty_fields", settings.allow_empty_fields)
                    ),
                    "regenerate_from_clippers": bool(
                        opts.get(
                            "regenerate_from_clippers",
                            settings.regenerate_from_clippers,
                        )
                    ),
                    "discard_unfilled_clips": bool(
                        opts.get(
                            "discard_unfilled_clips", settings.discard_unfilled_clips
                        )
                    ),
                    "gen_status_field": bool(
                        opts.get("gen_status_field", settings.gen_status_field)
                    ),
                    # The two performance knobs are handled by _performance_updates above, and
                    # deliberately not here: naming a key in this dict marks it SET on the model,
                    # which is exactly what decides whether SmartNotesSettings.dict serializes it.
                    # Merge so integration keys not sent by this page are preserved.
                    "auto_generate_integrations": {
                        **settings.auto_generate_integrations,
                        **(opts.get("auto_generate_integrations") or {}),
                    },
                }
            )
        )
        if bool(opts.get("gen_status_field", settings.gen_status_field)):
            # Ticked just now: every configured note type. Already on: only the note type
            # this save configured, so one set up after the opt-in is offered the field too.
            # Posted to the next tick so the question is not asked from inside the page's
            # bridge callback, which is still waiting for this save's answer.
            only = [note_type] if settings.gen_status_field else None
            anki_compat.single_shot(0, lambda: self._offer_status_field(only))
        return {"ok": True}

    def _offer_status_field(self, only: list[str] | None = None) -> None:
        """Ask ONCE, then add the status field to the configured note types lacking it.

        Adding a field is a schema change — the next sync becomes a one-way full sync — so it
        happens only from a save with the option on, only for note types that lack it, and only
        with the user's yes. The add runs off the UI thread, like Anki's own Fields dialog.
        Declining leaves the option on (the tags are still written; the field just is not) and
        is logged. Unticking never removes the field: that would delete what it holds.

        Args:
            only: Narrow the question to these note types; ``None`` asks about all of them.
        """
        try:
            missing = note_types_needing_status_field(
                self._ctx.settings(), anki_compat.note_type_field_names, only
            )
            if not missing:
                return
            if not self._confirm(_status_field_question(missing)):
                logger.info(
                    "smart_notes: user declined adding %r to %s", STATUS_FIELD, missing
                )
                return
            anki_compat.add_field_to_note_types(
                missing,
                STATUS_FIELD,
                on_done=lambda added: logger.info(
                    "smart_notes: added %r to %s", STATUS_FIELD, added
                ),
            )
        except Exception:  # a timer callback: nothing above us would report it
            logger.exception("smart_notes: could not add the %r field", STATUS_FIELD)

    @staticmethod
    def _confirm(question: str) -> bool:
        """Anki's Yes/No question (a seam, so tests can answer it)."""
        from aqt.utils import askUser

        return bool(askUser(question))

    @staticmethod
    def _performance_updates(
        opts: dict[str, Any], settings: SmartNotesSettings
    ) -> dict[str, int]:
        """The performance keys this save actually CHANGES — usually none.

        Three rules, and each one is a bug that happened.

        An ABSENT key keeps the stored value verbatim — not clamped, not defaulted. A page that
        predates one of these controls (or one that failed to seed it) would otherwise reset a
        value set on another device on every save, and clamping the fallback would quietly narrow
        a newer release's number.

        A key whose value EQUALS the stored one is left out too, and that is not an
        optimisation. Naming a key here marks it set on the model, and
        :meth:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesSettings.dict` serializes exactly the
        keys that are set — so including an unchanged value would make merely opening the dialog
        and pressing Save write two keys that a pre-ADR-010 device rejects with a crash on every
        note-add hook. Untouched stays unwritten.

        A key whose posted value DIFFERS from the stored one is named, whatever it holds —
        including this build's own default. That is the half that used to be missing: the old
        prune dropped any value equal to the current default, so the day the default moved to 8,
        a user who had deliberately set 8 lost it.

        KNOWN LIMIT, stated because the rule above cannot express it. "Differs from stored" is a
        proxy for "the user touched this", and the two part company in one case: a key that has
        never been set, whose effective value is the default, cannot be PINNED to that same
        default. Post 8 while 8 is both the default and unset and nothing is written, so a later
        release moving the default to 4 carries the user with it. Closing that needs the page to
        say whether the control was touched, which is a wire change; until then the workaround is
        to set a different value, save, set it back, and save again.

        Args:
            opts: The ``options`` object the Advanced pane posted.
            settings: The settings as loaded, i.e. what the collection currently stores.

        Returns:
            The subset of ``{"max_concurrent_generations", "batch_notes_per_call"}`` whose posted
            value differs from the stored one, clamped to this build's ceiling.
        """
        # What the ENVIRONMENT allows is a separate ceiling applied at the point of use
        # (SmartNotesSettings.notes_per_call), never written here — a machine's knob must not
        # travel through sync.
        ceilings = {
            "max_concurrent_generations": _MAX_CONCURRENCY,
            "batch_notes_per_call": MAX_NOTES_PER_CALL,
        }
        updates: dict[str, int] = {}
        for key, ceiling in ceilings.items():
            if key not in opts:
                continue
            stored = int(getattr(settings, key))
            chosen = _clamp_int(opts[key], 1, ceiling, stored)
            if chosen != stored:
                updates[key] = chosen
        return updates

    def on_cancel(self, data: dict[str, Any]) -> None:
        # The shell owns the QDialog (or the pane its page); reject lives there, wired in at
        # construction.
        self._reject(str(data.get("note_type", "")))

    def on_chain_reads_prompt(self, data: dict[str, Any]) -> dict[str, bool]:
        """Whether an edited row's chain reads the prompt, so the page can fade its Prompt cell.

        Asked after every Tools-picker edit: the answer is a tool's own ``reads_prompt``, which
        only Python can evaluate (see :func:`chain_reads_prompt_payload`).
        """
        return {
            "reads_prompt": FieldRowCodec.chain_reads_prompt_payload(data.get("tools"))
        }

    def _options_payload(self) -> dict[str, Any]:
        """The global Smart Notes option flags for the Options modal."""
        settings = self._ctx.settings()
        return {
            "generate_at_review": settings.generate_at_review,
            "refresh_after_review_edit": settings.refresh_after_review_edit,
            "batch_in_background": settings.batch_in_background,
            "overwrite_scope": settings.overwrite_scope,
            "regenerate_when_batching": settings.regenerate_when_batching,
            "allow_empty_fields": settings.allow_empty_fields,
            "regenerate_from_clippers": settings.regenerate_from_clippers,
            "discard_unfilled_clips": settings.discard_unfilled_clips,
            "gen_status_field": settings.gen_status_field,
            "max_concurrent_generations": settings.max_concurrent_generations,
            "batch_notes_per_call": settings.batch_notes_per_call,
            "auto_generate_integrations": settings.auto_generate_integrations,
            "integration_status": self._integrations.status_counts(),
            # The registered integrations (key + display text), so the Integrations tab renders
            # one row per entry instead of hardcoding a single clipper — adding an Integration to
            # the INTEGRATIONS tuple now shows up in the UI automatically.
            "integrations": self._integrations.listing(),
        }


def _status_field_question(note_types: list[str]) -> str:
    """The one confirmation asked before adding the status field."""
    return t(
        "Recording the generation status needs a field named “{field}” on: "
        "{note_types}.\n\n"
        "Add it now? Adding a field changes the note type, so your next sync will be a "
        "one-way full sync (Anki asks which side to keep).\n\n"
        "If you choose No, the option stays on and Omnia still tags notes that did not "
        "fully generate. Omnia asks again the next time you save a note type that lacks it.",
        "Để ghi trạng thái tạo cần một field tên “{field}” trên: {note_types}.\n\n"
        "Thêm ngay bây giờ? Thêm field làm thay đổi note type, nên lần đồng bộ tới sẽ là "
        "đồng bộ toàn bộ một chiều (Anki sẽ hỏi giữ bên nào).\n\n"
        "Nếu bạn chọn Không, tùy chọn vẫn bật và Omnia vẫn gắn tag cho note chưa được tạo "
        "đầy đủ. Omnia sẽ hỏi lại lần tới bạn lưu một note type còn thiếu field này.",
        field=STATUS_FIELD,
        note_types=", ".join(note_types),
    )

"""The authoring controller: ✨ Auto-prompt, ✦ Improve (one + all), ▶ Preview.

The three off-thread LLM authoring actions: Auto-prompt writes a prompt+type for every
Generate-on + unlocked field; Improve rewrites a rough prompt into a polished one (per field
and "Improve all"); Preview generates a sample for one field against a real (or fabricated)
note. Each pushes its result back through a page hook from the ``run_in_background`` success
callback (never the worker — off-main ``eval_js`` hard-crashes Qt).

Auto-prompt and Improve-all fold in the Feature-1 prompt→graph classify so the new/improved
prompts' refs are coloured hard/soft in the graph; that one cross-controller call goes through
the injected :class:`~omnia.gui.intelligence.smart_notes.controllers.graph.GraphController`. Only loaded
inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.smart_notes.context import (
    SmartNotesContext,
    smart_note_type_fields,
)
from omnia.gui.intelligence.smart_notes.controllers.graph import GraphController
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
        SmartNotesNoteTypeConfig,
    )
    from omnia.plugins.intelligence.smart_notes.engine import GenerationResult


def _truncate(value: str, limit: int = 120) -> str:
    """Collapse whitespace and cap length so a long field body can't bloat the preview payload."""
    text = " ".join(value.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


class AuthoringController:
    """Auto-prompt / improve / preview ops.

    Args:
        ctx: The shared service context.
        graph: The graph controller, for the Feature-1 prompt→graph classify fold (the only
            cross-controller dependency).
    """

    def __init__(self, ctx: SmartNotesContext, graph: GraphController) -> None:
        self._ctx = ctx
        self._graph = graph

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "auto_smart": self.on_auto_smart,
            "improve_prompt": self.on_improve_prompt,
            "improve_all": self.on_improve_all,
            "preview": self.on_preview,
        }

    def on_auto_smart(self, data: dict[str, Any]) -> None:
        """Run Auto-prompt off the Qt main thread; push the result back via the page hook.

        Returns None immediately — the LLM call can't block the main thread, so the new rows
        are delivered to the page through ``window.__snAutoResult`` once the background op
        finishes (success or a friendly ProviderError message). Reports a clear, actionable
        message when there is nothing to fill (no Generate-on + unlocked field) instead of
        silently succeeding. After the prompts are written it folds in the SAME batched
        prompt→graph classify (Feature 1) so the new prompts' refs are coloured hard/soft in the
        graph — done in the worker (already off-thread), pushed once from the success callback.
        """
        note_type = str(data.get("note_type", ""))
        base_field = str(data.get("base_field", ""))
        config = FieldRowCodec.note_type_config_from_payload(
            note_type,
            base_field,
            list(data.get("rows", [])),
            list(data.get("decks", [])),
        )

        from omnia.plugins.intelligence.smart_notes.authoring import (
            PromptAuthor,
            candidate_fields,
        )

        candidates = candidate_fields(config)
        if not candidates:
            self._push_auto_result(
                error=t(
                    "Nothing to fill — switch Generate on (and unlock) for at least one "
                    "field, then run Auto-prompt.",
                    "Không có gì để điền — hãy bật Tạo (và mở khóa) cho ít nhất một field, rồi "
                    "chạy Auto-prompt.",
                )
            )
            return
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_auto_result(
                error=t(
                    "Provider config error — see logs.",
                    "Lỗi cấu hình nhà cung cấp — xem log.",
                )
            )
            return

        def work() -> tuple[Any, dict[str, list[dict[str, Any]]]]:
            updated = PromptAuthor(hub.llm()).auto_smart(config)
            rows = [FieldRowCodec.row_to_payload(row) for row in updated.fields]
            deps = self._graph.deps_map_for_rows(note_type, base_field, rows)
            return updated, deps

        anki_compat.run_in_background(
            work,
            on_success=lambda result: self._push_auto_result(
                config=result[0], filled=len(candidates), deps=result[1]
            ),
            on_failure=self._on_auto_failure,
            label=t("Omnia: auto-prompt…", "Omnia: đang tự viết prompt…"),
        )

    def on_improve_prompt(self, data: dict[str, Any]) -> None:
        """Rewrite ONE field's rough prompt into a polished one (off-thread; pushed back).

        Mechanism X: the user types a short/rough request and clicks ✨ Improve in the prompt
        editor; the result returns through ``window.__snImproveResult``.
        """
        note_type = str(data.get("note_type", ""))
        base_field = str(data.get("base_field", ""))
        field = str(data.get("field", ""))
        rough = str(data.get("prompt", ""))
        kind = str(data.get("type", "text"))
        if not rough.strip():
            self._push_improve(
                field,
                error=t(
                    "Type a rough prompt first, then Improve it.",
                    "Hãy gõ sơ một prompt trước, rồi bấm Improve.",
                ),
            )
            return
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_improve(
                field,
                error=t(
                    "Provider config error — see logs.",
                    "Lỗi cấu hình nhà cung cấp — xem log.",
                ),
            )
            return
        other_fields = [
            name for name in smart_note_type_fields(note_type) if name != field
        ]

        from omnia.plugins.intelligence.smart_notes.authoring import PromptAuthor

        anki_compat.run_in_background(
            lambda: PromptAuthor(hub.llm()).improve(
                note_type=note_type,
                base_field=base_field,
                target_field=field,
                rough=rough,
                other_fields=other_fields,
                kind=kind,
            ),
            on_success=lambda text: self._push_improve(field, prompt=text),
            on_failure=lambda exc: self._push_improve(
                field,
                error=self._ctx.friendly(
                    exc, t("Improve failed", "Improve không thành công")
                ),
            ),
            label=t("Omnia: improving prompt…", "Omnia: đang cải thiện prompt…"),
        )

    def on_improve_all(self, data: dict[str, Any]) -> None:
        """Rewrite every Generate-on + unlocked field's rough prompt at once (off-thread; pushed).

        The result returns through ``window.__snImproveAllResult`` as ``{field: prompt}`` plus an
        optional ``deps`` map. After the prompts are rewritten it folds in the SAME batched
        prompt→graph classify (Feature 1) against the IMPROVED prompts so the graph recolours —
        run in the worker (already off-thread), pushed once from the success callback.
        """
        note_type = str(data.get("note_type", ""))
        base_field = str(data.get("base_field", ""))
        posted_rows = list(data.get("rows", []))
        items = [
            (
                str(row.get("field", "")),
                str(row.get("prompt", "")),
                str(row.get("type", "text")),
            )
            for row in posted_rows
            if row.get("enabled")
            and not row.get("prompt_locked")
            and str(row.get("field", "")) != base_field
            and str(row.get("prompt", "")).strip()
        ]
        if not items:
            self._push_improve_all(
                error=t(
                    "No field has a prompt to improve — switch Generate on (and unlock) a "
                    "field with a prompt first.",
                    "Không field nào có prompt để cải thiện — hãy bật Tạo (và mở khóa) một "
                    "field có prompt trước.",
                )
            )
            return
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_improve_all(
                error=t(
                    "Provider config error — see logs.",
                    "Lỗi cấu hình nhà cung cấp — xem log.",
                )
            )
            return

        from omnia.plugins.intelligence.smart_notes.authoring import PromptAuthor

        def work() -> tuple[dict[str, str], dict[str, list[dict[str, Any]]]]:
            improved = PromptAuthor(hub.llm()).improve_all(
                note_type=note_type, base_field=base_field, items=items
            )
            # Classify against the IMPROVED prompts (keeping each row's current depends_on).
            rows = [
                {
                    "field": str(row.get("field", "")),
                    "prompt": improved.get(
                        str(row.get("field", "")), str(row.get("prompt", ""))
                    ),
                    "depends_on": row.get("depends_on", []),
                }
                for row in posted_rows
                if str(row.get("field", "")) in improved
            ]
            deps = self._graph.deps_map_for_rows(note_type, base_field, rows)
            return improved, deps

        anki_compat.run_in_background(
            work,
            on_success=lambda result: self._push_improve_all(
                improved=result[0], deps=result[1]
            ),
            on_failure=lambda exc: self._push_improve_all(
                error=self._ctx.friendly(
                    exc, t("Improve all failed", "Improve mọi prompt không thành công")
                )
            ),
            label=t("Omnia: improving prompts…", "Omnia: đang cải thiện các prompt…"),
        )

    def on_preview(self, data: dict[str, Any]) -> None:
        """Generate a sample for one field against a real (or fabricated) note (off-thread).

        Lets the user test a prompt before saving; the result returns through
        ``window.__snPreviewResult``.

        The rule is built by the SAME compiler the engine uses
        (:func:`~omnia.plugins.intelligence.smart_notes.engine.rules.compile_field_rule`, via
        :func:`~omnia.gui.intelligence.smart_notes.payload.FieldRowCodec.field_configs_from_payload`)
        rather than field-by-field
        here. That is what keeps the preview honest as the row grows state: it inherits the
        posted TOOL CHAIN (a row configured "cloze → ai" previews cloze first, and costs nothing
        when cloze produces), the base field, and the empty-prompt→base-field source fallback,
        with no second place for those rules to drift.
        """
        from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec
        from omnia.plugins.intelligence.smart_notes.engine import (
            GenerationService,
            compile_field_rule,
        )

        note_type = str(data.get("note_type", ""))
        base_field = str(data.get("base_field", ""))
        field = str(data.get("field", ""))
        rows = FieldRowCodec.field_configs_from_payload([data])
        if not rows:
            self._push_preview(
                field,
                error=t(
                    "Pick a field to preview first.", "Hãy chọn một field để xem trước."
                ),
            )
            return
        rule = compile_field_rule(rows[0], base_field).copy(
            update={"note_type": note_type}
        )
        if not rule.tools:
            # An empty chain used to silently mean "use AI", so previewing a row with every
            # tool unticked reached a provider and cost money. It means nothing now, and saying
            # so is the point — a preview that quietly generated with a tool the row does not
            # list is how the surprise was paid for in the first place.
            self._push_preview(
                field,
                error=t(
                    "No tool is configured for this field — tick one in the Tools column.",
                    "Field này chưa có công cụ nào — hãy tick một công cụ ở cột Tools.",
                ),
            )
            return
        fields = self._preview_fields(note_type, base_field)
        # The input fields (+ sample values) this preview reads, so the result shows WHAT it ran
        # against — not only the generated output. Computed here (main thread) and echoed on success.
        inputs = self._preview_inputs(rule, fields)
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_preview(
                field,
                error=t(
                    "Provider config error — see logs.",
                    "Lỗi cấu hình nhà cung cấp — xem log.",
                ),
            )
            return
        service = GenerationService(hub)

        anki_compat.run_in_background(
            lambda: service.generate(rule, fields),
            on_success=lambda result: self._push_preview(
                field, result=result, inputs=inputs
            ),
            on_failure=lambda exc: self._push_preview(
                field,
                error=self._ctx.friendly(
                    exc, t("Preview failed", "Xem trước không thành công")
                ),
            ),
            label=t("Omnia: preview…", "Omnia: đang xem trước…"),
        )

    def _preview_inputs(
        self, rule: SmartNotesFieldRule, fields: dict[str, str]
    ) -> list[dict[str, str]]:
        """The input fields a preview reads, paired with their sample values.

        :func:`rule_inputs`, which is read-vs-depend and NEITHER of the two obvious neighbours.

        ``rule_source_fields`` alone is too narrow: it answers only the prompt's ``{{refs}}``
        and the rule's ``source_field``, so a row whose chain is a tool reading
        ``Example 1 (audio) (backup)`` showed ``{{WORD}}`` — the prompt, which that chain never
        reads — and the panel described a run that did not happen.

        ``rule_prerequisites`` is too wide, and wide in a way that looks right: it unions the
        inputs with the rule's explicit ``depends_on``, which are ordering edges. A leftover
        ``{{WORD}}`` prompt leaves an ``auto`` classifier edge behind even once the chain stops
        reading prompts, and a hand-drawn SOFT edge only orders by definition. Listing those
        puts the wrong field back in the panel — now beside the right one, with a sample value
        attached, which reads as "this is what I ran against".

        A promptless field is the one case where what the run reads is deliberately not an edge:
        its base-field source is always present, so it is no dependency, but the run does read
        it — added back here or the preview would claim to have run on nothing. Values are
        looked up case-insensitively (Anki field names are) and truncated.
        """
        from omnia.plugins.intelligence.smart_notes.engine.rules import rule_inputs

        lower = {name.strip().lower(): value for name, value in fields.items()}
        out: list[dict[str, str]] = []
        seen: set[str] = set()
        sources = rule_inputs(rule) or (
            [rule.source_field] if rule.source_field else []
        )
        for name in sources:
            key = name.strip().lower()
            # A prompt may reference the same field twice — show it once.
            if key in seen:
                continue
            seen.add(key)
            value = fields.get(name)
            if value is None:
                value = lower.get(key, "")
            out.append({"field": name, "value": _truncate(str(value))})
        return out

    def _preview_fields(self, note_type: str, base_field: str) -> dict[str, str]:
        """The field values a preview runs against.

        Uses the FIRST existing note of ``note_type`` when there is one; otherwise fabricates a
        sample (all fields blank). Either way, a blank base field is seeded with a sample word —
        most prompts self-guard to output nothing for an empty base, which is exactly the
        "(empty result)" the preview was hitting, so the seed makes the preview meaningful.
        """
        note = anki_compat.random_note_of_type(note_type or None)
        if note is not None:
            fields = {name: note[name] for name in note.keys()}  # noqa: SIM118
        else:
            fields = {name: "" for name in smart_note_type_fields(note_type)}
        if base_field and not str(fields.get(base_field, "")).strip():
            fields[base_field] = "example"
        return fields

    def _on_auto_failure(self, exc: Exception) -> None:
        self._push_auto_result(
            error=self._ctx.friendly(
                exc, t("Auto-prompt failed", "Auto-prompt không thành công")
            )
        )

    def _push_auto_result(
        self,
        *,
        config: Optional[SmartNotesNoteTypeConfig] = None,
        filled: int = 0,
        deps: Optional[dict[str, list[dict[str, Any]]]] = None,
        error: str = "",
    ) -> None:
        """Send the Auto-smart outcome to the page's ``window.__snAutoResult`` hook.

        Carries the filled ``rows`` and, when the prompt→graph fold ran, an optional ``deps`` map
        (``{field: [{field, kind, auto}]}``) the page applies per-field to recolour the graph.
        """
        if error:
            result: dict[str, Any] = {"error": error}
        else:
            assert config is not None
            result = {
                "rows": [FieldRowCodec.row_to_payload(row) for row in config.fields],
                "filled": filled,
            }
            if deps:
                result["deps"] = deps
        self._ctx.eval_js(f"window.__snAutoResult({json.dumps(result)});")

    def _push_improve(self, field: str, *, prompt: str = "", error: str = "") -> None:
        """Send one Improve outcome to the page's ``window.__snImproveResult`` hook."""
        result: dict[str, Any] = {"error": error} if error else {"prompt": prompt}
        self._ctx.eval_js(
            f"window.__snImproveResult({json.dumps(field)}, {json.dumps(result)});"
        )

    def _push_improve_all(
        self,
        *,
        improved: Optional[dict[str, str]] = None,
        deps: Optional[dict[str, list[dict[str, Any]]]] = None,
        error: str = "",
    ) -> None:
        """Send the Improve-all outcome to the page's ``window.__snImproveAllResult`` hook.

        Carries the ``{field: prompt}`` map and, when the prompt→graph fold ran, an optional
        ``deps`` map (``{field: [{field, kind, auto}]}``) the page applies per-field.
        """
        if error:
            result: dict[str, Any] = {"error": error}
        else:
            result = {"improved": improved or {}}
            if deps:
                result["deps"] = deps
        self._ctx.eval_js(f"window.__snImproveAllResult({json.dumps(result)});")

    def _push_preview(
        self,
        field: str,
        *,
        result: Optional[GenerationResult] = None,
        inputs: Optional[list[dict[str, str]]] = None,
        error: str = "",
    ) -> None:
        """Send a Preview outcome to the page's ``window.__snPreviewResult`` hook.

        Text previews carry the rendered HTML; audio is played here and reported as a note;
        an image is reported as generated (not inserted — this is only a preview). On success the
        payload also carries ``inputs`` (``[{field, value}]``) — the fields the preview read — so
        the page can show what it ran against. Error paths carry no inputs.
        """
        if error:
            payload: dict[str, Any] = {"error": error}
        elif result is None:
            payload = {
                "error": t(
                    "Preview produced no result.", "Bản xem trước không cho ra kết quả."
                )
            }
        else:
            payload = self._ctx.result_payload(result)
            payload["inputs"] = inputs or []
        self._ctx.eval_js(
            f"window.__snPreviewResult({json.dumps(field)}, {json.dumps(payload)});"
        )

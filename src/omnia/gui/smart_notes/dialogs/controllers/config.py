"""The note-type config table controller: load, base-field, field-create, save, cancel.

Owns the per-note-type table the dialog edits — picking the note type, designating its base
(input) field + decks, rendering the per-field rows, and persisting the merged config + the
global option flags into the synced store. The pure row↔config mapping lives in ``html.py``;
this is the thin ``pycmd`` glue over it. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from omnia import addon_user_files_dir
from omnia.core import anki_compat
from omnia.core.i18n import message_of, t, tr
from omnia.core.logging import get_logger
from omnia.core.providers import available_llm_providers
from omnia.gui.smart_notes.dependency_graph import DependencyGraphPayload
from omnia.gui.smart_notes.dialogs.context import (
    SmartNotesContext,
    smart_note_type_fields,
)
from omnia.gui.smart_notes.payload import FieldRowCodec, PagePayload
from omnia.plugins.smart_notes.config import (
    MAX_NOTES_PER_CALL,
    MAX_WORKERS,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.smart_notes.gen_status import (
    STATUS_FIELD,
    note_types_needing_status_field,
    smart_field_names,
)
from omnia.plugins.smart_notes.integration.external.installer import (
    ClipperInstaller,
    InstallError,
    SubprocessCommandRunner,
)
from omnia.plugins.smart_notes.integration.external.integrations import (
    INTEGRATIONS,
    Integration,
    integration_for_key,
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
            "install_integration": self.on_install_integration,
            "launch_integration": self.on_launch_integration,
            "refresh_install_status": self.on_refresh_install_status,
            "configure_lookup": self.on_configure_lookup,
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
        :meth:`~omnia.plugins.smart_notes.config.SmartNotesSettings.dict` serializes exactly the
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

    # -- One-click integration install (Integrations tab) -------------------------------------

    def on_install_integration(self, data: dict[str, Any]) -> dict[str, Any]:
        """Start a one-click install of the integration ``key`` OFF the Qt main thread.

        Cloning + a PyInstaller build (desktop) is a multi-minute, hundreds-of-MB job, so it runs
        via :func:`anki_compat.run_in_background`, pushing step-by-step progress and the final
        outcome to the page through ``window.__snClipperInstall*`` (mirrors the native-runtime
        installer). Returns immediately with ``{"started": True}``.
        """
        key = str(data.get("key", ""))
        integration = integration_for_key(key)
        if integration is None or not integration.install_kind:
            return {
                "started": False,
                "error": t(
                    "This integration can't be installed.",
                    "Không cài được tích hợp này.",
                ),
            }

        installer = self._build_installer()

        def op() -> None:
            installer.install(
                integration, lambda msg: self._push_install_progress(key, msg)
            )

        anki_compat.run_in_background(
            op,
            on_success=lambda _none: self._push_install_done(key, ok=True),
            on_failure=lambda exc: self._push_install_done(
                key, ok=False, error=self._install_error_text(exc)
            ),
            label=t(
                "Omnia: installing {name}…",
                "Omnia: đang cài {name}…",
                name=integration.name,
            ),
        )
        return {"started": True}

    def on_launch_integration(self, data: dict[str, Any]) -> dict[str, Any]:
        """Open (desktop) or reload (web) an ALREADY-installed integration, off the Qt thread.

        Short where :meth:`on_install_integration` is long: nothing is cloned or built, so this
        finishes in the time it takes to start a process. It still goes to a worker because it
        spawns one and, for the web clipper, reads Chrome's profile files — neither belongs on
        the thread painting the dialog.

        Reuses the install progress channel, so the row reports success or failure exactly where
        the user is already looking, with no second mechanism to keep working.
        """
        key = str(data.get("key", ""))
        integration = integration_for_key(key)
        if integration is None or not integration.install_kind:
            return {
                "started": False,
                "error": t(
                    "This integration can't be opened.", "Không mở được tích hợp này."
                ),
            }

        # No host-Python probe: launching runs no build, and probing is a main-thread
        # subprocess sweep that would delay the very thing the user wants to be instant.
        installer = self._build_installer(resolve_host_python=False)

        def op() -> str:
            return installer.launch(integration)

        anki_compat.run_in_background(
            op,
            on_success=lambda message: self._push_install_done(
                key, ok=True, message=str(message), action="launch"
            ),
            on_failure=lambda exc: self._push_install_done(
                key, ok=False, error=self._launch_error_text(exc), action="launch"
            ),
        )
        return {"started": True}

    def on_refresh_install_status(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Compute each installable integration's Install/Upgrade/Up-to-date state OFF the Qt main
        thread (a ``git ls-remote`` per integration hits the network) and push the result to
        ``window.__snClipperInstallStatus`` so the buttons reflect it. Returns immediately.
        """
        # No host-Python needed for status (only git ls-remote + the marker), so don't probe for
        # one here — that probing is a main-thread subprocess sweep and is irrelevant to a check.
        installer = self._build_installer(resolve_host_python=False)
        installables = [i for i in INTEGRATIONS if i.install_kind]

        def op() -> dict[str, dict[str, bool]]:
            return {i.key: installer.status(i) for i in installables}

        # NO label: a labelled run pops a modal progress dialog, and this fires automatically from
        # inside the Options modal's own render — a modal-over-modal that wedges the check (buttons
        # would sit on "Checking…" forever). Status is a silent background check.
        anki_compat.run_in_background(
            op,
            on_success=self._push_install_status,
            # Status is cosmetic; on any failure push an empty map (buttons fall back to "Install").
            on_failure=lambda _exc: self._push_install_status({}),
        )
        return {"started": True}

    def _build_installer(self, *, resolve_host_python: bool = True) -> ClipperInstaller:
        """Construct the installer against ``user_files/clippers`` (+ a real host Python).

        Shared by the install op and the status refresh so both clone/check the same location.
        ``resolve_host_python`` is ``False`` for the status refresh, which never builds anything —
        skipping the (main-thread) interpreter probe keeps the check cheap and side-effect-free.
        """
        return ClipperInstaller(
            clones_dir=addon_user_files_dir() / "clippers",
            host_python=(
                self._ctx.native_manager.host_python(min_python=(3, 10))
                if resolve_host_python
                else None
            ),
            runner=SubprocessCommandRunner(),
            # The dialog layer is the only place allowed to know both plugins: the token is
            # word_lookup's, the reload is smart_notes'. Read per call so a token issued after
            # this installer was built is still the one handed over.
            token_provider=self._lookup_token,
        )

    def _lookup_token(self) -> str:
        """The loopback token word_lookup issued, read raw so a shape it cannot parse is fine."""
        try:
            return str(self._ctx.repo.raw_section("word_lookup").get("token") or "")
        except Exception:
            return ""

    def on_configure_lookup(self, data: dict[str, Any]) -> None:
        """Open the word-lookup field picker for ONE clipper.

        Each clipper decides for itself which note types are searched and which fields come
        back, so the picker is reached from that clipper's card rather than from a single
        add-on-wide dialog. word_lookup owns the settings; this layer owns the button, which is
        why the import is local to the call — it must not become a module-level dependency of
        the Smart Notes dialog on another plugin's GUI.

        DEFERRED off the pycmd callback for the same reason ``SettingsDialog._on_configure``
        is: opening a modal synchronously from inside a webview bridge callback leaves the
        child unpainted.
        """
        from aqt.qt import QTimer

        key = str(data.get("key", "")).strip()
        integration = integration_for_key(key)
        if integration is None:
            return
        QTimer.singleShot(0, lambda: self._open_lookup_dialog(integration))

    def _open_lookup_dialog(self, integration: Integration) -> None:
        from omnia.gui.word_lookup.dialog import WordLookupSettingsDialog

        WordLookupSettingsDialog(
            self._ctx.repo,
            self._ctx.parent_widget(),
            client=integration.key,
            client_name=integration.name,
        ).exec()

    def _push_install_status(self, states: dict[str, dict[str, bool]]) -> None:
        """Push the per-integration install states to the page (already on the Qt main thread)."""
        self._ctx.eval_js(f"window.__snClipperInstallStatus({json.dumps(states)});")

    @staticmethod
    def _launch_error_text(exc: Exception) -> str:
        """A user-facing one-liner for a failed Open/Reload (full detail goes to the log).

        Separate from :meth:`_install_error_text` because that one says "Install failed", and
        telling someone who pressed Open that an install failed sends them to look at the wrong
        thing entirely. An :class:`InstallError` here already carries a message written for this
        button — no Chrome, no profile, not installed — so it is shown as-is.
        """
        logger.exception("smart_notes: clipper launch failed")
        return (
            message_of(exc)
            if isinstance(exc, InstallError)
            else t("Could not open it — see the log.", "Không mở được — xem log.")
        )

    @staticmethod
    def _install_error_text(exc: Exception) -> str:
        """A user-facing one-liner for a failed install (full detail goes to the log)."""
        logger.exception("smart_notes: clipper install failed")
        return (
            message_of(exc)
            if isinstance(exc, InstallError)
            else t("Install failed — see the log.", "Không cài được — xem log.")
        )

    def _push_install_progress(self, key: str, message: str) -> None:
        """Send an install progress line to the page AND to the modal covering it (main thread).

        MUST marshal to the Qt main thread: this runs on the ``run_in_background`` worker thread,
        and touching the WebView off-thread hard-crashes Qt (see the native-runtime controller).

        The modal matters as much as the page. ``run_in_background``'s label is fixed for the
        whole run, and a clipper install is minutes of cloning, several hundred MB of pip and a
        PyInstaller freeze — so the user watched one unchanging line, with these very messages
        being written to the page the modal was covering, and reasonably read it as hung.
        """

        def _show() -> None:
            self._ctx.eval_js(
                f"window.__snClipperInstallProgress({json.dumps(key)}, {json.dumps(message)});"
            )
            anki_compat.update_progress(message)

        anki_compat.run_on_main(_show)

    def _push_install_done(
        self,
        key: str,
        *,
        ok: bool,
        error: str = "",
        message: str = "",
        action: str = "install",
    ) -> None:
        """Send the install outcome to ``window.__snClipperInstallDone`` (already on main).

        ``message`` is what a SUCCESS has to say. An install has nothing to add — the button
        flipping to "Up to date" is the whole result — but Open and Reload do: which app was
        launched, or which Chrome profile is being reloaded.

        ``action`` is sent so the page never has to INFER which job finished. Only an install
        may relabel the Install button to "Up to date"; a launch proves nothing about whether
        the clone is current, and inferring the difference from "did it send a message" would
        silently relabel the moment a launch stopped having anything to say.
        """
        result: dict[str, Any] = {"ok": ok} if ok else {"ok": False, "error": error}
        result["action"] = action
        if ok and message:
            result["message"] = message
        self._ctx.eval_js(
            f"window.__snClipperInstallDone({json.dumps(key)}, {json.dumps(result)});"
        )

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
            "integration_status": self._integration_status(),
            # The registered integrations (key + display text), so the Integrations tab renders
            # one row per entry instead of hardcoding a single clipper — adding an Integration to
            # the INTEGRATIONS tuple now shows up in the UI automatically.
            "integrations": [
                {
                    "key": integration.key,
                    "name": integration.name,
                    "description": tr(integration.description),
                    "install_kind": integration.install_kind,
                }
                for integration in INTEGRATIONS
            ],
        }

    @staticmethod
    def _integration_status() -> dict[str, int]:
        """Per-integration counts of notes already carrying that integration's source tag.

        Best-effort — a collection-read failure yields 0 rather than crashing the dialog, so the
        "Detected N cards" status line never breaks the Options modal.
        """
        status: dict[str, int] = {}
        for integration in INTEGRATIONS:
            try:
                status[integration.key] = len(
                    anki_compat.find_note_ids(f"tag:{integration.source_tag}")
                )
            except Exception:  # status is cosmetic; never break the Options modal
                logger.exception(
                    "smart_notes: could not count notes for integration %s",
                    integration.key,
                )
                status[integration.key] = 0
        return status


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

"""The AI settings usage + keys controller: Usage, Keys and the playground.

Reads the models-in-use + recorded usage tables (synchronous, no network), fetches provider
credit/quota off-thread, runs the one-off playground generation, persists provider keys/secrets,
and the small browse-file / open-url / replay-audio actions. The defaults and voices are
:class:`~.defaults.DefaultsController`'s; the learner's endpoints
:class:`~.endpoints.EndpointController`'s.

Every network/LLM/TTS action runs off the Qt main thread and pushes its result back through a
page hook ONLY from the ``run_in_background`` success/failure callback. The shared
result→payload conversion (and the replayable last-audio clip) lives on the context, since
Smart Notes' Preview path uses it too. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views.accounts import (
    card_state,
    credit_note,
    not_set_up_note,
)
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import (
    AiSettingsContext,
    save_failed_message,
)
from omnia.gui.intelligence.settings.controllers.defaults import DefaultsController

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.hub.views.accounts import Row
    from omnia.plugins.intelligence.smart_notes.engine import GenerationResult

logger = get_logger("ai_settings")


class AccountController:
    """Usage / Keys / playground ops."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "account_data": self.on_account_data,
            "account_credit": self.on_account_credit,
            "account_test": self.on_account_test,
            "account_keys": self.on_account_keys,
            "account_keys_credit": self.on_account_keys_credit,
            "set_secrets": self.on_set_secrets,
            "browse_file": self.on_browse_file,
            "open_url": self.on_open_url,
            "replay_audio": self.on_replay_audio,
        }

    # --- usage tables ----------------------------------------------------------------
    def on_account_data(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The usage tables: models-in-use merged with the recorded usage.

        Synchronous + main-thread-safe: it only reads config + the recorder's usage snapshot
        (no network). The credit line is fetched separately off-thread (``account_credit``).
        """
        from omnia.core.intelligence.providers.hub import usage
        from omnia.core.intelligence.providers.hub.views.accounts import merge_usage

        models = self._models_in_use()
        rows = usage.default_recorder().snapshot()
        return {
            "models": {
                kind: merge_usage(models[kind], rows, kind)
                for kind in ("text", "image", "sound")
            },
            "defaults": DefaultsController.payload(self._ctx.repo),
            "auto_voices": dict(self._ctx.repo.tts_settings().auto_voices),
        }

    def _models_in_use(self) -> dict[str, list[Row]]:
        """The rows the usage tables list: the central defaults plus what Smart Notes pins.

        Read from Smart Notes' synced rules whether or not the feature is switched on — a
        disabled feature's pins are still what it will call once it is back on, and the
        recorded usage they made is still in the table.

        This window must open whatever state Smart Notes is in, so a store that cannot be read
        (no collection yet, a blob a newer build wrote) costs only those extra rows: the
        central defaults are listed on their own and the failure is logged.
        """
        from omnia.core.intelligence.providers.hub.provider_configs import (
            ProviderConfigs,
        )
        from omnia.core.intelligence.providers.hub.views.accounts import central_models

        configs = ProviderConfigs(self._ctx.repo)
        llm = self._ctx.repo.llm_settings()
        tts = self._ctx.repo.tts_settings()
        # ponytail: only Smart Notes is asked which models it pins; Phrase Check and later AI
        # features only show up through their recorded usage rows -- when a second feature
        # pins its own models, have each publish them through core.services instead.
        try:
            from omnia.plugins.intelligence.smart_notes.engine.account import (
                models_in_use,
            )
            from omnia.plugins.intelligence.smart_notes.generation.records import (
                SmartNotesStore,
            )

            return models_in_use(SmartNotesStore().load(), llm, tts, configs)
        except Exception:  # boundary: the window must open without Smart Notes' rules
            logger.exception("ai_settings: could not read Smart Notes' models in use")
            return central_models(llm, tts, configs)

    def on_account_credit(self, _data: dict[str, Any]) -> None:
        """Fetch the OpenRouter credit off-thread; push it via ``window.__snCreditResult``.

        Best-effort: a non-OpenRouter provider or any error yields ``{error}`` (the page just
        hides the line). The fetch is network I/O, so it must not block the Qt main thread.
        """
        llm = self._ctx.repo.llm_settings()
        provider_name = llm.provider
        if not llm.is_set_up(provider_name):
            # Nothing to ask yet: a fresh profile's default is not a failure (it used to say
            # "Credit fetch failed: … requires a GCP 'project'" before anything was set).
            self._push_credit(credit={"note": not_set_up_note()})
            return
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_credit(error=_config_error())
            return

        def fetch() -> dict[str, Any]:
            provider = hub.llm()
            fetch_credit = getattr(provider, "fetch_credit", None)
            credit = fetch_credit() if callable(fetch_credit) else None
            # Only OpenRouter exposes a real credit balance to an API key; for everyone else
            # surface an honest note rather than a blank line (the data lives in their console).
            return (
                credit if credit is not None else {"note": credit_note(provider_name)}
            )

        anki_compat.run_in_background(
            fetch,
            on_success=lambda credit: self._push_credit(credit=credit),
            on_failure=lambda exc: self._push_credit(
                error=self._ctx.friendly(
                    exc, t("Credit fetch failed", "Không lấy được credit")
                )
            ),
            label=t("Omnia: checking credit…", "Omnia: đang kiểm tra credit…"),
            # Network only: off the single collection thread every review and sync queues on.
            uses_collection=False,
        )

    def on_account_test(self, data: dict[str, Any]) -> None:
        """Run a one-off generation from the Account playground (off-thread; pushed back).

        Builds a self-contained rule from the playground input (the prompt is used verbatim;
        for sound the input is the spoken text) and runs it through the generation service.
        The result returns through ``window.__snAccountTestResult``.

        The engine is Smart Notes', imported here and only here, behind a boundary: this window
        opens with every feature off, and an engine that cannot load must answer the page with
        a message rather than leave it on "Running…" (ADR-030).
        """
        kind = str(data.get("kind", "text"))
        prompt = str(data.get("input", ""))
        if not prompt.strip():
            self._push_account_test(
                kind,
                error=t("Type something to test first.", "Hãy nhập gì đó để chạy thử."),
            )
            return
        try:
            from omnia.plugins.intelligence.smart_notes.config import (
                SmartNotesFieldRule,
            )
            from omnia.plugins.intelligence.smart_notes.engine import GenerationService
        except Exception:  # boundary: the page must hear back either way
            logger.exception("ai_settings: playground engine unavailable")
            self._push_account_test(
                kind,
                error=t(
                    "Test unavailable — see logs.", "Không chạy thử được — xem log."
                ),
            )
            return
        rule = SmartNotesFieldRule(
            kind=kind,
            prompt=prompt,
            provider=str(data.get("provider", "")),
            model=str(data.get("model", "")),
            voice=str(data.get("voice", "")),
        )
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_account_test(kind, error=_config_error())
            return
        service = GenerationService(hub)

        anki_compat.run_in_background(
            lambda: service.generate(rule, {}),
            on_success=lambda result: self._push_account_test(kind, result=result),
            on_failure=lambda exc: self._push_account_test(
                kind,
                error=self._ctx.friendly(exc, t("Test failed", "Chạy thử thất bại")),
            ),
            label=t("Omnia: account test…", "Omnia: đang chạy thử…"),
        )

    def on_account_keys(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The Keys subtab cards: each managed provider's credential fields + state."""
        from omnia.core.intelligence.providers.hub.views.accounts import key_cards

        return {"providers": key_cards(self._ctx.repo.llm_settings())}

    def on_set_secrets(self, data: dict[str, Any]) -> dict[str, Any]:
        """Persist a provider card's editable fields in one write (one Save per card).

        Each field carries its kind so secrets are routed into the secrets store (only a
        ``secret:`` ref hits providers.toml) while plain fields (project/location) stay inline.
        """
        provider = str(data.get("provider", ""))
        fields = list(data.get("fields", []))
        if not provider:
            return {"error": t("Missing provider.", "Thiếu nhà cung cấp.")}
        updates = [
            (str(f.get("key", "")), str(f.get("type", "")), str(f.get("value", "")))
            for f in fields
            if f.get("key")
        ]
        try:
            self._ctx.repo.set_provider_fields("llm", provider, updates)
        except ValueError as exc:
            # A card for an endpoint that has since been removed. Saying which one, the way
            # add and remove already do, beats sending the user to the logs to find out that
            # the thing they were editing is gone.
            return {"error": message_of(exc)}
        except Exception:  # boundary: surface a bad write instead of crashing
            logger.exception("ai_settings: failed to save secrets for %s", provider)
            return {"error": save_failed_message()}
        return {"ok": True, **self._after_save(provider)}

    def _after_save(self, provider: str) -> dict[str, Any]:
        """What a card's save changed elsewhere: its chip, and what every tab offers.

        A key set on the default makes it "active"; an endpoint's models are what the Text,
        Image and Speech recognition pickers list for it. Sent back with the save, so no tab
        shows a list the config has moved past until the window is reopened.
        """
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        try:
            llm = self._ctx.repo.llm_settings()
            return {
                "card": card_state(llm, provider),
                **CatalogInputs.read(self._ctx).endpoint_catalog(),
            }
        except (
            Exception
        ):  # boundary: what was saved stays saved; the tabs catch up on reopen
            logger.exception("ai_settings: could not re-read the settings after a save")
            return {}

    def on_browse_file(self, data: dict[str, Any]) -> dict[str, Any]:
        """Pick a credential file (Vertex JSON), copy it into secrets/, store the ref.

        Returns the resolved absolute path of the secrets copy so the field shows where the
        key now lives (inside the add-on, portable — not the original source path).
        """
        provider = str(data.get("provider", ""))
        field = str(data.get("field", ""))
        path = anki_compat.pick_file(
            title=t(
                "Select the service-account JSON key",
                "Chọn tệp JSON key của service account",
            ),
            file_filter=t(
                "JSON files (*.json);;All files (*)",
                "Tệp JSON (*.json);;Mọi tệp (*)",
            ),
            parent=self._ctx.parent_widget(),
        )
        if not path:
            return {"path": ""}
        if not (provider and field):
            return {"path": path}
        try:
            stored = self._ctx.repo.set_provider_credential_file(
                "llm", provider, field, path
            )
        except Exception:  # boundary: surface a bad copy/write instead of crashing
            logger.exception("ai_settings: failed to import credential file")
            return {
                "error": t(
                    "Could not import the file — see logs.",
                    "Không nhập được tệp — xem log.",
                )
            }
        return {"path": stored, "ok": True}

    def on_open_url(self, data: dict[str, Any]) -> None:
        """Open a provider's console/billing URL in the user's browser (http/https only)."""
        url = str(data.get("url", ""))
        if url.startswith(("http://", "https://")):
            anki_compat.open_external_url(url)

    def on_replay_audio(self, _data: dict[str, Any]) -> None:
        """Replay the last sound preview/test clip (the playground "Play again" button)."""
        if self._ctx.last_audio_path:
            anki_compat.replay_audio_file(self._ctx.last_audio_path)

    def on_account_keys_credit(self, _data: dict[str, Any]) -> None:
        """Fetch the OpenRouter balance from its configured key (off-thread) for the Keys subtab.

        Independent of which provider is currently active — it builds an OpenRouter provider
        straight from ``[llm.openrouter]`` so the quota bar works even when another provider is
        active. Pushed via ``window.__snKeysCreditResult``.
        """
        sub = self._ctx.repo.llm_settings().openrouter
        if not sub.api_key:
            self._push_keys_credit(
                "openrouter",
                error=t(
                    "Add an OpenRouter API key to see live credit.",
                    "Thêm API key OpenRouter để xem credit trực tiếp.",
                ),
            )
            return

        def fetch() -> Optional[dict[str, Any]]:
            from omnia.core.intelligence.providers.llm.openai_compatible import (
                OpenAICompatibleProvider,
            )

            provider = OpenAICompatibleProvider(
                api_key=sub.api_key,
                base_url=sub.base_url or "https://openrouter.ai/api/v1",
            )
            return provider.fetch_credit()

        anki_compat.run_in_background(
            fetch,
            on_success=lambda credit: self._push_keys_credit(
                "openrouter", credit=credit
            ),
            on_failure=lambda exc: self._push_keys_credit(
                "openrouter",
                error=self._ctx.friendly(
                    exc, t("Credit fetch failed", "Không lấy được credit")
                ),
            ),
            label=t(
                "Omnia: checking OpenRouter credit…",
                "Omnia: đang kiểm tra credit OpenRouter…",
            ),
        )

    def _push_keys_credit(
        self,
        provider: str,
        *,
        credit: Optional[dict[str, Any]] = None,
        error: str = "",
    ) -> None:
        """Send a Keys-subtab credit outcome to ``window.__snKeysCreditResult``."""
        if error:
            payload: dict[str, Any] = {"error": error}
        elif credit is None:
            payload = {
                "error": t(
                    "OpenRouter didn't return a balance.",
                    "OpenRouter không trả về số dư.",
                )
            }
        else:
            payload = dict(credit)
        self._ctx.eval_js(
            f"window.__snKeysCreditResult({json.dumps(provider)}, {json.dumps(payload)});"
        )

    def _push_credit(
        self, *, credit: Optional[dict[str, Any]] = None, error: str = ""
    ) -> None:
        """Send the OpenRouter credit outcome to ``window.__snCreditResult``."""
        if error:
            payload: dict[str, Any] = {"error": error}
        elif credit is None:
            payload = {
                "error": t(
                    "No credit info for this provider.",
                    "Nhà cung cấp này không có thông tin credit.",
                )
            }
        else:
            payload = dict(credit)
        self._ctx.eval_js(f"window.__snCreditResult({json.dumps(payload)});")

    def _push_account_test(
        self,
        kind: str,
        *,
        result: Optional[GenerationResult] = None,
        error: str = "",
    ) -> None:
        """Send an account-test outcome to ``window.__snAccountTestResult``."""
        if error:
            payload: dict[str, Any] = {"kind": kind, "error": error}
        elif result is None:
            payload = {
                "kind": kind,
                "error": t("Test produced no result.", "Chạy thử không ra kết quả."),
            }
        else:
            payload = self._ctx.result_payload(result)
        self._ctx.eval_js(f"window.__snAccountTestResult({json.dumps(payload)});")


def _config_error() -> str:
    """The sentence for a provider config that would not build (the hub logged why)."""
    return t(
        "Provider config error — see logs.", "Lỗi cấu hình nhà cung cấp — xem log."
    )

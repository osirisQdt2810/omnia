"""The AI settings usage + keys controller: Usage, Keys, the playground, defaults, voices.

Reads the models-in-use + recorded usage tables (synchronous, no network), fetches provider
credit/quota off-thread, runs the one-off playground generation, manages the central default
provider/model per kind + the Auto-detect voice map, persists provider keys/secrets, refreshes
the voice catalog, and the small browse-file / open-url / replay-audio actions.

Every network/LLM/TTS action runs off the Qt main thread and pushes its result back through a
page hook ONLY from the ``run_in_background`` success/failure callback. The shared
result→payload conversion (and the replayable last-audio clip) lives on the context, since
Smart Notes' Preview path uses it too. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core import anki_compat
from omnia.core.i18n import message_of, t
from omnia.core.logging import get_logger
from omnia.core.providers.views.accounts import credit_note
from omnia.gui.ai_settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.network.http import HttpClient
    from omnia.core.providers.endpoints.server_control import ServerControl
    from omnia.core.providers.views.accounts import Row
    from omnia.plugins.smart_notes.engine import GenerationResult

logger = get_logger("ai_settings")


class AccountController:
    """Usage / Keys / playground / defaults / voices ops."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "account_data": self.on_account_data,
            "account_credit": self.on_account_credit,
            "account_test": self.on_account_test,
            "account_keys": self.on_account_keys,
            "add_endpoint": self.on_add_endpoint,
            "remove_endpoint": self.on_remove_endpoint,
            "account_keys_credit": self.on_account_keys_credit,
            "list_endpoint_models": self.on_list_endpoint_models,
            "endpoint_server_settings": self.on_endpoint_server_settings,
            "endpoint_stop_gpu": self.on_endpoint_stop_gpu,
            "set_default_model": self.on_set_default_model,
            "set_auto_voice": self.on_set_auto_voice,
            "refresh_voices": self.on_refresh_voices,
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
        from omnia.core.providers import usage
        from omnia.core.providers.views.accounts import merge_usage

        models = self._models_in_use()
        rows = usage.default_recorder().snapshot()
        return {
            "models": {
                kind: merge_usage(models[kind], rows, kind)
                for kind in ("text", "image", "sound")
            },
            "defaults": self._defaults_payload(),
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
        from omnia.core.providers.views.accounts import central_models

        llm = self._ctx.repo.llm_settings()
        tts = self._ctx.repo.tts_settings()
        # ponytail: only Smart Notes is asked which models it pins; Phrase Check and later AI
        # features only show up through their recorded usage rows -- when a second feature
        # pins its own models, have each publish them through core.services instead.
        try:
            from omnia.plugins.smart_notes.account import models_in_use
            from omnia.plugins.smart_notes.integration import SmartNotesStore

            return models_in_use(SmartNotesStore().load(), llm, tts)
        except Exception:  # boundary: the window must open without Smart Notes' rules
            logger.exception("ai_settings: could not read Smart Notes' models in use")
            return central_models(llm, tts)

    def on_account_credit(self, _data: dict[str, Any]) -> None:
        """Fetch the OpenRouter credit off-thread; push it via ``window.__snCreditResult``.

        Best-effort: a non-OpenRouter provider or any error yields ``{error}`` (the page just
        hides the line). The fetch is network I/O, so it must not block the Qt main thread.
        """
        hub = self._ctx.build_hub()
        if hub is None:
            self._push_credit(error=_config_error())
            return

        provider_name = self._ctx.repo.llm_settings().provider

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
            from omnia.plugins.smart_notes.config import SmartNotesFieldRule
            from omnia.plugins.smart_notes.engine import GenerationService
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

    # --- default-model picker + key management --------------------------------------
    def on_set_default_model(self, data: dict[str, Any]) -> dict[str, Any]:
        """Set the central default provider+model for a kind.

        text/image → ``[llm]``, sound → ``[tts]``, stt → ``[stt]``. These central defaults are
        Omnia's default: what every AI feature reaches unless it has a choice of its own under
        Per feature. Persists to providers.toml and returns the refreshed defaults so the
        picker reflects the saved state.
        """
        kind = str(data.get("kind", "text"))
        provider = str(data.get("provider", "")).strip()
        model = str(data.get("model", ""))
        if not provider:
            return {"defaults": self._defaults_payload()}
        try:
            if kind == "sound":
                self._ctx.repo.set_active_tts(provider, voice=model or None)
            elif kind == "stt":
                self._ctx.repo.set_active_stt(provider, model=model or None)
            elif kind == "image":
                self._ctx.repo.set_active_llm(provider, image_model=model or None)
            else:
                self._ctx.repo.set_active_llm(provider, text_model=model or None)
        except Exception:  # boundary: a bad write must not crash the dialog
            logger.exception("ai_settings: failed to set default model")
            return {
                "error": t(
                    "Could not update the default model — see logs.",
                    "Không cập nhật được model mặc định — xem log.",
                )
            }
        return {"defaults": self._defaults_payload()}

    def _defaults_payload(self) -> dict[str, Any]:
        """The central default (provider, model) per kind for the Account default picker."""
        from omnia.core.providers.views.accounts import default_models

        return default_models(
            self._ctx.repo.llm_settings(),
            self._ctx.repo.tts_settings(),
            self._ctx.repo.stt_settings(),
        )

    def on_set_auto_voice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Set (or clear) one language's global Auto-detect voice; return the refreshed map.

        The ``[tts.auto_voices]`` map is the source of truth for Auto-detect generation: this
        only writes the ``lang → "provider:voice"`` entry (an empty value clears it) and never
        validates it against the catalog — a stale mapping surfaces at generation time.
        """
        lang = str(data.get("lang", "")).strip()
        value = str(data.get("value", ""))
        if not lang:
            return {"auto_voices": dict(self._ctx.repo.tts_settings().auto_voices)}
        try:
            self._ctx.repo.set_auto_voice(lang, value)
        except Exception:  # boundary: a bad write must not crash the dialog
            logger.exception("ai_settings: failed to set auto voice")
            return {
                "error": t(
                    "Could not update the Auto-detect voice — see logs.",
                    "Không cập nhật được giọng tự nhận diện — xem log.",
                )
            }
        return {"auto_voices": dict(self._ctx.repo.tts_settings().auto_voices)}

    def on_refresh_voices(self, _data: dict[str, Any]) -> None:
        """Refresh the voice catalog off-thread (provider-agnostic), cache it, push the options.

        Calls the generic :func:`omnia.core.providers.tts.refresh_voices` — each provider decides
        whether it can fetch a live list (only edge_tts does this pass; google_cloud needs auth);
        no concrete provider is named here. Enriches ONLY the dropdown options (the fetched voices
        merged over the curated seed); it never touches the saved ``[tts.auto_voices]`` map.
        Pushed back through ``window.__snVoicesRefreshed`` with the rebuilt ``auto_voice_options``
        AND the refreshed per-provider ``voices`` map, so the Default/row voice pickers (which read
        ``CATALOG.voices``) also reflect the fetched voices.

        The cache write happens in ``on_success`` (the Qt main thread) — the collection-backed
        cache uses ``col.set_config``, which must never be touched from the background worker.
        """

        def fetch() -> dict[str, Any]:
            from omnia.core.providers import tts
            from omnia.core.providers.views.catalog import catalog_payload

            voices = tts.refresh_voices()
            payload = catalog_payload(voices)
            return {
                "voices": voices,  # the raw fetched map, saved on the main thread
                "options": {
                    "auto_voice_options": payload["auto_voice_options"],
                    "voices": payload["voices"],
                },
            }

        def on_success(res: dict[str, Any]) -> None:
            # QueryOp's success callback runs on the Qt main thread, the only safe place to
            # write the collection-backed voice cache.
            self._ctx.voice_cache().save(res["voices"])
            self._push_voices_refreshed(options=res["options"])

        anki_compat.run_in_background(
            fetch,
            on_success=on_success,
            on_failure=lambda exc: self._push_voices_refreshed(
                error=self._ctx.friendly(
                    exc, t("Refresh voices failed", "Không làm mới được giọng")
                )
            ),
            label=t("Omnia: refreshing voices…", "Omnia: đang làm mới giọng…"),
        )

    def _push_voices_refreshed(
        self, *, options: Optional[dict[str, Any]] = None, error: str = ""
    ) -> None:
        """Send the refreshed Auto-detect options to ``window.__snVoicesRefreshed``."""
        payload: dict[str, Any] = {"error": error} if error else (options or {})
        self._ctx.eval_js(f"window.__snVoicesRefreshed({json.dumps(payload)});")

    def on_account_keys(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The Keys subtab cards: each managed provider's credential fields + state."""
        from omnia.core.providers.views.accounts import key_cards

        return {"providers": key_cards(self._ctx.repo.llm_settings())}

    def on_add_endpoint(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create one of the user's own endpoints and hand back the refreshed card list.

        The cards come back in the SAME reply rather than the page refetching them, so the new
        card is on screen as part of the click that made it. A second round trip is a window in
        which the page and the config disagree about what exists.
        """

        try:
            provider = self._ctx.repo.add_custom_provider(
                "llm", str(data.get("label", ""))
            )
        except ValueError as exc:
            # The user's own mistake — a blank or duplicate name — said back plainly.
            return {"error": message_of(exc)}
        except Exception:  # boundary: a bad write must not take the dialog down
            logger.exception("ai_settings: failed to add an endpoint")
            return {"error": _save_failed()}
        return {"ok": True, "provider": provider, **self._endpoints_payload()}

    def on_remove_endpoint(self, data: dict[str, Any]) -> dict[str, Any]:
        """Delete one of the user's endpoints, its stored secrets included."""

        provider = str(data.get("provider", ""))
        try:
            self._ctx.repo.remove_custom_provider("llm", provider)
        except ValueError as exc:
            return {"error": message_of(exc)}
        except Exception:  # boundary: as above
            logger.exception("ai_settings: failed to remove %s", provider)
            return {
                "error": t("Could not remove — see logs.", "Không gỡ được — xem log.")
            }
        return {"ok": True, **self._endpoints_payload()}

    def _endpoints_payload(self) -> dict[str, Any]:
        """Everything on screen that adding or removing an endpoint invalidates.

        Three things, in the same reply as the click that changed them, because a second round
        trip is a window in which the page and the config disagree about what exists:

        * the Keys cards, so the endpoint appears or goes;
        * the LLM provider list and the model ids per provider, baked into the catalog when the
          dialog opened — rebuilt through the same reader the bake uses, so the two cannot
          derive a different answer. A removed
          endpoint stayed in the Account default picker, and choosing a model for it wrote a
          section back — so an endpoint whose key had already been shredded reappeared in Keys
          with no URL and no key. A new one, conversely, could not be picked as a default until
          the dialog was reopened;
        * the central defaults, since removing the active endpoint resets the domain's provider
          and the panel would otherwise go on showing the one that is gone.
        """
        from omnia.core.providers.views.accounts import key_cards
        from omnia.gui.ai_settings.catalog_inputs import CatalogInputs

        return {
            "providers": key_cards(self._ctx.repo.llm_settings()),
            "defaults": self._defaults_payload(),
            **CatalogInputs.read(self._ctx).llm_catalog(),
        }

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
            return {"error": _save_failed()}
        return {"ok": True}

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

    def on_list_endpoint_models(self, data: dict[str, Any]) -> None:
        """Ask an OpenAI-compatible endpoint which models it serves (off-thread; pushed back).

        So the Text / Image model boxes offer what the server actually has instead of asking
        the user to type an id they would have to look up. Uses what is IN the card — a URL
        and key typed a moment ago, not yet saved — falling back to the saved values, so the
        list can be checked before pressing Save. Pushed via ``window.__snEndpointModels``.
        """
        provider = str(data.get("provider", ""))
        base_url, api_key, missing = self._endpoint_address(provider, data)
        if missing:
            self._push_endpoint_models(provider, error=missing)
            return

        auto = bool(data.get("auto"))

        def fetch() -> tuple[list[Any], str]:
            from omnia.core.providers.endpoints.openai_family import with_api_path
            from omnia.core.providers.errors import ProviderError
            from omnia.core.providers.llm.openai_compatible import (
                OpenAICompatibleProvider,
            )

            http = self._endpoint_http(auto)

            def listing(url: str) -> list[Any]:
                return OpenAICompatibleProvider(
                    api_key=api_key, base_url=url, http=http
                ).list_models()

            try:
                return listing(base_url), ""
            except ProviderError as exc:
                # "HTTP 404 from https://host/models" does not tell anyone that the API is one
                # level down. Try that once; on success, hand the page the corrected address
                # to put in the box, so the fix is visible and saved rather than guessed again.
                corrected = with_api_path(base_url)
                if exc.status_code != 404 or not corrected:
                    raise
                try:
                    return listing(corrected), corrected
                except ProviderError:
                    raise exc from None  # the address the user typed is the one to explain

        anki_compat.run_in_background(
            fetch,
            on_success=lambda result: self._push_endpoint_models(
                provider, models=result[0], base_url=result[1]
            ),
            on_failure=lambda exc: self._push_endpoint_models(
                provider,
                error=self._ctx.friendly(
                    exc, t("Could not list models", "Không lấy được danh sách model")
                ),
            ),
            label=t(
                "Omnia: listing the endpoint's models…",
                "Omnia: đang lấy danh sách model của endpoint…",
            ),
            # Network only: off the single collection thread every review and sync queues on.
            uses_collection=False,
        )

    def _endpoint_address(
        self, provider: str, data: dict[str, Any]
    ) -> tuple[str, str, str]:
        """``(base_url, api_key, missing)`` for an endpoint card's op.

        What is IN the card wins — a URL and key typed a moment ago, not yet saved — and the
        saved subsection fills what is blank. ``missing`` is the plain sentence to show when
        either is still empty, else ``""``.
        """
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(
            data.get("base_url") or getattr(sub, "base_url", "") or ""
        ).strip()
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "").strip()
        if not base_url:
            return (
                base_url,
                api_key,
                t("Fill in the Base URL first.", "Hãy điền Base URL trước."),
            )
        if not api_key:
            return (
                base_url,
                api_key,
                t(
                    "Fill in the API key (any text, if your server needs none).",
                    "Hãy điền API key (gõ gì cũng được nếu server của bạn không cần).",
                ),
            )
        return base_url, api_key, ""

    @staticmethod
    def _endpoint_http(auto: bool) -> HttpClient:
        """The HTTP client for an endpoint card's request (built off-thread, in the op).

        An automatic load (the card just rendered) gives up in seconds and does not retry:
        opening a tab must never wait out a dead tunnel. A click is patient, because the user
        asked and the server may be waking up.
        """
        from omnia.core.network.http import RetryPolicy, UrllibHttpClient

        if auto:
            return UrllibHttpClient(timeout=8, retry=RetryPolicy(max_attempts=1))
        return UrllibHttpClient(timeout=30, retry=RetryPolicy(max_attempts=2))

    def on_endpoint_server_settings(self, data: dict[str, Any]) -> None:
        """Read the server's idle timeout, or set it when ``minutes`` is given (off-thread).

        For a self-hosted server that frees its GPU after a model sits idle (omnia-infer). Read
        automatically when the card renders; set by its Apply button. Pushed via
        ``window.__snEndpointServer`` — the settings (with ``saved`` after a set),
        ``{unsupported}`` for a server without remote control, or ``{error}``.
        """
        provider = str(data.get("provider", ""))
        minutes: Optional[int] = None
        if "minutes" in data:
            try:
                minutes = int(str(data["minutes"]).strip())
            except ValueError:
                self._push_endpoint_server(
                    provider,
                    {
                        "error": t(
                            "Enter the minutes as a whole number.",
                            "Hãy nhập số phút là một số nguyên.",
                        )
                    },
                )
                return

        def apply(control: ServerControl) -> dict[str, Any]:
            if minutes is None:
                return control.settings().to_payload()
            return {**control.set_idle_timeout(minutes).to_payload(), "saved": True}

        self._run_server_control(
            provider,
            data,
            apply,
            failed=(
                t(
                    "Could not read the server's settings",
                    "Không đọc được cài đặt của server",
                )
                if minutes is None
                else t(
                    "Could not change the idle timeout",
                    "Không đổi được thời gian chờ",
                )
            ),
            label=t(
                "Omnia: asking the endpoint for its settings…",
                "Omnia: đang hỏi cài đặt của endpoint…",
            ),
        )

    def on_endpoint_stop_gpu(self, data: dict[str, Any]) -> None:
        """Stop the server's running models now, freeing its GPU (off-thread; pushed back)."""

        def stop(control: ServerControl) -> dict[str, Any]:
            control.stop()
            return {"stopped": True}

        self._run_server_control(
            str(data.get("provider", "")),
            data,
            stop,
            failed=t(
                "Could not stop the server's models",
                "Không dừng được các model của server",
            ),
            label=t(
                "Omnia: stopping the endpoint's models…",
                "Omnia: đang dừng các model của endpoint…",
            ),
        )

    def _run_server_control(
        self,
        provider: str,
        data: dict[str, Any],
        action: Callable[[ServerControl], dict[str, Any]],
        *,
        failed: str,
        label: str,
    ) -> None:
        """Run ``action(ServerControl)`` off the collection thread and push its payload.

        A 404 is ``{unsupported: true}`` — a server without remote control, not a failure.
        Never logs the address or key: both belong to the user's own server.
        """
        base_url, api_key, missing = self._endpoint_address(provider, data)
        if missing:
            self._push_endpoint_server(provider, {"error": missing})
            return
        auto = bool(data.get("auto"))

        def work() -> dict[str, Any]:
            from omnia.core.providers.endpoints.server_control import ServerControl

            return action(ServerControl(base_url, api_key, self._endpoint_http(auto)))

        def on_failure(exc: Exception) -> None:
            from omnia.core.providers.endpoints.server_control import (
                RemoteControlUnsupportedError,
            )

            if isinstance(exc, RemoteControlUnsupportedError):
                self._push_endpoint_server(provider, {"unsupported": True})
            else:
                self._push_endpoint_server(
                    provider, {"error": self._ctx.friendly(exc, failed)}
                )

        anki_compat.run_in_background(
            work,
            on_success=lambda payload: self._push_endpoint_server(provider, payload),
            on_failure=on_failure,
            label=label,
            # Network only: off the single collection thread every review and sync queues on.
            uses_collection=False,
        )

    def _push_endpoint_server(self, provider: str, payload: dict[str, Any]) -> None:
        """Send a remote-control result to the endpoint's Keys card."""
        self._ctx.eval_js(
            f"window.__snEndpointServer({json.dumps(provider)}, {json.dumps(payload)});"
        )

    def _push_endpoint_models(
        self,
        provider: str,
        *,
        models: Optional[list[Any]] = None,
        base_url: str = "",
        error: str = "",
    ) -> None:
        """Send ``{text: [ids], image: [ids], stt: [ids]}`` (or ``{error}``) to the Keys card.

        ``base_url`` rides along only when the listing worked at a corrected address, which
        the card then writes into its Base URL box.
        """
        if error:
            payload: dict[str, Any] = {"error": error}
        else:
            payload = {
                kind: [m.id for m in (models or []) if m.kind == kind]
                for kind in ("text", "image", "stt")
            }
            if base_url:
                payload["base_url"] = base_url
        self._ctx.eval_js(
            f"window.__snEndpointModels({json.dumps(provider)}, {json.dumps(payload)});"
        )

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
            from omnia.core.providers.llm.openai_compatible import (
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


def _save_failed() -> str:
    """The sentence for a write that failed (the caller logged why)."""
    return t("Could not save — see logs.", "Không lưu được — xem log.")

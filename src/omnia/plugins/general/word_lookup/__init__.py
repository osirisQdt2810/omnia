"""Word Lookup feature: answer "is this word already in my collection?" for the clippers.

The companion clippers float a magnifier next to their "+" — over whatever app you are reading
(desktop) or the page you are on (browser). Clicking it must show the matching card, but a
clipper is a separate process, and the decisions worth making centrally (which note types count,
which of a 35-field note type is worth showing, how hits are ranked) belong with the collection,
not duplicated in every client. Each client brings its own profile (see
:mod:`~omnia.plugins.general.word_lookup.config`); the logic is shared.

So this plugin owns the *logic* and exposes a small loopback endpoint; the clipper stays a thin
renderer. The split is deliberate:

* :mod:`.search` — pure ranking/triage/cleaning (unit-tested headless);
* :mod:`.server` — the loopback HTTP surface + main-thread marshalling;
* :mod:`.sources` — the only part that touches Anki: reading
  notes/cards out of the collection, and reaching smart_notes and phrase_check by name;
* this module — the facility, which wires them together and runs the server.

Everything the endpoint returns is display-ready, so a client never has to understand Anki's
field HTML, cloze markup, ``[sound:…]`` refs, or scheduler internals.

A client can also ask for a field to be REGENERATED (``POST /generate``). That work belongs to
smart_notes, and this plugin reaches it through the ``core/components/services`` seam rather than
importing it: smart_notes may be disabled or missing, and a lookup must answer exactly as it
always did when it is — turning one feature off may not degrade another.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.components.sections import SectionFacility
from omnia.core.components.services import provide, revoke
from omnia.core.language.i18n import Text, t
from omnia.core.plugin import PluginContext
from omnia.core.registry import register
from omnia.core.system import anki_compat
from omnia.plugins.general.word_lookup.config import WordLookupSettings
from omnia.plugins.general.word_lookup.server import (
    PORT_CAPABILITY,
    LookupPayloads,
    LookupService,
    PortControl,
)
from omnia.plugins.general.word_lookup.sources import (
    CollectionReader,
    PhraseCheckBridge,
    RegenerationGateway,
    TranslateBridge,
)

logger = get_logger("word_lookup")

#: The name its search is published under: ``(word) -> payload`` (:meth:`WordLookupFacility.
#: lookup`), on the main thread. A card may ask what a clipper asks.
LOOKUP_CAPABILITY = "word_lookup.lookup"


@register("word_lookup")
class WordLookupFacility(SectionFacility):
    """Serves word lookups from the collection to the companion desktop clipper."""

    name = "Word Lookup"
    description = Text(
        "Let the clippers look a word up in your collection.",
        "Cho các clipper tra một từ trong bộ sưu tập của bạn.",
    )
    # No card on the settings grid, and no switch. This is not a feature somebody chooses: it
    # is what the clippers talk to, and a user who finds it switched off experiences it as the
    # clippers being broken rather than as a setting they changed. The grid reads as "the
    # features you can turn on", and a row in it whose only effect is to break another program
    # dilutes every other row.
    #
    # It was the only thing in "General", so that category goes with it.
    order = 50
    config_model = WordLookupSettings

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._service: Optional[LookupService] = None
        self._reader = CollectionReader(self._settings, lambda: self._service)
        self._phrases = PhraseCheckBridge(lambda: self._service)
        self._translations = TranslateBridge()

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        settings = self._settings()
        port = int(getattr(settings, "port", 8766))
        self._service = self._build_service(port)
        if not self._service.start():
            # The server logged the one line; the learner is told where to pick another.
            anki_compat.show_tooltip(
                t(
                    "Word Lookup could not start: port {port} is in use. Pick another in "
                    "Tools → Omnia → AI → Features → Clippers → Connection service.",
                    "Không khởi động được Word Lookup: cổng {port} đang bị dùng. Hãy chọn "
                    "cổng khác trong Tools → Omnia → AI → Tính năng → Clipper → Dịch vụ kết "
                    "nối.",
                    port=port,
                ),
                period_ms=10000,
            )
        provide(
            PORT_CAPABILITY,
            PortControl(self._port, self._serving, self._serve_on),
        )
        provide(LOOKUP_CAPABILITY, self.lookup)

    def on_disable(self, ctx: PluginContext) -> None:
        revoke(PORT_CAPABILITY)
        revoke(LOOKUP_CAPABILITY)
        if self._service is not None:
            self._service.stop()
        self._service = None
        self._ctx = None

    def _build_service(self, port: int) -> LookupService:
        """The loopback service on ``port`` (not bound yet)."""
        return LookupService(
            self.lookup,
            media_dir=CollectionReader.media_dir,
            generate=self.generate,
            check=self.check_phrase,
            save=self.save_phrase,
            translate=self._translations.translate,
            features=self.features,
            port=port,
            run_on_main=anki_compat.run_on_main,
        )

    def _port(self) -> int:
        return self._service.port if self._service is not None else 0

    def _serving(self) -> bool:
        return self._service is not None and self._service.running

    def _serve_on(self, port: int) -> bool:
        """Move the service to ``port``: the new socket first, so a taken port keeps the old.

        Called from the Clippers page when its Service port is applied; the page writes the
        setting only once this says the port is free.
        """
        if self._ctx is None:
            return False
        if self._serving() and self._port() == port:
            return True
        moved = self._build_service(port)
        if not moved.start():
            return False
        if self._service is not None:
            self._service.stop()
        self._service = moved
        return True

    # No ``custom_config_dialog``. What lookup returns is a property of the CLIPPER asking,
    # not of the collection, so the picker is reached from each clipper's card on the Clippers
    # page and opens scoped to that client; the port, the one setting of the server itself,
    # is that page's Connection service.

    # -- the endpoints the service calls ---------------------------------------------------

    def lookup(self, word: str, client: str = "") -> dict[str, Any]:
        """Search the collection for ``word`` and return a display-ready payload.

        Runs on the Qt main thread (the service marshals it there) because it reads the
        collection. Never raises for an ordinary miss — a word that is simply not in the
        collection is a successful lookup with no cards.

        Args:
            word: The word/phrase the clipper captured.
            client: Which clipper asked, so it gets its own profile. ``""`` (an older build
                that sends none) resolves to the settings saved before profiles existed.

        Returns:
            ``{"word", "found", "truncated", "can_regenerate", "regenerate_reason",
            "cards": [...]}`` where each card carries its title, triaged fields, deck, tags and
            scheduling state. ``regenerate_reason`` is why ``can_regenerate`` is false, so a
            client renders one message per cause instead of guessing at the commoner one.
        """
        return self._reader.lookup(word, client)

    def check_phrase(self, text: str, mode: str, refresh: bool) -> dict[str, Any]:
        """Correct a phrase through phrase_check, found by NAME through the core seam.

        Never imported: two plugins that import each other cannot be switched off independently,
        and this one must keep serving lookups when Phrase Check is off (ADR-019).

        Raises:
            PhraseCheckUnavailableError: When Phrase Check is not running.
        """
        return self._phrases.check(text, mode, refresh)

    def features(self, client: str) -> dict[str, bool]:
        """Which of its buttons ``client`` shows (``GET /features``), from its own switches.

        Translate is served on only while the feature runs too: unlike the older buttons, a
        clipper never shows one that could only answer "switched off". Read on the HTTP worker
        thread: only the settings are read, never the collection.
        """
        served = self._settings().features_for(client).served()
        served["translate"] = served["translate"] and self._translations.available
        return served

    def save_phrase(self, text: str, mode: str, client: str = "") -> dict[str, Any]:
        """Save a checked phrase as a note, through phrase_check, where ``client`` saves them.

        Found by NAME through the core seam, like :meth:`check_phrase` (ADR-019). The deck and
        note type are the clipper's own (its Fix a phrase settings); empty ones, and a client
        that names none, leave them to Phrase Check's settings, as before.

        Runs on the HTTP WORKER thread, and must: the first thing a save does is resolve the
        correction, which on a cache miss is a synchronous call to an LLM. What is handed over
        is the marshaller, so phrase_check can put the COLLECTION work — and only that — on the
        Qt main thread. One implementation of "hop and wait" is the point; a second copy would
        be a second timeout policy to keep in step with this one.

        Raises:
            PhraseCheckUnavailableError: When Phrase Check is not running.
        """
        features = self._settings().features_for(client)
        return self._phrases.save(
            text,
            mode,
            deck=features.save_deck.strip(),
            note_type=features.save_note_type.strip(),
        )

    def generate(
        self, client: str, note_id: int, fields: Optional[list[str]]
    ) -> dict[str, Any]:
        """Regenerate a note's fields through smart_notes and report what they now hold.

        Runs on the HTTP worker thread, NOT the Qt main thread: generation calls LLM/TTS
        providers, and the main thread may not be held for that. smart_notes marshals the parts
        that touch the collection itself; only the read-back below hops over.

        Args:
            client: Which clipper asked (logged; the profiles do not change what is generated).
            note_id: The note to regenerate.
            fields: The field names to regenerate, or ``None`` for every field.

        Returns:
            ``{"note_id", "results": [{"field", "status", "message", "text", "audio",
            "images"}]}`` — one entry per field smart_notes reported on, carrying the STORED
            value so the clipper renders what the note actually holds now.

        Raises:
            RegenerationUnavailableError: smart_notes publishes no regeneration service.
            RegenerationDisabledError: the user switched clipper regeneration off.
        """
        logger.info(
            "word_lookup: %s asked to regenerate note %s (%s)",
            client or "an unnamed client",
            note_id,
            "all fields" if fields is None else ", ".join(fields),
        )
        outcomes = RegenerationGateway.resolve().regenerate(note_id, fields)
        stored = self._reader.stored_fields(note_id)
        return {
            "note_id": int(note_id),
            "results": [
                LookupPayloads.outcome(outcome, stored) for outcome in outcomes
            ],
        }

    def _settings(self) -> WordLookupSettings:
        """The plugin's settings, read from the config repository on every request.

        "Read-through" rather than "re-read from disk": the repository answers from a merged
        cache that its own ``_reload`` refreshes, and a write through ``update_section`` goes
        through that. What matters here is that the value is not frozen at enable time.

        Not ``ctx.settings``, which is the snapshot ``PluginManager`` took at enable time and
        only ``manager.reload()`` refreshes — so a lookup profile saved from a clipper's
        “Lookup…” dialog was not served until Anki restarted, while the smart_notes settings the
        very same panel depends on applied at once (its store re-reads per request). One feature
        whose two settings behave differently is the defect; both are read-through now.

        The one setting this cannot make live is ``port``: it is bound to a socket at enable
        time, so its description says a change needs a restart rather than pretending otherwise.

        Falls back to the enable-time snapshot (then to the defaults) when the read fails — a
        config that cannot be parsed must degrade to a stale lookup, never to no lookup.
        """
        ctx = self._ctx
        fresh = self._read_settings(ctx)
        if fresh is not None:
            return fresh
        snapshot = getattr(ctx, "settings", None) if ctx is not None else None
        return (
            snapshot
            if isinstance(snapshot, WordLookupSettings)
            else WordLookupSettings()
        )

    def _read_settings(
        self, ctx: Optional[PluginContext]
    ) -> Optional[WordLookupSettings]:
        """Read this plugin's settings through the config repository (``None`` on any failure)."""
        config = getattr(ctx, "config", None) if ctx is not None else None
        if config is None:
            return None
        try:
            settings = config.feature_settings(self.id)
        except Exception:
            # Boundary: a config the models cannot parse (hand-edited, or written by a newer
            # Omnia) must not take the lookup service down with it.
            logger.exception(
                "word_lookup: could not re-read settings; using the snapshot"
            )
            return None
        return settings if isinstance(settings, WordLookupSettings) else None

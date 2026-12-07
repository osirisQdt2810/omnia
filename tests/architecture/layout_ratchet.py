"""Shrink-only allowlists for the layout rules while the package restructure lands.

Each rule of the package layout (CONVENTIONS, "Package structure") is checked by its own test
module. While the restructure moves the tree one group at a time, the offenders a rule still
finds are listed here under the rule's id. A listed offender may stay until its move lands; an
offender not listed fails, and so does a listed one that is gone, so each list only shrinks.
The restructure ends with every list empty and this module deleted.
"""

from __future__ import annotations

from collections.abc import Iterable

#: ``{rule id: offenders still allowed}``.
RATCHET: dict[str, frozenset[str]] = {
    "R1": frozenset(
        {
            "extra:agent",
            "extra:anki_compat",
            "extra:assistant",
            "extra:audio",
            "extra:concurrency",
            "extra:config",
            "extra:guides",
            "extra:i18n",
            "extra:lang",
            "extra:logging",
            "extra:network",
            "extra:pronunciation",
            "extra:providers",
            "extra:runtime",
            "extra:sections",
            "extra:services",
            "extra:speech_input",
            "missing:components",
            "missing:intelligence",
            "missing:language",
            "missing:system",
        }
    ),
    "R2": frozenset(
        {
            "omnia.core.components:missing",
            "omnia.core.intelligence.speech:missing",
            "omnia.core.intelligence:missing",
            "omnia.core.language:missing",
            "omnia.core.system:missing",
            "omnia.gui.editing:missing",
            "omnia.gui.general:missing",
            "omnia.gui.grading.settings:missing",
            "omnia.gui.grading:missing",
            "omnia.gui.intelligence:missing",
            "omnia.gui.progress:missing",
            "omnia.gui.reviewing:missing",
            "omnia.gui.samples:missing",
            "omnia.gui.shell:missing",
            "omnia.gui:modules",
        }
    ),
    "R4": frozenset(
        {
            "omnia.core",
            "omnia.core.assistant",
            "omnia.core.providers",
            "omnia.gui",
            "omnia.plugins",
        }
    ),
    "R4-roots": frozenset(
        {
            "omnia.gui=20",
            "omnia.plugins=8",
        }
    ),
    "R5": frozenset(
        {
            "omnia.plugins.reviewing.word_mastery.domain.overlay.quiz",
            "omnia.plugins.samples.sample_library.features.thread_view.domain",
            "omnia.plugins.samples.sample_library.features.thread_view.integration",
            "omnia.plugins.smart_notes.engine.tools.builtin.cloze",
            "omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio",
            "omnia.plugins.smart_notes.engine.tools.user.trial",
        }
    ),
    "R7": frozenset(
        {
            "omnia.core.agent.trace",
            "omnia.core.assistant.knowledge.code",
            "omnia.core.config.storage.secrets",
            "omnia.core.logging",
            "omnia.core.network.http",
            "omnia.gui.ai_settings.html",
            "omnia.gui.assistant.html",
            "omnia.gui.cultivation.html",
            "omnia.gui.settings.html",
            "omnia.gui.smart_notes.html",
            "omnia.gui.sync.html",
            "omnia.gui.sync.offer.html",
            "omnia.plugins.smart_notes.engine.execution.batching.chunk",
            "omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.codecs",
        }
    ),
    "R8": frozenset(
        {
            "omnia.core.assistant.collection.index.collection_index",
            "omnia.core.assistant.guard.scope_guard",
            "omnia.core.assistant.service.assistant_service",
            "omnia.core.assistant.tools.assistant_tool",
            "omnia.core.config.repository.config_repository",
            "omnia.core.providers.hub.hub",
            "omnia.core.providers.infer.admin.infer_admin",
            "omnia.core.providers.llm.openai_compatible.provider",
            "omnia.core.providers.tts.remote.edge_tts",
            "omnia.core.reviewer.bottom_bar.bottom_bar",
            "omnia.core.reviewer.placement.placements",
            "omnia.core.reviewer.voice_input.voice_input",
            "omnia.core.runtime.native_runtime",
            "omnia.core.runtime.omnia_infer.service.runtime",
            "omnia.core.sections.section",
            "omnia.gui.settings.category_settings",
            "omnia.gui.settings.form.config_panel.panel",
            "omnia.gui.settings.page.overview.overview",
            "omnia.gui.smart_notes.dialogs.controllers.config.controller",
            "omnia.gui.smart_notes.dialogs.controllers.user_tools.controller",
            "omnia.plugins.progress.cultivation.services.cultivation_service",
            "omnia.plugins.reviewing.voice_answer.domain.answer",
            "omnia.plugins.samples.sample_library.domain.catalog.catalog",
            "omnia.plugins.samples.sample_library.domain.catalog.sample",
            "omnia.plugins.samples.sample_library.services.library",
            "omnia.plugins.smart_notes.authoring.prompts.auto_smart",
            "omnia.plugins.smart_notes.engine.tools.builtin.cloze.tool",
            "omnia.plugins.smart_notes.engine.tools.builtin.cloze_audio.tool",
            "omnia.plugins.smart_notes.integration.external.installer.installer",
            "omnia.plugins.smart_notes.integration.external.integrations",
            "omnia.plugins.smart_notes.integration.generation.batch.live_note",
            "omnia.plugins.smart_notes.integration.notes",
        }
    ),
    "R9": frozenset(
        {
            "omnia.core.assistant.service:last:turn",
            "omnia.core.providers.llm:first:gemini",
            "omnia.core.reviewer.bottom_bar:first:bar",
            "omnia.core.reviewer.voice_input:first:spoken",
            "omnia.gui.settings.controllers:last:ops",
            "omnia.gui.settings.controls:last:choice",
        }
    ),
    "R10": frozenset(
        {
            "omnia.core.runtime.native_runtime.install_marker",
        }
    ),
    "R11": frozenset(
        {
            "omnia.plugins.grading.overdue_guard:logic",
            "omnia.plugins.grading.overdue_guard:preview",
            "omnia.plugins.grading.settings.display_interval:logic",
            "omnia.plugins.grading.settings.grading_status:logic",
            "omnia.plugins.grading.typed_accuracy:logic",
            "omnia.plugins.grading.typed_accuracy:store",
            "omnia.plugins.reviewing.audio_speed:logic",
            "omnia.plugins.reviewing.auto_flip:countdown",
            "omnia.plugins.reviewing.auto_flip:logic",
            "omnia.plugins.reviewing.auto_flip:media_watch",
            "omnia.plugins.reviewing.auto_flip:runtime",
            "omnia.plugins.smart_notes:account",
            "omnia.plugins.smart_notes:gen_status",
            "omnia.plugins.smart_notes:provenance",
        }
    ),
    "R12": frozenset(
        {
            "omnia.plugins.editing.note_maintenance.domain",
            "omnia.plugins.editing.note_maintenance.integration",
            "omnia.plugins.general.word_lookup.domain",
            "omnia.plugins.general.word_lookup.integration",
            "omnia.plugins.grading.overdue_guard.logic",
            "omnia.plugins.grading.settings.display_interval.logic",
            "omnia.plugins.grading.settings.grading_status.logic",
            "omnia.plugins.grading.typed_accuracy.logic",
            "omnia.plugins.intelligence.phrase_check.domain",
            "omnia.plugins.intelligence.phrase_check.integration",
            "omnia.plugins.progress.cultivation.domain",
            "omnia.plugins.progress.cultivation.integration",
            "omnia.plugins.reviewing.audio_speed.logic",
            "omnia.plugins.reviewing.auto_flip.integration",
            "omnia.plugins.reviewing.auto_flip.logic",
            "omnia.plugins.reviewing.voice_answer.domain",
            "omnia.plugins.reviewing.voice_answer.integration",
            "omnia.plugins.reviewing.voice_answer.ui",
            "omnia.plugins.reviewing.word_mastery.domain",
            "omnia.plugins.reviewing.word_mastery.integration",
            "omnia.plugins.samples.sample_library.domain",
            "omnia.plugins.samples.sample_library.features.thread_view.domain",
            "omnia.plugins.samples.sample_library.features.thread_view.integration",
            "omnia.plugins.smart_notes.integration",
        }
    ),
    "R15": frozenset(
        {
            "omnia.gui.ai_settings",
            "omnia.gui.ai_settings.controllers",
            "omnia.gui.ai_settings.controllers.speech",
            "omnia.gui.assistant",
            "omnia.gui.audio_speed",
            "omnia.gui.auto_flip",
            "omnia.gui.cultivation",
            "omnia.gui.display_interval",
            "omnia.gui.embedded",
            "omnia.gui.grading_status",
            "omnia.gui.guides",
            "omnia.gui.note_maintenance",
            "omnia.gui.overdue_guard",
            "omnia.gui.sample_library",
            "omnia.gui.settings",
            "omnia.gui.settings.category_settings",
            "omnia.gui.settings.controllers",
            "omnia.gui.settings.controls",
            "omnia.gui.settings.form",
            "omnia.gui.settings.form.config_panel",
            "omnia.gui.settings.page",
            "omnia.gui.settings.page.overview",
            "omnia.gui.smart_notes",
            "omnia.gui.smart_notes.dialogs",
            "omnia.gui.smart_notes.dialogs.controllers",
            "omnia.gui.smart_notes.dialogs.controllers.config",
            "omnia.gui.smart_notes.dialogs.controllers.user_tools",
            "omnia.gui.sync",
            "omnia.gui.sync.offer",
            "omnia.gui.sync.pull",
            "omnia.gui.sync.sharing",
            "omnia.gui.sync.tailscale",
            "omnia.gui.thread_view",
            "omnia.gui.typed_accuracy",
            "omnia.gui.voice_answer",
            "omnia.gui.word_lookup",
            "omnia.gui.word_mastery",
            "omnia.gui.word_mastery.help",
        }
    ),
    "R16-name": frozenset(
        {
            "gui/assistant/web/assistant.css",
            "gui/assistant/web/assistant.html",
            "gui/cultivation/web/cultivation.css",
            "gui/cultivation/web/cultivation.html",
            "gui/cultivation/web/cultivation.js",
            "gui/guides/web/guide_tabs.css",
            "gui/guides/web/guide_tabs.js",
            "gui/settings/web/settings.css",
            "gui/settings/web/settings.html",
            "gui/sync/offer/web/offer.css",
            "gui/sync/offer/web/offer.html",
            "gui/sync/offer/web/offer.js",
            "gui/sync/web/sync.css",
            "gui/sync/web/sync.html",
            "gui/sync/web/sync.js",
            "gui/typed_accuracy/web/typed_accuracy.css",
            "gui/typed_accuracy/web/typed_accuracy.html",
        }
    ),
}


def check(rule: str, offenders: Iterable[str]) -> None:
    """Fail on an offender ``rule`` does not allow yet, and on an allowance no longer needed."""
    found = set(offenders)
    allowed = RATCHET.get(rule, frozenset())
    new = sorted(found - allowed)
    stale = sorted(allowed - found)
    assert new == [], f"{rule}: fix these (the ratchet only shrinks): {new}"
    assert stale == [], f"{rule}: drop these from layout_ratchet.RATCHET: {stale}"

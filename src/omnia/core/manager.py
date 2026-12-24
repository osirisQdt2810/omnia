"""The plugin lifecycle manager (ADR-002).

Built once at add-on startup. It installs the shared reviewer seams, instantiates every
registered :class:`~omnia.core.plugin.Component` — features, section settings and section
facilities (ADR-063) — and drives ``on_enable``/``on_disable``: a component starts when its
:meth:`~omnia.core.plugin.Component.starts_on` says so (a feature: its ``enabled`` switch; the
other kinds: always). The settings GUI calls :meth:`set_enabled` to toggle a feature at runtime.

A failure in one plugin's enable/disable is isolated (logged, not re-raised) so a single
bad feature can't take down Anki or the other features — this is the plugin-isolation
boundary referenced in CONVENTIONS Part 1 (Error Handling).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Optional

from omnia.core.components.config import ConfigRepository
from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    OverrideCompletion,
    ScopeSwitchAdoption,
)
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers import ProviderHub
from omnia.core.intelligence.providers.presets import AIConsumer
from omnia.core.plugin import AddonPaths, Component, FeaturePlugin, PluginContext
from omnia.core.registry import get_registered
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import EasePipeline, GraderSlot
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector

logger = get_logger()


class PluginManager:
    """Owns the component instances, their contexts, and the active set."""

    def __init__(
        self,
        config: ConfigRepository,
        paths: AddonPaths,
        *,
        providers: Optional[ProviderHub] = None,
        ease: Optional[EasePipeline] = None,
        web: Optional[WebInjector] = None,
        bar: Optional[BottomBar] = None,
        voice: Optional[VoiceInput] = None,
        answers: Optional[AnswerEvents] = None,
    ) -> None:
        self._config = config
        self._paths = paths
        # Pass the repo (not snapshots) so the hub reads provider settings FRESH: a live config
        # change (e.g. an Auto-detect voice edit) reaches generation without an Anki restart.
        self._providers = providers or ProviderHub(config=config)
        self._ease = ease or EasePipeline()
        self._web = web or WebInjector()
        self._bar = bar or BottomBar(self._web)
        self._voice = voice or VoiceInput(self._web)
        self._answers = answers or AnswerEvents(self._web)
        # What the learner reads over the card, one for every component.
        self._reading = ReadingPause()
        self._components: dict[str, Component] = {}
        self._contexts: dict[str, PluginContext] = {}
        self._active: set[str] = set()

    # --- startup --------------------------------------------------------------------
    def setup(self) -> None:
        """Install the seams, instantiate every component, and start those that start on."""
        self._ease.install()
        self._web.install()
        self._bar.install()
        self._voice.install()
        self._answers.install()
        self._adopt_renamed_sections()
        self._release_machine_keys()
        self._adopt_scope_switches()
        self._complete_note_type_overrides()
        for plugin_id, cls in get_registered().items():
            self._components[plugin_id] = cls()
        for plugin_id, component in self._components.items():
            if component.starts_on(self._config):
                self._activate(plugin_id)

    def _adopt_renamed_sections(self) -> None:
        """Move a renamed component's stored config to its new id (``former_ids``, ADR-094).

        Before any component is built, so each reads its settings where they are now. A failure
        is logged and the component starts on what it finds: the old section is left as it
        was, for the next start to try again.
        """
        for plugin_id, cls in get_registered().items():
            former = tuple(getattr(cls, "former_ids", ()))
            if not former:
                continue
            try:
                self._config.adopt_section(plugin_id, former)
            except Exception:  # plugin-isolation boundary — see module docstring
                logger.exception(
                    "Could not move %s's settings from %s", plugin_id, ", ".join(former)
                )

    def _release_machine_keys(self) -> None:
        """Move a setting that stopped being per machine out of ``machine.toml``, once.

        Before the note types' settings are completed, so a note type stored before the move
        takes the value this computer had. A failure is logged and the component starts on
        what it finds: the machine's copy is left, for the next start to try again.
        """
        for plugin_id in get_registered():
            try:
                self._config.release_machine_keys(plugin_id)
            except Exception:  # plugin-isolation boundary — see module docstring
                logger.exception(
                    "Could not move %s's settings out of machine.toml", plugin_id
                )

    def _adopt_scope_switches(self) -> None:
        """Move a retired per-scope bool setting into the scopes' switches, once.

        For each component naming one (``former_scope_switch``). Before the scopes are
        completed, so the retired key is gone before completion would freeze it. A feature-wide
        ``false`` becomes the section's ``run_unlisted = false`` (a stored one wins) and leaves
        the section. A failure is logged and that component starts on what it finds, for the
        next start to try again.
        """
        for plugin_id, cls in get_registered().items():
            key = str(getattr(cls, "former_scope_switch", "") or "")
            if not key:
                continue
            try:
                section = self._config.raw_section(plugin_id)
                adoption = ScopeSwitchAdoption(key)
                unlisted = adoption.feature_wide(section)
                if unlisted is not None:
                    if unlisted:
                        self._config.update_section(plugin_id, unlisted)
                    self._config.drop_section_keys(plugin_id, (key,))
                    logger.info("%s: feature-wide %s moved", plugin_id, key)
                adopted = adoption.adopt(section)
                if adopted is not None:
                    self._config.update_section(plugin_id, {OVERRIDES_KEY: adopted})
                    logger.info("%s: %s moved into the scope switches", plugin_id, key)
            except Exception:  # plugin-isolation boundary — see module docstring
                logger.exception("Could not move %s's %s into switches", plugin_id, key)

    def _complete_note_type_overrides(self) -> None:
        """Fill every stored note type or card scope with the settings it lacks (ADR-098).

        Before any component is built, so each reads full copies. Idempotent: only a scope
        missing a flagged key is written, at the value it read before, so a later start writes
        nothing. A failure is logged and that component starts on what it finds.
        """
        for plugin_id, cls in get_registered().items():
            model = getattr(cls, "config_model", None)
            if model is None:
                continue
            try:
                section = self._config.raw_section(plugin_id)
                completed = OverrideCompletion(model, plugin_id).complete(section)
                if completed is not None:
                    self._config.update_section(plugin_id, {OVERRIDES_KEY: completed})
                    logger.info("%s: note type settings completed", plugin_id)
            except Exception:  # plugin-isolation boundary — see module docstring
                logger.exception(
                    "Could not complete %s's note type settings", plugin_id
                )

    # --- context ---------------------------------------------------------------------
    def _context(self, plugin_id: str) -> PluginContext:
        ctx = self._contexts.get(plugin_id)
        if ctx is None:
            ctx = PluginContext(
                plugin_id=plugin_id,
                settings=self._config.feature_settings(plugin_id),
                log=get_logger(plugin_id),
                ease=self._ease,
                web=self._web,
                bar=self._bar,
                voice=self._voice,
                answers=self._answers,
                reading=self._reading,
                # The plugin's own view of the one hub: its unpinned calls follow its AI preset
                # (ADR-034), and every view shares the hub's built providers.
                providers=self._providers.for_plugin(plugin_id),
                paths=self._paths,
                config=self._config,
                reload_self=lambda pid=plugin_id: self.reload(pid),
            )
            self._contexts[plugin_id] = ctx
        return ctx

    # --- activation (isolated) ------------------------------------------------------
    def _activate(self, plugin_id: str) -> bool:
        plugin = self._components[plugin_id]
        try:
            plugin.on_enable(self._context(plugin_id))
        except Exception:  # plugin-isolation boundary — see module docstring
            logger.exception("Failed to enable plugin %s", plugin_id)
            return False
        self._active.add(plugin_id)
        logger.info("Enabled plugin %s", plugin_id)
        return True

    def _deactivate(self, plugin_id: str) -> bool:
        plugin = self._components[plugin_id]
        ok = True
        try:
            plugin.on_disable(self._context(plugin_id))
        except Exception:  # plugin-isolation boundary — see module docstring
            logger.exception("Failed to disable plugin %s", plugin_id)
            ok = False
        # Always drop from the active set: a plugin that failed teardown is in an unknown
        # state, and leaving it "active" only causes cascading errors on retry/teardown.
        self._active.discard(plugin_id)
        # Evict the cached context so a later re-enable rebuilds it from a FRESH settings
        # snapshot — otherwise a config edit made while the plugin was disabled would be
        # ignored on re-enable (the stale snapshot from the previous activation would be used).
        self._contexts.pop(plugin_id, None)
        if ok:
            logger.info("Disabled plugin %s", plugin_id)
        return ok

    # --- public API (used by the settings GUI) --------------------------------------
    def set_enabled(self, plugin_id: str, enabled: bool) -> bool:
        """Toggle a plugin at runtime; persist the choice. Returns the resulting active state.

        Persists the ``enabled`` flag regardless, so the user's intent survives a restart
        even if activation failed this session.
        """
        if plugin_id not in self._components:
            raise KeyError(f"Unknown plugin: {plugin_id!r}")
        if not self._components[plugin_id].switchable:
            # Nothing in the UI can reach this, but the API must not pretend to have done
            # something: a component that is not a feature has no enable flag to set, and
            # writing one would leave a value in config that is read by nothing.
            return plugin_id in self._active
        self._config.set_enabled(plugin_id, enabled)  # persists + reloads config
        if enabled and plugin_id not in self._active:
            return self._activate(plugin_id)
        if not enabled and plugin_id in self._active:
            self._deactivate(plugin_id)
            return False
        return plugin_id in self._active

    def reload(self, plugin_id: str) -> None:
        """Re-apply a plugin's config by disabling then re-enabling it (if active).

        ``_deactivate`` drops the cached context, so the re-enable rebuilds the plugin with a
        fresh settings snapshot.
        """
        if plugin_id in self._active:
            self._deactivate(plugin_id)
            self._activate(plugin_id)

    def plugins(self) -> list[FeaturePlugin]:
        """Return the features (the cards) sorted for display (by ``order`` then ``name``)."""
        features = [
            c for c in self._components.values() if isinstance(c, FeaturePlugin)
        ]
        return sorted(features, key=lambda p: (p.order, p.name))

    def components(self) -> list[Component]:
        """Return every hosted component, of every kind, in registration order."""
        return list(self._components.values())

    def component(self, component_id: str) -> Optional[Component]:
        """Return the hosted component with ``component_id``, of any kind, or None."""
        return self._components.get(component_id)

    def is_active(self, plugin_id: str) -> bool:
        """Return whether ``plugin_id`` is currently active this session."""
        return plugin_id in self._active

    @property
    def config(self) -> ConfigRepository:
        """The config repository (used by the settings GUI)."""
        return self._config

    def provider_view(self, consumer_id: str) -> ProviderHub:
        """The one provider hub as ``consumer_id`` sees it (ADR-048).

        ``consumer_id`` is a registered plugin or one of Omnia's own AI consumers
        (``OMNIA_AI_CONSUMERS``): an unpinned call follows that id's own model choice, and
        the view shares the hub's built providers, settings and usage recorder — the same view
        a plugin's context holds, so nothing is built twice.

        Raises:
            KeyError: ``consumer_id`` is neither; a view scoped to an unknown id would quietly
                follow Omnia's default and hide the typo.
        """
        if consumer_id not in get_registered() and AIConsumer.find(consumer_id) is None:
            raise KeyError(f"Unknown AI consumer: {consumer_id!r}")
        return self._providers.for_plugin(consumer_id)

    def grader_order(self) -> tuple[GraderSlot, ...]:
        """The graders registered right now, in the order the grade is decided (read-only)."""
        return self._ease.grader_order()

    def teardown(self) -> None:
        """Disable all active plugins and uninstall the seams (on profile close)."""
        for plugin_id in list(self._active):
            self._deactivate(plugin_id)
        self._ease.uninstall()
        self._web.uninstall()
        self._bar.uninstall()
        self._voice.uninstall()
        self._answers.uninstall()


def group_plugins(
    plugins: Iterable[FeaturePlugin],
    *,
    order: Sequence[str] = (),
) -> list[tuple[str, list[FeaturePlugin]]]:
    """Group plugins by :attr:`FeaturePlugin.group` for the settings UI.

    Sections follow ``order``, with any group it does not name appended in first-seen order,
    so a plugin declaring a brand-new group still renders. Plugins within a section are
    sorted by ``order`` then ``name``. Pure — no Anki/Qt — so it unit-tests headless.

    The caller supplies the section order rather than this module owning a list of it: which
    sections exist and how they read is the settings page's business, and ``core`` must not
    import ``gui`` to find out. See :func:`omnia.gui.shell.settings.categories.category_order`.

    Args:
        plugins: The feature-plugin instances to group.
        order: Preferred section order; unnamed groups sort after, in first-seen order.

    Returns:
        ``[(group_name, [plugins])]`` in display order.
    """
    by_group: dict[str, list[FeaturePlugin]] = {}
    for plugin in plugins:
        by_group.setdefault(plugin.group, []).append(plugin)

    def _group_rank(name: str) -> tuple[int, int]:
        # Named groups sort by their index in `order`; the rest sort after, by first-seen
        # position (stable) so the list is deterministic.
        if name in order:
            return (0, order.index(name))
        return (1, list(by_group).index(name))

    ordered: list[tuple[str, list[FeaturePlugin]]] = []
    for name in sorted(by_group, key=_group_rank):
        members = sorted(by_group[name], key=lambda p: (p.order, p.name))
        ordered.append((name, members))
    return ordered


def grouped_plugins(
    manager: PluginManager, *, order: Sequence[str] = ()
) -> list[tuple[str, list[FeaturePlugin]]]:
    """Return the manager's plugins grouped for display (see :func:`group_plugins`)."""
    return group_plugins(manager.plugins(), order=order)

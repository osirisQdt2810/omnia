"""The plugin lifecycle manager (ADR-002).

Built once at add-on startup. It installs the shared reviewer seams, instantiates every
registered :class:`FeaturePlugin`, and drives ``on_enable``/``on_disable`` based on the
config's ``enabled`` map. The settings GUI calls :meth:`set_enabled` to toggle a feature at
runtime.

A failure in one plugin's enable/disable is isolated (logged, not re-raised) so a single
bad feature can't take down Anki or the other features — this is the plugin-isolation
boundary referenced in CONVENTIONS Part 1 (Error Handling).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Optional

from omnia.core.config import ConfigRepository
from omnia.core.logging import get_logger
from omnia.core.plugin import AddonPaths, FeaturePlugin, PluginContext
from omnia.core.providers import ProviderHub
from omnia.core.providers.presets import AIConsumer
from omnia.core.registry import get_registered
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import EasePipeline, GraderSlot
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector

logger = get_logger()


class PluginManager:
    """Owns plugin instances, their contexts, and the active set."""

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
        self._plugins: dict[str, FeaturePlugin] = {}
        self._contexts: dict[str, PluginContext] = {}
        self._active: set[str] = set()

    # --- startup --------------------------------------------------------------------
    def setup(self) -> None:
        """Install the seams, instantiate plugins, and enable those marked enabled."""
        self._ease.install()
        self._web.install()
        self._bar.install()
        self._voice.install()
        for plugin_id, cls in get_registered().items():
            self._plugins[plugin_id] = cls()
        for plugin_id, plugin in self._plugins.items():
            # An always-on plugin ignores the enable map entirely — there is no card to set it
            # from, so a stale ``enabled = false`` left by an older build must not switch off
            # something the clippers now depend on.
            if plugin.always_on or self._config.is_enabled(plugin_id):
                self._activate(plugin_id)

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
        plugin = self._plugins[plugin_id]
        try:
            plugin.on_enable(self._context(plugin_id))
        except Exception:  # plugin-isolation boundary — see module docstring
            logger.exception("Failed to enable plugin %s", plugin_id)
            return False
        self._active.add(plugin_id)
        logger.info("Enabled plugin %s", plugin_id)
        return True

    def _deactivate(self, plugin_id: str) -> bool:
        plugin = self._plugins[plugin_id]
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
        if plugin_id not in self._plugins:
            raise KeyError(f"Unknown plugin: {plugin_id!r}")
        if self._plugins[plugin_id].always_on:
            # Nothing in the UI can reach this, but the API must not pretend to have done
            # something: an always-on plugin has no enable flag to set, and writing one would
            # leave a value in config that is read by nothing.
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
        """Return plugin instances sorted for display (by ``order`` then ``name``)."""
        return sorted(self._plugins.values(), key=lambda p: (p.order, p.name))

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
    import ``gui`` to find out. See :func:`omnia.gui.settings.categories.category_order`.

    :attr:`FeaturePlugin.always_on` plugins are left out: they are not choices, so a card for one
    would be a switch whose only effect is to break something that depends on it. Filtered HERE
    rather than in the page, so every surface that groups plugins agrees — and :meth:`plugins`
    still returns them, because looking one up by id must keep working.

    Args:
        plugins: The feature-plugin instances to group.
        order: Preferred section order; unnamed groups sort after, in first-seen order.

    Returns:
        ``[(group_name, [plugins])]`` in display order.
    """
    by_group: dict[str, list[FeaturePlugin]] = {}
    for plugin in plugins:
        if getattr(plugin, "always_on", False):
            continue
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

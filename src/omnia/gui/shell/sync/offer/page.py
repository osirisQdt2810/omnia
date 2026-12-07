"""The picker: what the other machine has, and what to take.

Shown in the Sync pane in place of the pairing page (:class:`~omnia.gui.shell.sync.page.SyncPage`)
once the other computer answers, with the way back to it. A page of its own rather than more
rows under the pairing panel, because they are separate jobs: pairing is done once per pair of
machines and then never looked at again; picking is the thing somebody comes back to, and
sharing one page would mean the ID and the access code scrolling away exactly when the other
machine's owner is trying to read them out.

Thin glue. The tree's behaviour is in the page, the selection rules are in
:mod:`omnia.core.sync.pull.tree`, and the markup is in :mod:`omnia.gui.shell.sync.offer.document`.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Mapping
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t
from omnia.core.sync.protocol.package import PackageError, PackageRequest
from omnia.core.sync.pull.progress import DONE, FAILED
from omnia.core.sync.pull.selection import OfferSelection
from omnia.gui.shell.kit.embedded import FrameHost, PageOp
from omnia.gui.shell.sync.offer.document import build_offer_html

logger = get_logger("sync")


class OfferPage:
    """Shows one machine's decks, note types and settings, and takes a selection.

    Args:
        inventory: What the other machine has.
        client: The connection to it, which the copying goes through.
        repo: The config repository (the duplicate policy is remembered there).
        host: Where the page is drawn: a pull's progress is pushed into it.
    """

    def __init__(self, inventory: Any, client: Any, repo: Any, host: FrameHost) -> None:
        self._inventory = inventory
        self._client = client
        self._repo = repo
        self._host = host
        self._timer: Any = None
        self._job: Any = None
        # The selection lives HERE, not in the page. What a click means is a rule with corners
        # in it — unpicking a parent whose child was picked separately, a note type that lights
        # up because a deck needs it — and the page owning a second copy is how it got painted
        # wrong: the script read its own set while still mutating it, and every expandable
        # sibling of a picked deck came out half-selected.
        self._selection = OfferSelection(inventory)

    def html(self) -> str:
        """The picker's document, in Omnia's current language."""
        from aqt.theme import theme_manager

        return build_offer_html(self._inventory, dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """The picker's ops (its way back is the pairing page's, ``back``)."""
        return {
            "pick_deck": self._on_pick_deck,
            "toggle_note_type": self._on_toggle_note_type,
            "pick_feature": self._on_pick_feature,
            "check": self._on_check,
            "set_policy": self._on_set_policy,
            "pull": self._on_pull,
        }

    def close(self) -> None:
        """The picker leaves the screen: stop watching the pull (which carries on)."""
        self._stop_watching()

    def _on_pick_deck(self, data: dict[str, Any]) -> dict[str, Any]:
        """Toggle one deck. Answers for the note types too — they follow the decks."""
        return self._answer(self._selection.pick_deck(str(data.get("name", ""))))

    def _on_toggle_note_type(self, data: dict[str, Any]) -> dict[str, Any]:
        """Click one note type: drop it, take it back, or choose it outright."""
        return self._answer(self._selection.toggle_note_type(str(data.get("name", ""))))

    def _on_pick_feature(self, data: dict[str, Any]) -> dict[str, Any]:
        """Toggle one feature's settings."""
        return self._answer(self._selection.pick_feature(str(data.get("name", ""))))

    def _answer(self, changed: dict[str, Any]) -> dict[str, Any]:
        """One shape for every op: what changed, and the tally, so the page never derives either."""
        answer: dict[str, Any] = {"decks": {}, "note_types": {}, "features": {}}
        answer.update(changed)
        answer["tally"] = self._selection.tally()
        return answer

    def _on_check(self, _data: dict[str, Any]) -> dict[str, Any]:
        """What this copy would land on, before anything moves.

        Asked and answered on THIS machine: the target is the only one that knows what it already
        has, and a warning computed anywhere else would be a guess.
        """
        from omnia.core.sync.pull.clash import describe, find_clashes, normalise

        policy = self._policy()
        try:
            request = self._build_request()
        except PackageError as exc:
            return {"refused": message_of(exc)}
        clashes = find_clashes(
            decks=request.decks,
            note_types=request.note_types,
            here=self._local_inventory(),
            there=self._inventory,
        )
        return {
            "clashes": bool(clashes),
            "serious": bool(clashes.serious),
            "lines": describe(clashes, normalise(policy)),
            "policy": normalise(policy),
            "decks": len(request.decks),
            "note_types": len(request.note_types),
        }

    def _on_set_policy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Remember what to do with a note that exists on both machines."""
        from omnia.core.sync.pull.clash import normalise

        policy = normalise(data.get("policy"))
        try:
            self._repo.update_section("sync", {"on_duplicate": policy})
        except Exception:
            logger.exception("sync: could not remember the duplicate choice")
        return {"policy": policy}

    def _policy(self) -> str:
        from omnia.core.sync.pull.clash import normalise

        try:
            return normalise(self._repo.raw_section("sync").get("on_duplicate"))
        except Exception:
            return normalise(None)

    def _local_inventory(self) -> Any:
        """What THIS machine already has, for the clash check."""
        from omnia.gui.shell.sync.sharing.collect import read_inventory

        return read_inventory(self._repo)

    def _build_request(self) -> PackageRequest:
        return PackageRequest(
            decks=tuple(sorted(self._selection.decks)),
            note_types=tuple(sorted(self._selection.note_types)),
            definitions=tuple(sorted(self._selection.chosen_note_types)),
            config=tuple(sorted(self._selection.features)),
        )

    def _on_pull(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Start copying what was picked.

        Returns at once. The pull outlives this page on purpose — the user can leave it and
        carry on studying — so progress is PUSHED in while the page happens to be on screen,
        rather than the page asking for it.
        """
        from omnia.gui.shell.sync.pull.job import PullRefusedError, start_pull

        try:
            request = self._build_request()
        except PackageError as exc:
            return {"refused": message_of(exc)}
        if self._client is None:
            return {
                "refused": t(
                    "This page is not connected to the other computer any more.",
                    "Trang này không còn kết nối với máy tính kia nữa.",
                )
            }

        logger.info(
            "sync: pulling %d deck(s), %d note type(s), %d setting(s)",
            len(request.decks),
            len(request.note_types),
            len(request.config),
        )
        try:
            self._job = start_pull(
                self._client,
                request,
                self._repo,
                machine=self._inventory.machine or "the other computer",
                policy=self._policy(),
            )
        except PullRefusedError as exc:
            return {"refused": message_of(exc)}
        self._watch()
        return {"started": True}

    # --- showing a pull that is running ---------------------------------------------------
    def _watch(self) -> None:
        """Repaint the strip a few times a second while a pull is running.

        A timer rather than a callback from the job: the job outlives this page, and a callback
        held by a page that is gone is a call into a deleted webview. Polling means a page that
        is gone simply stops asking (:meth:`close`).
        """
        from aqt import mw

        if self._timer is not None:
            return
        self._timer = mw.progress.timer(
            400, self._tick, True, parent=self._host.parent_widget()
        )
        self._tick()

    def _tick(self) -> None:
        # The job THIS page started, not whatever is current: a pull can finish between two
        # ticks, and a page that looked up "the current pull" would find it gone and never
        # show the outcome it was waiting for.
        job = self._job
        if job is None:
            self._stop_watching()
            return
        progress = job.snapshot()
        finished = progress.phase in (DONE, FAILED)
        self._host.eval_js(
            "window.omniaSync && window.omniaSync.showProgress("
            + json.dumps(
                {
                    "percent": progress.percent,
                    "summary": job.result if finished else progress.summary(),
                    "finished": finished,
                }
            )
            + ");"
        )
        if finished:
            self._stop_watching()

    def _stop_watching(self) -> None:
        timer, self._timer = self._timer, None
        if timer is not None:
            # A timer whose Qt parent has already gone raises rather than no-opping.
            with contextlib.suppress(Exception):
                timer.stop()

"""Builds a :class:`~.schema.ShotList` from its JSON, refusing what the schema does not say.

Strict on purpose: an unknown key is a typo, and a typo in a list that only shows up inside a
launched Anki costs a minute per try. Every error names where it is (``shots[3].crop``).

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

from scripts.dev.guide_shots.shot_list.naming import ShotFile
from scripts.dev.guide_shots.shot_list.schema import (
    DIALOGS,
    FILMS,
    JOURNEY_PRESSES,
    LANGS,
    MAKERS,
    OMNIA_INFER_STATES,
    PAGE,
    SCREENS,
    SERVER_JOBS,
    STEP_SPECS,
    SURFACE_PAGES,
    SURFACE_REGIONS,
    SURFACE_TARGETS,
    TAILSCALE_STATES,
    THEMES,
    Crop,
    DeckSpec,
    Fakes,
    MemorySpec,
    NoteSpec,
    NoteTypeSpec,
    Region,
    Shot,
    ShotList,
    Step,
    Surface,
    TemplateSpec,
)


class ShotListError(ValueError):
    """A shot list that does not follow the schema."""


_LIST_KEYS = {
    "guide",
    "note_types",
    "samples",
    "samples_at",
    "media",
    "notes",
    "deck",
    "collection_config",
    "enable",
    "config",
    "fakes",
}
_SHOT_KEYS = {
    "id",
    "surface",
    "pane",
    "tab",
    "dialog",
    "cards",
    "note",
    "screen",
    "steps",
    "crop",
    "langs",
    "themes",
    "mask",
    "enable",
    "config",
    "fakes",
    "seed",
    "width",
    "colours",
}
#: The keys of a canned speech (a ``speak`` step's ``recheck`` / ``voice``).
_SPEECH_KEYS = {"transcript", "words"}


class ShotListParser:
    """Parses one shot list (``parse``); every method raises :class:`ShotListError`."""

    def parse(self, data: Any) -> ShotList:
        """The shot list ``data`` describes (the JSON, already decoded)."""
        top = self._mapping(data, "the list")
        self._keys(top, _LIST_KEYS | {"shots"}, "the list", required={"guide", "shots"})
        guide = self._text(top["guide"], "guide")
        note_types = tuple(
            self._note_type(item, f"note_types[{i}]")
            for i, item in enumerate(
                self._list(top.get("note_types", []), "note_types")
            )
        )
        notes = tuple(
            self._note(item, f"notes[{i}]")
            for i, item in enumerate(self._list(top.get("notes", []), "notes"))
        )
        self._unique((note.key for note in notes), "notes")
        shots = tuple(
            self._shot(item, f"shots[{i}]")
            for i, item in enumerate(self._list(top["shots"], "shots"))
        )
        if not shots:
            raise ShotListError("shots: a list needs at least one shot")
        self._unique((shot.id for shot in shots), "shots")
        keys = {note.key for note in notes}
        for i, shot in enumerate(shots):
            missing = [card for card in shot.cards if card not in keys]
            for step in shot.steps:
                missing += [key for key in step.arg("cards", []) if key not in keys]
            if missing:
                raise ShotListError(f"shots[{i}].cards: no note called {missing}")
            if shot.note and shot.note not in keys:
                raise ShotListError(f"shots[{i}].note: no note called {shot.note!r}")
        return ShotList(
            guide=guide,
            shots=shots,
            note_types=note_types,
            samples=self._texts(top.get("samples", []), "samples"),
            samples_at=self._commit(top.get("samples_at", ""), "samples_at"),
            media=self._texts(top.get("media", []), "media"),
            notes=notes,
            deck=self._deck(top.get("deck", {}), "deck"),
            collection_config=dict(
                self._mapping(top.get("collection_config", {}), "collection_config")
            ),
            enable=self._texts(top.get("enable", []), "enable"),
            config=self._config(top.get("config", {}), "config"),
            fakes=self._fakes(top.get("fakes", {}), "fakes"),
        )

    def _commit(self, data: Any, where: str) -> str:
        commit = self._text(data, where, empty=True)
        if commit and not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ShotListError(f"{where}: {commit!r} is not a commit's full hash")
        return commit

    # --- the shots ------------------------------------------------------------------------
    def _shot(self, data: Any, where: str) -> Shot:
        item = self._mapping(data, where)
        self._keys(item, _SHOT_KEYS, where, required={"id", "surface"})
        shot_id = self._text(item["id"], f"{where}.id")
        if not ShotFile.ID.match(shot_id):
            raise ShotListError(
                f"{where}.id: {shot_id!r} is not NN-<words> in lowercase"
            )
        surface = self._choice(item["surface"], Surface, f"{where}.surface")
        pane = self._text(item.get("pane", ""), f"{where}.pane", empty=True)
        dialog = self._text(item.get("dialog", ""), f"{where}.dialog", empty=True)
        cards = self._texts(item.get("cards", []), f"{where}.cards")
        note = self._text(item.get("note", ""), f"{where}.note", empty=True)
        screen = self._text(item.get("screen", ""), f"{where}.screen", empty=True)
        self._target(
            surface,
            {
                "pane": pane,
                "dialog": dialog,
                "cards": cards,
                "note": note,
                "screen": screen,
            },
            where,
        )
        tab = item.get("tab", 0)
        if not isinstance(tab, int) or isinstance(tab, bool) or tab < 0:
            raise ShotListError(f"{where}.tab: a tab is a number from 0")
        if tab and surface is not Surface.GUIDE:
            raise ShotListError(f"{where}.tab: only a guide shot has tabs")
        return Shot(
            id=shot_id,
            surface=surface,
            pane=pane,
            tab=tab,
            dialog=dialog,
            cards=cards,
            note=note,
            screen=screen or SCREENS[0],
            steps=tuple(
                self._step(step, surface, f"{where}.steps[{n}]")
                for n, step in enumerate(self._list(item.get("steps", []), where))
            ),
            crop=self._crop(item.get("crop"), surface, f"{where}.crop"),
            langs=self._variants(
                item.get("langs", list(LANGS)), LANGS, f"{where}.langs"
            ),
            themes=self._variants(
                item.get("themes", list(THEMES)), THEMES, f"{where}.themes"
            ),
            mask=self._mask(item.get("mask", []), f"{where}.mask"),
            enable=self._texts(item.get("enable", []), f"{where}.enable"),
            config=self._config(item.get("config", {}), f"{where}.config"),
            fakes=self._fakes(item.get("fakes", {}), f"{where}.fakes"),
            seed=self._text(item.get("seed", ""), f"{where}.seed", empty=True),
            width=self._size(item, "width", where) if surface is Surface.MAKER else 0,
            colours=self._size(item, "colours", where),
        )

    @staticmethod
    def _size(item: Mapping[str, Any], name: str, where: str) -> int:
        """A whole number from 0 (not given)."""
        value = item.get(name, 0)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ShotListError(f"{where}.{name}: a whole number from 0")
        return value

    @staticmethod
    def _target(surface: Surface, given: Mapping[str, Any], where: str) -> None:
        """Each surface names exactly what it shows, and nothing another surface needs."""
        required, allowed = SURFACE_TARGETS[surface]
        present = {name for name, value in given.items() if value}
        missing = sorted(required - present)
        if missing:
            raise ShotListError(
                f"{where}: a {surface.value} shot names its {', '.join(missing)}"
            )
        extra = sorted(present - allowed)
        if extra:
            raise ShotListError(f"{where}: a {surface.value} shot has no {extra}")
        windows = {Surface.DIALOG: DIALOGS, Surface.MAKER: MAKERS}.get(surface)
        if windows is not None and given["dialog"] not in windows:
            raise ShotListError(
                f"{where}.dialog: {given['dialog']!r} is not one of {windows}"
            )
        if given["screen"] and given["screen"] not in SCREENS:
            raise ShotListError(
                f"{where}.screen: {given['screen']!r} is not one of {SCREENS}"
            )

    def _step(self, data: Any, surface: Surface, where: str) -> Step:
        item = self._mapping(data, where)
        action = str(item.get("do", ""))
        spec = STEP_SPECS.get(action)
        if spec is None:
            raise ShotListError(f"{where}.do: unknown step {action!r}")
        if spec.surfaces and surface not in spec.surfaces:
            raise ShotListError(f"{where}: {action!r} is not a {surface.value} step")
        if not SURFACE_PAGES[surface]:
            raise ShotListError(f"{where}: a {surface.value} shot takes no steps")
        args = {key: value for key, value in item.items() if key != "do"}
        self._keys(args, spec.required | spec.optional, where, required=spec.required)
        page = args.get("in", PAGE)
        if page not in SURFACE_PAGES[surface]:
            raise ShotListError(
                f"{where}.in: {page!r} is not a page of a {surface.value}"
            )
        step = Step(action, args)
        for lang in LANGS:  # an {"en", "vi"} argument is checked in each language
            self._step_values(action, step.in_language(lang).args, where)
        return step

    def _step_values(self, action: str, args: Mapping[str, Any], where: str) -> None:
        """The arguments whose shape a typo gets wrong: speech, a reply, note keys, numbers."""
        if action in ("speak", "heard"):
            self._words(args.get("words", []), f"{where}.words")
            for name in ("recheck", "voice"):
                if name in args:
                    speech = self._mapping(args[name], f"{where}.{name}")
                    self._keys(
                        speech, _SPEECH_KEYS, f"{where}.{name}", required={"transcript"}
                    )
                    self._text(speech["transcript"], f"{where}.{name}.transcript")
                    self._words(speech.get("words", []), f"{where}.{name}.words")
        elif action == "film":
            if args["name"] not in FILMS:
                raise ShotListError(f"{where}.name: not one of {FILMS}")
        elif action == "ask":
            self._text(args["question"], f"{where}.question")
            if args.get("send", True) and not isinstance(args.get("reply"), str):
                raise ShotListError(f"{where}.reply: a question sent needs its reply")
            pause = args.get("pause_after", 0)
            if not isinstance(pause, int) or isinstance(pause, bool) or pause < 0:
                raise ShotListError(f"{where}.pause_after: a number of characters")
        elif action == "sync_connect" and "inventory" in args:
            self._mapping(args["inventory"], f"{where}.inventory")
        elif action == "select":
            self._texts(args.get("cards", []), f"{where}.cards")
            if not isinstance(args.get("current", False), bool):
                raise ShotListError(f"{where}.current: true or false")
        elif action == "journey":
            if args["press"] not in JOURNEY_PRESSES:
                raise ShotListError(
                    f"{where}.press: {args['press']!r} is not one of {JOURNEY_PRESSES}"
                )
            times = args.get("times", 1)
            if not isinstance(times, int) or isinstance(times, bool) or times < 1:
                raise ShotListError(f"{where}.times: a number of presses from 1")
        elif action == "table_width":
            px = args["px"]
            if not isinstance(px, int) or isinstance(px, bool) or px <= 0:
                raise ShotListError(f"{where}.px: a width in pixels")
        elif action == "zoom":
            percent = args["percent"]
            if not isinstance(percent, int) or not 50 <= percent <= 100:
                raise ShotListError(f"{where}.percent: a whole number from 50 to 100")
        elif action == "context_menu" and not isinstance(args.get("action", ""), str):
            if not self._texts(args["action"], f"{where}.action"):
                raise ShotListError(f"{where}.action: a name, or a list of names")

    def _words(self, data: Any, where: str) -> None:
        for i, pair in enumerate(self._list(data, where)):
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not isinstance(pair[0], str)
                or not isinstance(pair[1], (int, float))
                or isinstance(pair[1], bool)
            ):
                raise ShotListError(f"{where}[{i}]: [word, probability]")

    def _crop(self, data: Any, surface: Surface, where: str) -> Crop:
        regions = SURFACE_REGIONS[surface]
        if data is None:
            return Crop(regions[0])
        if isinstance(data, str):
            data = {"region": data}
        item = self._mapping(data, where)
        self._keys(item, {"region", "selector", "in", "pad", "height"}, where)
        default = Region.SELECTOR if "selector" in item else regions[0]
        region = self._choice(item.get("region", default.value), Region, where)
        if region not in regions:
            raise ShotListError(
                f"{where}: a {surface.value} shot has no {region.value}"
            )
        selector = self._text(item.get("selector", ""), f"{where}.selector", empty=True)
        if (region is Region.SELECTOR) != bool(selector):
            raise ShotListError(
                f"{where}: a selector crop, and only that, has a selector"
            )
        within = item.get("in", PAGE)
        if within not in (SURFACE_PAGES[surface] or (PAGE,)):
            raise ShotListError(f"{where}.in: {within!r} is not a page of this surface")
        pad = item.get("pad", 0)
        if not isinstance(pad, int) or isinstance(pad, bool) or not 0 <= pad <= 64:
            raise ShotListError(f"{where}.pad: 0 to 64 pixels")
        height = item.get("height", 0)
        if not isinstance(height, int) or isinstance(height, bool) or height < 0:
            raise ShotListError(f"{where}.height: a number of pixels")
        return Crop(region, selector, within, pad, height)

    def _variants(
        self, data: Any, known: tuple[str, ...], where: str
    ) -> tuple[str, ...]:
        values = self._texts(data, where)
        if not values or any(value not in known for value in values):
            raise ShotListError(f"{where}: one or more of {known}")
        self._unique(values, where)
        return tuple(value for value in known if value in values)

    def _mask(self, data: Any, where: str) -> tuple[tuple[str, str], ...]:
        pairs = []
        for i, item in enumerate(self._list(data, where)):
            if (
                not isinstance(item, list)
                or len(item) != 2
                or not all(isinstance(part, str) and part for part in item)
            ):
                raise ShotListError(f"{where}[{i}]: [selector, replacement text]")
            pairs.append((item[0], item[1]))
        return tuple(pairs)

    # --- the synthetic data ---------------------------------------------------------------
    def _note_type(self, data: Any, where: str) -> NoteTypeSpec:
        item = self._mapping(data, where)
        self._keys(
            item,
            {"name", "fields", "templates", "css"},
            where,
            required={"name", "fields"},
        )
        fields = self._texts(item["fields"], f"{where}.fields")
        if not fields:
            raise ShotListError(f"{where}.fields: a note type has fields")
        templates = []
        for i, template in enumerate(self._list(item.get("templates", []), where)):
            spot = f"{where}.templates[{i}]"
            entry = self._mapping(template, spot)
            self._keys(
                entry, {"name", "front", "back"}, spot, required={"name", "front"}
            )
            templates.append(
                TemplateSpec(
                    self._text(entry["name"], f"{spot}.name"),
                    self._text(entry["front"], f"{spot}.front"),
                    self._text(
                        entry.get("back", "{{FrontSide}}"), f"{spot}.back", empty=True
                    ),
                )
            )
        if not templates:
            raise ShotListError(f"{where}.templates: a note type has a card template")
        return NoteTypeSpec(
            name=self._text(item["name"], f"{where}.name"),
            fields=fields,
            templates=tuple(templates),
            css=self._text(item.get("css", ""), f"{where}.css", empty=True),
        )

    def _note(self, data: Any, where: str) -> NoteSpec:
        item = self._mapping(data, where)
        self._keys(
            item,
            {
                "key",
                "note_type",
                "fields",
                "tags",
                "overdue",
                "memory",
                "suspended",
                "templates",
            },
            where,
            required={"key", "note_type", "fields"},
        )
        if "overdue" in item and "memory" in item:
            raise ShotListError(f"{where}: a note is overdue or has a memory, not both")
        suspended = item.get("suspended", False)
        if not isinstance(suspended, bool):
            raise ShotListError(f"{where}.suspended: true or false")
        fields = self._mapping(item["fields"], f"{where}.fields")
        if not all(isinstance(value, str) for value in fields.values()):
            raise ShotListError(f"{where}.fields: every field is text")
        overdue = item.get("overdue")
        if overdue is not None and (
            not isinstance(overdue, list)
            or len(overdue) != 2
            or not all(isinstance(n, int) and n > 0 for n in overdue)
        ):
            raise ShotListError(f"{where}.overdue: [interval days, days late]")
        return NoteSpec(
            key=self._text(item["key"], f"{where}.key"),
            note_type=self._text(item["note_type"], f"{where}.note_type"),
            fields=dict(fields),
            tags=self._texts(item.get("tags", []), f"{where}.tags"),
            overdue=(overdue[0], overdue[1]) if overdue else None,
            memory=(
                self._memory(item["memory"], f"{where}.memory")
                if "memory" in item
                else None
            ),
            suspended=suspended,
            templates=self._texts(item.get("templates", []), f"{where}.templates"),
        )

    def _memory(self, data: Any, where: str) -> MemorySpec:
        item = self._mapping(data, where)
        self._keys(
            item,
            {"stability", "recall", "difficulty"},
            where,
            required={"stability", "recall"},
        )
        stability = self._number(item["stability"], f"{where}.stability")
        recall = self._number(item["recall"], f"{where}.recall")
        difficulty = self._number(item.get("difficulty", 5.0), f"{where}.difficulty")
        if stability <= 0:
            raise ShotListError(f"{where}.stability: days, above 0")
        if not 0 < recall < 1:
            raise ShotListError(f"{where}.recall: a probability between 0 and 1")
        if not 1 <= difficulty <= 10:
            raise ShotListError(f"{where}.difficulty: from 1 to 10")
        return MemorySpec(stability, recall, difficulty)

    def _deck(self, data: Any, where: str) -> DeckSpec:
        item = self._mapping(data, where)
        self._keys(item, {"name", "description"}, where)
        return DeckSpec(
            name=self._text(item.get("name", ""), f"{where}.name", empty=True),
            description=self._text(
                item.get("description", ""), f"{where}.description", empty=True
            ),
        )

    def _fakes(self, data: Any, where: str) -> Fakes:
        item = self._mapping(data, where)
        self._keys(
            item,
            {"runtimes", "omnia_infer", "tailscale", "sharing", "server_job"},
            where,
        )
        for name, known in (
            ("omnia_infer", OMNIA_INFER_STATES),
            ("tailscale", TAILSCALE_STATES),
            ("server_job", SERVER_JOBS),
        ):
            if name in item and item[name] not in known:
                raise ShotListError(f"{where}.{name}: one of {known}")
        if "sharing" in item and not isinstance(item["sharing"], bool):
            raise ShotListError(f"{where}.sharing: true or false")
        return Fakes(
            runtimes=(
                self._texts(item["runtimes"], f"{where}.runtimes")
                if "runtimes" in item
                else None
            ),
            omnia_infer=item.get("omnia_infer"),
            tailscale=item.get("tailscale"),
            sharing=item.get("sharing"),
            server_job=item.get("server_job"),
        )

    def _config(self, data: Any, where: str) -> dict[str, dict[str, Any]]:
        sections = self._mapping(data, where)
        return {
            str(name): dict(self._mapping(values, f"{where}.{name}"))
            for name, values in sections.items()
        }

    # --- primitives -----------------------------------------------------------------------
    @staticmethod
    def _keys(
        item: Mapping[str, Any],
        allowed: Iterable[str],
        where: str,
        *,
        required: Iterable[str] = (),
    ) -> None:
        unknown = sorted(set(item) - set(allowed))
        if unknown:
            raise ShotListError(f"{where}: unknown {unknown}")
        missing = sorted(set(required) - set(item))
        if missing:
            raise ShotListError(f"{where}: missing {missing}")

    @staticmethod
    def _mapping(data: Any, where: str) -> Mapping[str, Any]:
        if not isinstance(data, dict):
            raise ShotListError(f"{where}: expected an object")
        return data

    @staticmethod
    def _list(data: Any, where: str) -> list[Any]:
        if not isinstance(data, list):
            raise ShotListError(f"{where}: expected a list")
        return data

    @staticmethod
    def _text(data: Any, where: str, *, empty: bool = False) -> str:
        if not isinstance(data, str) or (not empty and not data.strip()):
            raise ShotListError(f"{where}: expected text")
        return data

    @staticmethod
    def _number(data: Any, where: str) -> float:
        if not isinstance(data, (int, float)) or isinstance(data, bool):
            raise ShotListError(f"{where}: expected a number")
        return float(data)

    def _texts(self, data: Any, where: str) -> tuple[str, ...]:
        return tuple(
            self._text(item, f"{where}[{i}]")
            for i, item in enumerate(self._list(data, where))
        )

    @staticmethod
    def _choice(data: Any, kind: type[Any], where: str) -> Any:
        try:
            return kind(data)
        except ValueError:
            known = [member.value for member in kind]
            raise ShotListError(f"{where}: {data!r} is not one of {known}") from None

    @staticmethod
    def _unique(values: Iterable[str], where: str) -> None:
        seen: set[str] = set()
        for value in values:
            if value in seen:
                raise ShotListError(f"{where}: {value!r} appears twice")
            seen.add(value)

"""What importing a bundle would do, worked out before anything is written (:class:`ImportPlanner`)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import USER_TOOL_PREFIX
from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
    NoteTypeBundle,
)
from omnia.plugins.intelligence.smart_notes.transfer.remap import (
    suggest_renames,
)
from omnia.plugins.intelligence.smart_notes.transfer.target import (
    TransferError,
    TransferTarget,
)

#: What an import may do about a name that already exists on the target.
MODE_CREATE = "create"  # no such note type here — make it from the bundle's schema
MODE_CLONE = "clone"  # there is one — make a SECOND note type under a new name
MODE_OVERWRITE = (
    "overwrite"  # there is one — reuse it, mapping the bundle's fields onto its
)


@dataclass
class ImportPlan:
    """What an import would do, computed before anything is written."""

    mode: str
    target_note_type: str
    renames: dict[str, str] = dataclass_field(default_factory=dict)
    unmapped_source_fields: list[str] = dataclass_field(default_factory=list)
    unused_target_fields: list[str] = dataclass_field(default_factory=list)
    #: Target fields whose EXISTING rule the overwrite carries forward, because the file
    #: configures nothing for them. A subset of ``unused_target_fields``, which also holds
    #: fields that have no rule at all — including the base field.
    kept_local_fields: list[str] = dataclass_field(default_factory=list)
    creates_note_type: bool = False
    replaces_config: bool = False
    tools_to_install: list[str] = dataclass_field(default_factory=list)
    #: Tools the bundle carries that the user has NOT approved to run here. Installing one
    #: means executing its module body, so they are listed rather than run.
    unapproved_tools: list[str] = dataclass_field(default_factory=list)
    missing_tools: list[str] = dataclass_field(default_factory=list)
    missing_decks: list[str] = dataclass_field(default_factory=list)
    warnings: list[str] = dataclass_field(default_factory=list)


class ImportPlanner:
    """Decides the mode, the field mapping and what an import would install, for review first."""

    def __init__(self, col: Any) -> None:
        self._col = col
        self._target = TransferTarget(col)

    # --- planning an import ---------------------------------------------------------------------
    def plan(
        self,
        bundle: NoteTypeBundle,
        *,
        mode: str = "",
        target_name: str = "",
        renames: Optional[Mapping[str, str]] = None,
        tool_loader: Any = None,
        approved_tools: Optional[Iterable[str]] = None,
    ) -> ImportPlan:
        """Work out what importing ``bundle`` into ``col`` would do, without doing any of it.

        Args:
            bundle: The parsed bundle.
            mode: :data:`MODE_CREATE` / :data:`MODE_CLONE` / :data:`MODE_OVERWRITE`. Empty picks
                ``create`` when the name is free and ``overwrite`` when it is taken.
            target_name: The note type to write to (clone: the NEW name; overwrite: an existing
                one). Empty uses the bundle's own name.
            renames: ``{bundle field: target field}`` for an overwrite. Empty asks
                :func:`~omnia.plugins.intelligence.smart_notes.transfer.remap.suggest_renames` for the
                unambiguous pairings and leaves the rest for the user.
            tool_loader: The user-tool loader (its ``store`` says what is already installed).
            approved_tools: The ``user:`` tool names the user has read and agreed to run here.
                Installing a carried tool EXECUTES its module body, so the default (``None``)
                approves nothing and every carried tool is listed for review instead. A caller
                that has obtained consent passes the names it obtained it for.

        Returns:
            The plan.

        Raises:
            TransferError: The requested mode cannot apply (e.g. cloning onto a name in use).
        """
        col = self._col
        wanted = target_name or bundle.note_type_name
        existing = col.models.by_name(wanted)
        if not mode:
            mode = MODE_OVERWRITE if existing is not None else MODE_CREATE

        if mode == MODE_CREATE and existing is not None:
            raise TransferError(
                Text(
                    "This collection already has a note type called {name}. Import it under a new "
                    "name, or overwrite the existing one.",
                    "Bộ sưu tập này đã có một note type tên {name}. Hãy nhập với tên mới, hoặc ghi "
                    "đè note type đang có.",
                ).format(name=repr(wanted))
            )
        if mode == MODE_CLONE and existing is not None:
            raise TransferError(
                Text(
                    "{name} is already taken — pick a name that is free for the copy.",
                    "{name} đã có người dùng — hãy chọn một tên còn trống cho bản sao.",
                ).format(name=repr(wanted))
            )
        if mode == MODE_OVERWRITE and existing is None:
            raise TransferError(
                Text(
                    "There is no note type called {name} here to overwrite.",
                    "Ở đây không có note type nào tên {name} để ghi đè.",
                ).format(name=repr(wanted))
            )
        if mode in (MODE_CREATE, MODE_CLONE) and bundle.anki_note_type is None:
            raise TransferError(
                Text(
                    "This bundle carries configuration only, so it can only be applied to a note "
                    "type that already exists here.",
                    "Gói này chỉ chứa thiết lập, nên chỉ áp dụng được cho một note type đã có sẵn "
                    "ở đây.",
                )
            )

        source_fields = bundle.field_names()
        if mode == MODE_OVERWRITE:
            target_fields = [
                str(f.get("name", "")) for f in (existing or {}).get("flds", [])
            ]
            # ``is None``, not truthiness: setting every row to "not imported" sends an EMPTY
            # mapping, and that is a decision. Falling back to the suggestion there would import
            # everything the user had just declined.
            mapping = (
                dict(renames)
                if renames is not None
                else suggest_renames(source_fields, target_fields)
            )
        else:
            target_fields = source_fields
            mapping = {name: name for name in source_fields}

        # The page is the UNTRUSTED side of a pycmd boundary, so both of its guarantees about the
        # mapping are re-checked here: that no two source fields collapse onto one target, and
        # that every target is a field the note type actually has. Its <select> constrains the
        # second today, which is exactly why leaving it unchecked would go unnoticed if it ever
        # stopped doing so.
        unknown = sorted(
            {t for t in mapping.values() if t and t not in set(target_fields)}
        )
        if unknown and mode == MODE_OVERWRITE:
            raise TransferError(
                Text(
                    "These are not fields of {name}: {fields}",
                    "Đây không phải field của {name}: {fields}",
                ).format(name=repr(wanted), fields=", ".join(unknown))
            )
        # Two source fields onto one target would write two rules with the same ``field``.
        collapsed = [
            target
            for target in {t for t in mapping.values() if t}
            if sum(1 for value in mapping.values() if value == target) > 1
        ]
        if collapsed:
            raise TransferError(
                Text(
                    "These fields would both map onto the same field here, which cannot work: "
                    "{fields}",
                    "Các field này sẽ cùng ghép vào một field ở đây, như vậy không được: {fields}",
                ).format(fields=", ".join(sorted(collapsed)))
            )

        local = self._target.settings().note_type_config(wanted)
        incoming_fields = {
            mapping.get(rule.field) for rule in bundle.smart_notes.fields
        }
        plan = ImportPlan(
            mode=mode,
            target_note_type=wanted,
            renames=mapping,
            unmapped_source_fields=[n for n in source_fields if n not in mapping],
            unused_target_fields=[
                n for n in target_fields if n not in set(mapping.values())
            ],
            # Only the fields whose rules the merge actually carries forward. The wider
            # "receives nothing from the file" set includes fields with no rule at all — saying
            # their rules are kept is noise at best and, for the base field, wrong.
            kept_local_fields=(
                [
                    rule.field
                    for rule in local.fields
                    if rule.field not in incoming_fields
                ]
                if local is not None and mode == MODE_OVERWRITE
                else []
            ),
            creates_note_type=mode in (MODE_CREATE, MODE_CLONE),
            replaces_config=local is not None,
            missing_tools=bundle.missing_user_tools(),
        )

        store = getattr(tool_loader, "store", None)
        installed = set(store.slugs()) if store is not None else set()
        approved = set(approved_tools or ())
        for tool_name in bundle.required_user_tools():
            slug = tool_name[len(USER_TOOL_PREFIX) :]
            if tool_name not in bundle.user_tools or slug in installed:
                continue
            # Installing a carried tool runs it. The add-on's safety boundary for user tools is
            # the read-and-run review (see ``risky_operations``), not the import allowlist — which
            # had to permit ``os`` and ``subprocess`` — so a bundle from someone else must not be
            # able to execute anything the reader has not looked at.
            if tool_name in approved:
                plan.tools_to_install.append(tool_name)
            else:
                plan.unapproved_tools.append(tool_name)

        for name in bundle.deck_names:
            if col.decks.by_name(name) is None:
                plan.missing_decks.append(name)

        if plan.unmapped_source_fields:
            plan.warnings.append(
                Text(
                    "These configured fields have no counterpart here and their rules will be "
                    "dropped: {fields}",
                    "Các field đã thiết lập này không có field tương ứng ở đây nên quy tắc của "
                    "chúng sẽ bị bỏ: {fields}",
                ).format(fields=", ".join(plan.unmapped_source_fields))
            )
        if plan.kept_local_fields:
            plan.warnings.append(
                Text(
                    "These fields are not configured by the file, so the rules they already have "
                    "here are kept as they are: {fields}",
                    "Tệp không thiết lập các field này, nên quy tắc chúng đang có ở đây được giữ "
                    "nguyên: {fields}",
                ).format(fields=", ".join(plan.kept_local_fields))
            )
        if plan.mode == MODE_OVERWRITE and local is not None:
            plan.warnings.extend(self._envelope_warnings(bundle, mapping, local))
        if plan.missing_tools:
            plan.warnings.append(
                Text(
                    "The bundle references user tools whose source it does not carry: {tools}",
                    "Gói này nhắc tới các công cụ của người dùng mà không kèm mã nguồn: {tools}",
                ).format(tools=", ".join(plan.missing_tools))
            )
        if plan.unapproved_tools:
            plan.warnings.append(
                Text(
                    "These user tools travel with the file but will NOT be installed until you "
                    "have read them and said so — installing one runs it: {tools}",
                    "Các công cụ này đi kèm tệp nhưng sẽ KHÔNG được cài cho tới khi bạn đã đọc và "
                    "đồng ý — cài một công cụ là chạy nó: {tools}",
                ).format(tools=", ".join(plan.unapproved_tools))
            )
        if plan.missing_decks:
            keeps_own = (
                plan.mode == MODE_OVERWRITE and local is not None and local.decks
            )
            missing = ", ".join(plan.missing_decks)
            plan.warnings.append(
                Text(
                    "These decks do not exist here and will be left out of the deck restriction "
                    "(if none of them resolve, this note type keeps the deck restriction it "
                    "already has): {decks}",
                    "Các deck này không có ở đây và sẽ bị bỏ khỏi giới hạn deck (nếu không deck "
                    "nào khớp, note type này giữ giới hạn deck nó đang có): {decks}",
                ).format(decks=missing)
                if keeps_own
                else Text(
                    "These decks do not exist here and will be left out of the deck restriction "
                    "(if none of them resolve, the configuration applies to all decks): {decks}",
                    "Các deck này không có ở đây và sẽ bị bỏ khỏi giới hạn deck (nếu không deck "
                    "nào khớp, thiết lập áp dụng cho mọi deck): {decks}",
                ).format(decks=missing)
            )
        if plan.mode == MODE_OVERWRITE and plan.replaces_config:
            plan.warnings.append(
                Text(
                    "{name} already has a Smart Notes configuration here. The fields you map "
                    "below have their rules replaced by the file's; the rest keep theirs.",
                    "{name} đã có thiết lập Smart Notes ở đây. Các field bạn ghép bên dưới sẽ được "
                    "thay quy tắc bằng quy tắc trong tệp; các field còn lại giữ nguyên.",
                ).format(name=repr(wanted))
            )
        return plan

    def _envelope_warnings(
        self,
        bundle: NoteTypeBundle,
        mapping: Mapping[str, str],
        local: SmartNotesNoteTypeConfig,
    ) -> list[str]:
        """Say what an overwrite does to the base field and the deck scope.

        Neither is a rule, so neither shows up in the mapping table the user is reading — and both
        change what generates. See :func:`_merged_with_local` for what actually happens to them.
        """
        col = self._col
        warnings: list[str] = []
        incoming_base = bundle.smart_notes.base_field
        mapped_base = mapping.get(incoming_base, "") if incoming_base else ""
        if incoming_base and not mapped_base and local.base_field:
            warnings.append(
                Text(
                    "The file's base field ({incoming}) has no counterpart here, so {local} "
                    "stays the base field.",
                    "Field gốc của tệp ({incoming}) không có field tương ứng ở đây, nên {local} "
                    "vẫn là field gốc.",
                ).format(incoming=repr(incoming_base), local=repr(local.base_field))
            )
        elif mapped_base and local.base_field and mapped_base != local.base_field:
            warnings.append(
                Text(
                    "The base field changes from {old} to {new} — every rule with no prompt of "
                    "its own generates from it.",
                    "Field gốc đổi từ {old} sang {new} — mọi quy tắc không có prompt riêng sẽ tạo "
                    "từ field này.",
                ).format(old=repr(local.base_field), new=repr(mapped_base))
            )

        if local.decks and not self._target.deck_ids(bundle.deck_names):
            names = [name for name in (col.decks.name(i) for i in local.decks) if name]
            warnings.append(
                Text(
                    "The file carries no deck restriction that applies here, so this note type "
                    "keeps its own ({decks}).",
                    "Tệp không có giới hạn deck nào áp dụng được ở đây, nên note type này giữ "
                    "giới hạn của nó ({decks}).",
                ).format(decks=", ".join(names))
                if names
                else Text(
                    "The file carries no deck restriction that applies here, so this note type "
                    "keeps its own.",
                    "Tệp không có giới hạn deck nào áp dụng được ở đây, nên note type này giữ "
                    "giới hạn của nó.",
                )
            )
        return warnings

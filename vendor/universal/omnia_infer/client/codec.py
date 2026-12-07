"""``Codec``: turns a frozen stdlib dataclass into plain JSON-shaped data, and back.

Unknown keys in incoming data are ignored, and a missing key leaves the field's own default
(ADR-010 on the wire): an old client decoding a newer server's reply, or the reverse, must never
raise over a field it does not know yet. Recursive: a dataclass field, a list/tuple of them, a
``Mapping`` of them, an ``Optional``/``Union`` of them, and ``enum.Enum`` members all decode.

Holds ``CodecError``, ``Codec``.
"""

from __future__ import annotations

import collections.abc
import dataclasses
import enum
import typing
from typing import Any, Union, get_args, get_origin

_NONE_TYPE = type(None)
#: Origins decoded as a mapping: plain ``dict`` and every ``typing.Mapping``/``typing.Dict``.
_MAPPING_ORIGINS = (dict, collections.abc.Mapping)
#: Origins decoded as a sequence: ``list``/``tuple`` and their ``typing`` spellings.
_SEQUENCE_ORIGINS = (list, tuple, collections.abc.Sequence)


class CodecError(ValueError):
    """``data`` cannot be decoded as the requested type."""


class Codec:
    """Stateless: every method is a classmethod, so decoding needs no instance."""

    @classmethod
    def decode(cls, target: Any, data: Any) -> Any:
        """``data`` (plain JSON-shaped values) as ``target`` (a type annotation)."""
        if data is None:
            return None
        if dataclasses.is_dataclass(target):
            return cls._decode_dataclass(target, data)
        origin = get_origin(target)
        if origin is Union:
            return cls._decode_union(target, data)
        if origin in _SEQUENCE_ORIGINS or target in (list, tuple):
            return cls._decode_sequence(target, data)
        if origin in _MAPPING_ORIGINS or target is dict:
            return cls._decode_mapping(target, data)
        if isinstance(target, type) and issubclass(target, enum.Enum):
            return target(data)
        return data

    @classmethod
    def _decode_dataclass(cls, target: type, data: Any) -> Any:
        if not isinstance(data, dict):
            raise CodecError(f"{target.__name__} expects an object, got {type(data).__name__}")
        hints = cls._hints(target)
        kwargs = {}
        for field in dataclasses.fields(target):
            if field.name not in data:
                continue  # the field's own default applies
            kwargs[field.name] = cls.decode(hints.get(field.name, Any), data[field.name])
        return target(**kwargs)

    @classmethod
    def _decode_union(cls, target: Any, data: Any) -> Any:
        members = [a for a in get_args(target) if a is not _NONE_TYPE]
        if len(members) == 1:
            return cls.decode(members[0], data)
        for member in members:  # a tagged union: the first member that decodes without error
            try:
                return cls.decode(member, data)
            except (CodecError, TypeError, ValueError):
                continue
        raise CodecError(f"no member of {target} decodes {data!r}")

    @classmethod
    def _decode_sequence(cls, target: Any, data: Any) -> Any:
        if not isinstance(data, (list, tuple)):
            raise CodecError(f"expected a list, got {type(data).__name__}")
        args = get_args(target)
        item_type = args[0] if args else Any
        origin = get_origin(target) or target
        items = [cls.decode(item_type, item) for item in data]
        return tuple(items) if origin is tuple else items

    @classmethod
    def _decode_mapping(cls, target: Any, data: Any) -> Any:
        if not isinstance(data, dict):
            raise CodecError(f"expected an object, got {type(data).__name__}")
        args = get_args(target)
        value_type = args[1] if len(args) == 2 else Any
        return {key: cls.decode(value_type, value) for key, value in data.items()}

    @classmethod
    def encode(cls, obj: Any) -> Any:
        """``obj`` (a dataclass, or a plain value) as JSON-shaped data."""
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return obj
        if isinstance(obj, enum.Enum):
            return obj.value
        if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            return {f.name: cls.encode(getattr(obj, f.name)) for f in dataclasses.fields(obj)}
        if isinstance(obj, (list, tuple)):
            return [cls.encode(item) for item in obj]
        if isinstance(obj, dict):
            return {key: cls.encode(value) for key, value in obj.items()}
        return obj

    @staticmethod
    def _hints(target: type) -> dict:
        try:
            return typing.get_type_hints(target)
        except Exception:  # noqa: BLE001 - a forward ref that cannot resolve: fall back to raw
            return {f.name: f.type for f in dataclasses.fields(target)}

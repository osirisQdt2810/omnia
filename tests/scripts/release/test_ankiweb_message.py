"""Tests for the hand-written protobuf encoder the AnkiWeb upload speaks (:class:`AnkiWebMessage`).

Hand-written means the wire format needs pinning — a field number off by one produces bytes the
server rejects with a 400 and an empty body, which is indistinguishable from every other
rejection and has already cost hours once.
"""

from __future__ import annotations

import pytest

from scripts.release.ankiweb_message import AnkiWebMessage, PublishError
from scripts.release.publish_ankiweb import AnkiWebPublisher


def _fields(payload: bytes) -> dict[int, object]:
    """Decode a flat protobuf message into ``{field number: value}``.

    Varints come back as ints and length-delimited fields as bytes — enough to assert that the
    encoder put each value under the number the schema says, which is the whole risk here.
    """
    out: dict[int, object] = {}
    index = 0
    while index < len(payload):
        key, index = AnkiWebMessage.read_varint(payload, index)
        field, wire = key >> 3, key & 0x07
        if wire == 0:
            value, index = AnkiWebMessage.read_varint(payload, index)
            out[field] = value
        elif wire == 2:
            length, index = AnkiWebMessage.read_varint(payload, index)
            out[field] = payload[index : index + length]
            index += length
        else:
            raise AssertionError(f"unexpected wire type {wire}")
    return out


class TestTheWireFormat:
    def test_a_varint_round_trips(self):
        for value in (0, 1, 127, 128, 300, 250900, 726991726, 2**31):
            assert (
                AnkiWebMessage.read_varint(AnkiWebMessage.varint(value), 0)[0] == value
            )

    def test_a_negative_number_is_refused_rather_than_wrapped(self):
        # int32 on the wire encodes negatives as ten bytes; silently emitting the wrong thing
        # would be a 400 with no reason attached.
        with pytest.raises(PublishError, match="negative"):
            AnkiWebMessage.varint(-1)

    def test_addon_info_puts_each_value_under_its_schema_number(self):
        info = _fields(
            AnkiWebMessage.addon_info(
                addon_id=726991726,
                title="Omnia",
                tags="",
                support_url="https://example.test",
                description="hello",
                min_version=AnkiWebPublisher.MIN_POINT_VERSION,
                max_version=AnkiWebPublisher.MAX_POINT_VERSION,
            )
        )

        assert info[1] == 726991726  # addon_id — what makes this an UPDATE
        assert info[2] == b"Omnia"
        assert info[3] == b""
        assert info[4] == b"https://example.test"
        assert info[5] == b"hello"
        assert _fields(info[6])[1] == AnkiWebPublisher.MIN_POINT_VERSION

    def test_the_version_branch_months_are_real_months(self):
        # 26.99 is month 99. The form clamps it, the server rejects the upload with a 400 and an
        # empty body, and nothing on screen says why. Checked on the MAGNITUDE, because the
        # maximum is negative on purpose — see TestTheVersionBranch.
        for point in (
            AnkiWebPublisher.MIN_POINT_VERSION,
            AnkiWebPublisher.MAX_POINT_VERSION,
        ):
            if not point:
                continue
            month = abs(point) // 100 % 100
            assert 1 <= month <= 12, point

    def test_an_empty_string_field_is_still_sent(self):
        # proto3 cannot tell "unset" from "empty", and the server takes what it is given: a
        # description omitted is a description blanked.
        info = _fields(
            AnkiWebMessage.addon_info(
                addon_id=1,
                title="t",
                tags="",
                support_url="",
                description="",
                min_version=AnkiWebPublisher.MIN_POINT_VERSION,
                max_version=AnkiWebPublisher.MAX_POINT_VERSION,
            )
        )

        assert info[3] == b"" and info[4] == b"" and info[5] == b""

    def test_the_package_travels_under_field_one_of_the_file(self):
        file = _fields(AnkiWebMessage.addon_file(b"PK\x03\x04zip", branch_index=0))

        assert file[1] == b"PK\x03\x04zip"
        assert 2 not in file  # branch 0 is proto3's default and is not put on the wire

    def test_the_request_nests_info_then_file(self):
        request = _fields(AnkiWebMessage.upload_request(b"\x08\x01", b"\x0a\x03abc"))

        assert request[1] == b"\x08\x01"
        assert request[2] == b"\x0a\x03abc"

    def test_the_answer_gives_up_the_addon_id(self):
        assert (
            AnkiWebMessage.read_addon_id(AnkiWebMessage.uint(1, 726991726)) == 726991726
        )

    def test_an_answer_without_an_id_reads_as_zero(self):
        # Treated by the caller as "it answered, but not with an id" — not as success.
        assert AnkiWebMessage.read_addon_id(b"") == 0
        assert (
            AnkiWebMessage.read_addon_id(AnkiWebMessage.text(2, "something else")) == 0
        )

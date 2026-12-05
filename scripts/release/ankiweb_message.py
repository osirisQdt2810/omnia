"""The AnkiWeb upload request and its answer, in protobuf's wire format (:class:`AnkiWebMessage`).

::

    UploadAddonRequest { AddonInfo info = 1; optional AddonFile file = 2; }
    AddonInfo  { optional uint32 addon_id = 1; string title = 2; string tags = 3;
                 string support_url = 4; string description = 5;
                 repeated AddonBranch branches = 6; }
    AddonBranch{ uint32 min_version = 1; int32 max_version = 2; }
    AddonFile  { bytes zip_data = 1; uint32 branch_index = 2; }
    -> UploadAddonResponse { uint32 addon_id = 1; }

Those four messages are encoded here by hand. Proto3's wire format for them is varints and
length-delimited bytes and nothing else, so a dependency would buy nothing that sixty lines do
not — and CI installing a package to send one request is a package that can break the release.
"""

from __future__ import annotations


class PublishError(RuntimeError):
    """The upload did not happen, with a reason the log can show."""


class AnkiWebMessage:
    """Encodes the upload request, and reads the add-on id out of the answer."""

    @staticmethod
    def varint(value: int) -> bytes:
        """Encode a non-negative int as a base-128 varint."""
        if value < 0:
            raise PublishError(f"cannot encode a negative value ({value}) as a varint")
        out = bytearray()
        while True:
            seven = value & 0x7F
            value >>= 7
            out.append(seven | (0x80 if value else 0))
            if not value:
                return bytes(out)

    @staticmethod
    def tag(field: int, wire: int) -> bytes:
        """The key byte(s) introducing ``field``."""
        return AnkiWebMessage.varint((field << 3) | wire)

    @staticmethod
    def uint(field: int, value: int) -> bytes:
        """A varint field. Omitted entirely when zero, which is what proto3 does on the wire."""
        return (
            b""
            if not value
            else AnkiWebMessage.tag(field, 0) + AnkiWebMessage.varint(value)
        )

    @staticmethod
    def signed(field: int, value: int) -> bytes:
        """A signed ``int32`` field, which proto3 encodes as a 64-bit two's complement varint.

        Not zig-zag — that is ``sint32``, a different wire encoding — so a negative always costs ten
        bytes. Getting this wrong is not a size bug: the server would read a wildly large positive
        version and the listing would be published with a ceiling nobody could reach.
        """
        if not value:
            return b""
        return AnkiWebMessage.tag(field, 0) + AnkiWebMessage.varint(
            value & 0xFFFFFFFFFFFFFFFF
        )

    @staticmethod
    def delimited(field: int, payload: bytes) -> bytes:
        """A length-delimited field: string, bytes, or a nested message."""
        return (
            AnkiWebMessage.tag(field, 2) + AnkiWebMessage.varint(len(payload)) + payload
        )

    @staticmethod
    def text(field: int, value: str) -> bytes:
        """A string field. Sent even when empty — see ``AnkiWebPublisher.description`` for why that matters."""
        return AnkiWebMessage.delimited(field, value.encode("utf-8"))

    @staticmethod
    def addon_branch(min_version: int, max_version: int) -> bytes:
        """Encode one ``AddonBranch``.

        ``max_version`` goes through :meth:`signed`, not :meth:`uint`: it is a signed field and the
        value that means "and everything newer" is negative.
        """
        return AnkiWebMessage.uint(1, min_version) + AnkiWebMessage.signed(
            2, max_version
        )

    @staticmethod
    def addon_info(
        *,
        addon_id: int,
        title: str,
        tags: str,
        support_url: str,
        description: str,
        min_version: int,
        max_version: int,
    ) -> bytes:
        """Encode the ``AddonInfo`` for a listing, with its single version branch."""
        return (
            AnkiWebMessage.uint(1, addon_id)
            + AnkiWebMessage.text(2, title)
            + AnkiWebMessage.text(3, tags)
            + AnkiWebMessage.text(4, support_url)
            + AnkiWebMessage.text(5, description)
            + AnkiWebMessage.delimited(
                6, AnkiWebMessage.addon_branch(min_version, max_version)
            )
        )

    @staticmethod
    def addon_file(zip_data: bytes, branch_index: int = 0) -> bytes:
        """Encode the ``AddonFile`` carrying the package."""
        return AnkiWebMessage.delimited(1, zip_data) + AnkiWebMessage.uint(
            2, branch_index
        )

    @staticmethod
    def upload_request(info: bytes, file: bytes) -> bytes:
        """Encode the ``UploadAddonRequest``."""
        return AnkiWebMessage.delimited(1, info) + AnkiWebMessage.delimited(2, file)

    @staticmethod
    def read_addon_id(payload: bytes) -> int:
        """Read ``UploadAddonResponse.addon_id`` out of a response body.

        Deliberately minimal: it walks to field 1 and reads its varint, ignoring anything else the
        server may add later. A response that carries no field 1 returns 0, which the caller treats
        as "it answered, but not with an id" rather than as success.
        """
        index = 0
        while index < len(payload):
            key, index = AnkiWebMessage.read_varint(payload, index)
            field, wire = key >> 3, key & 0x07
            if wire == 0:
                value, index = AnkiWebMessage.read_varint(payload, index)
                if field == 1:
                    return value
            elif wire == 2:
                length, index = AnkiWebMessage.read_varint(payload, index)
                index += length
            else:  # a wire type this response is not expected to use
                break
        return 0

    @staticmethod
    def read_varint(payload: bytes, index: int) -> tuple[int, int]:
        """Read one varint, returning ``(value, next_index)``."""
        value = shift = 0
        while index < len(payload):
            byte = payload[index]
            index += 1
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value, index
            shift += 7
        raise PublishError("the server's answer ended mid-number")

"""Upload a built ``.ankiaddon`` to an existing AnkiWeb listing.

AnkiWeb has no public upload API. Its own documentation says to use the Upload button on the
website, and an Anki maintainer has stated on the official forum that the Terms do not currently
permit third-party API access — so this drives the private endpoint the site's own page calls,
with the owner's session, at the owner's explicit instruction. It is deliberately **not** wired
to every merge: it runs when a version tag is pushed, which is a person deciding to publish.

The endpoint speaks protobuf, not form-encoded fields::

    POST https://ankiweb.net/svc/shared/upload-addon
    Cookie: has_auth=1; ankiweb=<session>
    Content-Type: application/octet-stream

    UploadAddonRequest { AddonInfo info = 1; optional AddonFile file = 2; }
    AddonInfo  { optional uint32 addon_id = 1; string title = 2; string tags = 3;
                 string support_url = 4; string description = 5;
                 repeated AddonBranch branches = 6; }
    AddonBranch{ uint32 min_version = 1; int32 max_version = 2; }
    AddonFile  { bytes zip_data = 1; uint32 branch_index = 2; }
    -> UploadAddonResponse { uint32 addon_id = 1; }

Those four messages are encoded by hand (:class:`~scripts.release.ankiweb_message.AnkiWebMessage`).

**The session is handled as a credential, in a PUBLIC repository whose action logs anyone can
read.** It is taken from the environment and never from a command line (argv shows up in logs
and in ``ps``), never echoed, never transformed — GitHub masks a secret by matching it exactly,
so base64-ing or splitting it defeats the masking — and a failure reports a status code and a
sentence rather than a response body that could echo a header back.

Usage:
    OMNIA_ANKIWEB_COOKIE=… python -m scripts.release.publish_ankiweb dist/omnia.ankiaddon v0.1.0
"""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from scripts import REPO_ROOT
from scripts.console import Utf8Console
from scripts.release.ankiweb_message import AnkiWebMessage, PublishError


class AnkiWebPublisher:
    """Uploads a built package to Omnia's existing AnkiWeb listing, as an update."""

    UPLOAD_URL = "https://ankiweb.net/svc/shared/upload-addon"

    #: The listing this publishes to. Sending it is what makes the upload an UPDATE rather than a
    #: new add-on with a new code that nobody has installed.
    ADDON_ID = 726991726

    TITLE = "Omnia — All-in-One Toolkit"

    #: The listing's search tags, declared here because this request REPLACES the whole record: an
    #: empty string is not "leave them alone", it is "erase them", by the same mechanism that would
    #: blank the description. Sent deliberately rather than defaulting to the value that destroys.
    TAGS = "ai tts cloze automation reviewer"

    SUPPORT_URL = "https://github.com/osirisQdt2810/omnia"

    #: The oldest Anki this add-on supports, in AnkiWeb's scale — ``major*10000 + minor*100 + patch``,
    #: so 25.09 is 250900. The MONTH half must be a real month: the upload form silently clamps an
    #: impossible one and the server then rejects the whole request with a 400 and an EMPTY body,
    #: which is indistinguishable from every other rejection and cost hours once already.
    MIN_POINT_VERSION = 250900

    #: The ceiling, NEGATIVE, which is how AnkiWeb spells "and everything newer".
    #:
    #: Read out of the upload page's own code rather than guessed. ``max_version`` is a SIGNED int32
    #: (``{no:2,name:"max_version",kind:"scalar",T:5}``), the page renders a negative with a leading
    #: minus and parses one back, and its "Add New Branch" button flips the previous branch's
    #: negative max positive before opening the next — which only makes sense if a negative max is
    #: the open-ended one.
    #:
    #: Zero does NOT mean "no maximum". Zero is proto3's default, so the field is dropped from the
    #: wire entirely, and the server answers 400 with an empty body — the same silent rejection that
    #: cost hours over an impossible month once before. A positive ceiling is worse than either: it
    #: is an exact version, so ``260900`` blocks every Anki from 26.9.1 on, and users simply stop
    #: getting updates with no signal anywhere.
    MAX_POINT_VERSION = -260900

    #: The listing's description, kept in the repo. AnkiWeb's request carries the description on
    #: every upload, and proto3 cannot tell "unset" from "empty" — so omitting it would blank the
    #: page. Keeping the text here means the listing is versioned with the code instead of living
    #: only in a textarea nobody has a copy of.
    DEFAULT_DESCRIPTION = REPO_ROOT / "docs" / "ankiweb.md"

    def __init__(self, description_file: Path = DEFAULT_DESCRIPTION) -> None:
        self._description_file = description_file

    def description(self) -> str:
        """The listing text to publish, or raise when it is missing.

        Raising rather than defaulting to "": an empty description would overwrite the page with
        nothing, and a release that quietly erases the listing's text is worse than one that stops.
        """
        if not self._description_file.is_file():
            raise PublishError(
                f"{self._description_file.name} is missing — it is the listing's description, and "
                "uploading without it would blank the page"
            )
        text = self._description_file.read_text(encoding="utf-8").strip()
        if not text:
            raise PublishError(f"{self._description_file.name} is empty — see above")
        return text

    def publish(self, package: Path, version: str, cookie: str) -> int:
        """Upload ``package`` to the listing and return the add-on id AnkiWeb answered with.

        Args:
            package: The built ``.ankiaddon``.
            version: The tag being published, for the log line only — the version a user sees comes
                from ``human_version`` inside the package, stamped at build time.
            cookie: The session, straight from the environment.

        Returns:
            The add-on id from the response.

        Raises:
            PublishError: On anything that means the listing was not updated, with the status code
                and a sentence — never the response body, which can echo a request header back into
                a public log.
        """
        if not package.is_file():
            raise PublishError(f"no package to upload at {package}")
        body = AnkiWebMessage.upload_request(
            AnkiWebMessage.addon_info(
                addon_id=self.ADDON_ID,
                title=self.TITLE,
                tags=self.TAGS,
                support_url=self.SUPPORT_URL,
                description=self.description(),
                min_version=self.MIN_POINT_VERSION,
                max_version=self.MAX_POINT_VERSION,
            ),
            AnkiWebMessage.addon_file(package.read_bytes()),
        )
        request = urllib.request.Request(
            self.UPLOAD_URL,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/octet-stream",
                # Both parts matter: the site sets `has_auth` alongside the session and the endpoint
                # expects the pair.
                "Cookie": f"has_auth=1; ankiweb={cookie}",
                "User-Agent": "omnia-release",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                answer = response.read()
        except urllib.error.HTTPError as exc:
            raise PublishError(self.explain(exc.code)) from None
        except urllib.error.URLError as exc:
            raise PublishError(f"could not reach AnkiWeb: {exc.reason}") from None
        addon_id = AnkiWebMessage.read_addon_id(answer)
        if not addon_id:
            raise PublishError(
                "AnkiWeb accepted the request but did not answer with an add-on id, so the "
                "listing may not have been updated"
            )
        print(f"Uploaded {package.name} ({version}) to add-on {addon_id}.")
        return addon_id

    @staticmethod
    def explain(status: int) -> str:
        """What a status code means here, in words a log reader can act on."""
        if status in (401, 403):
            return (
                f"AnkiWeb refused the session ({status}). Log in at ankiweb.net, take the cookie "
                "again and update the ANKIWEB_COOKIE secret — logging out is also what revokes the "
                "old one."
            )
        if status == 400:
            return (
                "AnkiWeb rejected the upload (400, and it sends no reason). The usual cause is a "
                "version branch whose month is not a real month — check MIN/MAX_POINT_VERSION."
            )
        if status == 413:
            return "AnkiWeb refused the package as too large (413)."
        return f"AnkiWeb answered {status}."


def main(argv: list[str]) -> int:
    """Entry point: ``python -m scripts.release.publish_ankiweb <package> <version>``."""
    Utf8Console.enable()
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    cookie = os.environ.get("OMNIA_ANKIWEB_COOKIE", "").strip()
    if not cookie:
        print(
            "OMNIA_ANKIWEB_COOKIE is not set — nothing was uploaded.",
            file=sys.stderr,
        )
        return 1
    try:
        AnkiWebPublisher().publish(Path(argv[1]), argv[2], cookie)
    except PublishError as exc:
        print(f"AnkiWeb upload failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

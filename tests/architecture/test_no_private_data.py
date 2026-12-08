"""No tracked file names a real person, machine or employer (CLAUDE.md, privacy rule).

Every file git tracks is public. Two guards read all of them (vendored code, the read-only
reference snapshots and third-party license texts aside):

- :class:`GenericPatterns`: home folders, IPv4 addresses, e-mail addresses and tunnel hosts that
  point at a real user or machine, whatever its name. Stand-ins pass: ``/Users/learner``, the
  documentation, private and loopback address ranges (plus ``100.64.0.x`` for a mesh address),
  ``@example.com`` and the GitHub noreply address.
- :class:`HashedDenylist`: specific private words, listed in :data:`HASHES` only as the sha256
  of the lowercased word, so the list names nobody. A hit reports the file and line, never the
  word.

A value that must stay (a public resolver a probe dials, a fabricated mesh address outside the
stand-in range) is listed in :data:`ALLOWLIST` with its reason. The local half of the guard is
the ``private-denylist`` pre-commit hook (:mod:`scripts.dev.private_denylist`).
"""

from __future__ import annotations

import hashlib
import ipaddress
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.conftest import REPO_ROOT

#: The sha256 of every private word, one per line.
HASHES = REPO_ROOT / "tests" / "architecture" / "private_terms.sha256"
#: The address-shaped values allowed to stay, each with its reason.
ALLOWLIST = REPO_ROOT / "tests" / "architecture" / "private_data_allowlist.txt"


class TrackedText:
    """The text files git tracks under ``root``, read line by line."""

    #: Third-party code and snapshots: their authors' names and addresses are theirs to publish.
    SKIPPED_DIRS = ("vendor/", "src/omnia/vendor/", "references/")
    #: Third-party license texts carry their authors' names and e-mail addresses by design.
    LICENSE_NAMES = re.compile(r"^(LICEN[CS]E|NOTICE|COPYING)", re.IGNORECASE)

    def __init__(self, root: Path) -> None:
        self._root = root

    def paths(self) -> list[str]:
        """Every tracked path worth reading; empty when git cannot list them."""
        done = subprocess.run(
            ["git", "-c", "core.quotePath=false", "ls-files", "-z"],
            cwd=self._root,
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            return []
        own = {HASHES, ALLOWLIST}
        return [
            path
            for path in done.stdout.decode("utf-8").split("\0")
            if path
            and not path.startswith(self.SKIPPED_DIRS)
            and not self.LICENSE_NAMES.match(Path(path).name)
            and (self._root / path).resolve() not in own
        ]

    def lines(self) -> Iterator[tuple[str, int, str]]:
        """Yield ``(path, line number, line)`` for every line of every tracked text file."""
        for path in self.paths():
            file = self._root / path
            if not file.is_file():
                continue  # a submodule's gitlink, or a path deleted but not yet staged
            data = file.read_bytes()
            if b"\0" in data[:8192]:
                continue  # binary: an image, an archive
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                yield path, number, line


class GenericPatterns:
    """Values that identify a real user or machine by their shape, not by a listed word."""

    #: A home folder, not a package folder that happens to be called ``home``.
    HOME = re.compile(
        r"(?:(?<![\w.-])/Users/|(?<![\w.-])/home/|\b[A-Za-z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/))"
        r"(?P<name>[^/\\\s\"'`<>)\],;]*)"
    )
    #: Not after ``==`` or ``name-`` (a pinned or packaged version: ``cublas-12.8.4.1``) and not
    #: before ``/n`` (a network, not a host).
    IPV4 = re.compile(
        r"(?<![\w.])(?<!==)(?<!\w-)(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d|/\d)"
    )
    EMAIL = re.compile(
        r"[\w.+-]+@(?P<domain>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b"
    )
    TUNNEL = re.compile(
        r"(?<![\w.-])[\w-]+(?:\.[\w-]+)*\.(?:ngrok[\w-]*\.(?:dev|app|io)|ts\.net)\b"
    )

    #: User names a doc or a test may put in a home folder: none of them is a person.
    STAND_IN_USERS = frozenset({"learner", "someone", "me", "u"})
    #: Where an address may come from without naming a machine: unspecified, loopback, the
    #: private ranges, the three documentation ranges, and the first /24 of the mesh range.
    STAND_IN_NETWORKS = tuple(
        ipaddress.ip_network(net)
        for net in (
            "0.0.0.0/32",
            "127.0.0.0/8",
            "10.0.0.0/8",
            "172.16.0.0/12",
            "192.168.0.0/16",
            "192.0.2.0/24",
            "198.51.100.0/24",
            "203.0.113.0/24",
            "100.64.0.0/24",
        )
    )
    STAND_IN_EMAIL_DOMAINS = ("example.com", "example.org", "example.net")
    NOREPLY = "users.noreply.github.com"

    def __init__(self, allowed: frozenset[str] = frozenset()) -> None:
        self._allowed = allowed

    def findings(self, line: str) -> list[str]:
        """Name the kind of every identifying value on ``line`` (empty when it has none).

        The value itself is never repeated: a failing run's log is as public as the repo.
        """
        found = [
            "a home folder named after a real user"
            for m in self.HOME.finditer(line)
            if not self._stand_in_user(m["name"])
        ]
        found += [
            "an IPv4 address outside the stand-in ranges"
            for m in self.IPV4.finditer(line)
            if not self._stand_in_ip(m.group(0))
        ]
        found += [
            "a personal e-mail address"
            for m in self.EMAIL.finditer(line)
            if not self._stand_in_email(m)
        ]
        found += [
            "a real tunnel host name"
            for m in self.TUNNEL.finditer(line)
            if not self._stand_in_host(m.group(0))
        ]
        return found

    def _stand_in_user(self, name: str) -> bool:
        # Empty ("/Users/" in prose) or a placeholder ("<name>", "${USER}", "%USERNAME%", "…").
        return not name[:1].isalnum() or name.lower() in self.STAND_IN_USERS

    def _stand_in_ip(self, text: str) -> bool:
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            return True  # an octet over 255: a version number, not an address
        return text in self._allowed or any(
            address in net for net in self.STAND_IN_NETWORKS
        )

    def _stand_in_email(self, match: re.Match[str]) -> bool:
        domain = match["domain"].lower()
        return (
            match.group(0) in self._allowed
            or domain == self.NOREPLY
            or any(
                domain == d or domain.endswith("." + d)
                for d in self.STAND_IN_EMAIL_DOMAINS
            )
        )

    def _stand_in_host(self, host: str) -> bool:
        return host in self._allowed or "example" in host.lower()


class HashedDenylist:
    """Private words known only by their sha256, matched against every word of a line."""

    TOKEN = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")

    def __init__(self, hashes: frozenset[str]) -> None:
        self.digests = hashes
        self._seen: dict[str, bool] = {}

    @classmethod
    def load(cls, path: Path) -> HashedDenylist:
        """Read one lowercase hex digest per line; ``#`` starts a comment."""
        lines = path.read_text(encoding="utf-8").splitlines()
        return cls(frozenset(line.split("#")[0].strip() for line in lines) - {""})

    @staticmethod
    def candidates(token: str) -> set[str]:
        """The token, each of its words, and each dotted suffix (from its second label on)."""
        found = {token, *filter(None, re.split(r"[._-]", token))}
        labels = token.split(".")
        found.update(".".join(labels[i:]) for i in range(1, len(labels)))
        return found

    def hits(self, line: str) -> bool:
        """Whether any word of ``line`` (lowercased) is on the list."""
        for match in self.TOKEN.finditer(line.lower()):
            for candidate in self.candidates(match.group(0)):
                hit = self._seen.get(candidate)
                if hit is None:
                    digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
                    hit = self._seen[candidate] = digest in self.digests
                if hit:
                    return True
        return False


def _allowlist() -> frozenset[str]:
    lines = ALLOWLIST.read_text(encoding="utf-8").splitlines()
    return frozenset(line.split("#")[0].strip() for line in lines) - {""}


@pytest.fixture(scope="module")
def tracked() -> list[tuple[str, int, str]]:
    if shutil.which("git") is None:
        pytest.skip("git is not installed: the tracked files cannot be listed")
    lines = list(TrackedText(REPO_ROOT).lines())
    if not lines:
        pytest.skip("not a git checkout: the tracked files cannot be listed")
    return lines


def _at(found: list[str]) -> str:
    return "\n  ".join(found)


class TestTheRepoHoldsNoPrivateData:
    def test_no_tracked_line_has_an_identifying_value(self, tracked):
        patterns = GenericPatterns(_allowlist())
        found = [
            f"{path}:{number}: {finding}"
            for path, number, line in tracked
            for finding in patterns.findings(line)
        ]

        assert found == [], (
            "use a stand-in (CLAUDE.md, 'Privacy in public repos'), or list a value that must "
            f"stay in {ALLOWLIST.name} with its reason:\n  {_at(found)}"
        )

    def test_no_tracked_line_has_a_denylisted_word(self, tracked):
        denylist = HashedDenylist.load(HASHES)
        found = [
            f"{path}:{number}" for path, number, line in tracked if denylist.hits(line)
        ]

        # The word itself is never printed: the point of hashing it is that nothing names it.
        assert found == [], (
            f"a private word listed in {HASHES.name} (by its hash) is on these lines; replace it "
            f"with a neutral stand-in:\n  {_at(found)}"
        )

    def test_every_allowlisted_value_is_still_used(self, tracked):
        text = "\n".join(line for _, _, line in tracked)
        stale = sorted(value for value in _allowlist() if value not in text)

        assert (
            stale == []
        ), f"drop these {ALLOWLIST.name} entries, nothing uses them: {stale}"

    def test_the_hash_list_holds_only_sha256_digests(self):
        digests = HashedDenylist.load(HASHES).digests

        assert digests and all(re.fullmatch(r"[0-9a-f]{64}", d) for d in digests)


def _join(*parts: str) -> str:
    """Build a sample at run time, so this file's own lines never hold a flagged value."""
    return "".join(parts)


class TestGenericPatterns:
    @pytest.mark.parametrize(
        "line",
        [
            _join("/Users/", "alice", "/Library"),
            _join("/home/", "alice", "/clippers"),
            _join(r"C:\Users", "\\", "alice", r"\AppData"),
            _join("C:\\\\Users\\\\", "alice", "\\\\AppData"),
            _join("host = '8.8", ".4.4'"),
            _join("100.71", ".1.2"),
            _join("alice", "@", "mail.test.org"),
            _join("https://my-box", ".tail1234.ts.net"),
            _join("my-box", ".ngrok-free.dev"),
        ],
    )
    def test_a_real_looking_value_is_flagged(self, line):
        assert GenericPatterns().findings(line)

    @pytest.mark.parametrize(
        "line",
        [
            "/Users/learner/Library and C:\\Users\\learner\\AppData and /home/someone/x",
            "macOS keeps it under /Users/, and C:\\Users\\<name>\\AppData on Windows",
            "127.0.0.1 0.0.0.0 10.0.0.5 172.17.0.1 192.168.1.40 192.0.2.40 100.64.0.10",
            "the mesh range 100.64.0.0/10, a CIDR rather than a host",
            "version 1.2.300.4 is no address, core/home/layout.py no home folder",
            "pkg==12.8.4.1 and lib_cu12-12.8.4.1-py3-none-any.whl are versions",
            "learner@example.com 1+osirisQdt2810@users.noreply.github.com",
            "<your-domain>.ngrok-free.dev and my-box.example.ts.net",
        ],
    )
    def test_a_stand_in_passes(self, line):
        assert GenericPatterns().findings(line) == []

    def test_an_allowlisted_value_passes(self):
        address = _join("8.8", ".8.8")

        assert GenericPatterns(frozenset({address})).findings(address) == []


class TestHashedDenylist:
    _WORD = "zebracorn"

    @pytest.fixture
    def denylist(self) -> HashedDenylist:
        return HashedDenylist(
            frozenset({hashlib.sha256(self._WORD.encode()).hexdigest()})
        )

    @pytest.mark.parametrize(
        "line",
        [
            "Zebracorn wrote this",
            "profile name='zebracorn'",
            "custom:zebracorn-server",
            "mail.zebracorn.example",
            "ZEBRACORN_HOME=1",
        ],
    )
    def test_the_word_is_found_however_it_is_written(self, denylist, line):
        assert denylist.hits(line)

    @pytest.mark.parametrize("line", ["zebracorns", "a zebra corn", "unzebracorn"])
    def test_a_longer_or_split_word_is_not_the_word(self, denylist, line):
        assert not denylist.hits(line)

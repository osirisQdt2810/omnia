"""The interpreter a runtime's venv is built from: the host's, else a pinned standalone one."""

from __future__ import annotations

import glob
import os
from collections.abc import Callable
from pathlib import Path

from omnia.core.language.i18n import Text, tr
from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.venvs.process import ProcessRunner
from omnia.core.system.native_runtimes.venvs.spec import NativeRuntimeSpec
from omnia.core.system.native_runtimes.venvs.standalone_python import StandalonePython
from omnia.core.system.network.pinned_download import DownloadFeedback

# Windows seam: which names and folders are probed. Tests monkeypatch it to exercise both.
_IS_WINDOWS = os.name == "nt"


# Bootstrap-interpreter preference, BEST FIRST. Native runtime deps (PyTorch, onnxruntime) lag the
# newest CPython by a release or two, so a bleeding-edge interpreter (e.g. 3.14, no wheels yet →
# ``pip install`` fails) is a WORSE choice than an established minor. ``host_python`` uses this
# both as the ``which`` probe-name list AND (via the derived versions below) as the selection
# ranking: a candidate whose minor is listed here ranks by its index (3.13 best … 3.9 last
# established); any minor NOT listed — a too-new 3.14, or whatever generic ``python3``/``python``
# resolves to — ranks AFTER all of these, a last resort used only when no established minor exists.
_PREFERRED_HOST_PYTHONS = (
    "python3.13",
    "python3.12",
    "python3.11",
    "python3.10",
    "python3.9",
)


def _preferred_host_versions() -> tuple[tuple[int, int], ...]:
    """Parse the ``(major, minor)`` versions from ``_PREFERRED_HOST_PYTHONS`` (best first).

    Derived so the probe-name list and the selection ranking never drift; reads the module-level
    tuple by name so tests can monkeypatch ``_PREFERRED_HOST_PYTHONS``.
    """
    versions: list[tuple[int, int]] = []
    for name in _PREFERRED_HOST_PYTHONS:
        major, _, minor = name.removeprefix("python").partition(".")
        versions.append((int(major), int(minor)))
    return tuple(versions)


# Common install locations to glob for a host Python *off* PATH. Anki's app subprocess PATH on
# macOS is minimal (often only ``/usr/bin/python3``, which is 3.9.6 and too old for some runtimes),
# so a user's Homebrew / MacPorts / python.org interpreter won't be on PATH. Globbing these lets
# ``host_python`` still find a suitable interpreter. POSIX-only; Windows has its own list below.
# Tests monkeypatch this to ``()`` to stay hermetic.
_PYTHON_SEARCH_GLOBS = (
    "/opt/homebrew/bin/python3.*",
    "/usr/local/bin/python3.*",
    "/opt/local/bin/python3.*",
    "/Library/Frameworks/Python.framework/Versions/3.*/bin/python3",
    "/usr/bin/python3.*",
)


# The Windows counterpart, as ``(environment variable, pattern under it)``. On Windows ``py`` and
# ``python`` both answer with the NEWEST interpreter, so a runtime with a ceiling (kokoro needs
# < 3.13) could never reach the 3.12 installed beside a 3.13 without looking in the folders the
# installers use: python.org per-user, python.org all-users, and the Python install manager.
# Anchored on environment variables (never a hard-coded drive or user name); tests monkeypatch
# this to ``()`` or point the variables at a temp dir.
_WINDOWS_PYTHON_SEARCH_GLOBS: tuple[tuple[str, str], ...] = (
    ("LOCALAPPDATA", "Programs/Python/Python3*/python.exe"),
    ("ProgramFiles", "Python3*/python.exe"),
    ("LOCALAPPDATA", "Python/pythoncore-3.*/python.exe"),
)


def _within(version: tuple[int, int], spec: NativeRuntimeSpec) -> bool:
    """Whether ``version`` satisfies ``spec``'s ``min_python`` floor and ``max_python`` ceiling."""
    if version < spec.min_python:
        return False
    return spec.max_python is None or version < spec.max_python


class BootstrapInterpreter:
    """Finds the interpreter a runtime's venv is built from (NOT Anki's frozen one).

    The host's best-fitting Python when one is found (PATH names, then common off-PATH install
    folders, each probed for its real version), else the pinned standalone CPython this was
    given (ADR-051). All probing goes through the injected :class:`ProcessRunner`.
    """

    def __init__(
        self,
        runner: ProcessRunner,
        *,
        override: str | None = None,
        standalone: StandalonePython | None = None,
    ) -> None:
        """Args:
        runner: The process seam the candidates are probed through.
        override: An explicit interpreter path that wins unconditionally (mainly tests).
        standalone: The pinned standalone CPython used when no host interpreter fits;
            None means no fallback, and so never the network.
        """
        self._runner = runner
        self._override = override
        self._standalone = standalone

    def host_python(
        self,
        min_python: tuple[int, int] = (3, 9),
        max_python: tuple[int, int] | None = None,
    ) -> str | None:
        """Detect a bootstrap interpreter to create the venv (NOT Anki's frozen one).

        An explicit ``override`` wins unconditionally (an explicit/test choice; no
        version check). Otherwise this discovers candidate interpreters — PATH names via
        ``runner.which`` (preferred minors, then ``python3``/``python``, plus ``py`` on Windows),
        then common off-PATH install locations (see :meth:`_glob_python_candidates`) — probes each
        one's real version, keeps only those ``>= min_python`` (the hard floor), and returns the
        BEST-RANKED.

        Ranking favours an *established* minor over a bleeding-edge one: native deps (PyTorch,
        onnxruntime) lag CPython, so a freshly-released 3.14 with no wheels is worse than 3.13.
        A candidate whose minor is in ``_PREFERRED_HOST_PYTHONS`` ranks by its index there (3.13
        best … 3.9 last); any other minor (a too-new 3.14, or whatever generic ``python3``
        resolves to) ranks after all of them — a last resort. Probing real versions (not
        filenames) is what lets this skip Anki's minimal-PATH ``/usr/bin/python3`` (3.9.6) and
        pick a newer Homebrew/MacPorts/python.org interpreter for a runtime that needs ``>=3.10``.

        Args:
            min_python: Minimum acceptable ``(major, minor)`` (the hard floor).
            max_python: EXCLUSIVE ceiling, or None for none. A candidate at or above it is
                dropped before ranking, so a capped runtime gets the best interpreter it can
                actually install into rather than the best one overall.

        Returns:
            The interpreter path, or None when no candidate fits the bounds.
        """
        if self._override:
            return self._override

        preferred = _preferred_host_versions()
        last_resort = len(preferred)

        def rank(version: tuple[int, int]) -> int:
            try:
                return preferred.index(version)
            except ValueError:
                return last_resort

        # Each entry is (rank, discovery_index, path); discovery order is the tie-breaker so a
        # which-name beats a glob hit at the same minor. Probe each interpreter exactly once.
        qualifying: list[tuple[int, int, str]] = []
        for index, path in enumerate(self._python_candidates()):
            version = self._runner.python_version(path)
            if version is None or version < min_python:
                continue
            if max_python is not None and version >= max_python:
                continue
            qualifying.append((rank(version), index, path))
        if not qualifying:
            return None
        return min(qualifying)[2]

    def _python_candidates(self) -> list[str]:
        """Build the de-duplicated list of host-Python paths to probe (discovery order).

        PATH names (via ``runner.which``) come first, then the off-PATH glob hits (see
        :meth:`_glob_python_candidates`). Paths are de-duplicated (resolving symlinks where cheap)
        while preserving first-seen order. Ordering here is only a tie-breaker — final preference
        is the version ranking in :meth:`host_python`.
        """
        names = [*_PREFERRED_HOST_PYTHONS, "python3", "python"]
        if _IS_WINDOWS:
            names.append("py")
        found = [self._runner.which(name) for name in names]
        raw = [path for path in found if path]
        raw.extend(self._glob_python_candidates())

        candidates: list[str] = []
        seen: set[str] = set()
        for path in raw:
            try:
                key = str(Path(path).resolve())
            except OSError:
                key = path
            if key in seen:
                continue
            seen.add(key)
            candidates.append(path)
        return candidates

    @staticmethod
    def _glob_python_candidates() -> list[str]:
        """Glob common off-PATH install locations for python interpreters.

        Returns the (sorted, de-duplicated) matches for the POSIX ``_PYTHON_SEARCH_GLOBS``, or on
        Windows for ``_WINDOWS_PYTHON_SEARCH_GLOBS`` under each environment variable that is set.
        Tests set both to ``()`` to keep discovery hermetic. Final preference among hits is the
        version ranking in :meth:`host_python`, not this order.
        """
        if _IS_WINDOWS:
            patterns = [
                str(Path(os.environ[var]) / pattern)
                for var, pattern in _WINDOWS_PYTHON_SEARCH_GLOBS
                if os.environ.get(var)
            ]
        else:
            patterns = list(_PYTHON_SEARCH_GLOBS)
        matches: list[str] = []
        for pattern in patterns:
            matches.extend(glob.glob(pattern))
        return sorted(set(matches))

    def resolve(
        self,
        spec: NativeRuntimeSpec,
        feedback: DownloadFeedback | None = None,
    ) -> str:
        """The interpreter ``spec``'s venv is built from: the host's, else the standalone one.

        :meth:`host_python` wins whenever it finds an interpreter inside ``spec``'s bounds.
        Only when it finds none, and this was given a :class:`StandalonePython` whose
        version fits the bounds and which has a pinned build for this platform, is that one
        used — downloaded and unpacked first if this is its first use (ADR-051). Called from
        the install path only, so the download happens on the learner's Install click and never
        on a run path (ADR-015).

        Args:
            spec: The runtime whose bounds the interpreter must satisfy.
            feedback: Where the standalone download reports progress and is polled for
                Cancel; inert when omitted.

        Raises:
            ProviderError: No interpreter fits and there is no usable standalone one, the
                standalone download or unpack failed, or the unpacked interpreter does not run.
        """
        host = self.host_python(spec.min_python, spec.max_python)
        if host is not None:
            return host
        standalone = self._standalone
        if (
            standalone is not None
            and standalone.available()
            and _within(standalone.VERSION, spec)
        ):
            path = standalone.ensure(
                feedback if feedback is not None else DownloadFeedback()
            )
            # Probe before trusting it: a Linux whose glibc is older than the build's, or an
            # antivirus that quarantined the binary, fails here with a sentence rather than
            # later inside `python -m venv` with an exit code.
            if self._runner.python_version(path) is None:
                raise ProviderError(
                    Text(
                        "{name}: the standalone Python {version} does not run on this "
                        "computer. Install Python {version} from python.org, then try again.",
                        "{name}: bản Python độc lập {version} không chạy được trên máy tính "
                        "này. Hãy cài Python {version} từ python.org rồi thử lại.",
                    ).format(name=spec.name, version=standalone.FULL_VERSION)
                )
            return path
        maj, minr = spec.min_python
        needs, install = f">= {maj}.{minr}", f"{maj}.{minr}+"
        if spec.max_python is not None:
            top_maj, top_min = spec.max_python
            needs += f" and < {top_maj}.{top_min}"
            install += f" (below {top_maj}.{top_min})"
        raise ProviderError(
            Text(
                "{name}: needs Python {needs}, but no suitable interpreter was found. "
                "Anki's PATH can be minimal — install Python {install} (python.org) or "
                "ensure it's on PATH, then try again.",
                "{name}: cần Python {needs} nhưng không tìm thấy trình thông dịch nào "
                "phù hợp. PATH của Anki có thể rất tối giản — hãy cài Python {install} "
                "(python.org) hoặc đảm bảo nó nằm trong PATH, rồi thử lại.",
            ).format(name=spec.name, needs=needs, install=install)
        )


class BootstrapFeedback(DownloadFeedback):
    """Forwards a bootstrap download's progress lines to ``ensure_installed``'s callback.

    Cancels when the install it belongs to was given a ``cancelled`` check that says so (the
    omnia-infer row's Cancel); without one it never does, and a download nobody can stop is still
    bounded by its pinned size.
    """

    def __init__(
        self,
        on_progress: Callable[[str], None] | None,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        self._on_progress = on_progress
        self._cancelled = cancelled

    def report(self, message: str) -> None:
        if self._on_progress is not None:
            self._on_progress(tr(message))

    def cancelled(self) -> bool:
        return self._cancelled is not None and self._cancelled()

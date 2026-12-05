"""Moving an omnia-llm 0.3 install to omnia-infer 0.4, once (ADR-010).

omnia-llm 0.3 lived in ``native_envs/omnia_llm``; omnia-infer lives in ``native_envs/omnia_infer``.
A venv is never relocated (its interpreter paths are absolute), so the move builds the new venv
with the pinned omnia-infer, then carries over what the old one fetched and kept — the model
cache, the llama.cpp builds, the token store and logs (``home/{.model-cache,bin,state}``) — and
lets omnia-infer's own ``init`` write the home's config again for the mode the learner had. The
model is kept selected when its file came across whole; a half-finished 0.3 install (no model)
moves what it has and starts with no model. The key the endpoint holds is adopted again with
the admin scope; the old venv is deleted last.

**Safe at every step.** Until the old venv is deleted nothing is lost: a failure after the data
moved puts it back and removes the half-built new venv, so the next Install tries the move again
from the start. A breadcrumb in the new home marks a move under way: if Anki is killed half-way, or
something cannot be put back (a file still held), the new venv is kept with what it holds and the
next run merges the rest into it, never rebuilding the venv over it. The old gateway must not be running (the files would be in use): the facade
checks the port first and postpones the move while another Anki's old gateway answers.

Pure, apart from the manager and CLI it is handed: no ``aqt``/``anki``.
"""

from __future__ import annotations

import contextlib
import errno
import os
import shutil
from collections.abc import Callable
from pathlib import Path

from omnia.core.i18n import Text
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.folder_remover import FolderRemover
from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, SPEC
from omnia.core.runtime.omnia_infer.tools.cli import (
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)
from omnia.core.runtime.omnia_infer.tools.installer import (
    FIRST_MODE,
    Feedback,
    InstallProgress,
    OmniaInferInstaller,
)

_logger = get_logger("omnia_infer")

#: In the new home while a move is under way: what makes an interrupted one finish next time.
_BREADCRUMB = ".moving-from-omnia-llm"

#: What the old home kept that the new one reuses: downloads, builds, tokens and logs. Its
#: ``config.toml`` stays behind: its paths point into the old venv, and ``init`` writes a new one.
_DATA = (".model-cache", "bin", "state")

_NOT_MOVED = Text(
    "Could not move omnia-llm's “{name}” folder (a file may be in use): {reason}",
    "Không chuyển được thư mục “{name}” của omnia-llm (có thể một tệp đang được dùng): "
    "{reason}",
)

#: The token store, inside the moved ``state``: the key step rewrites it (revoke, then adopt).
_TOKENS = Path("state") / "tokens.json"


class LegacyOmniaLlmMigration:
    """Moves omnia-llm 0.3's install (``native_envs/omnia_llm``) to omnia-infer's, once.

    Args:
        manager: The native-runtime manager (venvs and homes).
        installer: Builds the new venv and adopts the key.
        cli: Runs ``capabilities`` and ``init`` in the new venv.
        remover: Deletes the old venv (retrying on Windows while files are released).
    """

    def __init__(
        self,
        manager: NativeRuntimeManager,
        installer: OmniaInferInstaller,
        cli: OmniaInferCli,
        remover: FolderRemover | None = None,
    ) -> None:
        self._manager = manager
        self._installer = installer
        self._cli = cli
        self._remover = remover or FolderRemover()

    def legacy_dir(self) -> Path:
        """Where omnia-llm 0.3's venv is: beside the new one, under its old name."""
        return self._manager.venv_dir(SPEC).with_name(LEGACY_NAME)

    def needed(self) -> bool:
        """Whether there is a move to make, or one to finish.

        An old venv with no new one installed; or a move that began and did not end (Anki
        was killed half-way, or a folder could not be put back): the breadcrumb in the new
        home says so, and the next run merges what is left into it.
        """
        if not self.legacy_dir().is_dir():
            return False
        return not self._manager.is_installed(SPEC) or self._breadcrumb().exists()

    def put_back_unfinished(self) -> bool:
        """Before an uninstall: move an unfinished move's folders back into omnia-llm's venv.

        Returns:
            True when nothing of the learner's is left in the new home (no move under way, or
            every folder went back); False when something could not go back (a file still
            held), and the uninstall must not delete the new home.
        """
        if not self._breadcrumb().exists() or not self.legacy_dir().is_dir():
            return True
        new_home = self._manager.home_dir(SPEC)
        old_home = self.legacy_dir() / "home"
        whole = self._put_back([(new_home / name, old_home / name) for name in _DATA])
        return whole and not any((new_home / name).exists() for name in _DATA)

    def run(
        self,
        *,
        token: str,
        port: int,
        mode: str,
        model: str,
        feedback: Feedback,
        cancelled: Callable[[], bool],
    ) -> tuple[InitReport, list[Path]]:
        """Build the new venv, carry the old data over, set the home up, adopt ``token``.

        Args:
            token: The key to keep (the endpoint's), or a new one.
            port: The gateway's port.
            mode: The mode omnia-llm ran in (``[omnia_llm].mode``).
            model: Its text model (``[omnia_llm].model``), kept when its file came across.
            feedback: Progress for the row.
            cancelled: Cancel: before any data moved it stops at once; after, it puts the
                data back as a failure would.

        Returns:
            What ``init`` wrote, and what of the old venv could not be deleted (a process on
            Windows still held it; reported under the row, removed by a later uninstall).

        Raises:
            InstallCancelledError: Cancel was pressed; the old venv is as it was.
            ProviderError: A step failed; the old venv is as it was (or, where a folder could
                not be put back, the move is left to be finished by the next run).
        """
        self._installer.setup(feedback, cancelled)
        feedback(InstallProgress("moving"))
        new_home = self._manager.home_dir(SPEC)
        new_home.mkdir(parents=True, exist_ok=True)
        moved: list[tuple[Path, Path]] = []
        tokens: _TokenStore | None = None
        try:
            # Before the first move: a run killed from here on is finished by the next one.
            # Inside the boundary: a disk that refuses it removes the new venv (nothing has
            # moved), so the next Install tries the move again rather than a fresh install.
            self._breadcrumb().write_text(
                "moving omnia-llm's files here\n", encoding="utf-8"
            )
            old_home = self.legacy_dir() / "home"
            for name in _DATA:
                if (old_home / name).exists():
                    # Recorded first: a merge that stops half-way is put back too, before
                    # the new venv (and its home) is removed.
                    moved.append((new_home / name, old_home / name))
                    try:
                        _merge_move(old_home / name, new_home / name)
                    except OSError as exc:  # a file in use: said as the step it is
                        raise ProviderError(
                            _NOT_MOVED.format(name=name, reason=str(exc))
                        ) from exc
            present = self._cli.capabilities().models_present if model else frozenset()
            report = self._cli.init(
                mode=mode or FIRST_MODE,
                text=model if model in present else "",
                port=port,
                cancelled=cancelled,
            )
            _check(cancelled)
            feedback(InstallProgress("token"))
            # The store is the learner's (moved in from omnia-llm): kept as it was, so a
            # failure between the revoke and the adopt never leaves their key revoked.
            tokens = _TokenStore.snapshot(new_home / _TOKENS)
            self._installer.replace_token(token)
            _check(cancelled)
        except BaseException:
            if tokens is not None:
                tokens.restore()
            put_back = self._put_back(moved)
            # Only an empty new home may go with its venv: an earlier run's rescued folder,
            # or a file a merge left behind, is the learner's data.
            if put_back and not any((new_home / name).exists() for name in _DATA):
                try:
                    self._manager.uninstall(SPEC)
                except (
                    Exception
                ):  # the failure (or Cancel) being raised is the one to tell
                    _logger.exception(
                        "omnia_infer: removing the half-moved venv failed"
                    )
            # Otherwise something stays in the new home: the venv and its breadcrumb are
            # kept (a reinstall's ``venv --clear`` would delete the home), and the next run
            # merges the rest into it.
            raise
        left = self._remover.remove(self.legacy_dir())
        # Last: killed while the old venv is removed, the next run finishes removing it.
        self._breadcrumb().unlink(missing_ok=True)
        _logger.info(
            "omnia_infer: moved omnia-llm's install (%d folder(s)); %s",
            len(moved),
            "its venv is removed" if not left else f"{len(left)} path(s) were left",
        )
        return report, left

    def _breadcrumb(self) -> Path:
        """The file that says a move into the new home began and has not ended."""
        return self._manager.home_dir(SPEC) / _BREADCRUMB

    @staticmethod
    def _put_back(moved: list[tuple[Path, Path]]) -> bool:
        """Move every recorded folder back; False when one could not be (a file still held).

        Never raises: the failure that started the rollback is the one to report.
        """
        whole = True
        for source, target in reversed(moved):
            try:
                _merge_move(source, target)
            except OSError:
                _logger.exception("omnia_infer: could not put %s back", source.name)
                whole = False
        return whole


def _check(cancelled: Callable[[], bool]) -> None:
    """Stop with :class:`InstallCancelledError` once Cancel was pressed."""
    if cancelled():
        raise InstallCancelledError()


def _merge_move(source: Path, target: Path) -> None:
    """Move ``source`` to ``target``; into it, child by child, when ``target`` exists already.

    A rename within one ``native_envs`` folder: no copy, so a model of gigabytes moves at once.
    A file ``target`` already has is kept and the source's copy left where it was; a source that
    is not there (a move recorded before it began) moves nothing.
    """
    if not source.exists():
        return
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.replace(source, target)
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            # ``native_envs`` linked across drives: a copy, then the source removed.
            shutil.move(str(source), str(target))
        return
    if source.is_dir() and target.is_dir():
        for child in list(source.iterdir()):
            _merge_move(child, target / child.name)
        with contextlib.suppress(OSError):  # a file both had stays behind in it
            source.rmdir()


class _TokenStore:
    """A token store's bytes before the key step, to put back if the move fails after it."""

    def __init__(self, path: Path, content: bytes | None) -> None:
        self._path = path
        self._content = content

    @classmethod
    def snapshot(cls, path: Path) -> _TokenStore:
        """What ``path`` holds now (None: there is no store yet)."""
        return cls(path, path.read_bytes() if path.is_file() else None)

    def restore(self) -> None:
        """Write the store back as it was; never raises (a rollback must go on)."""
        try:
            if self._content is None:
                self._path.unlink(missing_ok=True)
            else:
                self._path.write_bytes(self._content)
        except OSError:
            _logger.exception("omnia_infer: the token store could not be restored")

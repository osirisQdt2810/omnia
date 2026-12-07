"""The web clipper: cloned and handed to Chrome's "Load unpacked" (:class:`WebExtensionInstaller`).

A browser extension cannot be installed programmatically (Chrome blocks it), so an install clones
the repo, puts the folder on the clipboard, and opens a local finish-install page in the Chrome
profile the user actually uses. Chrome will not open ``chrome://extensions`` from the command
line either (it drops the URL), which is why that page exists.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import quote

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t
from omnia.plugins.intelligence.smart_notes.clippers.install.commands import (
    CommandRunner,
    InstallError,
    Progress,
)
from omnia.plugins.intelligence.smart_notes.clippers.install.source import (
    ClipperSource,
)
from omnia.plugins.intelligence.smart_notes.clippers.integrations import Integration

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.clippers.chrome import ChromeProfile

# The extension page Reload opens. It carries ?omnia-reload=1, which the clipper answers by
# reloading itself and reopening Settings (see that repo's options.js / background.js).
_WEB_OPTIONS_PAGE = "src/options.html"


class WebExtensionInstaller:
    """Takes the web clipper as far as Chrome allows, and reloads it where it is loaded."""

    def __init__(
        self,
        source: ClipperSource,
        runner: CommandRunner,
        *,
        platform: str,
        token_provider: Callable[[], str],
    ) -> None:
        """Args:
        source: The clones directory the extension is loaded from.
        runner: The subprocess seam.
        platform: ``sys.platform``, or a test's override.
        token_provider: The loopback token handed to the extension in the Reload URL (see
            :class:`~.installer.ClipperInstaller`); ``""`` omits it.
        """
        self._source = source
        self._runner = runner
        self._platform = platform
        self._token_provider = token_provider

    def install(self, integration: Integration, progress: Progress) -> None:
        """Take the user as far as Chrome allows, and say where the last step is.

        Chrome has closed every route to installing an unpacked extension programmatically —
        measured on Chrome 151/152, not assumed: ``--load-extension`` is ignored, and while the
        DevTools ``Extensions.loadUnpacked`` command does load one, it is SESSION-ONLY (nothing
        is recorded in the profile, so it is gone at the next restart). A CRX outside the Web
        Store is refused. So the final click is the user's, and the job here is to leave them
        one paste away from it rather than in a file manager wondering what to do.

        It cannot even open ``chrome://extensions`` for them: Chrome drops a ``chrome://`` URL
        given on the command line and opens the new-tab page instead (see
        :mod:`~omnia.plugins.intelligence.smart_notes.clippers.install_page`). So what gets
        opened, in the right profile, is a local page carrying the folder, the address, and the
        steps.
        """
        src = self._source.clone_or_update(integration, progress)
        self._copy_to_clipboard(str(src))
        profile = self._chrome_profile()
        page = self._write_install_page(integration, src, profile)
        progress(
            t(
                "Opening the finish-install page in your '{profile}' profile. Go to "
                "chrome://extensions, turn on Developer mode, click 'Load unpacked', and paste "
                "the path (already copied): {path}",
                "Đang mở trang hoàn tất cài đặt trong profile '{profile}' của bạn. Vào "
                "chrome://extensions, bật Developer mode, bấm 'Load unpacked', rồi dán đường "
                "dẫn (đã được sao chép): {path}",
                profile=profile.name,
                path=src,
            )
            if profile
            else t(
                "Opening the finish-install page. Go to chrome://extensions, turn on "
                "Developer mode, click 'Load unpacked', and paste the path (already copied): "
                "{path}",
                "Đang mở trang hoàn tất cài đặt. Vào chrome://extensions, bật Developer mode, "
                "bấm 'Load unpacked', rồi dán đường dẫn (đã được sao chép): {path}",
                path=src,
            )
        )
        self._open_chrome(page.as_uri() if page else None, profile)
        self._source.write_marker(src)

    def _write_install_page(
        self,
        integration: Integration,
        source: Path,
        profile: Optional[ChromeProfile],
    ) -> Optional[Path]:
        """Write the finish-install page next to the clone; None when it cannot be written.

        Beside the clone rather than inside it: the folder is about to be handed to "Load
        unpacked", and an extension directory should contain the extension and nothing else.
        """
        from omnia.plugins.intelligence.smart_notes.clippers.install_page import (
            render_install_page,
        )

        path = self._install_page_path(integration)
        try:
            path.write_text(
                render_install_page(source, profile.name if profile else ""),
                encoding="utf-8",
            )
        except (
            OSError
        ):  # a page we cannot write must not fail an install that succeeded
            return None
        return path

    def _install_page_path(self, integration: Integration) -> Path:
        """Where an install writes (and a later Reload looks for) the finish-install page.

        One definition because two features depend on the same file: the install opens it, and
        a Reload that finds nothing loaded points the user back at it.
        """
        return self._source.clones_dir / f"{integration.key}-finish-install.html"

    def _chrome_profile(self) -> Optional[ChromeProfile]:
        """The Chrome profile to INSTALL into, or None when it cannot be determined.

        Deliberately still the last-used one: an install has to choose a single profile, and
        the one Chrome is sitting in is the only defensible choice. Finding an EXISTING
        install is the opposite problem — see :meth:`_chrome_profiles`.
        """
        return next(iter(self._chrome_profiles()), None)

    def _chrome_profiles(self) -> list[ChromeProfile]:
        """Every Chrome profile, preferred first — the profiles a lookup must search."""
        from omnia.plugins.intelligence.smart_notes.clippers.chrome import (
            chrome_profiles,
        )

        try:
            return chrome_profiles(self._platform)
        except Exception:  # reading Chrome's files is best-effort, never a crash
            return []

    def _copy_to_clipboard(self, text: str) -> None:
        """Put ``text`` on the clipboard so 'Load unpacked' is a paste, not a hunt.

        Best-effort and silent on failure: a missing clipboard tool must not fail an install
        whose real output is the cloned folder.
        """
        try:
            if self._platform == "darwin":
                self._runner.run_stdin(["pbcopy"], text)
            elif self._platform.startswith("win"):
                self._runner.run_stdin(["clip"], text)
            else:
                self._runner.run_stdin(["xclip", "-selection", "clipboard"], text)
        except Exception:
            pass

    def _open_chrome(
        self,
        url: Optional[str],
        profile: Optional[ChromeProfile] = None,
        *,
        executable: Optional[str] = None,
    ) -> None:
        """Open ``url`` in Chrome — in ``profile`` when one could be identified.

        Chrome numbers profile directories in creation order and shows an unrelated display
        name, so on a machine with several profiles the plain "open Chrome" shortcuts land in
        whichever one Chrome picks. ``--profile-directory`` is the only way to say which, and
        it needs Chrome's real executable: ``open -a`` / ``start chrome`` take a URL but not
        Chrome's own flags.

        ``url`` is None when the page could not be written; Chrome is still raised on the right
        profile, since the progress message carries the steps either way.
        """
        from omnia.plugins.intelligence.smart_notes.clippers.chrome import (
            chrome_executable,
        )

        if executable is None and profile is not None:
            executable = chrome_executable(self._platform)
        if executable and profile is not None:
            argv = [executable, f"--profile-directory={profile.directory}"]
            self._runner.spawn([*argv, url] if url else argv)
            return
        if url is None:  # nothing to open and no profile to aim at
            return
        if self._platform == "darwin":
            self._runner.spawn(["open", "-a", "Google Chrome", url])
        elif self._platform.startswith("win"):
            self._runner.spawn(["cmd", "/c", "start", "chrome", url])
        else:
            self._runner.spawn(["google-chrome", url])

    def launch(self, integration: Integration) -> str:
        """Reload the extension wherever it is loaded, and show its Settings.

        Chrome gives an outside process no way to reload an unpacked extension — a ``chrome://``
        URL is dropped from the command line and DevTools ``loadUnpacked`` is session-only — but
        it does open an extension's OWN page. So this opens the clipper's options page with
        ``?omnia-reload=1``, and the extension does the rest: that page stores a flag, calls
        ``chrome.runtime.reload()``, and the fresh service worker reopens Settings.

        The id cannot be hard-coded. An unpacked extension with no manifest ``key`` gets an id
        derived from its path, so it differs per machine and has to be read out of the profile
        Chrome recorded it in — and NOT only out of the last-used one. A user whose Chrome is
        sitting in "Default" while the clipper runs in "Profile 3" was told a running extension
        was not loaded, and pointed at a button that is not on screen in that state. So the
        search walks every profile (preferred first, so the working case is unchanged), Chrome
        is opened on the profile that actually has it, and failing that the message names the
        page and the folder that finish the job.
        """
        from omnia.plugins.intelligence.smart_notes.clippers.chrome import (
            chrome_executable,
            locate_extension,
        )

        # Resolved ONCE and handed to _open_chrome, which would otherwise sweep the same
        # candidate paths again for the same click.
        executable = chrome_executable(self._platform)
        if executable is None:
            raise InstallError(
                Text(
                    "Google Chrome is not installed on this machine, so there is nothing to "
                    "reload. The Omnia Web Clipper is a Chrome extension.",
                    "Máy này chưa cài Google Chrome, nên không có gì để nạp lại. Omnia Web "
                    "Clipper là một tiện ích của Chrome.",
                )
            )
        profiles = self._chrome_profiles()
        if not profiles:
            raise InstallError(
                Text(
                    "Could not tell which Chrome profile to use. Open Chrome once, then try "
                    "again.",
                    "Không xác định được nên dùng profile Chrome nào. Hãy mở Chrome một lần, "
                    "rồi thử lại.",
                )
            )
        source_dir = self._source.dir(integration)
        located = locate_extension(
            profiles,
            name=integration.name,
            source_dir=source_dir,
            platform=self._platform,
        )
        if located is None:
            raise InstallError(self._not_loaded_message(integration, profiles))
        # The token rides along with the reload. The extension cannot read the token file the
        # desktop clipper uses, and asking a user to copy a secret by hand to make a button work
        # is a step most will not complete; the page stores it and strips it from its own URL.
        url = f"chrome-extension://{located.extension_id}/{_WEB_OPTIONS_PAGE}?omnia-reload=1"
        token = ""
        try:
            token = (self._token_provider() or "").strip()
        except Exception:  # a token we cannot read must not stop a reload
            get_logger("smart_notes").exception(
                "clipper: could not read the lookup token"
            )
        if token:
            url += f"&omnia-token={quote(token, safe='')}"
        self._open_chrome(url, located.profile, executable=executable)
        return t(
            "Reloading in Chrome profile {profile}…",
            "Đang nạp lại trong profile Chrome {profile}…",
            profile=repr(located.profile.name),
        )

    def _not_loaded_message(
        self, integration: Integration, profiles: list[ChromeProfile]
    ) -> str:
        """Explain that nothing was found, and name something the user can act on NOW.

        The state this fires in is "installed and up to date": the install button reads "Up to
        date" and is disabled, so telling the user to click Set up… names a control that is not
        on their screen. What IS available is the finish-install page the install already wrote
        and the cloned folder itself, so the message hands over both, plus the profiles that
        were searched — the fastest way for a user to spot that they loaded it into a profile
        Chrome has since forgotten.
        """
        # Display names collide routinely (Chrome's own defaults are "Person 1", "Person 2",
        # and users rename by account — three of the reporting machine's profiles are
        # "personal"), so a bare name list cannot tell the user WHICH one Chrome forgot. The
        # directory is the disambiguator, shown only when it adds information.
        checked = ", ".join(
            f"{p.name} ({p.directory})" if p.name != p.directory else p.directory
            for p in profiles
        )
        page = self._install_page_path(integration)
        folder = self._source.dir(integration)
        if not page.is_file():
            return Text(
                "{name} is not loaded in any of your Chrome profiles (searched: {checked}). "
                "Load it once and Reload will work from then on: in Chrome open "
                "chrome://extensions, turn on Developer mode, click 'Load unpacked' and pick "
                "{folder}.",
                "{name} chưa được nạp trong profile Chrome nào của bạn (đã tìm: {checked}). "
                "Hãy nạp nó một lần, từ đó Nạp lại sẽ chạy: trong Chrome mở "
                "chrome://extensions, bật Developer mode, bấm 'Load unpacked' rồi chọn "
                "{folder}.",
            ).format(name=integration.name, checked=checked, folder=folder)
        return Text(
            "{name} is not loaded in any of your Chrome profiles (searched: {checked}). "
            "Load it once and Reload will work from then on: in Chrome open "
            "chrome://extensions, turn on Developer mode, click 'Load unpacked' and pick "
            "{folder}. The same steps, with copy buttons, are on the page this add-on wrote: "
            "paste {page} into Chrome's address bar.",
            "{name} chưa được nạp trong profile Chrome nào của bạn (đã tìm: {checked}). "
            "Hãy nạp nó một lần, từ đó Nạp lại sẽ chạy: trong Chrome mở "
            "chrome://extensions, bật Developer mode, bấm 'Load unpacked' rồi chọn "
            "{folder}. Các bước này, kèm nút sao chép, có trên trang add-on đã tạo: dán "
            "{page} vào thanh địa chỉ của Chrome.",
        ).format(
            name=integration.name, checked=checked, folder=folder, page=page.as_uri()
        )

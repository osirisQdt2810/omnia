"""One-click installer for the companion clippers, driven from the Integrations tab.

Two install kinds (see
:class:`~omnia.plugins.smart_notes.integration.external.integrations.Integration`):

* ``"desktop"`` — clone the repo → create a build venv from a real host Python (NOT Anki's frozen
  interpreter) → ``pip install`` its deps + PyInstaller → run ``build.py --no-install`` (which builds
  into ``dist/`` and, on macOS, ad-hoc-signs the bundle with the STABLE bundle-identifier
  requirement, but does NOT install) → install the built app into a per-platform location (macOS
  ``/Applications``, Windows ``%LOCALAPPDATA%\\Programs``, Linux ``~/.local/share``) → open it (which
  then prompts for the OS permissions). Replaces the whole manual "make a venv, pip install, python
  build.py, install, open, grant" flow with one click. It is a genuinely long job (hundreds of MB + a
  PyInstaller freeze), so callers run :meth:`install` OFF the Qt main thread and surface ``progress``.
* ``"web"`` — a browser extension can't be installed programmatically (Chrome blocks it), so this
  clones the repo, puts the folder on the clipboard, and opens a local finish-install page in the
  Chrome profile the user actually uses. Chrome will not open ``chrome://extensions`` from the
  command line either (it drops the URL), which is why that page exists.

Everything is cross-platform (macOS / Windows / Linux): git + venv + pip + build.py are the same
everywhere, and the venv python and install location branch on ``platform``. The installer is the
single owner of installation (``build.py`` is run with ``--no-install``) so it controls both the
location it opens and the copy tool: macOS copies with ``ditto`` to preserve the code signature
``build.py`` applied (that signature is what keeps Accessibility / Input-Monitoring grants across
rebuilds); Windows/Linux copy with :func:`shutil.copytree`. Reinstalling later pulls + rebuilds;
:meth:`status` compares the installed commit (recorded in an ``.omnia-installed`` marker) against
the remote ``main`` HEAD so the button can offer Install / Upgrade / Up-to-date.

The orchestration is pure of Anki/Qt and takes an injected :class:`CommandRunner` + host-python +
clones dir (and an optional ``install_root``), so it unit-tests with a fake runner (no real
git/pip/network) and installs under a temp dir instead of the real ``/Applications``.

- ``installer``: :class:`ClipperInstaller`, the facade, and the :class:`IntegrationInstaller`
  each install kind implements.
- ``desktop``: :class:`DesktopAppInstaller`, the desktop clipper.
- ``web``: :class:`WebExtensionInstaller`, the web clipper.
- ``source``: :class:`ClipperSource`, the clone and its install marker.
- ``commands``: :class:`CommandRunner`, the subprocess seam, and :class:`InstallError`.
"""

from omnia.plugins.smart_notes.integration.external.installer.commands import (
    CommandRunner,
    InstallError,
    Progress,
    SubprocessCommandRunner,
)
from omnia.plugins.smart_notes.integration.external.installer.desktop import (
    DesktopAppInstaller,
)
from omnia.plugins.smart_notes.integration.external.installer.installer import (
    ClipperInstaller,
    IntegrationInstaller,
)
from omnia.plugins.smart_notes.integration.external.installer.source import (
    ClipperSource,
)
from omnia.plugins.smart_notes.integration.external.installer.web import (
    WebExtensionInstaller,
)

__all__ = [
    "ClipperInstaller",
    "ClipperSource",
    "CommandRunner",
    "DesktopAppInstaller",
    "InstallError",
    "IntegrationInstaller",
    "Progress",
    "SubprocessCommandRunner",
    "WebExtensionInstaller",
]

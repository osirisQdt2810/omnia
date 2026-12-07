"""The page the web-clipper install lands on, because Chrome refuses to open its own.

Chrome silently DROPS any ``chrome://`` URL passed on the command line and opens the new-tab
page instead. Measured on Chrome 152, macOS 15.6 and Windows 11, every spelling: with and
without the trailing slash, ``--new-window``, ``--app=``, and ``chrome://settings/`` as a
control. An ``https://`` or ``file://`` URL in the same position opens normally, so this is a
scheme filter, not a launch bug — and it means "we opened the extensions page for you" is a
promise the installer cannot keep.

What it CAN do is open a local page in the right profile. So the install writes this one: the
folder to load, a button that copies it, the address to paste, and the three steps in order.
That leaves the user one paste from the end instead of on a blank tab wondering what happened.

Pure: builds a string from a path and a profile name. No Anki, no Qt, no filesystem.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from omnia.core.language.i18n import Text, language, t, tr

#: What the user must paste into the address bar. Chrome blocks a LINK to it from a page just
#: as it blocks the command line, so this is text with a copy button, not an ``<a href>``.
EXTENSIONS_URL = "chrome://extensions/"

_PAGE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{
    font: 15px/1.6 -apple-system, "Segoe UI", system-ui, sans-serif;
    margin: 0; padding: 48px 24px; background: #f6f7f9; color: #1c1e21;
  }}
  @media (prefers-color-scheme: dark) {{
    body {{ background: #16181c; color: #e8eaed; }}
    .card {{ background: #202226 !important; box-shadow: none !important; }}
    code {{ background: #2b2e33 !important; }}
  }}
  .card {{
    max-width: 640px; margin: 0 auto; background: #fff; border-radius: 12px;
    padding: 32px 36px; box-shadow: 0 1px 3px rgba(0,0,0,.12);
  }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  p.lead {{ margin: 0 0 28px; color: #5f6368; }}
  ol {{ margin: 0; padding-left: 22px; }}
  li {{ margin-bottom: 18px; }}
  code {{
    background: #eef0f3; border-radius: 6px; padding: 3px 7px;
    font: 13px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace;
    word-break: break-all;
  }}
  button {{
    font: inherit; font-size: 13px; cursor: pointer; margin-left: 8px;
    border: 1px solid #c7cad1; background: #fff; color: inherit;
    border-radius: 6px; padding: 3px 10px;
  }}
  button:hover {{ background: #eef0f3; }}
  .note {{ margin-top: 26px; font-size: 13px; color: #5f6368; }}
  .hint {{ display: block; margin-top: 8px; font-size: 13px; color: #5f6368; }}
  kbd {{
    display: inline-block; border: 1px solid #c7cad1; border-bottom-width: 2px;
    border-radius: 5px; padding: 1px 6px; margin: 0 1px; background: #fff;
    font: 12px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; color: #202124;
  }}
</style>
</head>
<body>
<div class="card">
  <h1>{heading}</h1>
  <p class="lead">{lead}</p>
  <ol>
    <li>{copy} <code id="omnia-url">{url}</code>
        <button data-copy="omnia-url">{copy}</button>
        {paste}</li>
    <li>{developer_mode}</li>
    <li>{load_unpacked}<br>
        <code id="omnia-path">{path}</code>
        <button data-copy="omnia-path">{copy}</button>
        <span class="hint">{reach}</span></li>
  </ol>
  <p class="note">{note}</p>
</div>
<script>
// What gets copied is READ BACK OUT OF THE DOM, never baked into a JS string literal: a
// Windows path is full of backslashes, and one inside a naive literal is a broken escape
// that takes the script down and with it the only buttons on the page.
function flash(button) {{
  var was = button.textContent;
  button.textContent = {copied};
  setTimeout(function () {{ button.textContent = was; }}, 1500);
}}
// file:// is a secure context in Chrome, so the async clipboard API is normally available;
// this is for the browser, or the policy, where it is not.
function fallback(text, button) {{
  var area = document.createElement("textarea");
  area.value = text;
  document.body.appendChild(area);
  area.select();
  try {{ document.execCommand("copy"); flash(button); }} catch (e) {{ /* nothing left to try */ }}
  document.body.removeChild(area);
}}
document.querySelectorAll("button[data-copy]").forEach(function (button) {{
  button.addEventListener("click", function () {{
    var text = document.getElementById(button.getAttribute("data-copy")).textContent;
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(
        function () {{ flash(button); }},
        function () {{ fallback(text, button); }}
      );
    }} else {{
      fallback(text, button);
    }}
  }});
}});
</script>
</body>
</html>
"""


#: How to reach a folder the platform's file picker will not show you by browsing.
#:
#: Every one of these paths is inside a hidden directory: macOS marks ``~/Library`` hidden, so
#: it is simply absent from Chrome's open panel — and the panel's sidebar offers a "Library"
#: that is the SYSTEM ``/Library``, a different folder with no Anki2 in it, which is where
#: someone following the path in this page lands and concludes the install failed. Linux hides
#: ``~/.local`` the same way. Windows shows the folder, but typing beats clicking there too.
_REACH_HINT = {
    "darwin": Text(
        "In that window press <kbd>&#8984;</kbd><kbd>&#8679;</kbd><kbd>G</kbd>, paste the "
        "path, then press Enter. macOS hides your <code>Library</code> folder, so browsing "
        "to it will not work &mdash; and the <code>Library</code> in the sidebar is a "
        "different one.",
        "Trong cửa sổ đó, nhấn <kbd>&#8984;</kbd><kbd>&#8679;</kbd><kbd>G</kbd>, dán đường "
        "dẫn rồi nhấn Enter. macOS ẩn thư mục <code>Library</code> của bạn nên duyệt tới đó "
        "sẽ không được &mdash; và mục <code>Library</code> ở thanh bên là một thư mục khác.",
    ),
    "win32": Text(
        "In that window, paste the path into the address bar at the top and press Enter.",
        "Trong cửa sổ đó, dán đường dẫn vào thanh địa chỉ ở trên cùng rồi nhấn Enter.",
    ),
    # Anything else: say what to do without claiming anything about a file picker we have never
    # seen, or about where the folder sits on a system we do not know.
    "other": Text(
        "If that window does not show the folder, paste the path into it directly &mdash; "
        "most file pickers accept a typed or pasted path.",
        "Nếu cửa sổ đó không hiện thư mục, hãy dán thẳng đường dẫn vào &mdash; hầu hết hộp "
        "chọn tệp đều nhận đường dẫn gõ hoặc dán vào.",
    ),
    "linux": Text(
        "In that window press <kbd>Ctrl</kbd><kbd>L</kbd>, paste the path, then press Enter. "
        "The folder is inside a hidden <code>.local</code>, so browsing to it will not work.",
        "Trong cửa sổ đó, nhấn <kbd>Ctrl</kbd><kbd>L</kbd>, dán đường dẫn rồi nhấn Enter. "
        "Thư mục nằm trong <code>.local</code> bị ẩn nên duyệt tới đó sẽ không được.",
    ),
}


def _reach_hint(platform: str) -> str:
    """The hint for ``platform``, or a neutral one where we cannot know the file picker.

    The neutral branch is not decoration: the Linux text asserts the folder "is inside a hidden
    ``.local``", which is false on a platform we have not thought about, and a wrong reason is
    worse than none when it is the only instruction on the page.
    """
    if platform.startswith("win"):
        return tr(_REACH_HINT["win32"])
    if platform.startswith("darwin"):
        return tr(_REACH_HINT["darwin"])
    if platform.startswith("linux"):
        return tr(_REACH_HINT["linux"])
    return tr(_REACH_HINT["other"])


def render_install_page(
    extension_dir: str | Path,
    profile_name: str = "",
    platform: str | None = None,
) -> str:
    """Return the HTML for the "finish the install" page.

    Args:
        extension_dir: The cloned folder the user must pick in "Load unpacked".
        profile_name: The Chrome profile this page was opened in, when it is known. Named in
            the page because a user with eight profiles needs to see WHICH one is about to get
            the extension — installing into the wrong one is the failure this whole path exists
            to avoid.
        platform: ``sys.platform`` override (for tests). Decides how the page says to REACH the
            folder, which the path alone does not answer: it lives somewhere the file picker
            hides, so a reader who tries to browse to it finds nothing and stops.

    Returns:
        A complete, self-contained HTML document (no external assets: it is loaded over
        ``file://``, where a missing stylesheet would just render as nothing).
    """
    lead = t(
        "Chrome does not allow an extension to be installed from outside the Web Store, so "
        "the last step is yours. It takes about ten seconds.",
        "Chrome không cho cài tiện ích từ ngoài Web Store, nên bước cuối là của bạn. Chỉ mất "
        "khoảng mười giây.",
    )
    note = (
        t(
            "This page opened in your <strong>{profile}</strong> profile &mdash; the one "
            "Chrome used last. The extension will be installed there.",
            "Trang này mở trong profile <strong>{profile}</strong> của bạn &mdash; profile "
            "Chrome dùng gần nhất. Tiện ích sẽ được cài vào đó.",
            profile=html.escape(profile_name),
        )
        if profile_name
        else t(
            "The extension is installed into whichever Chrome profile this page is open in.",
            "Tiện ích được cài vào profile Chrome đang mở trang này.",
        )
    )
    return _PAGE.format(
        lang=language(),
        title=t(
            "Finish installing the Omnia Web Clipper",
            "Hoàn tất cài Omnia Web Clipper",
        ),
        heading=t(
            "Almost there &mdash; one manual step",
            "Sắp xong &mdash; còn một bước làm tay",
        ),
        copy=t("Copy", "Sao chép"),
        copied=json.dumps(t("Copied", "Đã sao chép")),
        paste=t(
            "and paste it into the address bar above, then press Enter.",
            "rồi dán vào thanh địa chỉ ở trên, sau đó nhấn Enter.",
        ),
        developer_mode=t(
            "Turn on <strong>Developer mode</strong> (top-right of that page).",
            "Bật <strong>Developer mode</strong> (góc trên bên phải trang đó).",
        ),
        load_unpacked=t(
            "Click <strong>Load unpacked</strong> and pick this folder:",
            "Bấm <strong>Load unpacked</strong> rồi chọn thư mục này:",
        ),
        lead=lead,
        note=note,
        url=html.escape(EXTENSIONS_URL),
        path=html.escape(str(extension_dir)),
        reach=_reach_hint(sys.platform if platform is None else platform),
    )

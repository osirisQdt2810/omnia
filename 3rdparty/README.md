# Omnia's companion projects (`3rdparty/`)

This directory hosts the **companion capture tools** for Omnia, and **omnia-infer**, the local
model server Omnia installs and talks to (its client is vendored from the pinned release). Each is an independent project
tracked here as a **git submodule** — so its own history, issues, and releases live in its own
repository, and Omnia only pins the exact commit it was verified against.

| Submodule | What it is | How you capture | Repo |
| --------- | ---------- | --------------- | ---- |
| [`omnia-web-clipper`](omnia-web-clipper) | Chrome/Chromium MV3 extension | Double-click a word (floating **"+"**) or right-click a phrase on any web page | <https://github.com/osirisQdt2810/omnia-web-clipper> |
| [`omnia-infer`](omnia-infer) | Self-hosted models behind one OpenAI-compatible address | Not a clipper: Omnia's local model server (**AI settings → Local models**) | <https://github.com/osirisQdt2810/omnia-infer> |
| [`omnia-desktop-clipper`](omnia-desktop-clipper) | Standalone PyQt6 tray app (macOS/Windows/Linux) | Global hotkey on the selection in **any** app, or screen-region **OCR** for non-selectable text | <https://github.com/osirisQdt2810/omnia-desktop-clipper> |

Both send the captured **word/phrase + surrounding context** into your running Anki through the
[AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on, tagged so that Omnia's
**Smart Notes** feature auto-generates the rest of the card. Each is installed and set up on
**Tools → Omnia → AI → Features → Clippers**. Neither is part of the Python add-on itself
— they talk to Anki over the local network — which is why they live here as submodules rather than
inside `src/omnia/`.

## Working with the submodules

```bash
# Fresh clone of Omnia, including the clippers:
git clone --recurse-submodules <omnia-repo-url>

# Existing clone that predates the submodules (or after pulling a submodule bump):
git submodule update --init --recursive

# Update a clipper to its latest upstream main and pin the new commit in Omnia:
git submodule update --remote 3rdparty/omnia-web-clipper
git add 3rdparty/omnia-web-clipper && git commit -m "chore: bump web-clipper submodule"
```

Full install, configuration, and usage instructions live in **each submodule's own `README.md`**.

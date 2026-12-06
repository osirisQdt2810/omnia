# Daily Workflow

Quick reference for working on **Omnia** (a pluginized Anki add-on) with Claude Code.

---

## First-time setup (once)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/requirements-dev.txt
pre-commit install            # installs git hooks into .git/hooks/
```

Verify hooks:
```bash
pre-commit run --all-files    # dry run on everything
```

---

## Start a session

```bash
cd <repo root>
claude
```

Inside Claude Code, run `/resume` to read JOURNAL.md and get oriented.

---

## The build/verify loop (host venv — no container)

```bash
pytest tests/ -vv                 # logic tests (Anki stubbed via tests/conftest.py)
pre-commit run                    # Black + Ruff + isort + hygiene on staged files
mypy src/omnia                    # types (manual; strict; not a commit gate yet)
```

Manual testing in real Anki:
```bash
python -m scripts.packaging.install_addon   # assemble src/omnia + data into the local Anki addons21/
# then launch Anki and open Tools → Omnia
```

Build a distributable:
```bash
python -m scripts.packaging.build_addon     # -> dist/omnia.ankiaddon
```

---

## Guide screenshots (`scripts/dev/guide_shots`)

The pictures in `docs/guidance/<slug>/images/` and `docs/samples/<id>/images/` come from a real
Anki on a throwaway profile, never from the maintainer's own Anki, collection or `user_files`.
One JSON shot list per guide (`scripts/dev/guide_shots/lists/<guide>.json`, a sample's guide is
`samples-<id>.json`) declares the synthetic notes, the features switched on, and each picture.

```bash
python -m scripts.dev.guide_shots --check                    # parse every list (no Anki)
python -m scripts.dev.guide_shots                            # every list, EN+VI, light+dark
python -m scripts.dev.guide_shots --guides voice-answer      # one guide (or several)
python -m scripts.dev.guide_shots --langs en --themes light  # a quick pass while editing a list
python -m scripts.dev.guide_shots --guides auto-flip --publish   # copy passing pictures into docs/
```

- **Runs on the host venv**; it starts Anki's own interpreter for the shooting
  (`~/Library/Application Support/AnkiProgramFiles/.venv/bin/python` on macOS; override with
  `--anki-python` or `OMNIA_ANKI_PYTHON`). Anki runs `offscreen` (no window, no focus taken) with
  `--disable-gpu`, on a scratch base folder in the system temp dir, beside a running Anki (its
  own single-instance key). A real Anki base folder is refused.
- **Output**: `build/guide-shots/<repo path>` (git-ignored), then a table of every picture with
  its size and pixels. Exit code 1 if any picture failed. `--publish` copies only the passing
  ones into `docs/` and never stages them: review them, then `git add` by path.
- **Names**: `NN-<step>[.vi][.dark].png` (`p…`/`o…` for the pronunciation / omnia-infer
  sub-pages; plain names such as `settings-home` for the index). A shot showing no Omnia text
  lists `"langs": ["en"]`.
- **Budget**: 100 KB and 960 px wide per picture, 15 MB in total, enforced by
  `tests/scripts/dev/guide_shots/image/test_budget.py` on every harness-named picture in
  `docs/`. Over it: crop (`"crop": "card"`, `"bar"`, or `{"selector": "...", "pad": 16}`).
- **Deterministic**: fixed window sizes (settings 920×680, main window 960×720), US-English
  locale, stable card ids, transitions off, looping animations held at their first frame,
  Auto Flip's ring held by `freeze_countdown`, and a stdlib PNG encoder. A re-run changes a file
  only when the interface did (`tests/scripts/dev/guide_shots/driver/test_camera.py` checks a
  render twice where Anki's interpreter exists; it skips on CI).
- **Canned services**: the microphone records silence; speech-to-text "hears" the `speak` step's
  transcript (with per-word probabilities for the Pronunciation check); text and TTS answer
  from a script. They are registered only for reviewer shots, so panes list the real providers.
- **Privacy check**: a picture whose text shows an IPv4 address, the home folder or the user
  name fails; replace such text with `"mask": [["<selector>", "<placeholder>"]]`.
- **Shot list vocabulary**: surfaces `settings` (`pane`: a plugin id, `settings:AI`,
  `omnia:sync`, `omnia:assistant`, `sample:<id>`, or `overview`), `guide` (`pane` + `tab`),
  `reviewer` (`cards`: note keys), `dialog` (`auto_flip_deck`). Steps: `wait`, `js`, `wait_for`,
  `click` (each with `"in": "page" | "frame" | "bar"`), and on the reviewer `show_answer`,
  `type`, `enter`, `answer`, `menu`, `record`, `speak`, `pronunciation`, `freeze_countdown`.
  `ShotListParser` (`scripts/dev/guide_shots/shot_list/parser.py`) is the full schema.
- **Debugging a list**: `--keep` keeps the scratch Anki (`anki.log`, `report.json`, the base
  folder); `--cdp 9333` exposes its webviews to Chrome DevTools while it runs.
- Settings-pane pictures depend on the settings UI on `main`: re-shoot after a UI PR merges.

---

## Subagent workflow (ENABLED — all on Opus 4.8)

For non-trivial features/refactors:
1. **Explore** (built-in) — locate the relevant seams, plugins, tests.
2. **planner** — produce the plan (files, signatures, edge cases). No code.
3. **coder** — implement the plan + tests directly; validate with the tooling.
4. **reviewer** — solution-architecture review (abstraction, reuse, cohesion, coupling) +
   correctness, conventions, tests.
5. **debugger** — only when a test/run fails; root-cause + minimal fix.

Skip the flow for small tasks (<~20 lines) or obvious fixes — do them directly.

---

## Pre-commit details

`.pre-commit-config.yaml` runs on **staged files only**:
- trailing-whitespace, check-yaml, check-json, check-added-large-files (>5MB)
- isort (profile=black) → Black → Ruff (`--fix`)

mypy is intentionally **not** a commit gate yet (the package is not fully typed for
`strict`); run it manually / in CI as typing is filled in.

Never run `black .` / `ruff check .` / `mypy .` at the repo root — only on changed files
(see CONVENTIONS.md → "Convention Enforcement on Existing Code"). Do NOT lint the
vendored `src/omnia/vendor/` tree or any untracked reference checkouts.

---

## End a session

Run `/daily-wrap` to append today's summary to JOURNAL.md. After a large feature, also add
an entry to FEATURE_LOG.md.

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

Inside Claude Code, read JOURNAL.md (newest on top) to get oriented.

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

## How to cut a release

Merging a PR releases nothing. A release is cut from a version tag and bundles every PR merged
since the previous `v*` tag.

1. **Pick the version** `x.y.z`, higher than the newest `v*` tag (`git tag -l 'v*' --sort=-v:refname | head -1`).
2. **Update the release notes**, the "New in x.y.z" section of `docs/changelog.md`, and
   `docs/ankiweb.md`, the AnkiWeb listing sent with every upload, when what it says changed (its
   Markdown has no tables; its pictures are read from `main`). Land that through a normal PR first.
3. **Tag `v<x.y.z>` on main**, on a commit that is already on `origin/main`:
   `git fetch origin && git tag vX.Y.Z origin/main`.
4. **Push the tag** from your machine: `git push origin vX.Y.Z`. The Release workflow
   (`.github/workflows/release.yml`) then builds `omnia.ankiaddon` from the tagged commit
   (stamping the tag as the version Anki shows), creates one GitHub release named after the tag
   whose notes list the PRs merged since the previous tag, and uploads that same file to AnkiWeb.

The workflow refuses a tag that is not `v<x.y.z>` or not on main. To re-run it for a tag that
already exists, use **Run workflow** on the Release workflow with the tag as input — that also
re-publishes to AnkiWeb, so do not run it for an older tag by mistake.

---

## Guide screenshots (`scripts/dev/guide_shots`)

The pictures in `docs/guidance/<slug>/images/` and `docs/samples/<id>/images/` come from a real
Anki on a throwaway profile, never from the maintainer's own Anki, collection or `user_files`.
One JSON shot list per guide (`scripts/dev/guide_shots/lists/<guide>.json`, a sample's guide is
`samples-<id>.json`) declares the synthetic notes, the features switched on, and each picture.

```bash
python -m scripts.dev.guide_shots --check                    # parse every list (no Anki)
python -m scripts.dev.guide_shots                            # every list, EN+VI, light
python -m scripts.dev.guide_shots --guides voice-answer      # one guide (or several)
python -m scripts.dev.guide_shots --langs en --themes light  # a quick pass while editing a list
python -m scripts.dev.guide_shots --guides auto-flip --publish   # copy passing pictures into docs/
python -m scripts.dev.guide_shots --lists scripts/dev/guide_shots/examples --guides sync  # an example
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
- **Light only**: the guides publish light pictures (dark ones for every guide would not fit
  the budget), so `--themes` defaults to `light`. The in-app guide draws a picture's `.dark`
  sibling in Anki's dark theme when one is published (`GuideCatalog.dark_variant`).
- **Budget**: 100 KB and 960 px wide per picture, 15 MB in total, enforced by
  `tests/scripts/dev/guide_shots/image/test_budget.py` on every harness-named picture in
  `docs/`. Over it: crop (`"crop": "card"`, `"bar"`, or `{"selector": "...", "pad": 16}`).
- **Deterministic**: fixed window sizes (settings 920×680, main window 960×720, Add 900×640,
  Browser 960×640), US-English locale, stable card and note ids, transitions off, looping
  animations held at their first frame, Auto Flip's ring held by `freeze_countdown`, and a stdlib
  PNG encoder. Every shot starts from its list's configuration (the live config files are put
  back before each shot, so a switch a step clicked never leaks into the next picture). A re-run
  changes a file only when the interface did (`tests/scripts/dev/guide_shots/driver/test_camera.py`
  checks a render twice where Anki's interpreter exists; it skips on CI).
- **Canned services**: the microphone records silence (Voice Answer's and the speech
  playground's). Every registered provider is shadowed on every shot (same name, models and
  voices in the panes; its answers come from the shot's script), so a Run test, a re-check model,
  an Auto-detect voice or the Assistant never reach a network or a download. Outside the settings
  window the canned providers are also registered and routed. `heard` / `speak` say what speech
  models hear (the take; `recheck`: a stronger model; `voice`: the synthetic voice of "Is it me or
  the model?"; `fit`: how well the take fits a candidate the Scoring model weighs, as a share of
  what was heard, `{"pounce": 0.63}`, through the canned scorer put in place of omnia-infer's);
  `llm_reply` says what the text model writes (by `match` on the prompt).
- **The windows that make notes** (`"surface": "maker", "dialog": "add_film" | "add_tapes"`): the real window, whose film,
  stills and tapes come from `driver/fixtures/media/making` (openly licensed, credited there); the step `film` has one
  found, `width` sets the window's.
- **Photographs in a picture**: `"colours": 128` draws it with that many colours, its flat ones kept exactly. A still of a
  film then costs a third of the bytes.
- **No fixed port is taken**: whatever asks for one in a scratch Anki gets a free one, so the maintainer's own Anki keeps
  8766 and 8767.
- **Each list starts as the run did**: the note types, samples, settings and collection config of the
  list before it are gone, so a picture is the same whether its list runs alone or with the others.
- **Cards a sample no longer ships** (Step-through, Conversation View): `"samples_at": "<commit>"` reads the
  list's samples from the repository's history; Omnia around the card is today's.
- **Names are checked without Anki**: `tests/scripts/dev/guide_shots/shot_list/test_loader.py` fails a list that
  names a field, card template, setting (`[data-key=…]`), command or pane the app no longer has. What a page
  shows while it runs is seen only by shooting: run every list before a release.
- **Fakes** (`"fakes"` on the list or a shot): `runtimes` (Native runtimes shown installed:
  `speech`, `kokoro`, `piper`, `viettts`, `audio`), `omnia_infer` (`running`, `stopped`, `idle`,
  `not_installed`; a placeholder address and key), `tailscale` (`not_installed` by default,
  `not_connected`, `connected`), `sharing` (the Sync pane opens with sharing on; no socket),
  `server_job` (`idle` by default, `fetching`, `done`: the setup job of the canned omnia-infer
  server that answers every endpoint's Models & mode row). The Sync pane's ID and access code are
  canned too (the same on every machine, no real address). No request reaches the network during
  a shot: omnia-infer's `/capabilities`, `/setup`, `/settings` and `/models` are answered by the
  canned server and anything else fails as offline.
- **Privacy check**: a picture whose text shows an IPv4 address, the home folder or the user
  name fails; replace such text with `"mask": [["<selector>", "<placeholder>"]]`.
- **Shot list vocabulary**: surfaces `settings` (`pane`: a plugin id, `settings:AI`,
  `omnia:sync`, `omnia:assistant`, `sample:<id>`, or `overview`; optional `cards` for a pane that
  reads the collection), `guide` (`pane` + `tab`), `reviewer` (`cards`: note keys), `dialog`
  (`auto_flip_deck`), `main` (`screen`: `decks` or `overview`, optional `cards`), `add` (`note`:
  the note typed into the Add window, not added), `browser` (`cards`). Steps everywhere: `wait`,
  `js`, `wait_for`, `click` (each with `"in": "page" | "frame" | "bar" | "toolbar"`), `heard`,
  `llm_reply`; on the reviewer `show_answer`, `type`, `enter` (a typed answer needs `enter`),
  `answer`, `menu` (one of Omnia's commands by its shortcut, listed in Tools or not, or by its English
  label there, so one list serves EN and VI), `record`, `speak`, `pronunciation`, `recheck`, `probe`, `retake` (the panel's ↻ Try
  again: a new take of its `transcript`), `say`,
  `freeze_countdown`; in settings `ask` (the Assistant: `question`, `reply` with `[S1]`/`[F]`/`[C]`
  markers, `send`, `pause_after`, `provider`, `model`) and `sync_connect` (`inventory`, `check`);
  in the Browser `select` and `context_menu` (`action`: a name, or its EN and VI names as a
  list); in Add `wait_filled`. Any step argument may be an `{"en": …, "vi": …}` pair, read in each
  picture's language (a question and its answer, a typed prompt). A dialog, message
  box (Anki's `askUser`/`showInfo` included) or menu a step opens is shown instead of run
  modally; `"crop": "opened"` frames the last one (or a window such as the Browser opened from
  the Assistant). A sample a list installs is finished as its Install button finishes it (tools,
  Memory Stages roles, Voice Answer fields). Qt formats numbers per shot language (`8.00` / `8,00`);
  the offscreen screen is 1920×1200, so no dialog is squeezed. Notes may carry `memory` (FSRS `stability`,
  `recall`, `difficulty`: a review due today at that recall; FSRS is on for that list) or be
  `suspended`; a list may name its `deck` (`name`, `description`) and `collection_config` keys
  (Smart Notes' rules live in `omnia:smart_notes`; a row with `"tools": []` generates nothing, so
  leave `tools` out). A list's own note types last for its shots (a same-named one with other
  fields in the same run is refused); a crop may keep only its first `height` pixels. `ShotListParser`
  (`scripts/dev/guide_shots/shot_list/parser.py`) is the full schema.
- **Examples**: `scripts/dev/guide_shots/examples/` holds working lists for every surface, step
  and fake (Add window ✨, Browser batch and menus, the Assistant flow, Sync, forged memory, the
  Pronunciation check's verdict and re-check, the playground, omnia-infer running, Grading
  Status in a corner). Borrow shots from them into a guide's own list; `--lists` runs them.
- **Grading Status at 960 px**: on the answer side the bottom bar has no room for its label
  (the four answer buttons take it); give that shot `"config": {"grading_status": {"position":
  "top_right"}}`. The question side fits in the bar.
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
- private-denylist (local): blocks a commit whose added lines or message hold a word from the
  git-ignored `archive/private-denylist.txt` (absent elsewhere, so it passes there). It reads the
  message at the commit-msg stage, which `pre-commit install` sets up from the config's
  `default_install_hook_types`; re-run `pre-commit install` once on an existing clone.

mypy is intentionally **not** a commit gate yet (the package is not fully typed for
`strict`); run it manually / in CI as typing is filled in.

Never run `black .` / `ruff check .` / `mypy .` at the repo root — only on changed files
(see CONVENTIONS.md → "Convention Enforcement on Existing Code"). Do NOT lint the
vendored `vendor/` tree or any untracked reference checkouts.

---

## End a session

Append today's summary to JOURNAL.md if the day's work matters later. After a large feature, also add
an entry to FEATURE_LOG.md.

## PR description format (MANDATORY — all repos, since 2026-08-14)

Every PR body uses `.github/pull_request_template.md`: **Context → Content / Changes → Test
Plan** (with `### Test Details` and `### Test Output / Feature Demonstration`), then the
repo's own checklist. GitHub pre-fills it in the web UI, but **`gh pr create --body` bypasses
the template**, so when opening a PR from the CLI, fill the template explicitly:

```bash
# Start FROM the template so no section is ever dropped
sed -e 's/^<!--.*-->$//' .github/pull_request_template.md > /tmp/pr-body.md   # then fill it in
gh pr create --base main --title "…" --body-file /tmp/pr-body.md
```

Rules for filling it:
- **Never quote the requester verbatim in Context — paraphrase.** Whatever language a request
  arrives in (and it is often Vietnamese), the PR states the *problem* in the author's own
  English words: what was wrong, for whom, and why it mattered. Do not paste the original
  message into `Context`, not even as a blockquote or an "original request" aside. A PR is a
  permanent public artefact read by people who were not in the conversation; a pasted chat
  message is context they cannot use, and it drags the conversation's register into the
  repository's. The same applies to ADRs, FEATURE_LOG entries and commit messages — see
  **Documentation Language** above, which this is a specific case of.
- **Never delete a heading.** A section that truly does not apply gets `N/A — <reason>`, not a
  silent removal; the CI `pr-body` check fails a PR missing any required heading.
- **Test Output is evidence, not a claim.** Paste the actual `pytest` tail, the lint result,
  the CDP/manual-run output, or a screenshot. "Tests pass" on its own is not a test plan.
- The checklist at the bottom is where the recurring bugs live (ADR-010 config compatibility,
  cross-platform vendoring, `core/*` blast radius) — answer it, don't tick it blindly.

## CI: the review gate and the Tech debt issue (all repos, since 2026-12-13)

Every repo's PR pipeline calls the shared review (`.github/workflows/reusable-pr-review.yml`)
and, after a merge, the shared Tech debt action (`.github/actions/tech-debt`); both live only in
omnia (shared workflows carry the `reusable-` prefix), and the other repos pin them by commit SHA.
- **The chain is `REVIEW_CHAIN=cubic,coderabbit,openrouter,groq,gemini,off`** (a repo variable on
  all 4 repos; also the default when it is empty): the hosted bots first, then the model APIs.
  `cubic` is asked on demand (its automatic reviews are off): the gate posts `@cubic-dev-ai
  review this pull request` once per head and waits up to 15 minutes (`cubic-wait-minutes`)
  for Cubic's review of that head; P0/P1 are Critical/Major (a finding Cubic rates ≤ 4
  confident counts as Minor), and a Critical/Major Cubic finding blocks only after the
  verifier and a second provider's confirmation (posted on its thread); when no second
  provider can answer, it keeps blocking (fail safe). If Cubic does not
  answer, the entry falls through with the reason. `coderabbit` is awaited as before.
  `openrouter` (a `:free` model), `groq` (`openai/gpt-oss-120b`) and `gemini` (Gemini Flash,
  AI Studio) are free model reviewers, each its own entry with its own parser and
  severity words (`review_gate/sources/models/providers/`). The first that can review posts ONE PR review
  per head with inline comments (a re-run on the same head reuses it; a later head reviews only
  the files changed since) and a summary naming the provider and model. Its unresolved
  Critical/Major threads block exactly like CodeRabbit's; Minor/Trivial go to Tech debt with
  their source. An entry falls through on its own (no key, a 429/quota/token limit, a 5xx, a
  timeout, malformed output after a retry) and the gate report lists each entry's reason.
  Keys: the secrets `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` (repo secrets,
  `secrets: inherit`); the maintainer's local copies live in the git-ignored `.secrets/`.
  Optional model overrides: the repo variable `REVIEW_MODELS`
  (`gemini=<id>,groq=<id>,openrouter=<id>:free`), passed by each caller as `review-models`.
  Each entry packs as many files per request as its context and per-minute token limit allow
  (`CONTEXT_TOKENS`, `TOKENS_PER_MINUTE`, `MAX_TOKENS` on each provider class: Gemini about
  200k tokens a request, Groq about 5k, OpenRouter 60k) and paces its requests to that limit;
  a quota 429 that names a short delay (a header, or Gemini's "Please retry in 41s" in the body)
  is waited for. Limits per entry and head: 8 requests, 6 minutes (action inputs
  `llm-max-requests`, `llm-max-minutes`). An entry that stops part-way (cap, time budget,
  quota) posts what it reviewed and hands the rest to the next model entry of the chain; the
  decisions merge (BLOCKING wins) and the gate's `source` names them all (`gemini+groq`); the
  report's **Source** line also names every model source with findings on the PR, even one
  that raised them on an earlier head (`openrouter+groq`). The
  report's **Coverage** line says "Reviewed X of Y files (by gemini: a, groq: b)", and each
  model review lists the files it covered and those it left. Files no model entry covered are
  listed under "Not reviewed" and the verdict reads `APPROVE (partial review)`; it does not
  block (the `verdict` output stays `APPROVE`), and the next head's review includes them. Lock,
  vendored, generated, golden/fixture and binary files are skipped. Fixing a model finding: push the fix,
  then resolve its thread (the model does not resolve its own threads).
- **How to add a reviewer.** The gate's reviewers are classes under
  `.github/actions/review-gate/review_gate/sources/`, one per chain id, each following the
  `ReviewSource` template (`review()` = `fetch` → `parse` → `normalise` → `conclude`):
  subclass `HostedBotSource` for a bot that posts its own review (trigger it if needed, wait,
  read its threads and bodies; see `hosted/cubic/`), or `ModelSource` for a model API the gate
  calls and posts for (endpoint, default model, key variable, budgets, parser; see
  `models/providers/`). Set `NAME` (the id), `LABEL` and `SEVERITIES` (its labels → Critical,
  Major, Minor, Trivial), decorate the class with `@register`, add tests under the mirrored
  `tests/scripts/ci/review_gate/sources/` path, and add the id to `REVIEW_CHAIN`. Nothing else
  changes: the registry discovers the module, and the verifier, the adjudication, the report
  and the Tech debt export work on every source. If its findings live in threads, add its
  `SourceThread` subclass to `SourceThreads.KINDS` (`sources/threads.py`) so the recheck, the
  comment rounds and Tech debt read them.
- **Precision guards (the free models are mostly false positives).** Every model finding must
  quote the exact code it criticises; the gate drops one whose quote is not in the file near its
  line (whitespace ignored), or that calls a backticked symbol or the tests missing when the head
  has them, as unverifiable. A Critical/Major finding blocks only when a second provider of the
  chain confirms it at review time; unconfirmed, it is posted as Minor (Tech debt) with a note,
  and with no second provider available it stays blocking. Requests carry the current files
  around the hunks and a preamble (today's date, Python 3.10–3.13 all released, never claim a
  version unreleased or a symbol missing unchecked) at temperature 0. The report's
  **Precision** footer counts, per source, findings unverifiable, unconfirmed, ruled not a
  defect and fixed, to tune the chain's order. Adjudication replies say what was judged ("the
  finding is not a real defect" / "the finding still stands"), one reply per finding, edited
  rather than reposted, and reused across heads while the code there and the replies are
  unchanged.
- **Resolving a blocker is not a fix.** A resolved Critical/Major model or Cubic thread counts as
  cleared only when a commit after the finding changed the lines it flagged (GitHub marks
  the thread outdated, the file is gone, or the diff touched the lines or their hunk; an open
  thread whose code changed stops blocking too, and a reply round resolves it), or an independent model, a different provider of the chain from the one that
  raised it, judges it `invalid` from the finding, the author's reply and the current code
  (`review_gate/adjudication/`). Otherwise it keeps blocking and the report says why
  ("resolved without a fix; adjudicator groq says valid: …", or no adjudicator available
  because of quota); the verdict is posted as a reply on the thread and reused by re-runs on the
  same head. **Agents must fix a Critical/Major blocker (push the change, then resolve), or
  reply with the reasoning and leave it for adjudication: never just resolve it**, least of all
  on their own PR.
- **Review rounds without a push** (`review-rounds.yml` → `reusable-review-rounds.yml`,
  `review_gate/rounds/`; the owner, members and collaborators only, never a bot): a reply on a
  model reviewer's thread (e.g. "false positive: …") is judged at once by another provider;
  `invalid` resolves the thread with the reason, `valid` keeps it open (reopens it) and says
  why. `/review` re-reviews the head in full (the same-head cache ignored), `/adjudicate`
  re-judges every resolved-without-fix blocker. Each then re-runs the head's pipeline gate job
  (and so the verdict and Auto-merge). The `automerge` label re-runs only Auto-merge once the
  run finished: the pipeline no longer starts on `labeled`, and only a new push cancels a
  pipeline run (a same-head event queues), so the PR list shows no cancelled suite.
- **Auto-merge rechecks the threads** (`python -m review_gate.recheck`) right before merging when
  the verdict came from an entry that reads threads, so a Critical/Major thread reopened after
  the gate still stops the merge.
- **The gate blocks only Critical/Major** CodeRabbit findings: an unresolved thread, or one listed
  only in the newest review body ("Outside diff", a large review's "Major comments: N" section,
  where CodeRabbit keeps only Critical inline, or an architecture finding; it has no thread to
  resolve, so it blocks until a
  review of a later commit no longer lists it). Body-only entries with no severity never block;
  the report lists them, and its "Open findings" line counts everything still open. The gate
  posts one report comment per head commit (a re-run on the same head edits it); older heads'
  reports are minimised as outdated.
- **Non-blocking findings go to the repo's "Tech debt" issue automatically** after each merge:
  open CodeRabbit Minor/Trivial/Nitpick threads, its body-only findings (labelled `Outside diff
  (no severity)` or `Actionable (no severity)` when they carry none; dropped when a thread holds
  the same finding), and the Claude review's non-blocking notes, one checklist line each with a
  stable `td:<id>`, in a new issue comment per merged PR ("From #N (title): k items"); the issue
  body is an index of those comments. Items whose file is gone from the default branch are
  ticked as obsolete; a box ticked by hand stays ticked; a closed finding that comes back on a
  newer PR is added again as a recurrence with a new id.
- **Each PR fixes the open items in the files it touches**, plus at most about 3 small others, and
  lists them in its body as `Fixes td:<id>` (one per line); the merge ticks them. The PR's sticky
  "Tech debt" comment lists them; before pushing, `python -m scripts.dev.tech_debt_touched` does.
- **Open a cleanup PR when more than 30 items are open.**

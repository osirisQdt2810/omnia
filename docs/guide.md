# Omnia — User Guide

A walkthrough of every feature, written to be followed in order on a machine with **no Omnia
installed**. It assumes nothing about the repository: everything here is done from AnkiWeb and
from Omnia's own settings dialog.

Tested on Windows 11 with Anki 25.09+. macOS and Ubuntu differ only where marked.

---

## 0. Before you start

### What "a clean machine" means

If you have used Omnia before, three things live outside the add-on folder and are **not**
removed when you uninstall it:

| Thing | Where | Removed by uninstall? |
|---|---|---|
| Feature settings (enabled plugins, per-plugin options) | inside `collection.anki2` | **No** |
| Provider settings + API keys | `user_files/config/` in the add-on folder | Yes |
| Desktop Clipper app | `%LOCALAPPDATA%\Programs\Omnia Desktop Clipper` | No — separate app |

The first row matters: your feature settings survive a reinstall and come straight back. That is
usually what you want — but it does mean a reinstall is **not** a way to get a clean slate
(§2.3).

### Back up your keys first

Provider keys live in the add-on folder and **are destroyed by an uninstall**. Copy this folder
somewhere safe before removing anything:

```
%APPDATA%\Anki2\addons21\<omnia-id>\user_files\config\
```

It contains `providers.toml` and a `.secrets\` folder holding one file per key. Restoring is
just copying it back (§8.4).

---

## 1. Install from AnkiWeb

1. Close Anki completely.
2. Open <https://ankiweb.net/shared/info/726991726> in a browser.
3. Note the **code** on that page (it is the number in the URL: `726991726`).
4. Start Anki → **Tools → Add-ons → Get Add-ons…**
5. Paste `726991726` → **OK**.
6. Restart Anki when prompted.

You should now see **Tools → Omnia** in the menu bar. That single entry is the whole UI.

> **Downloading the `.ankiaddon` file instead.** The AnkiWeb page has a Download button. If you
> use it, install with **Tools → Add-ons → Install from file…** and pick the downloaded
> `.ankiaddon`. Same result; the code method is fewer steps and gets updates automatically.

### Checking it loaded

**Tools → Add-ons** should list *Omnia — All-in-One Toolkit*. If it is greyed out or missing,
see §8.1.

---

## 2. The settings dialog

### 2.1 Opening it

**Tools → Omnia**. The window has a **sidebar** on the left listing every feature, grouped by
category, and opens on the **Overview**: every feature as a row with a line saying how it is set
up, and its switch. Pick a feature (in the sidebar, or its row) to open its **page**; Escape goes
back to the Overview. The window reopens on the page you were last on.

**Search settings** at the top of the sidebar (Ctrl+F, ⌘F on macOS) finds a feature or a setting by
its name and opens it, with the setting's row highlighted. The **EN | VI** switch is at the foot of
the sidebar. While a page with a **Save** button of its own (Note Maintenance, Memory Stages, Smart
Notes, a default model in the AI settings) has unsaved changes, the switch takes you to that page
and asks you to save or revert them first, so they are not lost.

| Category | Features |
|---|---|
| Reviewing | Auto Flip, Audio Speed, Memory Stages |
| Grading | Answer Grading, Overdue Guard (and the **Settings** window: Grading Status, Display Interval) |
| AI | Smart Notes, Phrase Check (and **Features**: the **Clippers** page, §5) |
| Editing | Note Maintenance |
| Progress | Cultivation |
| General | Word Lookup |

The **Sample Library** is not a feature: it is the library of note types Omnia designs, with no
switch, and opens from **Samples** in the sidebar, under **Samples & study**: one item, whose pane
lists every sample; the sample you open is nested under it. A feature made for one sample's note
type (Conversation View, for Interview Speaking) is a *note type feature*: it is turned on per
note type in that sample's pane, or added to any installed sample's note type from **Features**,
at the right of the **Samples & study** heading, rather than in the sidebar.

**Clippers** is a page rather than a feature: it has no switch. It opens from **Features**, at the
right of the **AI** heading, as a tab of the AI features. It holds everything about the companion
clippers (§5): installing each one, the connection service they reach Anki through (Word Lookup)
and its port, and a panel per clipper with four switches (look words up, new notes with Smart
Notes, regenerate from the lookup panel, fix a phrase), each showing or hiding one of that
clipper's buttons, with what it needs under it: the lookup settings, the Smart Notes toggle, and
the deck and note type a fixed phrase is saved to.

The **AI** category also lists **Settings**, after its features. It opens the window where every
AI feature's providers, keys, usage and local engines are set (§3). It belongs to no feature, so
it works with all of them switched off.

The **Grading** category lists **Settings** in the same way. It opens the Grading settings window,
with one tab per setting that is not a feature of its own:

- **Grading Status**: the reviewer label that says which features will grade a card, and why —
  show or hide it, its corner, icon only.
- **Display Interval**: the *interval: X* label on the answer side (§4.2) — show it, its colour,
  and whether card templates get the number.

They explain or show what the grading features do rather than being one of them, so they have no
page and no switch of their own. A change on a tab is saved as you make it.

A setting that only matters while a switch is on is greyed until you turn that switch on; its
value is kept.

### 2.2 How features work

Each feature has a **switch**: on its Overview row, and at the top right of its page, with its
state written beside it.

- Every feature is **off until you flip its switch**. Flipping takes effect immediately — no
  restart. So does flipping it back, which is the fastest way to isolate a feature that is
  misbehaving. A feature that is off can still be set up; its page says it is off.
- A feature's **page** holds its options. What you get depends on the feature:

| Feature | Its page holds |
|---|---|
| Auto Flip, Answer Grading, Overdue Guard, Audio Speed, Voice Answer, Phrase Check | Its options, grouped — each change is saved as you make it |
| Smart Notes, Note Maintenance, Memory Stages, Cultivation | A button that opens a window of their own (**Open Smart Notes…**, …) |
| Word Lookup | No page of its own: its port and what each clipper searches and shows are on the **Clippers** page (§5) |

A change on a page, or on a tab of the Grading settings window, is **saved as you make it** — half a
second after the last one — and the feature takes it up at once. A message at the bottom says what
was saved, with **Undo** to take it back (also Ctrl+Z, ⌘Z on macOS, while you are not typing in a
box). Ctrl+S (⌘S) saves at once. A value the feature cannot accept is not saved: the page says why
above its settings, and the next change tries again. The windows a feature opens for itself (Smart
Notes, Note Maintenance, Memory Stages…) keep their own **Save**, because what is in them changes
together: Smart Notes says *Unsaved changes* beside its Save while something waits. In the AI
**Settings** window, Omnia's default provider and model are saved together, from a bar that appears
under them once one is picked.

Some pages open with a **preview** of what the feature does, drawn as it looks in the reviewer and
redrawn as you change its settings: Auto Flip's timeline and countdown ring, and Overdue Guard's
grade path for an example card (pick its interval, how late it is and the button pressed). The
Grading settings window has one on each tab: Grading Status' label on a card, and Display
Interval's label on Anki's answer bar in its light and dark themes, with how well the colour reads.
Each setting has one line of help; a setting with more to say has an **ⓘ** after its name, which
shows the rest on hover, focus or click. A number shows its unit
in its box (*3.0 s*, *7 days*, *70%*, *0.8×*), and one that can be switched off (*Never*) has a
switch beside it. Closing the window, by its Close button, its title bar or Esc, saves a change
still waiting first.

Smart Notes' panel is the largest, and has its own **⚙ Options** modal inside it (§4.8) — which
is why its settings are two levels deep rather than one. Its providers and keys are not in
there: they are in **Settings** (§3), shared with every other AI feature.

### 2.3 Starting from a clean slate

Feature settings live in your collection, not in the add-on folder, so **reinstalling does not
reset them**, and there is no one-click reset. To start genuinely clean, untick every feature
and clear the options you changed, by hand, before you begin.

Practically this rarely matters: an unticked feature is inert. It matters when you are trying to
reproduce what a new user sees.

---

## 3. Connecting an AI provider

Only **Smart Notes** (§4.8) and the clippers need this. Every other feature works with no
account and no network.

### 3.1 Where keys are entered

Keys, like every other provider setting, are in the **Settings** window:

```
Tools → Omnia → AI → Settings → 🔑 Keys
```

**Settings** is in the sidebar, under **AI**. Smart Notes has a
shortcut to the same window: **⚙ Options → Settings ↗**. See
[Settings](guidance/ai-settings/README.md).

The page shows **three built-in cards** — Gemini · AI Studio, Gemini · Vertex AI, OpenRouter —
plus one card for each endpoint you add (§3.3). Each has its own fields and a link: to its
console for a built-in card, and to the guide for connecting a server for an endpoint.
OpenRouter's card also shows a live credit balance.

Keys are written to `user_files/config/.secrets/`, one file per key, never into your collection
and never into the collection sync.

### 3.2 Gemini · Vertex AI (service-account JSON)

Vertex does not use a simple API key. Its card has four fields:

| Field | Type | Notes |
|---|---|---|
| Project ID | text | Leave blank to read it from the JSON |
| Location | text | e.g. `us-central1` |
| **Service-account JSON** | **file picker** | This is the import |
| Access token (optional) | secret | Only for short-lived tokens; normally leave empty |

**To import:** click the file field, pick the service-account `.json` you downloaded from the
Google Cloud Console, and leave *Project ID* blank so it is read from the file. Then set
*Location* to the region your models are enabled in.

The $300 free credit and your quotas live in the GCP Console — Omnia deliberately does not
claim to show them, because they are not readable from a service-account key.

### 3.3 The other providers

| Provider | What it needs | Console |
|---|---|---|
| Gemini · AI Studio | API key | <https://aistudio.google.com/app/apikey> |
| OpenRouter | API key | <https://openrouter.ai/settings/credits> |

Those two, **plus Vertex (§3.2), are the built-in LLM providers**. The Keys page has three
built-in cards plus one per endpoint you add, and the Text subtab's dropdown offers the same
names.

> **A server of your own, or any other OpenAI-compatible service:** add it as an endpoint. In
> **🔑 Keys**, type a name and press **Add endpoint**. On its card fill in **Base URL** and
> **API key**, press **↻ Load models**, pick a **Text model**, and press **Save**: the boxes are
> filled from the list, but nothing is kept until you save. See
> [Self-hosted models](guidance/local-server/README.md). OpenAI itself has no card of its own:
> add it the same way with the Base URL `https://api.openai.com/v1`, or edit `[llm.openai]` in
> `user_files/config/providers.toml` by hand.

**Settings** has five tabs. Knowing which does what saves a lot of hunting:

| Subtab | What you set there |
|---|---|
| **Text** | The active **LLM** provider and its text model |
| **Image** | The active **image** provider and its model |
| **Sound** | The active **TTS** provider and its voice |
| **🔑 Keys** | Credentials for every provider (§3.1) |
| **Local models** | Optional local engines: Piper, VietTTS and the MP3 audio codec |

Do not skip **Image** if you generate picture fields — it is a first-class rule kind alongside
text and TTS, with its own provider and model.

These set the *defaults*. Each individual rule row can override the provider and model for
itself (§4.8).

Smart Notes' own **⚙ Options** modal has three tabs, **General**, **Tools** and **Advanced**,
and a **Settings ↗** button that opens this window on **🔑 Keys**. **Advanced** also points to the
**Clippers** page, where the clippers are installed and set up.

### 3.4 Text-to-speech

TTS is configured in **Settings → Sound**, separately from the LLM. The dropdown
offers six, and **five of them need no account at all**:

| Voice provider | Key needed? | Notes |
|---|---|---|
| **Edge TTS** | No | Free Microsoft voices; the best quality you can get without an account |
| **Google Translate TTS** | No | Free; pick a language rather than a named voice. Fine for vocabulary |
| **Piper** | No | Fully offline. Downloads a voice model on first use |
| **VietTTS** | No | A local open-source server — good Vietnamese, but you run the server |
| **Kokoro** | No | Natural English voices, offline once set up — see [Kokoro voices](guidance/kokoro/README.md) |
| **Google Cloud TTS** | **Yes** | Paid, via your Google Cloud project |

Piper, VietTTS and Kokoro run on this computer: switch their engine on under **Settings → Native
runtimes** first. Until then, choosing them ends in a message that says so.

If you just want audio working now, choose **Edge TTS** and move on.

---

## 4. The features, one at a time

Each subsection is: **what it does → turn it on → try it → what you should see.**

### 4.1 Auto Flip

Advances a card for you: question → answer → grade, on a timer. Useful for passive review and
for listening decks.

**Turn on:** tick *Auto Flip*.

**Options**

| Option | Meaning |
|---|---|
| `mode` | `auto` flips the question and grades the answer. `semi_auto` leaves the question to you: flip it yourself (Enter or Space) and the answer then grades on its own |
| `delay_question_seconds` | Seconds on the question before it flips (not used in `semi_auto`) |
| `delay_answer_seconds` | Seconds on the answer before it grades |
| `wait_for_audio` | Do not advance until the card's audio has finished |
| `show_timer` | Draw a countdown on the card |
| `per_deck` | Per-deck overrides (also reachable from the deck's options) |

**Try it:** set both delays to `3`, tick *show timer*, study any deck. The countdown appears and
the card advances on its own.

**Watch for:** with `wait_for_audio` off and a long audio field, the card flips mid-sentence.
That is the setting doing what it says, not a bug.

**Semi-auto:** set `mode` to `semi_auto` to take your time on the question but not on the answer.
The question waits for you; once you flip it, the answer counts down `delay_answer_seconds` and
grades Good, as in `auto` mode. Press Enter during that countdown to stop it and grade yourself.

### 4.2 Display Interval

Shows the interval each answer button would give you, on the answer side.

**Turn on:** *Grading* → **Settings** → the *Display Interval* tab → **Show the interval** (it
applies at once). It is a setting rather than a feature with a page (if you had it switched on in an
earlier version, it is still on).

**Options:** `text_color`, and `expose_to_templates` if you want to place the value yourself in
a card template rather than take the default position.

**Try it:** answer any card. The predicted next interval appears with the buttons.

### 4.3 Audio Speed

Plays a card's audio faster or slower, with a **separate speed for the front and the back** —
a one-word prompt and a long example sentence rarely want the same one.

**Turn on:** tick *Audio Speed*. Seven actions appear under **Tools**, all with shortcuts you
can change:

| Shortcut | What it moves |
|---|---|
| `]` / `[` | Both sides, one step each — a difference you set between them is kept |
| `Ctrl+]` | Both sides back to 1× |
| `Alt+]` / `Alt+[` | The front only |
| `Shift+]` / `Shift+[` | The back only |

Pressing a per-side shortcut while the other side is on screen is fine: the speed is stored and
takes effect at the flip, and the tooltip names the side it moved so it does not look like the
key did nothing.

It covers both players a card can use — `[sound:]` tags, which Anki plays through mpv, and any
`<audio>`/`<video>` the card template plays itself. That second half is the one per-element
speed add-ons miss, because Anki renders the answer side fresh and a rate set on the question
side's elements is gone by then.

**Options**

| Option | Meaning |
|---|---|
| `rate` / `answer_rate` | The two speeds, saved between sessions |
| `step` | How far one press moves a rate |
| `min_rate` / `max_rate` | The window the shortcuts stay inside |
| `remember_rate` | Off = every launch starts at 1× |
| `show_tooltip` | Flash the new speed on each change |
| the six shortcut fields | Qt key sequences; change them if your layout does not deliver one |

> On Windows a **video** `[sound:clip.mp4]` is played by a separate process the speed does not
> reach, so the clip stays at 1× while the tooltip reports the new rate. Audio files are
> unaffected.

### 4.4 Answer Grading

Two sections. **Typing**: for typed cards, grades from **how accurately you typed** rather than
from the button you press. **Choice**: an option you click (a Memory Stages choice) or a
template's own quiz (`omnia:answer:quiz:<right>:<total>:<ms>:<card id>`) is graded from the share
you got right: from `0.80` Good, from `0.50` Hard, below Again, never Easy; an answer slower than
**Slower than** (10 s a question) loses the **Slow deduction** (25%). A hint (a Memory Stages cue)
costs its **Help deduction** before a typed answer is graded. Adds Typing and Choice panels to the
Statistics screen.

**Turn on:** tick *Answer Grading*. Typing needs a note type with a `{{type:Field}}` on the
template.

**Options**

The grade comes from four bands of the accuracy score, low to high: **Again**, **Hard**, **Good**,
**Easy**. Three marks on one track separate them, and each band's grade is fixed by where it sits.

| Option | Meaning |
|---|---|
| Again below | Under this score the answer is graded *Again* (forgotten). `0` means no Again band |
| Pass mark | Under it (and above the Again mark) *Hard*; at or above it *Good* |
| Easy from | At or above this score *Easy*. Off (drag its handle past the right end of the track, or press End on it) means no Easy band; `1.00` means only a perfect answer |
| a band switched to **No** | That band picks no grade: the button you press counts as usual |
| Show stats | Add the accuracy panel to Statistics |

**With FSRS:** *Hard* tells FSRS you remembered the card, with difficulty. If every failing answer
is graded Hard, a card you had forgotten is recorded as remembered. Set the Again mark (for example
`0.40` with a `0.70` pass mark) so a mostly wrong answer is graded *Again* while a near miss stays
*Hard*.

**Upgrading:** an older Omnia let a band pick any grade (a fail graded Again, a pass graded Easy).
Those settings are converted to the band layout that grades the same way: a fail graded Again
becomes an Again band up to the pass mark, a pass graded Easy becomes an Easy band from the pass
mark. If you sync with a device still on an older Omnia, update it too: it does not know the Again
band's **No** switch, and it reads an Easy mark equal to the pass mark as no Easy band.

**Try it:** study a typed card and deliberately mistype one letter. The grade reflects the
accuracy, not the button. Then open **Statistics** to see the panel.

### 4.5 Overdue Guard

Forces very overdue cards down to Hard/Again no matter which button you press — so a card you
have not seen in months cannot jump straight back to a long interval.

**Turn on:** tick *Overdue Guard*.

**Options**

| Option | Meaning |
|---|---|
| `ratio` | How many times its interval a card must be overdue to count |
| `min_days` | Floor, so short-interval cards are not caught |
| `trust_typed`, `trust_spoken`, `trust_choice` | Trusted answers: the kinds of answer whose measured grade on a late card stands (typed and spoken by default) |
| `hard_cap_factor` | A late Hard waits at most this many times its old interval (1.2× by default) |
| `hard_cap_days` | Optional ceiling in days for that wait (`0` = no limit) |
| `force_again_after_days` | Past this, force *Again* outright |

**Try it:** find a badly overdue card and press **Easy**. It is graded down instead.

> Answer Grading and Overdue Guard both rewrite the grade. They cooperate rather than fight —
> both register on one shared pipeline instead of each patching Anki separately. A grade Answer
> Grading read off your typed answer stands when typed answers are trusted: it measured whether
> you remembered the card, which a count of days late can only guess. From an answer not trusted
> (a choice, by default), a measured Good or Easy becomes Hard, as a button press or Auto Flip's
> Good does. The order the graders act in is Grading Status' **Grading order**.

**With FSRS:** FSRS already accounts for how late a review is, and *Again* tells it you forgot
the card. Set `force_again_after_days` to `0` unless you want an overdue card you may well
remember recorded as forgotten.

### 4.6 Note Maintenance

Cleans and reformats text your notes **already contain** with deterministic, provider-free
tasks — no tokens, no network, no provider configured. It is the complement to Smart Notes, not
a cheaper version of it.

**Turn on:** tick *Note Maintenance*, then choose which note types and which tasks to run.

**Try it on a copy first.** It edits notes in place. Select a handful in the Browser and run it
there before pointing it at a whole deck.

### 4.7 Word Lookup

Runs a small local service so a clipper — Desktop **or** Web — can ask *"is this word already
in my collection?"*, show you the matching notes, and offer to regenerate their fields.

**Turn on:** tick *Word Lookup*. It only listens on `127.0.0.1` — nothing is exposed to your
network. It keeps working with Smart Notes switched off; searching needs no AI. What stops
then is regeneration, and the panel says so.

**What each clipper searches and shows is set per clipper**, from that clipper's **Lookup
settings…** button on the **Clippers** page (§5) — a browser panel a few centimetres wide and a
desktop panel with a note switcher rarely want the same fields back. Each profile holds:

| Option | Meaning |
|---|---|
| `note_types` | Which note types to search |
| `search_fields` / `display_fields` | Fields to search in; fields to show |
| `match_word_forms` | Match "running" against "run" |
| `hidden_fields` | Never show these |
| `max_results`, `max_fields` | Result limits. A note type with more fields than fit keeps a quarter of the budget for empty ones, so a field worth generating stays visible |

This feature's own page holds only what belongs to the service rather than to a
clipper:

| Option | Meaning |
|---|---|
| `port` | Default `8766` — change only on a conflict, and restart Anki afterwards |
| `token` | Issued automatically. A clipper must present it to regenerate anything, because that request changes notes and spends provider credits |

**Try it:** see §6.3, which uses it from the Desktop Clipper.

### 4.8 Smart Notes

The AI feature: generates note fields (text and images) and audio, from an LLM/TTS provider.
Needs §3 done first.

**Turn on:** tick *Smart Notes*.

**Key options**

| Option | Meaning |
|---|---|
| `note_types` | Per-note-type rules: which field is generated from which prompt |
| `generate_at_review` | Fill missing fields as cards come up in review |
| `refresh_after_review_edit` | After you answer a card whose field you edited, remake the fields generated from it |
| `regenerate_when_batching` | Overwrite fields that already have content |
| `allow_empty_fields` | Accept an empty result instead of treating it as failure |
| `max_concurrent_generations` | **Fields** generated at once — not notes (see below) |
| `batch_notes_per_call` | Notes packed into a single provider call |

**About `max_concurrent_generations`:** the unit is *fields*, because a field is the unit of
work sent to a provider. One note with four generated fields is four units. Counting notes
would make the real load swing wildly with note shape.

**Try it:**

1. On the Smart Notes panel itself (not in ⚙ Options), pick your note type from the **Note
   type** dropdown. The **Fields** table below lists every field of that note type, one row
   each, with columns **Generate**, **Type** (`text` / `image` / `tts`), **Prompt**,
   **Provider**, **Model**, **Voice**, **Preview** and **Overwrite**. Tick *Generate* on a
   field and fill in its prompt — the per-row Provider/Model override the defaults you set in
   §3.3, so you can leave them alone at first.
2. Open the Browser, select two or three notes, **right-click → the Omnia generate action**.
   (Omnia also adds entries to the Browser *sidebar* context menu and to the *editor* context
   menu, so you can generate from whichever you have open.)
3. Watch the progress line; the fields fill in.

Start with **two notes**, not two hundred. Every generation costs provider credit.

---

## 5. Installing the clippers

The clippers capture text from **outside** Anki and turn it into cards. They are optional, and
each is a separate program installed from Omnia rather than hunted down in the OS.

Go to:

```
Tools → Omnia → AI → Features → Clippers
```

Each clipper's panel has an install button whose **label changes with state** — there is never a button
simply reading "Install", so look for the label that matches your situation:

| Situation | Desktop Clipper | Web Clipper |
|---|---|---|
| Not installed yet | **Install app** | **Set up…** |
| Installed, newer build available | **Upgrade** | **Upgrade** |
| Installed and current | **Up to date** *(greyed out)* | **Up to date** *(greyed out)* |

"Up to date" being disabled is correct, not a broken UI: there is nothing to do.

Each card also has a second button that acts on an already-installed clipper:

| Card | Second button | What it does |
|---|---|---|
| Omnia Web Clipper | **Reload** | Reloads the extension in the Chrome profile you used last and opens its Settings |
| Omnia Desktop Clipper | **Open** | Re-opens the installed desktop app |

Both start **disabled** and enable once the card reports the clipper as installed — offering them
before that would only fail in a way you could not act on.

### 5.1 Desktop Clipper

1. **Clippers → Omnia Desktop Clipper → Install app.** It clones, builds and installs; the
   card shows progress. First install takes a few minutes.
2. When it finishes, the app launches on its own. Afterwards use **Open**.
3. Grant permissions when asked:
   - **macOS:** Accessibility *and* Input Monitoring, in System Settings → Privacy & Security.
   - **Windows:** no special permission; allow it through the firewall prompt if one appears.

**Upgrading:** press **Upgrade** when the card offers it. If the button reads **Up to date** and
is greyed out, you already have the current build and there is nothing to press.

You do **not** need to quit the clipper first — the upgrade moves the running copy aside rather
than trying to delete files Windows has locked. Restart the clipper afterwards to be running the
new build.

### 5.2 Web Clipper

1. **Clippers → Omnia Web Clipper → Set up….** Omnia prepares the extension and opens a
   finish-install page.
2. Follow that page: open `chrome://extensions`, enable **Developer mode**, choose **Load
   unpacked**, and select the folder the page names.
3. Afterwards, **Reload** re-loads it in your most recent Chrome profile and opens its Settings.
   It needs Chrome installed and the extension already loaded; with no Chrome it says so.

---

## 6. Using the clippers

### 6.1 Capturing with the Desktop Clipper

Select text in **any** application. Two gestures are recognised:

- **Double-click** a word (the two clicks within ~0.4 s and ~6 px of each other), or
- **Drag-select** a phrase (press → move at least ~8 px → release).

There are also global hotkeys, useful when a gesture is not detected:

| Action | Windows / Linux | macOS |
|---|---|---|
| Capture the current selection | `Ctrl+Shift+A` | `Cmd+Shift+A` |
| OCR a screen region | `Ctrl+Shift+O` | `Cmd+Shift+O` |

The tray menu's **Capture now** does the same as the capture hotkey.

On a successful gesture a small overlay appears next to the selection with two actions:

- **(+)** — send the selection to Anki as a new note.
- **(search)** — look the word up in your collection first (needs §4.7 on).

The clipper also captures the **surrounding context**, so the card carries the sentence the word
appeared in — including inside PDF viewers.

**If no overlay appears:** see §8.2.

### 6.2 Capturing with the Web Clipper

Select text on a page and use the extension's action. The selection, the page title and the URL
go to Anki. Configure what lands in which field in the extension's Settings (reachable via
**Reload**).

### 6.3 Word lookup, and the image preview

With **Word Lookup** on, the *(search)* action opens a panel showing the notes that already
contain the word, with their fields.

**Image previews** in that panel are served by Omnia itself. They used to be fetched through
AnkiConnect — a *separate* add-on — so on a machine without AnkiConnect every image read
"Image unavailable" while the panel around it worked perfectly. That is fixed: images now come
from the same service that answers the lookup, and AnkiConnect is no longer required.

If an image still does not appear, the message now tells you which failure it was:

| Message | Meaning |
|---|---|
| *Image not found in Anki* | The fetch returned nothing — the file is missing from the collection's media folder |
| *Image format not supported* | The file arrived, but Qt has no plugin for that format |

The audio button behaves the same way; hover it for the reason.

**Regenerating from the panel.** Every field in that panel carries a small generate button, and
the note carries a **Generate all**. They ask Omnia to run this note's Smart Notes rules again
and write the result straight into the panel you are looking at — which is the point: a note
whose Audio was never filled, or whose Definition needs redoing, no longer means leaving the
clipper for Anki's browser.

- Fields that are **empty** are shown too. They used to be dropped, which hid exactly the ones
  worth generating.
- A field that **cannot** be generated keeps its button and says why when you press it — no
  rule targets it, its Generate box is unticked, a field it depends on has not been made yet.
  "Generate all" runs to the end and reports the ones it could not do.
- Regenerating **overwrites**. That is why it has its own switch: **Smart Notes → ⚙ Options →
  General → "Regenerate from clippers"**, on by default. Turn it off and the buttons dim and
  say so.
- With **Smart Notes disabled**, searching still works and only the generating stops — the
  panel says that instead of pointing at a checkbox you cannot reach.

---

## 7. A suggested first session

If you just want to see everything work, in order:

1. Install from AnkiWeb (§1), open **Tools → Omnia**.
2. **Grading → Settings → Display Interval**: turn on **Show the interval**. Study
   one card — the interval shows. *(No setup, proves the add-on is live.)*
3. Tick **Auto Flip**, delays `3`/`3`, timer on. Study one card — it advances itself.
4. Tick **Answer Grading**. Study a typed card, mistype a letter — the grade follows accuracy.
5. Import your Vertex service-account JSON (§3.2), tick **Smart Notes**, add one rule, generate
   on **two** notes.
6. Install the **Desktop Clipper** (§5.1). Select a word in a browser or PDF, press **(+)**.
7. Tick **Word Lookup**, select a word you know is in your collection, press **(search)** — the
   panel opens with the note and its image preview.

---

## 8. Troubleshooting

### 8.1 The add-on does not load

- **Tools → Add-ons** — if Omnia is listed but disabled, enable it and restart.
- Anki must be **25.09 or newer**.
- Read the log: `%APPDATA%\Anki2\addons21\<omnia-id>\user_files\omnia.log`. It records startup
  and any plugin that failed to enable.

### 8.2 The Desktop Clipper shows no overlay

1. Is the clipper actually running? Check the tray icon; **Open** on the Clippers page re-launches it.
2. **macOS:** re-grant Accessibility *and* Input Monitoring. Both are needed — with only one,
   the gesture is seen but the overlay cannot be drawn.
3. Some applications refuse to expose their text to other programs. Try the same selection in a
   plain text editor to tell an app problem from a clipper problem.

### 8.3 "I have an OpenAI key and there is no card for it"

There isn't a built-in one, and you have not missed a setting. The Keys page has three built-in
cards (Gemini · AI Studio, Gemini · Vertex AI, OpenRouter) plus one per endpoint you add.

Add it as an endpoint: in **🔑 Keys**, type a name such as `openai` and press **Add endpoint**.
On its card set **Base URL** to `https://api.openai.com/v1`, paste your key as **API key**, press
**↻ Load models**, pick a **Text model**, and press **Save**. An endpoint saved without a Text
model sends no model at all, and OpenAI refuses the request. Any other OpenAI-compatible
service, or a server of your own, is added the same way — see
[Self-hosted models](guidance/local-server/README.md).

Or close Anki and edit `user_files/config/providers.toml` by hand:

```toml
[llm]
provider = "openai"

[llm.openai]
api_key = "sk-…"
base_url = "https://api.openai.com/v1"
text_model = "…"
```

Then reopen Anki.

### 8.4 Restoring your provider keys

Copy your backed-up folder back over:

```
%APPDATA%\Anki2\addons21\<omnia-id>\user_files\config\
```

Restart Anki. The Keys page shows the restored providers (values masked).

### 8.5 Port already in use

Word Lookup defaults to `8766`. If something else holds it, change `port` in the Word Lookup
options — and set the same port in the Desktop Clipper's settings, or the two stop talking.

### 8.6 Where the logs are

Omnia writes one log, crashes included:

```
%APPDATA%\Anki2\addons21\<omnia-id>\user_files\omnia.log
```

It rotates at 2 MB and keeps three older files beside it — `omnia.log.1`, `.2`, `.3`. `omnia.log`
is always the newest; reach for the numbered ones only when chasing something that happened a
while ago.

When reporting a problem, the last ~50 lines of `omnia.log` are usually enough.

The Desktop Clipper has no log viewer in its UI — its tray menu is only **Enabled**, **Capture
now**, **Settings…** and **Quit**. To see what it is doing, run it from a terminal so its output
goes to the console.

---

## 9. Uninstalling

1. **Tools → Add-ons → Omnia → Delete.** *(Back up `user_files\config\` first — §0.)*
2. The Desktop Clipper is a **separate application** and is not removed with the add-on. Quit it
   from the tray, then delete `%LOCALAPPDATA%\Programs\Omnia Desktop Clipper`. If Windows
   refuses because a file is in use, the app is still running.
3. The Web Clipper is removed in `chrome://extensions`.
4. Your **feature settings stay in the collection**, so reinstalling brings them back. There is
   no reset control — if you want them gone, untick the features and clear their options before
   you uninstall.

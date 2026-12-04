# Note clippers

Most new words turn up outside Anki: in an article, a PDF, an email, a video's subtitles. The
clippers send such a word to Anki in one click, with the sentence it came from, so neither is
lost by the time you open Anki. Smart Notes then writes the rest of the card.

![The Web Clipper's pill under a selected word: add, look up (with a 1 badge) and fix](images/pill.png)

## What it does

- **Two clippers, one way of working:**
  - **Omnia Web Clipper**: a Chrome extension, for any web page.
  - **Omnia Desktop Clipper**: an app for macOS, Windows and Linux. It works over any program on
    your computer (a PDF reader, Word, an e-book app), and it can even read text you cannot
    select, such as words in a picture or a scanned page.
- **A small pill with three buttons** appears next to a word you double-click or a phrase you
  drag across:

| Button | Question it answers | What happens |
|---|---|---|
| **(+) Add** | *I want this word in Anki.* | A new note is sent to Anki with the word and its sentence. Smart Notes fills in the definition, the audio, the picture and the rest. |
| **🔍 Look up** (Word Lookup) | *Is this word already in my collection?* | The button answers before you click: a small number means you have that many cards for the word, a faded button means none yet. Click it to see the note with every field, play its audio or open it in Anki. |
| **🪄 Fix** (Phrase Check) | *Is this sentence right?* | Each mistake becomes its own small fix, with the reason behind a **Why?** button, then the whole phrase rewritten. **Copy** it, or **Save to Anki** to practise it later. |

- The Desktop Clipper shows the same three buttons and the same panels, over any program instead
  of inside Chrome.

## Where

- Install: *Tools → Omnia* → **Smart Notes** → **Open Smart Notes…** → **⚙ Options** →
  **Integrations**.
- Each clipper's own page:
  [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper) ·
  [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).
- The 🪄 button needs **Phrase Check**: *Tools → Omnia* → **AI** → **Phrase Check** (see the
  [Phrase Check guide](../phrase-check/README.md)). Word Lookup is always on.

## How to use

1. **Install a clipper.** In **Integrations**, press **Install app** next to the Desktop Clipper,
   or **Set up…** next to the Web Clipper, and follow the steps on screen. The Web Clipper asks
   you to load it once in Chrome's extensions page; the page that opens shows you how.
2. **Install AnkiConnect**, a free add-on the **(+)** button adds notes through: *Tools →
   Add-ons → Get Add-ons…*, code **`2055492159`**, then restart Anki. The Web Clipper also needs
   AnkiConnect to allow the extension; the steps are on the
   [Web Clipper's page](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required).
3. **For the 🪄 button**, switch on **Phrase Check** in *Tools → Omnia* → **AI**.
4. **Keep Anki open** while you read.
5. **Select and pick a button.** Double-click a word or drag across a phrase, then press **(+)**,
   **🔍** or **🪄**. In the Desktop Clipper you can also press:
   - `Ctrl+Shift+A` (`Cmd+Shift+A` on a Mac): capture what you selected;
   - `Ctrl+Shift+O` (`Cmd+Shift+O` on a Mac): draw a box around text on screen.

![Word Lookup: the note for "resilient" that is already in the collection, with its fields](images/lookup.png)

### Example

Here is how the three buttons play out while you read:

| You meet… | You do | You get |
|---|---|---|
| *resilient* in an article | double-click it; 🔍 shows a **1** | one click shows its card: you check the meaning and keep reading |
| *ubiquitous* a line later | its 🔍 is faded, so you press **(+)** | a new note in Anki with the word and its sentence; Smart Notes fills in the definition, audio and picture |
| *I am agree with you*, in your own reply | select it and press 🪄 | *I agree with you*; **Why?** explains that *agree* is already a verb, so it needs no *am* |

![Phrase Check: "I am agree with you" becomes "I agree with you", with the reason](images/fix.png)

## Watch out

> **⚠ Before the first click**
>
> - Anki must be open: the clippers talk to it while you read.
> - **(+)** needs the AnkiConnect add-on; the Web Clipper also needs AnkiConnect to allow it.
> - **🪄** needs Phrase Check switched on and a text model set up in
>   [AI settings](../ai-settings/README.md).
> - Smart Notes fills a new note only for a note type it is set up for (see the
>   [Smart Notes guide](../smart-notes/README.md)).

## When something looks wrong

| You see | What to do |
|---|---|
| **(+)** adds nothing | Check that Anki is open and that AnkiConnect is installed (code `2055492159`); for the Web Clipper, that AnkiConnect allows the extension. |
| No green wand beside the selection | Word lookup is off in that clipper (no magnifier either), or the clipper is out of date: update it from **Integrations**. |
| *Phrase Check is switched off in Omnia* | Switch Phrase Check on in *Tools → Omnia* → **AI**. |
| A new note arrives with only the word and its sentence | Smart Notes is off, or not set up for that note type: see the [Smart Notes guide](../smart-notes/README.md). |

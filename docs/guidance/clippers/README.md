# Note clippers

## How to use

The clippers send a word to Anki from any page or app, in one click, with the sentence it came
from. Smart Notes then writes the rest of the note.

- **Omnia Web Clipper:** a Chrome extension, for any web page.
- **Omnia Desktop Clipper:** an app for macOS, Windows and Linux, over any program. It can also
  read text you cannot select, such as words in a picture.

You read an article in Chrome and meet *ubiquitous*.

1. **Install a clipper.** Tools → Omnia, then **Features** on the **AI** heading of the sidebar,
   then the **Clippers** tab. Press **Install app** on the Desktop Clipper's panel, or **Set up…**
   on the Web Clipper's, and follow the steps on screen. Under **(+) New notes with Smart Notes**,
   tick the box so Smart Notes fills the notes that clipper sends: it is off until you tick it.
   ![The Clippers page: the connection service on top, then the Web and Desktop Clippers side by side, each with its five switches](images/01-page.png)
2. **Install AnkiConnect.** Tools → Add-ons → Get Add-ons…, code **2055492159**, then restart
   Anki. The **(+)** button adds notes through it. The Web Clipper also needs AnkiConnect to allow
   it: the [Web Clipper's page](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required)
   shows how.
3. **Double-click the word.** A small pill appears with its buttons. Keep Anki open while you
   read.
   ![The Web Clipper's pill under a selected word: add, look up (with a 1 badge) and fix](images/pill.png)
4. **Look at 🔍 first.** A number means you already have that many cards for the word; a faded
   button means none yet. Click it to see the note, play its audio or open it in Anki.
   ![Word Lookup: the note for "resilient" that is already in the collection](images/lookup.png)
5. **Press (+).** A new note reaches Anki with the word and its sentence. Smart Notes fills the
   definition, audio and picture.
6. **Select your own sentence and press 🪄.** Phrase Check fixes each mistake, with **Why?** for
   the reason. **Copy** the fix, or **Save to Anki** to practise it later.
   ![Phrase Check: "I am agree with you" becomes "I agree with you", with the reason](images/fix.png)
7. **Select a sentence you do not understand and press the purple translate button.** The
   **Translation** panel shows it in your language. Each clipper has its own **Translate into**
   setting, Vietnamese to start with.

In the Desktop Clipper you can also press:

- `Ctrl+Shift+A` (`Cmd+Shift+A` on a Mac) to capture what you selected;
- `Ctrl+Shift+O` (`Cmd+Shift+O` on a Mac) to draw a box around text on screen.

Each clipper's panel has five switches. Each one shows or hides one of that clipper's buttons,
so you can keep a clipper to what you use it for:

- **🔍 Look words up:** the magnifier. While it is on, **Lookup settings…** sits under it: the
  [note types](../glossary/README.md#note-type) that clipper searches, the
  [fields](../glossary/README.md#field) it searches in and shows, and how many notes and fields
  come back.
- **(+) New notes with Smart Notes:** the **+** button, and **Add to Anki** in the lookup panel
  when the word is not in your collection yet. The box under it lets Smart Notes fill the new
  notes. If Smart Notes is off, the panel says so, with a link to open it.
- **↻ Regenerate from the lookup panel:** the regenerate buttons in the lookup panel. It works
  on a note the lookup found, so it can only be switched on while **Look words up** and **New
  notes with Smart Notes** are both on; otherwise it is greyed out, and its tooltip says why.
  Switching either of those off switches it off too.
- **🪄 Fix a phrase:** the wand. While it is on, the **Deck** and **Note type** that a phrase
  you save from that clipper goes to sit under it. Pick one or type a new name: it is created on
  the first save. Both clippers start with what Phrase Check used before. If Phrase Check is off,
  the panel says so, with a link to open it.
  ![Fix a phrase switched on: the deck and note type a phrase saved from this clipper goes to](images/02-fix-phrase.png)
- **🌐 Translate a selection:** the translate button. It shows only while Translate is on in Omnia
  too; if it is off, the panel says so, with a link to open it.

The page also holds:

- **Connection service**, in the strip at the top: the clippers reach your collection through
  it, inside Anki and on this computer only. It says whether it is running, and on which **Port**.
- **Notes it has added so far**, in small text under each clipper's name.
- **Discard a clipped note when nothing could be generated**, at the foot of the page.

A clipper picks up a switch you change by itself: the Web Clipper when you come back to the
browser, the Desktop Clipper at your next selection. A clipper that cannot reach Omnia shows every
button, as before.

## Watch out

- **Anki must be open.** The clippers talk to it while you read.
- **(+) needs AnkiConnect.** The Web Clipper also needs AnkiConnect to allow it.
- **🪄 needs Phrase Check** switched on, with a text model in [AI settings](../ai-settings/README.md).
  See the [Phrase Check guide](../phrase-check/README.md).
- **The translate button needs Translate** switched on. See the [Translate guide](../translate/README.md).
- **Smart Notes fills only note types it is set up for.** See the
  [Smart Notes guide](../smart-notes/README.md).
- **Regenerating from the lookup panel** needs **Regenerate from clippers** on, in Smart Notes'
  options, as well as the clipper's own **↻ Regenerate** switch. It replaces what the
  [field](../glossary/README.md#field) holds, your own edits too.
- **The switches belong to each clipper.** Switching a button off in the Web Clipper's panel
  leaves the Desktop Clipper as it was.

## When something looks wrong

| You see | What to do |
|---|---|
| **(+)** adds nothing | Check that Anki is open and AnkiConnect installed (code 2055492159); for the Web Clipper, that AnkiConnect allows it |
| A button is missing beside the selection | Its switch is off in that clipper's panel on the **Clippers** page. If 🔍 and 🪄 are both missing, the clipper's own lookup option may be off, or the clipper is out of date: update it there |
| *Phrase Check is switched off in Omnia* | Switch Phrase Check on: Tools → Omnia → **Phrase Check** |
| No translate button | Switch Translate on: Tools → Omnia → **Translate**. If it is on, update the clipper |
| A new note has only the word and its sentence | Tick the box under **(+) New notes with Smart Notes** in that clipper's panel; check that Smart Notes is on and set up for that [note type](../glossary/README.md#note-type) |
| **↻ Regenerate** cannot be switched on | Switch **🔍 Look words up** and **(+) New notes with Smart Notes** on in the same panel first |
| The lookup panel's regenerate buttons are dimmed | Switch **Regenerate from clippers** on in Smart Notes' options |
| *Word Lookup could not start: port 8766 is in use…* | Another program holds that port. On the **Clippers** page, type another **Port** under **Connection service** and press **Apply**. Then put the same port in each clipper's own **Lookup service URL** setting |
| The 🔍 panel shows the wrong notes or fields | Press **Lookup settings…** under **🔍 Look words up** in that clipper's panel and choose its note types and fields |
| A saved phrase is not where you expected | Look at **Deck** and **Note type** under **🪄 Fix a phrase** in the panel of the clipper you saved it from |

## Where

- Tools → Omnia → **AI** → **Features** → **Clippers**: installing, the connection service, and
  each clipper's switches and settings. Smart Notes' **⚙ Options** → **Advanced** has a way there
  too.
- Each clipper's own page: [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper)
  · [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).

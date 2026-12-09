# Note clippers

## How to use

The clippers send a word to Anki from any page or app, in one click, with the sentence it came
from. Smart Notes then writes the rest of the note.

- **Omnia Web Clipper:** a Chrome extension, for any web page.
- **Omnia Desktop Clipper:** an app for macOS, Windows and Linux, over any program. It can also
  read text you cannot select, such as words in a picture.

You read an article in Chrome and meet *ubiquitous*.

1. **Install a clipper.** Tools → Omnia → **Clippers**, under **AI** in the sidebar. Press
   **Install app** on the Desktop Clipper's card, or **Set up…** on the Web Clipper's, and follow
   the steps on screen. Under **What it can do**, tick the clipper's box so Smart Notes fills the
   notes it sends: each box is off until you tick it.
   ![The Clippers page: the connection service, then each clipper with its install button, its lookup settings and what it can do](images/01-page.png)
2. **Install AnkiConnect.** Tools → Add-ons → Get Add-ons…, code **2055492159**, then restart
   Anki. The **(+)** button adds notes through it. The Web Clipper also needs AnkiConnect to allow
   it: the [Web Clipper's page](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required)
   shows how.
3. **Double-click the word.** A small pill appears with three buttons. Keep Anki open while you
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

In the Desktop Clipper you can also press:

- `Ctrl+Shift+A` (`Cmd+Shift+A` on a Mac) to capture what you selected;
- `Ctrl+Shift+O` (`Cmd+Shift+O` on a Mac) to draw a box around text on screen.

The **Clippers** page also holds:

- **Connection service:** the clippers reach your collection through it, inside Anki and on this
  computer only. It says whether it is running, and on which **Service port**.
- **Lookup settings…** on each clipper's card: the [note types](../glossary/README.md#note-type)
  it searches, the [fields](../glossary/README.md#field) it searches in and shows, and how many
  notes and fields come back. Each clipper keeps its own.
- **What it can do** on each card: the features that clipper can use now, with a link to the one
  that is off.
- **Discard a clipped note when nothing could be generated**, at the foot of the page.

## Watch out

- **Anki must be open.** The clippers talk to it while you read.
- **(+) needs AnkiConnect.** The Web Clipper also needs AnkiConnect to allow it.
- **🪄 needs Phrase Check** switched on, with a text model in [AI settings](../ai-settings/README.md).
  See the [Phrase Check guide](../phrase-check/README.md).
- **Smart Notes fills only note types it is set up for.** See the
  [Smart Notes guide](../smart-notes/README.md).
- **Regenerating from the lookup panel** needs **Regenerate from clippers** on, in Smart Notes'
  options. It replaces what the [field](../glossary/README.md#field) holds, your own edits too.

## When something looks wrong

| You see | What to do |
|---|---|
| **(+)** adds nothing | Check that Anki is open and AnkiConnect installed (code 2055492159); for the Web Clipper, that AnkiConnect allows it |
| No 🔍 and no 🪄 beside the selection | Word lookup is off in that clipper, or the clipper is out of date: update it on the **Clippers** page |
| *Phrase Check is switched off in Omnia* | Switch Phrase Check on: Tools → Omnia → **Phrase Check** |
| A new note has only the word and its sentence | Tick the clipper's box under **What it can do** on the **Clippers** page; check that Smart Notes is on and set up for that [note type](../glossary/README.md#note-type) |
| The lookup panel's regenerate buttons are dimmed | Switch **Regenerate from clippers** on in Smart Notes' options |
| *Word Lookup could not start: port 8766 is in use…* | Another program holds that port. On the **Clippers** page, type another **Service port** under **Connection service** and press **Apply**. Then put the same port in each clipper's own **Lookup service URL** setting |
| The 🔍 panel shows the wrong notes or fields | Press **Lookup settings…** on that clipper's card and choose its note types and fields |

## Where

- Tools → Omnia → **Clippers** (under **AI** in the sidebar): installing, the connection service,
  each clipper's lookup settings. Smart Notes' **⚙ Options** → **Advanced** has a way there too.
- Each clipper's own page: [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper)
  · [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).

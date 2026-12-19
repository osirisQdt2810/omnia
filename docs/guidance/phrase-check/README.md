# Phrase Check

## How to use

Fixes a phrase you select on any page, and says why.

- It works through the Omnia clippers, in Chrome or in any desktop app.
- A sentence can be right as speech and wrong as writing, so you choose which.
- It also fixes the sentences in your notes: try one on its pane, then let a rule fix a whole note
  type (see [Fix the sentences in your notes](#fix-the-sentences-in-your-notes)).

You read *I am agree with you* on a web page and want it right.

1. **Switch it on.** *Tools → Omnia* → **Phrase Check**. It uses [Omnia’s default](../glossary/README.md#omnias-default) text model, or the
   one in its **Model** row. **Correct into (language)** sets the fixed phrase's language;
   **Explain in (language)** the reasons'.

   ![Phrase Check's pane: the languages, Model and Check as](images/01-pane.png)

2. **Select the phrase.** A row of round buttons appears beside it: **+**, the magnifier and a green
   wand.

   ![The clipper's buttons under a selection: add, look up and the green wand](../clippers/images/pill.png)

3. **Click the wand.** The **Correction** panel opens on **Check the phrase as** (writing or speaking).
   - Each fix is a card: the words before → after. **Why?** shows the reason.
   - **Writing** / **Speaking** at the top checks it the other way.
   - It lists at most **Show at most** fixes, the most important first.

   ![The Correction panel: "I am agree with you" becomes "I agree with you", with Why?](../clippers/images/fix.png)

4. **Keep it.** Under **Corrected**, the whole phrase is rewritten. **Copy** copies it; **Save to Anki**
   adds a note to the deck and [note type](../glossary/README.md#note-type) set for that clipper:
   **Deck** and **Note type** under **🪄 Fix a phrase** on the
   [Clippers page](../clippers/README.md). Each clipper has its own.

## Fix the sentences in your notes

Your note type *Sentence practice* keeps a sentence you wrote in its **Sentence** field. You want
the checked sentence beside it, in **Sentence (fixed)**.

1. **Try a sentence.** On Phrase Check's pane, under its settings, type *She don't like apples.* in
   **Try a sentence** and press **Run test**.
   - Each fix is a card: the words before → after, with the reason behind **Why?**.
   - Under **Corrected**, the sentence is rewritten with the changed words marked.
   - **Model** beside the button is the one in the **Model** row above.

   ![Try a sentence: "She don't like apples." becomes "She doesn't like apples."](images/02-try.png)

2. **Add a rule.** Under **Rules on note types**, press **+ Add a rule**.
   - **Note type** *Sentence practice*, **Read from field** **Sentence**, **Write into field**
     **Sentence (fixed)**.
   - **What to write**: **Corrected text**, or **Corrected text with the changes marked** (the
     changed words get a green wash, in the editor and on the card).
   - **When the destination already has content**: **Skip** leaves it alone; **Overwrite**
     replaces it.
   - Press **Save**. **Edit** and **Delete** change a rule later.

   ![A rule: Sentence practice · Sentence → Sentence (fixed), open for editing](images/03-rule.png)

3. **Fix the notes.** In the Browser, select the notes, then right-click (or open the **Notes**
   menu) → **🪄 Omnia · Fix phrases…**. A progress window counts the notes; close it to stop.

   ![The Browser's right-click menu with Omnia · Fix phrases…](images/04-menu.png)

4. **Read the summary.** A line says how many notes were changed, skipped and failed. A sentence with
   no mistakes is copied as it is. **Edit → Undo** takes the whole run back in one step.

   ![The summary after the run: 3 changed, 0 skipped, 0 failed](images/05-fixed.png)

   ![One note after the run: Sentence (fixed) holds the sentence with "doesn't" marked](images/06-note.png)

5. **Let Smart Notes do it.** Turn on **Use as a Smart Notes tool** on Phrase Check's pane. In
   [Smart Notes](../smart-notes/README.md), open the **Tools** of the **Sentence (fixed)** field
   and tick **Phrase fix**: your rule fills in its **Field to check** and what it writes. Smart Notes
   then fixes the sentence when a note is added or made again.

   ![The Use as a Smart Notes tool switch on Phrase Check's pane](images/07-tool.png)

## Watch out

- **Anki must be running.** The clipper asks Omnia, which asks your text model.
- **Each new phrase is one request** to your text model. A phrase checked before is answered from this
  computer, free.
- **A fix that surprises you** may be the other register: switch **Writing** / **Speaking**.
- **One model call per note.** **Fix phrases…** and the **Phrase fix** tool ask your text model once
  for each note they check. A sentence checked before is answered from this computer, free.
- **Skip or Overwrite.** With **Skip**, a destination that already holds something, even a picture,
  is left alone and counted as skipped, and the model is not asked. **Overwrite** replaces it, your
  own edits too: **Edit → Undo** takes a run back.
- **A note you edit during a run is left alone**, and counted as skipped.
- **Phrase fix off.** With **Use as a Smart Notes tool** off, Smart Notes no longer offers it; a
  field that already uses it keeps it, shows it as not available, and skips it.
- **No wand without word lookup.** The wand sits beside the clipper's magnifier.
- **The clippers are set up** in Tools → Omnia → **AI** → **Features** → **Clippers**: see
  [Note clippers](../clippers/README.md).

## When something looks wrong

| You see | What to do |
|---|---|
| No green wand beside the selection | **🪄 Fix a phrase** is off in that clipper's panel on the **Clippers** page, word lookup is off in the clipper itself, or the clipper is old: update it on the **Clippers** page. |
| *Phrase Check is switched off in Omnia — turn it on to correct a phrase* | Switch Phrase Check on in *Tools → Omnia*, with Anki running. |
| *That is too long to check at once* | Select a sentence or two (up to 2,000 characters). |
| *Something went wrong asking the model — see the Omnia log.* | Check the key and the text model in *AI settings*, then try again. |
| *Omnia did not return a correction for that phrase.* | Try again, or pick another model in Phrase Check's **Model** row. |
| A sentence you expected to pass was corrected | It was checked as the other register: switch **Writing** / **Speaking**. |
| Saved notes are not where you expected | Check **Deck** under **🪄 Fix a phrase** in that clipper's panel on the **Clippers** page. |
| *no Phrase Check rule covers these notes' note types* | Add a rule for that note type under **Rules on note types**. |
| *Phrase Check is off — turn it on to check a sentence.* | Switch Phrase Check on at the top of its pane. |
| A rule says *… has no field …* | The field was renamed or deleted: **Edit** the rule and pick the field again. |
| *Another rule already writes … on …* | Two rules cannot write one field: edit the other rule, or pick another field. |
| **Phrase fix** is greyed in Smart Notes, *Not available here* | Turn on Phrase Check and **Use as a Smart Notes tool**. |

## Where

- *Tools → Omnia* → **Phrase Check**, under **AI**.
- Use it from the Omnia Web Clipper or Desktop Clipper, not from Anki's own windows.
- **Try a sentence** and **Rules on note types**: on Phrase Check's pane, under its settings.
- **Fix phrases…**: the Browser's **Notes** menu, or right-click the selected notes.
- **Phrase fix**: Smart Notes, a field's **Tools**, while **Use as a Smart Notes tool** is on.
- Saved corrections: the deck **Omnia::Phrase Check**, unless you changed a clipper's **Deck** on the **Clippers** page.

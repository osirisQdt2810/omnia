# Phrase Check

## How to use

Fixes a phrase you select on any page, and says why.

- It works through the Omnia clippers, in Chrome or in any desktop app.
- A sentence can be right as speech and wrong as writing, so you choose which.

You read *I am agree with you* on a web page and want it right.

1. **Switch it on.** *Tools → Omnia* → **Phrase Check**. It uses [Omnia’s default](../glossary/README.md#omnias-default) text model, or the
   one in its **Model** row. **Correct into (language)** sets the fixed phrase's language;
   **Explain in (language)** the reasons'.

   ![Phrase Check's pane: the languages, Model and Check as](images/01-pane.png)

2. **Select the phrase.** A row of round buttons appears beside it: **+**, the magnifier and a green
   wand.

   ![The clipper's buttons under a selection: add, look up and the green wand](../clippers/images/pill.png)

3. **Click the wand.** The **Correction** panel opens on **Check as** (writing or speaking).
   - Each fix is a card: the words before → after. **Why?** shows the reason.
   - **Writing** / **Speaking** at the top checks it the other way.
   - It lists at most **Show at most** fixes, the most important first.

   ![The Correction panel: "I am agree with you" becomes "I agree with you", with Why?](../clippers/images/fix.png)

4. **Keep it.** Under **Corrected**, the whole phrase is rewritten. **Copy** copies it; **Save to Anki**
   adds a note to the deck and [note type](../glossary/README.md#note-type) set for that clipper:
   **Deck** and **Note type** under **🪄 Fix a phrase** on the
   [Clippers page](../clippers/README.md). Each clipper has its own.

## Watch out

- **Anki must be running.** The clipper asks Omnia, which asks your text model.
- **Each new phrase is one request** to your text model. A phrase checked before is answered from this
  computer, free.
- **A fix that surprises you** may be the other register: switch **Writing** / **Speaking**.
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

## Where

- *Tools → Omnia* → **Phrase Check**, under **AI**.
- Use it from the Omnia Web Clipper or Desktop Clipper, not from Anki's own windows.
- Saved corrections: the deck **Omnia::Phrase Check**, unless you changed a clipper's **Deck** on the **Clippers** page.

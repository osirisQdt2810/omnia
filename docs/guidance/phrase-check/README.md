# Phrase Check

Phrase Check tells you what is wrong with a sentence you are reading or writing, and why. It works
from the Omnia clippers, on any web page or desktop app.

![Phrase Check: "I am agree with you" becomes "I agree with you", with the reason](../clippers/images/fix.png)

## What it does

- **One small card per fix.** Select a phrase, press the green wand of an Omnia clipper, and each
  fix appears as its own card, with its reason behind a **Why?** button.
- **The whole phrase rewritten.** Under the fixes, the phrase comes back corrected; copy it or save
  it to Anki.
- **Writing or speech.** It judges the phrase as writing or as speech, because a sentence can be
  right in one and wrong in the other.

## Where

- *Tools → Omnia* → **Phrase Check** in the sidebar, under **AI**. Its switch is at the top right
  of its page, and its settings are below it.
- You use it from the **Omnia Web Clipper** (in Chrome) or the **Omnia Desktop Clipper** (in any
  app), not from Anki's own windows. See the [Note clippers guide](../clippers/README.md).
- Corrections you save go to the deck **Omnia::Phrase Check**.

Before the first check you need:

- a text model: *Tools → Omnia* → the ⚙ button at the left of **AI** in the sidebar (**AI settings**) (see
  [AI settings](../ai-settings/README.md)). Phrase Check uses Omnia's default text model, unless
  you give it its own in the **Model** row of Phrase Check's page;
- a clipper: *Tools → Omnia* → **Smart Notes** → **⚙ Options** →
  **Integrations**;
- word lookup switched on in the clipper: the wand sits beside its magnifier.

## How to use

1. Select a phrase or a sentence or two (up to 2,000 characters).
2. A small row of round buttons appears beside the selection: **+**, the magnifier and a green
   wand. Click the wand (*Check this phrase for mistakes*).

   ![The clipper's pill under a selected word: add, look up and the green wand](../clippers/images/pill.png)

3. The **Correction** panel opens. At the top, **Writing** / **Speaking** says how the phrase is
   judged; click the other one to check it the other way.
4. Each fix is a card: the words before → after. Press **Why?** to read the reason, **Hide** to
   close it.
5. Under **Corrected**, the whole phrase is rewritten with the changes marked. **Copy** copies it
   as plain text; **Save to Anki** adds it as a note.

- When nothing needs fixing, the panel says *This reads correctly as writing. Nothing to change.*
- Answers are remembered on this computer: checking the same phrase again answers at once and does
  not call the model again.

### Example

Say you select *I ain't got none* and press the wand. The panel depends on how the phrase is
judged:

| Checked as | The panel shows |
|---|---|
| **Writing** | Fixes such as *ain't got → don't have* and *none → any*, each with **Why?** explaining that the forms are informal or a double negative. **Corrected** reads *I don't have any*. |
| **Speaking** | The same sentence may be accepted as ordinary conversation. |

**Save to Anki** adds a note to **Omnia::Phrase Check**: the phrase on the front, the fixes and
the corrected phrase on the back.

## Watch out

> **⚠ Before you rely on it**
>
> - Anki must be running: the clipper asks Omnia, which asks your text model.
> - Every new phrase is one request to your text model; a phrase you already checked is answered
>   from this computer's memory, at no cost.
> - A sentence can be right as speech and wrong as writing: when a fix surprises you, switch
>   between **Writing** and **Speaking**.

## Settings

| Setting | What it does |
|---|---|
| **Correct into (language)** | The language the corrected phrase comes back in. A phrase written in another language is translated into it. |
| **Explain in (language)** | Only the language of the reasons behind **Why?**. |
| **Model** | The text model Phrase Check uses: **Omnia’s default — …** (it says what that is now), or a remote service or endpoint, with its model typed in the box beside the list, for a cheaper or stronger one only here. Saved as soon as you pick it. |
| **Check as** | Whether the panel opens on *written* or *spoken*. You can switch for each phrase. |
| **Show at most** | How many fixes the panel lists at once (default 5), most important first. The corrected phrase and a saved note keep every fix. |
| **Save to deck** | Where saved corrections go (default **Omnia::Phrase Check**). Pick one of your decks, or type a new name and press Enter; a deck that does not exist yet is created on the first save. |
| **Note type** | The note type for saved corrections (default **Omnia Phrase Check**). Pick one, or type a new name; it is created on the first save. |

## When something looks wrong

| You see | What to do |
|---|---|
| No green wand beside the selection | Word lookup is off in that clipper (no magnifier either), or the clipper is out of date: update it from **Integrations**. |
| *Phrase Check is switched off in Omnia — turn it on to correct a phrase* | Switch Phrase Check on in *Tools → Omnia*. Anki must be running. |
| *That is too long to check at once* | Select a sentence or two. |
| *Something went wrong asking the model — see the Omnia log.* | Check the key and the text model in **AI → Settings**; try again. |
| The panel says *Omnia did not return a correction for that phrase.* | Try again, or give Phrase Check another model in the **Model** row of its page. |
| A sentence you expected to pass was corrected | It is being judged as the other register: switch between **Writing** and **Speaking**. |
| Saved notes are not where you expected | Check **Save to deck** on Phrase Check's page. |

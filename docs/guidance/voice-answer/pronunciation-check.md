# Pronunciation check

## How to use

The Pronunciation check shows whether a misheard word was you or the speech model.

You answered a [speaking card](terms.md#speaking-card) by voice, and a word you said is marked wrong:

1. **Open the panel.** On the back, press **🗣 Pronunciation check** under what you said. The 🗣 in
   the bottom bar, or `Ctrl+Shift+K` (**Pronunciation check shortcut**), does the same. It opens as
   a panel on the right, beside the card.
   - Drag its left edge to make it wider or narrower; it keeps that width next time. **✕** or
     `Esc` closes it.
   - **▶ Replay what I said** plays your own recording.
   - Each word the model heard is a box, with how sure it was under it (*58% sure*). A dotted
     underline marks a word it was unsure of; a wavy one and **?** mean it nearly guessed. The
     **ⓘ** says what the lines mean.
   - The score line says how many words of the answer were heard right.
   - Each word of the answer gets a box. A word heard right is just the word. A **red** word was
     heard differently: under it, *heard "…"* (what the model heard) or *not heard*.
   - A word you said beyond the answer gets a grey box: *extra word*, with the word under it.

   ![The Pronunciation check panel: Replay what I said, what the model heard, each word of the answer](images/p01-panel.png)
2. **Ask "Is it me or the model?"** It appears only when a word was missed. A synthetic voice reads
   the answer, and the same model transcribes it. **What it means** then gives one line per wrong word:

   | On the synthetic voice, the model… | Verdict |
   |---|---|
   | also hears the word wrong | The word is hard for this model. Try a bigger one. |
   | hears the word right | The model can hear it, but not the way you said it: practise it. |

   ![What it means: one verdict line per misheard word](images/p02-verdict.png)
3. **Re-check with another engine.** Pick a [provider](../glossary/README.md#provider) and model in **Re-check with** and press
   **Re-check**: your same recording is heard again. If the other one hears you right, the first
   was the weak link.
   - **Re-check with** starts on the model you last re-checked with here; the first time, on the
     model that heard your recording. An engine you have not set up yet errors until you add its
     key or [endpoint](../glossary/README.md#endpoint).
   - **Hint the expected answer** (beside **Re-check**, on by default) tells the speech model the
     answer the card expects before it hears your recording, as grading does. Untick it to hear
     what the model makes of your recording alone; your recording is heard again at once. The
     panel remembers it.

   ![Re-check with: a Provider, a Model, and the Re-check button](images/p03-recheck.png)
4. **Hear your sounds.** In the panel, set **Listen to** to **Sounds** and pick a **Sounds
   model** just below it. The panel remembers both, and adds a section with one card per word
   of the answer:
   - **should sound** is the word in sound symbols (IPA, such as */s ɜː v/*); **heard** is what the
     sounds model heard there.
   - A card with a red edge has differences, one line each: */ɜː/ heard as /oʊ/* (you made another
     sound), */f/ not heard*, or *extra /t/* (a sound you added).
   - *no reference sounds* marks a word with no known sounds (a name, a number): it is skipped.
   - **Is it me or the model?** also sends the synthetic voice to the sounds model: if it hears a
     difference on the synthetic voice too, the sounds model is the weak link for that word.

   The sounds model is one that hears sounds rather than words, installed on a server of your own
   (see [Local server](../local-server/README.md#which-speech-models-to-install)). None yet: the
   link under the picker opens **🔑 Keys**, where you **⬇ Download** it in your server's **Speech
   model** list.

### Words vs Sounds: how the check works

1. **The shared steps.** You answer by voice and Voice Answer keeps your recording. The speech
   model turns it into words (for example *Stove*), and Voice Answer grades those words against
   the answer (*surf*). The sounds model plays no part in grading. On the back, the 🗣 or the
   shortcut opens the check, where **Listen to** offers **Words** or **Sounds**.
2. **Words.** A speech model (the one that heard your recording, or the one picked in
   **Re-check with**) returns words, each with how sure it was. Each word of the answer is
   compared, and a wrong one is shown in red: *surf → heard "Stove"*. You learn which word was
   wrong, not which sound.
3. **Sounds.** Your recording and the answer's text go to the sounds model (wav2vec2, on the
   CPU). It hears your recording as sounds, */s t ɑː f/*, without guessing words, and turns
   the answer into its standard sounds, */s ɜː f/*, from a pronunciation dictionary. The two
   are lined up:

   ```
   standard: s – ɜː f
   you:      s t ɑː f
   ```

   The differences are named: an extra */t/* after */s/* (a pause that sounds like "st"), and
   */ɜː/ heard as /ɑː/* (a vowel too open). You learn exactly which sound to practise.

| | Speech model | Sounds model |
|---|---|---|
| Gives | words | sounds |
| Used for grading | yes | no |
| Where | Voice Answer, and **Words** here | **Sounds** here only |
| Answers | "Which word did you say?" | "How did you pronounce each sound?" |

**Diagnostic only:** Sounds never changes the card's grade, and picking a sounds model never
replaces Voice Answer's speech model.

### In the playground

1. **Try it without a card.** *AI settings* → **Speech** → **Test playground**. Type
   what you mean to say in **Expected text (optional)**, then record or choose a file.

   ![AI settings, Speech: the Test playground with Expected text (optional)](images/p04-playground.png)

## Watch out

- **It never changes the grade.** Nothing you pick here (hint, Listen to, models) reaches the
  grade.
- **Your recording is temporary.** It is kept on this computer until the next card, the end of the
  review, or Anki closing. It is never saved in your collection or synced.
- **Every speech engine is reached over the network.** It receives the recording again, and the
  synthetic voice too; some report no confidence per word.
- **Auto Flip** waits while the panel is open: the card is not graded by its timer.

## When something looks wrong

| You see | What to do |
|---|---|
| No **Pronunciation check** button | It shows only on the back of a card you answered by voice, until the next card. Use the 🗣 in the bottom bar or `Ctrl+Shift+K`. |
| The 🗣 in the bottom bar is dimmed | Nothing to check yet: answer the card by voice, then show the answer. |
| *"No recording of this card is kept"* | The recording was let go when the card changed. Answer the card by voice again. |
| **🔊** or *Is it me or the model?* shows a voice error | Set a default voice in *AI settings* → **Sound**, and press **Run test** there. |
| **Re-check** takes long the first time | That model size is downloading; a progress window says so. |
| *"Re-check failed: …"* | The model picked in **Re-check with** could not run; the message says why. Pick another, or set it up in *AI settings*. |
| *"Choose a Sounds model…"* in the Sounds section | Pick one in **Sounds model**. None listed: press **Download a sounds model in AI settings → Keys**, then **⬇ Download** the sound recogniser in your server's **Speech model** list. |
| *"This server answered without sounds…"* | The server is older than 1.2, or the model picked hears words. Update the server, or pick the sound recogniser. |
| Many sounds marked on a word you are sure of | The sounds model can mishear too: press **Is it me or the model?**. A difference on the synthetic voice as well is the model's, not yours. |
| The panel covers the card | The window is too narrow for both. Widen the window, or drag the panel's edge to make it narrower. |

## Where

- On the back of a card you answered by voice: **🗣 Pronunciation check**, the 🗣 in the bottom bar,
  or `Ctrl+Shift+K`.
- In the panel itself: **Re-check with** and **Hint the expected answer**, **Listen to** (Words
  or Sounds), **Sounds model** and its link to *AI settings* → 🔑 **Keys**.
- *AI settings* → **Speech** → **Test playground**: the same panel, under a transcribed take.

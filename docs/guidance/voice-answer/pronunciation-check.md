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
   - **Re-check with** starts on Voice Answer's own speech-to-text choice until you pick another;
     an engine you have not set up yet errors until you add its key or [endpoint](../glossary/README.md#endpoint).

   ![Re-check with: a Provider, a Model, and the Re-check button](images/p03-recheck.png)

### In the playground

1. **Try it without a card.** *AI settings* → **Speech** → **Test playground**. Type
   what you mean to say in **Expected text (optional)**, then record or choose a file.

   ![AI settings, Speech: the Test playground with Expected text (optional)](images/p04-playground.png)

## Watch out

- **It never changes the grade.** Your answer is always transcribed without the expected answer, so
  a mispronounced word is not hidden.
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
| The panel covers the card | The window is too narrow for both. Widen the window, or drag the panel's edge to make it narrower. |

## Where

- On the back of a card you answered by voice: **🗣 Pronunciation check**, the 🗣 in the bottom bar,
  or `Ctrl+Shift+K`.
- *Tools → Omnia* → **Voice Answer** → **Re-check with**: the model the panel offers first.

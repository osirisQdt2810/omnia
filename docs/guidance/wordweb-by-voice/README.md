# Wordweb by voice

## How to use

The **AnkiVocabulary** sample's wordweb card shows a word with up to three blanks: its closest
synonym (≈), its opposite (≠) and a word family form in a sentence (⟲), each with its first
letter. Wordweb by voice asks those blanks out loud, one after another, and you say each word:
no keyboard, no mouse. It hears you with [Voice Answer](../voice-answer/README.md), so Voice
Answer must be on.

1. **Make the word family's sentence audio.** In Smart Notes, generate the field **Relation
   (family cloze audio)** for your AnkiVocabulary notes once: it is the word family's sentence
   spoken with a beep at the gap. A note without it hears “Word family: fill the gap” instead.
2. **Switch it on.** In *Tools → Omnia* → **Samples** → **AnkiVocabulary**, turn on **Answer
   wordweb by voice** for the AnkiVocabulary [note type](../glossary/README.md#note-type). Its
   other settings appear under it: **Say what each blank asks** (on), **Word family sentence
   audio** (the field above) and **Grade the card from the blanks** (on).

   ![AnkiVocabulary's pane: Answer wordweb by voice on, its three settings indented under it](images/03-settings.png)
3. **Review a wordweb card.** The front plays the definition. Then a voice says “Synonym, starts
   with S”: the ≈ blank lights up and Voice Answer listens. Say the word.
4. **Each blank in turn.** Right, the blank turns green with the word; wrong, it turns red with the
   word and what was heard, and the next blank is asked at once. Then “Opposite, starts with F”,
   then the word family's sentence with its beep. A blank the note does not have is skipped.

   ![The wordweb front: ≈ tough said right, ≠ asked now](images/01-asking.png)
5. **The grade.** Once every blank is said, the card shows each blank's score and the grade, and
   turns over. The grade is the mean of the blanks' spoken scores, read by Voice Answer's
   **Grade bands for spoken answers**. [Grading Status](../grading-status/README.md) shows the
   same line.

   ![Every blank heard: ≈ right, ≠ wrong with what was heard, ⟲ right, and the score line](images/02-heard.png)

Example: the word is *robust*. You hear its definition, then “Synonym, starts with S”: you say
*sturdy* ✓ (100%). “Opposite, starts with F”: you say *weak* ✗ (0%), and it goes straight on. The
word family's sentence plays, “The bridge was built to last, its ___ was tested”, with a beep:
you say *robustness* ✓ (90%). The card shows `≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard`.

## Watch out

- **Voice Answer must be on.** Without it the card stays as the sample draws it (its first
  letters, its buttons), and a short note says Voice Answer is needed.
- **Only the word whose first letter is shown counts.** Another synonym of the word, or another
  form of it, is wrong: the blank asks for that one word.
- **How you are heard is Voice Answer's.** Its microphone, [Bias
  recognition](../voice-answer/README.md#bias-recognition), the spoken verdict (“Not quite”, with its pause) and
  the grade bands follow Voice Answer's settings for the AnkiVocabulary note type.
- **One listener per card.** Turning this on is refused, with the reason, while Voice Answer
  itself answers the wordweb card by voice (Voice Answer switched on for that card in its **Note
  types / cards**). Installing AnkiVocabulary switches Voice Answer off there. While this is on,
  Voice Answer's **Note types / cards** does not open the wordweb card: it says AnkiVocabulary
  answers it by voice.
- **Turning the card early** (Space, **Show answer**) ends the blanks: the ones not said yet
  count 0.

## When something looks wrong

| You see | What to do |
|---|---|
| “needs Voice Answer switched on” | Turn on Voice Answer in *Tools → Omnia* → **Reviewing** |
| The switch turns itself off with a reason | In Voice Answer › **Note types / cards**, switch AnkiVocabulary › wordweb off with its **On/Off** icon, then switch this on |
| The word family is asked with “Word family: fill the gap” | Generate **Relation (family cloze audio)** with Smart Notes |
| Nothing is heard | Check Voice Answer's **Microphone**, and say the word after the prompt ends |
| The card is not graded | **Grade the card from the blanks** is off, or a blank could not listen (its reason was shown) |

## Where

- Tools → Omnia → **Samples** → **AnkiVocabulary** → **Answer wordweb by voice**.
- The same settings: Tools → Omnia → **Features** (right of **Samples & study**) → **Wordweb by
  voice**.

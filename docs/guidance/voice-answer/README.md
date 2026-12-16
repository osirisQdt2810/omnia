# Voice Answer

## How to use

Voice Answer lets you say your answer instead of typing it. Speech recognition is reached over the
network — a cloud key or one of your own [endpoints](../glossary/README.md#endpoint) — and has no default until you pick one.

You study a [speaking card](terms.md#speaking-card):

1. **Set up speech recognition, once.** *Tools → Omnia* → the ⚙ at the left of **AI** (**AI
   settings**) → **Speech** → pick a **[Provider](../glossary/README.md#provider)** (OpenAI, Groq, or your own
   [omnia-infer](../glossary/README.md#omnia-infer)) and enter its key on **🔑 Keys**: see [AI settings](../ai-settings/README.md).
2. **Switch Voice Answer on.** **Speech model** stays on **[Omnia’s default](../glossary/README.md#omnias-default)** unless you
   give it its own under **Model**.

   ![Voice Answer's page: Record shortcut, Speech model and Mode](images/02-pane.png)
3. **Choose the cards it runs on.** Under **Fields per note type**, add your [note type](../glossary/README.md#note-type)
   (**Add a note type…**), then click its name: tick **All cards**, or only the cards you answer
   aloud. Each ticked card is a chip; click a chip to set up that card below it.
   - **Key phrases field**: the [field](../glossary/README.md#field) listing what a good answer says, `||` between phrases:
     *wake up || have breakfast || take the bus || listen to a podcast*. Any field works: on a
     vocabulary card, the word itself (*Word*). A card without one shows ⚠: it is heard, never
     graded.
   - **Reduce words to their stem**: on, *invested* counts for *invest* and *resilient* for
     *resilience*; off, only the word itself counts. Turn it off when the exact word is the answer.
   - **Model answer fields**, **Language** and **Mode** are that card's too.
   - ✕ on a chip removes the card; **Undo** in the toast brings it back. A card not ticked is not
     answered by voice. A note type not on the list runs on every card, worked out from the card.

   ![Fields per note type: Vocabulary (demo) with the chips Word and ⚠ Meaning](images/03-cards.png)
4. **Meet the card.** It asks *Describe your morning routine.* Its **KeyPhrases** field lists the
   four points to cover.

   ![The question side: the bar reads Edit, 🎤, 🗣 and the Grading Status label](images/03-question.png)
5. **Speak.** Press `Ctrl+Shift+R` (`Cmd+Shift+R` on macOS), or the 🎤 after **Edit**. The button
   turns red: **Recording…**. Say your answer.
   - The first time, your system may ask whether Anki may use the microphone: allow it.
   - On your own omnia-infer, install the speech model on its card in **🔑 Keys** first (its [weights](../glossary/README.md#weights)
     download then), so the first answer does not wait for the download.

   ![The 🎤 button reads "Recording…" in red](images/04-recording.png)
6. **Stop and read the result.** Press the shortcut again. The card turns over: **You said:**,
   *3/4 key phrases (75%)*, and the missed phrase with ✗.
   - **How the score is made:** N of M [key phrases](../glossary/README.md#key-phrases). A phrase counts when you said at least
     **Phrase match** (60%) of its words, in any order. 3 of 4 phrases is 75%.
   - **Also check meaning** (off by default) also counts a missed phrase you said in other words,
     *over time* for *in the long run*, when its Sentence embedding model finds it close enough
     (**Meaning match**). The first check compares words and needs nothing; this one asks the
     model. MiniLM reads English only; a multilingual model reads every language.
   - With **Grade spoken answers** on, the **Grade bands** track turns the score into the grade,
     not an AI model: Again below **Hard from** (50%), Hard from there, Good from **Good from**
     (80%), Easy from **Easy from** (95%). Drag a mark to move it. 75% is Hard: the label reads
     *→ Hard by Voice Answer*. Nothing else lowers it: a hint costs a spoken answer nothing.
     Drag the Easy mark to the right end for *Easy: 100% only*: only a perfect score is Easy, and
     99% is Good.
   - **Show the answer after transcribing** (per card, in Fields per note type › the card ›
     **Advanced**) off lets you check your words before the card turns.

   ![The back: You said, 3/4 key phrases (75%), "listen to a podcast" missed](images/05-result.png)
7. **Check a misheard word.** Press **🗣 Pronunciation check** under what you said. It tells you
   whether a wrong word was you or the speech model: see [Pronunciation check](pronunciation-check.md).

   ![The 🗣 Pronunciation check button](images/06-pronunciation-button.png)

### Who grades a spoken answer

- On a card with a typing box, including a Memory Stages choice, your words go into the box.
  Answer Grading checks them letter by letter; Voice Answer also checks them, by the card's key
  phrases.
- The grader higher in Grading Status › **Grading order** decides. Answer Grading is higher by
  default. Move Voice Answer up to let the spoken score decide, for example when spelling should
  not count.
- A click on an option, or a tap in a template's quiz, is graded by Answer Grading's **Choice**
  section.
- A card with no box and no options is graded by Voice Answer alone.

### When you hesitate

You may say a short answer (a word, a phrase or a sentence) with wrong tries or a restart. Voice
Answer looks for it in what you said and ignores *uh*, *um*, *sorry*, *I mean* and repeated words:

- **Said at the first try:** graded as usual.
- **Found after wrong tries or a restart:** right, but *self-corrected*. The back says so under
  the score. With **Grade spoken answers** on, its score pays the **Self-correction penalty**
  (25% by default) and then falls into the Grade bands: a full answer after one wrong try scores
  100% × (1 − 0.25) = 75%, which is Hard. 0% grades it as a fluent answer.
- **Listed among many tries:** more than **Tries allowed** (3), or more than **Extra words per
  answer word** (3), counts as a guess: Again.

Example: a card asks for the word meaning *able to recover quickly*, with the key phrase
*resilient*. You say *"Robust… strong… resilient."* The back reads *Self-corrected (3 tries)* and
the card is graded Hard. *"Resilient."* at once is Easy; *"Cat, dog, bird, fish, resilient."* is
Again.

- **Only the answer is kept:** *"Headstand… handstand"* for *handstand* is typed into the box
  and shown as *handstand*, with a small *heard: Headstand Handstand* note under it, on every
  card, typing cards included.
- **Answer matching** (its own group of settings) sets the rule: *Tolerant* (the default, as
  above) or *Exact*, where only the answer said exactly as written counts.
- **Sentence match** (90%): how much of a phrase or sentence answer you must say, in its order.
- **Word match (spelling + sound)** (0.80): how alike a word you said must be to the answer
  word. *headstand* against *handstand* scores 0.78: not accepted at 0.80, accepted at 0.75. How
  it all fits together: [How Tolerant lines your words up with the answer](#how-tolerant-lines-your-words-up-with-the-answer).
- **Per extra try** (under Grading, off by default, shown while the penalty is above 0%): the
  penalty is paid once per wrong try, each on what is left, never above 100%. 25% per try: one
  wrong try → 75%, two → 56% (0.75 × 0.75), which is Hard.
- **Answer matching is the same for every card.** Per note type, under the card's **Advanced**,
  **Voice Answer grades this note type** off still listens and checks, but sets no grade.
- A long model answer is not looked for as a whole: its key phrases are checked as before.

### How the spoken score is worked out

With **Grade spoken answers** on, a spoken answer gets a score from 0% to 100%, and the
**Grade bands** turn it into a grade (by default: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy):

**score = correct × speed × (1 − hesitation) × (1 − self-correction)**

- **Correct:** each key phrase earns what you got right, and the card takes their mean. Each
  word of a phrase earns how alike the word you said is (spelling, word forms, sound), and the
  phrase their sum divided by its words; under **Least share of a phrase** (34%) it earns
  nothing. A phrase **Also check meaning** finds in your answer earns 100%.
- **Speed:** within **Grace before speed counts** (2 s, plus 0.5 s for each key phrase after
  the first; set the second number to 0 for a fixed grace) it keeps 100%. Then it falls in a
  straight line to **Slow score** (75%) at **Wait for you to speak** (6 s). It counts from when
  listening starts, so Manual mode is not timed.
- **Hesitation:** fillers (*um*, *uh*), long pauses (the *…* the speech model writes) and
  stretched sounds (*sooo*). One per key phrase is free; each one more costs **Cost per
  hesitation** (5%), up to **Most** (15%).
- **Self-correction:** the **Self-correction penalty** (25%), on the corrected phrase's share
  only, and never more than the penalty in all.

Each part has its own switch in the **Spoken score** group under Grading, the same for every
card. Grading Status shows how the score was worked out, every factor listed even at 1.00 so the
whole formula is visible, for example *correct 100% × speed 0.88 × hesitation 0.95 ×
self-correction 1.00 = 83% → Good*.

#### A worked example, step by step

The card asks *"Why did your weekend plans change?"*, with the key phrases **weather forecast**
and **postpone the picnic**. After 3.5 s you say: *"Um, so the whether forcast said it would rain
all day, uh, so we decided to postpone our picnick until next weekend."*

1. **Clean the words.** *um* and *uh* are taken out and counted: 2 hesitations.
2. **Score each pair of words** (1.00 is the same word; a pair counts from 0.80):

   | Key phrase word | Heard word | Score | Paired? |
   |---|---|---|---|
   | weather | whether | 0.90 (sounds the same) | ✓ |
   | forecast | forcast | 0.88 | ✓ |
   | postpone | postpone | 1.00 | ✓ |
   | the | the (early in the answer) | 1.00 | ✗ it comes before *postpone* |
   | the | our | 0.00 | ✗ |
   | picnic | picnick | 0.86 | ✓ |

3. **Find each phrase's best line-up.** *weather forecast* = (0.90 + 0.88) ÷ 2 = **0.89**.
   *postpone the picnic* = (1.00 + 0 + 0.86) ÷ 3 = **0.62** (*the* is missing).
4. **Correct** = (0.89 + 0.62) ÷ 2 = **0.75**.
5. **Speed:** grace = 2 + 0.5 = 2.5 s; 3.5 s is 1 s past it, out of the 3.5 s up to the 6 s
   wait: 1 − 0.25 × 1 ÷ 3.5 = **0.93**.
6. **Hesitation:** 2, and 2 are free (one per key phrase): nothing to pay.
7. **Self-correction:** none.
8. **Score** = 0.75 × 0.93 = **70% → Hard**.

With **Also check meaning** on, *postpone our picnic* means *postpone the picnic*: it earns 1.00,
correct = 0.94, and the score is 0.94 × 0.93 = **88% → Good**.

#### How a key phrase is matched

1. The transcript is cleaned: fillers, case and punctuation go.
2. Each key phrase is lined up with the whole transcript on its own: its words in their order,
   other words allowed between them, and the phrases in any order.
3. The phrase earns the paired words' scores, summed, divided by its number of words; only a pair
   of 0.80 or more is paired, and under 0.34 the phrase earns 0.

For example *delivered on time* heard as *"deliverd on time"*: (0.89 + 1 + 1) ÷ 3 = **0.96**.

**The best line-up, step by step:** the key phrase *delivered on time*, heard *"we delivered in
time"*.

| | we | delivered | in | time |
|---|---|---|---|---|
| **delivered** | 0.11 | **1.00** | 0.11 | 0.22 |
| **on** | 0.00 | 0.00 | 0.50 | 0.00 |
| **time** | 0.25 | 0.22 | 0.25 | **1.00** |

*on* and *in* share one letter of two and a sound code too short to count: 0.50, not paired.
The ways to line the words up in order:

- *delivered* with *delivered* and *time* with *time*, *in* skipped, *on* missing: **2.00** (the
  best);
- *delivered* alone: 1.00; *time* alone: 1.00;
- *on* with *in*: not allowed (under 0.80).

So the phrase earns 2.00 ÷ 3 = **0.67** on words alone, and 1.00 when **Also check meaning** finds
the same meaning.

| You say | Words alone | With Also check meaning |
|---|---|---|
| delivered on time | 1.00 | 1.00 |
| deliverd on time | 0.96 | 1.00 |
| delivered in time | 0.67 | 1.00 |
| delivered late | 0 (0.33 is under 0.34) | 0 (the opposite meaning) |
| arrived on schedule | 0 | 1.00 if close enough in meaning |
| finished the project | 0 | 0 |

Nothing has to be split up first; a word left unpaired counts as missing; only **Also check
meaning** rescues a paraphrase.

#### Edge cases

Key phrases: ① *tight deadline* ② *split the work* ③ *daily check-ins* ④ *delivered on time*.

| # | What you say | What it earns |
|---|---|---|
| 1 | The phrases in another order (④ ③ ② ①) | 1.00 each: their order does not matter |
| 2 | *"on time, we delivered"* | ④ 0.67: the best line-up is *on time*; 1.00 with meaning on |
| 3 | *"delivered everything on time"* | ④ 1.00: words in between are fine |
| 4 | *"we delivered it"* | ④ 0: 0.33 is under 0.34 |
| 5 | *"delivered on thyme"* | ④ 0.97: *thyme* sounds like *time* (0.90) |
| 6 | *"delivered late, sorry, delivered on time"* | ④ 1.00 from the best line-up; when the answer is found self-corrected, 25% ÷ 4 = −6.25% |
| 7 | *"tight deadline"* with a second phrase *deadline extension* | 1.00 and 0.50: one word can serve two phrases |
| 8 | *"shipped on time"* | ④ 0.67 on words alone; 1.00 with meaning on |
| 9 | A phrase not said | 0, which takes 25% off correct |

#### A whole answer

After 3 s (grace 2 + 3 × 0.5 = 3.5 s with four key phrases) you say: *"Um, we deliverd on time —
thanks to daily check-ins. I had to split up the work… under a tight deadline."* The phrases earn
1.00 / 1.00 / 1.00 / 0.96, so correct = **0.99**; speed 1.00; one *um* and one pause, with four
free: nothing to pay. Score **99% → Easy**.

#### One word: *evoke*

Grace 2 s, wait 6 s, slow score 75%, default bands.

| You say | When | Worked out | Grade |
|---|---|---|---|
| *"evoke"* | 1.2 s | 100% | Easy |
| *"evokes"* | 1.2 s | another form of the word: 0.90 → 90% | Good |
| *"um… evoke"* | 4 s | speed 0.88 × hesitation 0.95 × self-correction 1.00 (a filler and a pause, one free) → 83% | Good |
| *"um, uh… evoke"* | 6 s | speed 0.75 × hesitation 0.90 × self-correction 1.00 → 68% | Hard |
| *"invoke… evoke"* | 3 s | speed 0.94 × hesitation 1.00 × self-correction 0.75 → 70% | Hard |
| *"provoke"* | 1.2 s | 0.57, under 0.80: not the word → 0% | Again |

*evokes* counts as *evoke* only while the card's **Reduce words to their stem** is on.

#### Wrong phrases

After 3 s: *"We had a tight timeline, I divided the tasks, we had weekly meetings, and we shipped
on time."*

- Words alone: ① 0.50 (*tight*) ② 0 (*the* alone is 0.33, under 0.34) ③ 0 ④ 0.67 → correct
  **0.29 → Again**.
- With **Also check meaning** finding ①, ② and ④: 1 / 1 / 0 / 1 → **75% → Hard**.

### How Tolerant lines your words up with the answer

Every answer word is compared with every word you said, for spelling and sound: a score from 0
to 1. A pair counts only at **Word match** or more (0.80 by default).

Then a table is filled, one row per answer word and one column per word you said. Each cell
keeps the best of three moves:

- **pair** the two words: earn their score;
- **skip a word you said**: an extra word, −0.1;
- **miss an answer word**: −1.0.

Words before the first pair and after the last cost nothing, so the answer may start and end
anywhere in what you said, but its words keep their order. Reading the table back from its best
cell tells which word you said paired with which answer word:

- **Coverage** = paired answer words ÷ answer words (it must reach **Sentence match**);
- **extra words** = words you said that paired nothing ÷ answer words (at most **Extra words per
  answer word**);
- words before the start that open the answer again are **restarts**: the answer is
  *self-corrected*, and its score pays the **Self-correction penalty**.

A small example: the answer is *cat sat*, you said *cat sa cat sat*. *sa* against *sat* scores
0.67, under 0.80, so they do not pair.

|         | –  | cat | sa   | cat | sat   |
|---------|----|-----|------|-----|-------|
| –       | 0  | 0   | 0    | 0   | 0     |
| **cat** | −1 | 1   | 0.9  | 1   | 0.9   |
| **sat** | −2 | 0   | −0.1 | 0   | **2** |

The best cell is 2, under *sat*. Read back, *sat* pairs with *sat* and *cat* with the second
*cat*. The first *cat* comes before the start and opens the answer again: one restart, so
self-corrected. Coverage 2 of 2.

A bigger one: the answer is *the cat sat on the mat*, you said *"um, the cat sa- the cat sat on
a the mat"*.

1. The filler goes: *the cat sa the cat sat on a the mat*.
2. The answer's words pair in order: *the cat sat on [a] the mat*. *the cat sa* before it is a
   restart, and *a* inside is an extra word.
3. Coverage 6 of 6 = 100%, at least **Sentence match** (90%). Extra words 4 (*the, cat, sa, a*)
   ÷ 6 = 0.7, at most 3: said.
4. A restart was found: self-corrected, so the score pays the penalty (100% × 0.75 = 75%, Hard by
   default). The box gets *the cat sat on the mat*.

*"the cat on the mat"* misses *sat*: 5 of 6 = 83%, under 90%: not said.

### Answer hands-free

1. **Set Mode to Auto (hands-free).** It listens once the question's audio has finished and
   **Start listening after** (1 s) has passed, and stops when you pause for **End after a pause
   of** (1.2 s).

   ![Voice Answer's page with Mode set to Auto (hands-free)](images/07-mode-auto.png)
2. **Just speak.** The 🎤 reads **Listening…** with a dashed outline. In a noisy room, set
   **Sensitivity** to *Low*.
   - On a quiz card, say the option's number, its letter or its words.

   ![The 🎤 button reads "Listening…" with a dashed red outline](images/08-listening.png)

## Watch out

- **Auto Flip:** in *Manual* mode its timer keeps running while you record. Pause it with
  `Ctrl+J`, or use *Auto (hands-free)*, which holds Auto Flip until you have answered.
- **Typing cards** are measured twice: by Answer Grading (the box) and by Voice Answer (the key
  phrases). Only the one higher in the [grading order](../glossary/README.md#grading-order) counts.
- **Overdue Guard** keeps a [coverage](terms.md#coverage) grade on an overdue card while **Spoken answers** is ticked
  among its [trusted answers](../glossary/README.md#trusted-answers). [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Without a Key phrases field** a card is not graded. Japanese, Chinese or Thai answers get no
  score.
- **Your recording goes to the speech-recognition provider you picked:** a cloud one, or your
  own [endpoint](../glossary/README.md#endpoint) (on this computer, [omnia-infer](../glossary/README.md#omnia-infer) keeps it here).
- **The meaning check needs a Sentence embedding model:** turn on **Also check meaning**, then pick
  one in **Sentence embedding model** just below it ([Omnia’s default](../glossary/README.md#omnias-default) until you do). It lists the
  models installed on your [endpoints](../glossary/README.md#endpoint): install one on the endpoint's card in **🔑 Keys** first.
- **Endpoints and keys are per computer.** Add them on each computer you review on.
- **A narrow window** or Anki's **Hide bottom bar during review** hides the 🎤. Pick a corner in
  **Position**. The 🗣 is in the bar only while the 🎤 is.
- **Recognising a word said on its own:** use the computer's built-in microphone rather than a
  Bluetooth headset's. A headset microphone sends low-quality sound that blurs sounds like *s*
  and *f*, so "surf" can come out as another word. **Bias recognition toward the expected
  answer** (on by default, under **Recognition**) tells the speech model which answer the card
  expects, so it is not heard as a more common word; the model still writes what you said, and
  that is what is graded. It sends only the expected answer, whole, for a word or a sentence,
  for example: *English vocabulary practice. Expected answer: surf.* If the hinted result comes
  back empty or under 15% sure, your answer is heard again without the hint and the better one
  is kept. The Pronunciation check has its own **Hint the expected answer**, in its window.
- **Capitals and end marks from speech:** with **Ignore capitalisation and end punctuation from
  speech** on (the default, under **Recognition**), what you say goes into a typing box with the
  card's own capitals and without the full stop, ! or ? the speech model adds, so "Knitting
  needle." is not counted wrong against "knitting needle". Typed answers are never changed.
- **After transcribing, per card:** in Fields per note type › the card, click **Advanced ›** to
  open it (it stays open or closed as you left it). **Show the answer after transcribing** (on
  by default) turns the card once your words are written down. **When nothing is heard**, shown
  only while it is on, decides what Auto mode does when you say nothing: **Show the answer
  anyway** (the default), or **Stay on the question** until you press to answer again. A wrong
  answer still shows the answer and is graded. A note type not in the list uses the defaults.
- **Settings appear with their switch:** a setting that only acts under another (Position under
  **Show the 🎤 button**, the Auto settings under **Mode**) is hidden while that switch is off,
  and keeps its value. **Start listening after** goes from 0 s in steps of 0.25 s.
- **Headphones are not needed in Auto mode:** it starts listening only after the card's own
  audio has finished (and **Start listening after**, 1 s). They help only if you replay the
  audio while it listens, or a template starts its audio late; for the latter, raise **Start
  listening after**.

## When something looks wrong

| You see | What to do |
|---|---|
| *"… now runs in omnia-infer: install it …"* | A choice from an older version named the deleted local engine. Pick a speech-recognition model (step 1). |
| *"No sentence-embedding model is chosen"* | Pick one in **Sentence embedding model**, just below **Also check meaning** on Voice Answer's page. It lists none? Install one on your [omnia-infer](../glossary/README.md#omnia-infer) [endpoint](../glossary/README.md#endpoint)'s card in **🔑 Keys**. Or turn the meaning check off. |
| *"Could not open the microphone"* | Check the system's microphone permission for Anki, and that a microphone is connected. |
| *"Nothing was heard"* | The recording was silent or too quiet. Move closer to the microphone. |
| No 🎤 after **Edit** | The window is too narrow, or the bar is hidden. Widen it, or pick a corner in **Position**. The shortcut works either way. |
| The shortcut does nothing | Another key already uses it; Omnia named it when you started reviewing. Pick another **Record shortcut**. |
| The card flipped by itself while you spoke | Auto Flip is timing it in *Manual* mode. Pause it (`Ctrl+J`) or switch **Mode** to *Auto (hands-free)*. |
| *No answer* although you spoke | It did not hear you start. Set **Sensitivity** to *High*, or raise **Wait for you to speak**. |
| It switched to *press to stop* | Omnia could not hear the microphone live. Check the input device, or try another (a Bluetooth headset can do this), then press the shortcut or the 🎤 to finish the answer: it is still recorded and graded as usual. |
| *"Voice Answer is not set up for this card"* | Its note type is on **Fields per note type**, but this card is not ticked. Click the note type's name and tick it, or **All cards**. |
| A card's chip shows ⚠, or it is never graded | Click the chip and pick its **Key phrases field**. |
| A word form you said is marked ✗ | The card's **Reduce words to their stem** is off: only the exact word counts. Turn it on, if a form should count. |
| What you said is compared with the wrong text | Add the [note type](../glossary/README.md#note-type) under **Fields per note type** and choose its **Model answer fields**. |
| A word you said clearly comes out as another word | Speak into the built-in microphone, not a Bluetooth headset's, and keep **Bias recognition toward the expected answer** on. |
| A [key phrase](../glossary/README.md#key-phrases) you said is marked ✗ | The model may have misheard: open the **Pronunciation check**. Or lower **Phrase match** a little. |
| *Self-corrected* although you said the answer once | A word before it counted as a try. Say only the answer, or set **Answer matching** to *Exact*. |
| Graded Again although you said the answer | It came after too many tries or words. Say it alone, or raise **Tries allowed** or **Extra words per answer word**. |
| The first transcription takes long | Your own server is loading the model. Later ones take seconds. |

## Where

- *Tools → Omnia* → **Voice Answer**, under **Reviewing**: its switch and settings.
- **Fields per note type**: the cards it runs on and their fields. Its grade bands apply to every
  card.
- Grading Status › **Grading order**: whether Answer Grading or Voice Answer decides.
- *Tools → Omnia* → ⚙ **AI settings** → **Speech**: [Omnia's default](../glossary/README.md#omnias-default) speech model; **🔑 Keys**: your [endpoints](../glossary/README.md#endpoint) and their models.
- In the reviewer: `Ctrl+Shift+R`, or the 🎤 after **Edit**.
- [Voice Answer terms](terms.md): the words only it uses; the ones it shares are in the
  [glossary](../glossary/README.md).

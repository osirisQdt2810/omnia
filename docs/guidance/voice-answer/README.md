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

   ![Voice Answer's page, Listening: Shortcut to record an answer, Language you answer in, Microphone, How noise is handled and How recording starts](images/02-pane.png)
3. **Set up your cards.** Voice Answer runs on every card with the settings on its page (click a
   title with › to open it):
   - **The card's answer** holds the fields it reads. They are a note type's own, so they are
     chosen only for a note type or card (see the next point); on the page they read *Pick a note
     type / card under Note types / cards to choose its fields*. Left blank, Voice Answer works
     them out from the card:
     - **Model answer fields** (always used): on a cloze card the hidden text, otherwise the
       first field the back shows that the front does not (*Back* on a Basic card).
     - **Key phrases field** (optional): the [field](../glossary/README.md#field) listing what a good answer
       says, `||` between phrases: *wake up || have breakfast || take the bus || listen to a
       podcast*. Blank finds a field named like *Key phrases* (*KeyPhrases*, *Key Phrases*); any
       other field works once you pick it, on a vocabulary card the word itself (*Word*). A card
       with no key phrases is heard and graded only as a short answer; pick **None** when the note
       type has none ([A note type without key phrases](#a-note-type-without-key-phrases)).
   - **Reduce words to their stem** (in **Grading › Answer match ›**): on, *invested* counts for
     *invest* and *resilient* for *resilience*, for the model answer and the key phrases alike;
     off, only the word itself counts. Turn it off when the exact word is the answer.
   - **Language you answer in** is under **Listening**.
   - **One note type or card its own way:** press **Note types / cards** beside **Guide**, then
     **Add a note type or card…**. Until you change it, a card uses its
     [note type](../glossary/README.md#note-type)'s settings, and a note type uses the page's (the banner says so); press
     **Customise** and change what differs: each change is saved as you make it. Every setting can differ this way, from
     **How recording starts** to the **Spoken score**, and so can the **Speech model** and the **Scoring model**
     ([A model per note type](#a-model-per-note-type)); the shortcuts and the 🎤 button are the
     same everywhere.
   - **Only one card of a note type by voice:** switch the note type off with its **On/Off**
     icon, then add its card (for example *mean2word*) and switch it on. Settings are kept.
   - **Only the note types you list:** at the foot of **Note types / cards**, switch **Run on
     other note types** off. Voice Answer then answers only the note types and cards listed.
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
     **Share of a key phrase to say** (60%) of its words, in any order. 3 of 4 phrases is 75%.
   - **Also check meaning** (off by default) also counts a missed phrase you said in other words,
     *over time* for *in the long run*, when its Sentence embedding model finds it close enough
     (**How close the meaning must be**). The first check compares words and needs nothing; this one asks the
     model. MiniLM reads English only; a multilingual model reads every language.
   - With **Grade spoken answers** on, the **Grade bands for spoken answers** track turns the score into the grade,
     not an AI model: Again below **Hard from** (50%), Hard from there, Good from **Good from**
     (80%), Easy from **Easy from** (95%). Drag a mark to move it. 75% is Hard: the label reads
     *→ Hard by Voice Answer*. Nothing else lowers it: a hint costs a spoken answer nothing.
     Drag the Easy mark to the right end for *Easy: 100% only*: only a perfect score is Easy, and
     99% is Good.
   - **Show the answer after transcribing** (under **After answering**) off lets you check your
     words before the card turns.
   - **Answer panel** (under **Listening**: **On the answer**, then **Your answer**) sets how much
     of this the back shows: **Full** (all of it, the default), **Compact** (only **You said:**
     and *✓ Correct*, *✗ Not quite* or *No answer*; with **Ask the AI for feedback** on, **More**
     opens the rest) or **Off** (nothing, and the AI is not asked; the spoken verdict and the
     grade still work). A note type or card can have its own.

   ![The back: You said, 3/4 key phrases (75%), "listen to a podcast" missed](images/05-result.png)
7. **Check a misheard word.** Press the **🗣** in the bottom bar. It tells you
   whether a wrong word was you or the speech model: see [Pronunciation check](pronunciation-check.md).

   ![The 🗣 Pronunciation check in the bottom bar](images/06-pronunciation-button.png)

### Who grades a spoken answer

- On a card with a typing box, including a Memory Stages choice, your words go into the box.
  Answer Grading checks them letter by letter; Voice Answer also checks them, by the card's key
  phrases.
- The grader lower in Grading Status › **Grading order** decides. Voice Answer is lower by
  default. Move Answer Grading down to let the typed score decide, for example when spelling
  should count.
- A click on an option, or a tap in a template's quiz, is graded by Answer Grading's **Choice**
  section.
- A card with no box and no options is graded by Voice Answer alone.

### When you hesitate

You may say a short answer (a word, a phrase or a sentence) with wrong tries or a restart. Voice
Answer looks for it in what you said and ignores *uh*, *um*, *sorry*, *I mean* and repeated words:

- **Said at the first try:** graded as usual.
- **Found after wrong tries or a restart:** right, but *self-corrected*. The back says so under
  the score. With **Grade spoken answers** on, its score pays the **Penalty for self-correction**
  (25% by default) and then falls into the Grade bands: a full answer after one wrong try scores
  100% × (1 − 0.25) = 75%, which is Hard. 0% grades it as a fluent answer.
- **A correction** in a phrase: a restart (*"shopping, shopping cart"*; a lone *the* is not one),
  a near miss of the next word put in (*"the cat sap sat"*), or *sorry*/*no* after a wrong try.
- **Listed among many tries:** more than **Tries allowed per word** (3), or more than **Extra words per
  answer word** (3), counts as a guess: Again.

Example: a card asks for the word meaning *able to recover quickly*, with the key phrase
*resilient*. You say *"Robust… strong… resilient."* The back reads *Self-corrected (3 tries)* and
the card is graded Hard. *"Resilient."* at once is Easy; *"Cat, dog, bird, fish, resilient."* is
Again.

- **Only the answer is kept:** *"Headstand… handstand"* for *handstand* is typed into the box
  and shown as *handstand*, with a small *heard: Headstand Handstand* note under it, on every
  card, typing cards included.
- **Answer match ›** (in **Grading**, a group you open by its title) sets the rule: *Tolerant* (the default, as
  above) or *Exact*, where only the answer said exactly as written counts.
- **Share of a sentence to say** (90%): how much of a phrase or sentence answer you must say, in its order.
- **Word match (spelling + sound)** (0.90, always shown): the score at which a word you said
  counts as the answer word; below it the pair scores 0. The score is how alike the two words are
  in spelling and in sound, taken together. *headstand* against *handstand* scores 0.82: not
  accepted at 0.90, accepted at 0.80. Another form of the word (**Reduce words to their stem**)
  common words that sound the same (*there*, *their*) and the British or American spelling of the
  word (*theatre*, *theater*) always count, at 0.90 or at Word match if that is higher. Both answer matchings and the spoken score use it. How it all fits together:
  [4a. Answer match](#4a-answer-match-b).
- **Compare sounds by**, two tabs under it, for answers in English:
  - **IPA** (the default) compares the sounds a dictionary gives each word, vowels included.
    **Weight of sound** (60%), in this tab, is how much of the score is sound; the spelling has
    the rest: score = weight × sound + (1 − weight) × spelling. *serial* for *cereal*: sound
    1.00, spelling 0.67, so 0.6 × 1.00 + 0.4 × 0.67 = 0.87.
  - **Double Metaphone** compares the words' consonant codes, read off the spelling, half sound and
    half spelling. It accepts more: *adapt* for *adopt* scores 0.90, against 0.80 with IPA.

  *in so* for *ensue* scores 0.61 with IPA and 0.70 with Double Metaphone: not counted at 0.90
  with either. A pair with a word the dictionary does not list (a misspelling, a name) is scored by
  Double Metaphone, half and half. In other languages only the spelling is compared.
- **Words written joined or apart** count as one: *lobster pot*, *lobster-pot* and *lobsterpot*
  match each other, as do *pom-pom*, *pom pom* and *pompom*, and a slip still counts across the
  join (*losterpot* for *lobster pot* scores 0.88: counted at 0.85, not at 0.90).
- **Per extra try** (under Grading, off by default, shown while the penalty is above 0%): the
  penalty is paid once per wrong try, each on what is left, never above 100%. 25% per try: one
  wrong try → 75%, two → 56% (0.75 × 0.75), which is Hard.
- **Grade spoken answers** off for a note type or card (customise it there) still listens and
  checks, but sets no grade: use it where another grader decides.
- A long model answer is not looked for as a whole: its key phrases are checked as before.

### How the spoken score is worked out

With **Grade spoken answers** on, every answer goes through seven steps, top to bottom, and gets
a score from 0% to 100%:

**score = correct × speed × (1 − hesitation) × (1 − self-correction)**

The **Grade bands for spoken answers** then turn it into a grade (by default: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤
Easy). Grading Status shows how the score was worked out, factor by factor.

In **Grading**, **Answer match ›** and **Key phrases ›** come first: they also decide the spoken
verdict and moving on by voice, so they act with grading off too. **Spoken score ›** and **Grade
bands** are indented under **Grade spoken answers** and show only while it is on.

![Grading: Answer match and Key phrases, then Grade spoken answers with Spoken score and Grade bands under it](images/16-grading.png)

#### 1. Listen

Hands-free, listening starts once the card's audio has ended and **Start listening after**
(0.25 s) has passed. The time until your first word is your answer's *speed* (step 6). Say
nothing for **Wait for you to speak** (6 s) and the answer is empty: Again. A pause of
**End after a pause of** (1.0 s) ends the answer. A pressed recording is not timed.

#### 2. Speech to text

The speech model writes down what you said. **Bias recognition** decides how much it is told first,
so *pounce* is not heard as *pounds* ([Bias recognition](#bias-recognition)); **Ignore capitalisation
and end punctuation from speech** drops the capitals and the final full stop it adds.

#### 3. Clean

| What you said | What is kept | Counted |
|---|---|---|
| *um*, *uh*, *er*, *hmm* | taken out | one hesitation each |
| *…* (a long pause the speech model writes) | taken out | one hesitation each |
| *sooo* (a stretched sound) | kept | one hesitation |
| *would would* (a word said twice at once) | *would* | nothing |
| *the cat… the cat sat* (a phrase said again) | both kept | a restart (step 4a) |

*"um… evoke"* keeps *evoke* and counts 2 hesitations.

#### 4a. Answer match (B)

*B* is for the model answer, when it has up to 15 words. Every way of pairing the answer's words with the words you
said, **in order**, is tried, and the line-up with the highest total wins:

- **pair** two words, when they score at least **Word match** (0.80 in the examples here; 0.90 by
  default): + their score;
- **skip a word you said** inside the answer: −0.1;
- **skip an answer word**: −1.0;
- words before and after the answer are free.

Then **X** = paired answer words ÷ answer words. Below **Share of a sentence to say** (90%) the answer is not
said and *B* = 0; otherwise *B* = the paired scores, summed, ÷ answer words (an unpaired word adds
0, so a missing word is paid for once). Numbers are compared as numbers: *2* is *two*.

*"book a tabel table for 2"*, answer *book a table for two* (*tabel* scores 0.80, *table* 1.00):

| Line-up | Where it differs | Adds |
|---|---|---|
| X: *table* with *tabel*, *table* skipped | 0.80 − 0.1 | 0.70 |
| Y: *tabel* skipped, *table* with *table* | −0.1 + 1.00 | **0.90** |

Y wins: all 5 words paired, X 100%, *B* = 5 ÷ 5 = **1.00**. *tabel* was a wrong try, so the
answer is *self-corrected* (step 6).

*"she recomended a quite restorant"*, answer *she recommended a quiet restaurant*:

| Answer word | she | recommended | a | quiet | restaurant |
|---|---|---|---|---|---|
| Heard | she 1.00 | recomended 0.95 | a 1.00 | quite 0.72 ✗ | restorant 0.90 |

*quite* is under 0.80, so *quiet* is unpaired: X = 4 ÷ 5 = 80%, under 90%: **not said**, *B* = 0.
Had it counted, *B* would be (1 + 0.95 + 1 + 0 + 0.90) ÷ 5 = 0.77.

*"the cad sad on a the matt"*, answer *the cat sat on the mat*: *cad* and *sad* score 0.67,
under 0.80, and *matt* 0.90: X = 4 ÷ 6 = **67%**, not said.

Skip an answer word, or skip a word you said? Answer *a quiet place*:

| You say | Best line-up | X |
|---|---|---|
| *"a quite place"* | *quiet* skipped (−1.0): *quite* (0.72) cannot pair | 67%: not said |
| *"a quite quiet place"* | *quite* skipped (−0.1), *quiet* with *quiet* (+1.00) | 100%, self-corrected |

The same step gives the verdict: **fluent**; **self-corrected** (a wrong try or a restart before
the answer); **not said** (under **Share of a sentence to say**); or a **guess** (more than **Tries allowed per word**,
3, or more than **Extra words per answer word**, 3): Again. The words that paired are what goes
into a typing box: *"Headstand… handstand"* types *handstand*.

#### 4b. Key phrase match (A)

For each key phrase (*A*). Its words pair with words you said, in the phrase's order (other words
may sit between them, and the phrases come in any order); a pair counts from **Word match**, an
unpaired word adds 0; the phrase scores its pairs, summed, ÷ its words, and under 60% (**Share of a
key phrase to say**) it scores 0 and is not said.
Then, with **Also check meaning** on, every key phrase of two or more words is checked by meaning:
a phrase close enough (**How close the meaning must be**, 0.60) scores 1.00.

A card with the key phrases **postpone the picnic** and **heavy rain**. You say: *"um, we put off
the picnic because it rained a lot"*.

| Key phrase | Words alone | Meaning (the model's score) | Phrase scores |
|---|---|---|---|
| postpone the picnic | (0 + 1 + 1) ÷ 3 = 0.67 | 0.63 ≥ 0.60 ✓ | **1.00** |
| heavy rain | (0 + 0.90) ÷ 2 = 0.45, under 60%: 0 | 0.54 < 0.60 ✗ | **0** |

*A* = (1.00 + 0) ÷ 2 = **0.50**; on words alone it is (0.67 + 0) ÷ 2 = 0.33. *rained* counts for
*rain* at 0.90, another form of the word.

#### 5. Correct

- Said word for word (fillers, case and punctuation aside): correct = 1.00, and the answer is right.
- Else correct = the better of *A* and *B*, and the answer is right when either is: every key
  phrase covered, or *B* found the answer itself.
- **Without key phrases:** *B* alone, for an answer of up to 15 words; a longer one is *A*, the
  whole answer taken as one phrase, at **Share of a sentence to say**.

The answer *the meeting was moved to friday at eleven in the morning*; you say it without *at*:

| Card | A | B | Correct | Verdict |
|---|---|---|---|---|
| key phrases *moved to friday*, *at eleven*, *in the morning* | (1 + 0 + 1) ÷ 3 = 0.67 | 10 ÷ 11 = 0.91 | **0.91** | Incorrect |
| no key phrases | – | 0.91 | **0.91** | Incorrect |

The answer *book a table for two at seven*, with the key phrases *book a table*, *for two*, *at
seven*:

| You say | A | B | Correct with key phrases | Without key phrases |
|---|---|---|---|---|
| *"book a table for two at seven"* | 1.00 | 1.00 | 1.00 | 1.00 |
| *"book a tabel for two at seven"* | 0.98 | 0.97 | 0.98 | 0.97 |
| *"book a table for two at eleven"* | 0.67 | 0 (X 86%) | 0.67 | 0 |
| *"book a table at seven"* | 0.67 | 0 (X 71%) | 0.67 | 0 |

*"book a tabel for two at seven"*: every key phrase covered: Correct, though *B* found
*tabel*; *"book a table at seven"*: *for two* missed and *B* not found: Incorrect.

#### 6. Speed, hesitation, self-correction

- **Speed:** within **Grace period before speed counts** (2 s, + 0.5 s for each key phrase after the first) it is 1.00; then
  it falls in a straight line to **Score for a slow answer** (0.75) at **Wait for you to speak** (6 s). Started
  after 4 s, one key phrase: 1 − 0.25 × 2 ÷ 4 = **0.88**.
- **Hesitation:** one per key phrase is free; each one more costs 5%, at most 15%; a pause over
  1.2 s counts. 0% leaves it out.
- **Self-correction:** the **Penalty for self-correction** (25%), once, or per wrong try with **Per
  extra try**. It is found once on the whole answer, so several key phrases only spread its cost
  (three: 25% ÷ 3).

**Grace period before speed counts**, **Score for a slow answer**, **Penalty for hesitating** and
the **Penalty for self-correction** are in **Grading › Spoken score ›** (its ⓘ shows the formula).
The ⓘ of **Penalty for hesitating** gives its own:

![The ⓘ of Penalty for hesitating, open, in titled sections](images/13-info-sections.png)

#### 7. The grade

First, the question may adjust the score. On a [Memory Stages](../memory-stages/README.md) card,
a cue's hint costs its [help deduction](../glossary/README.md#help-deduction) (and an answer said
at a choice its **Spoken answer at a choice: penalty**), and a Level 2 round earns its
[Level 2 reward](../glossary/README.md#level-2-reward) (50% by default): the score s becomes
R + (1 − R) × (1 − P) × s, P the penalty and R the reward. Your own hesitation and
self-correction stay in the score above; only these come from the question. Said at 79% at Level
2 with a fill-blanks hint (5%): 0.50 + 0.50 × 0.95 × 0.79 = 87.5%, Good; without the reward,
75%, Hard. Even a guess or nothing said earns the reward: 50%, Hard.

The **Grade bands for spoken answers** then turn the score into a grade. On a card more than one grader measures, Grading
Status › **Grading order** decides: graders act top to bottom, and each one lower down that
measured replaces the grade so far (it can be set per card type). Voice Answer measures on its
own, typing box or not; a box only lets Answer Grading measure the spelling too.

#### One word: *evoke*

Grace 2 s, wait 6 s, slow score 0.75, default bands.

| You say | When | Worked out | Grade |
|---|---|---|---|
| *"evoke"* | 1.2 s | 100% | Easy |
| *"um… evoke"* | 4 s | speed 0.88 × hesitation 0.95 × self-correction 1.00 (one hesitation more than the one free) → 83% | Good |
| *"um, uh… evoke"* | 6 s | speed 0.75 × hesitation 0.90 × self-correction 1.00 → 68% | Hard |
| *"invoke… evoke"* | 1.2 s | speed 1.00 × hesitation 1.00 × self-correction 0.75 (self-corrected) → 75% | Hard |
| *"hackstar, hackstar, hackstar"* (for *hacksaw*) | 1.2 s | 0.68 each, under 0.80: never the word → 0% | Again |

#### What it cannot do

- **Only the cards answered by voice:** a card with **Voice Answer** switched off (its own switch,
  else its note type's) is not recorded.
- **Something to grade by:** a language written without spaces (Japanese, Chinese, Thai) is
  shown, never graded.
- **Choice cards:** saying the option's letter, number or words picks it; Voice Answer does not
  grade it (Answer Grading grades the pick); a word that names no option is "not understood".

### Answer hands-free

1. **Set Mode to Auto (hands-free).** It listens once the question's audio has finished and
   **Start listening after** (0.25 s) has passed, and stops when you pause for **End after a
   pause of** (1.0 s).

   ![Voice Answer's page with How recording starts set to Auto (hands-free)](images/07-mode-auto.png)
2. **Speak once the 🎤 reads Listening…** (dashed outline). Until then it reads **Waiting…**: the
   microphone is getting ready, which takes a moment, or about a second with a Bluetooth
   headset, and a word said then may be missed. In a noisy room, set **How loud you must
   speak** to *Low*.
   - On a quiz card, say the option's number, its letter or its words.
   - While it waits for you, five dots after **Listening…** show how loud it hears you
     (●●●○○); they fill up as you get close to the level an answer starts at. Hover the 🎤 to
     read why it has not started: *Too quiet*, *Loud enough, but not voice-like*, or *No sound
     comes from the microphone*.
3. **Say nothing, and it listens again.** **When nothing is heard, listen again**
   starts the next listen at once. Off, it stops at the first silence. **Listen again at most** (3 by default,
   *No limit* at 0)<!-- setting: voice_answer.listen_again_times --> says how many times on a card; with no limit, the microphone
   stays open until you answer, turn the card over or press Esc.

   ![The 🎤 button reads "Listening…" with a dashed red outline](images/08-listening.png)
4. **A right short answer ends at once.** When the card's answer is a word or a short phrase
   and your speech model is quick (it wrote down your last answer in under half a second), a
   short pause after the right answer ends it straight away, without waiting for **End after a
   pause of**. A wrong answer is never ended early: keep talking or correct yourself, and it is
   checked when you pause, as always. Saying it again and “done” on the back work the same way.
   The first answer after Anki starts always waits the full pause.
5. **Answer while the question's audio plays.** Turn on **Listen while the card's audio
   plays** (under *Auto*, off by default)<!-- setting: voice_answer.question_overlap --> and it
   listens as soon as the question shows, before its audio starts and all through it; the audio
   is never stopped, and you can speak at any moment. Your first answer with words in it is your answer: the 🎤 shows ✓ or ✗ and what was
   heard, and the card turns over (graded as always) once the audio ends; R replays the audio
   and it waits for that too. A silence or a noise does not count: it goes on listening past
   the end of the audio.

### Pick the microphone and the noise handling

All three are under **Listening**, just above **How recording starts**.

- **Microphone**: *System default* (the one your system's sound settings pick), or one of the
  microphones connected now. Voice Answer records and listens with it, in both modes. Example:
  with a Bluetooth headset on a Mac, pick the Mac's built-in microphone, so the headset keeps
  playing in full quality. It belongs to this computer only: each computer you review on keeps
  its own, and every note type uses it. A note type's page shows it too, marked *This computer,
  every note type*; changing it there changes it for this computer.
  - **Check level…**, under it, listens to the microphone picked on screen and shows its level:
    *Sound arrives*, *very quietly* (raise its input level), or *sends no sound to this
    computer*.
  - When the microphone sends no sound at all, Voice Answer stops and says *"… sends no sound to
    this computer"*, with **Use** *(your computer's own microphone)* to switch in one click and
    **How to fix**. Check its input meter in your system's sound settings. A Bluetooth headset
    that is also connected to your phone (multipoint), or has Speak-to-Chat on, can send nothing:
    disconnect it from the phone, or turn those off.
- **Bluetooth headset**, right under **Microphone** (*Wait for the switch* by default)<!-- setting: voice_answer.bluetooth_headset -->:
  what Voice Answer does when your microphone and your speakers are the same Bluetooth headset.
  Such a headset switches to call mode when its microphone opens and back when it closes; each
  switch takes one to a few seconds and cuts the start of whatever plays then (*"Correct"* heard as
  *"…rect"*). The line under it says whether your microphone and speakers are one headset now:
  with two devices, nothing is done, whatever you pick. Like **Microphone**, it belongs to this
  computer.
  - *Wait for the switch*: after each answer, the next audio (the verdict, the card's own audio,
    the items said aloud) waits on its own until the headset is back in full quality, and plays
    the moment it is: there is nothing to set. When the headset did not switch, nothing waits, so
    it costs nothing to leave it on. While you review, the headset is also kept awake with a silent
    sound, so a card's audio starts at once after a quiet card; the microphone stays closed, and
    the silent sound rests after two minutes without a new card. It suits reviewing away from the computer, where its own
    microphone cannot hear you.
  - *Keep the mic open*: the microphone stays open from the first card until you leave the review,
    so the headset never switches between answers, and everything sounds like a phone call
    meanwhile. Pick it when one steady sound matters more to you than full quality.
- **How noise is handled**: three tabs, **Standard | Robust | AI**, *Standard* by default. It travels with
  your settings like the others, and a note type or a card may have its own (Robust on a deck
  you review on the bus, say).
  - *Standard* listens for loudness alone; **How loud you must speak** sets how loud.
  - *Robust* also checks that the sound is voice-like and keeps changing, so a fan, an air
    conditioner or a constant hiss cannot keep a listen open. **How strict the voice check is** (*Low*,
    *Medium*, *High*) sets how voice-like a sound must be: *Low* for a soft voice in a quiet
    room, *High* next to a loud fan. It judges your voice against the room it hears: a voice a
    little louder than a fan still counts, the fan alone does not. Far from the microphone, pick
    *Medium* or *Low*.
  - *AI* asks a small model that knows what speech sounds like, so a breath, a chair, a knock or
    chewing does not start an answer, however loud. See the next section.

### Tell speech from noise with AI

Pick this when the microphone starts an answer although you said nothing.

1. **Have omnia-infer on this computer**, version 1.7 or newer:
   [set it up](../ai-settings/omnia-infer.md) once, and keep it running while you review.
2. **Pick the *AI* tab** of **How noise is handled**, on Voice Answer's page or on one note type's.
3. **Download the model.** Press **Download a model…** under **Model that detects speech**. On your
   omnia-infer's card, open **Voice-activity model**, press **⬇ Download** on **Silero VAD** (2 MB),
   pick it and **Save**. A note type or a card can use another one: pick it on its own page.
4. **Review as usual.** Nothing else changes: say your answer after **Listening…**, or a moment before.

- **How sure speech must be** is 50%. Raise it when a noise still starts an answer; lower it when a
  quiet word is missed. **How loud you must speak** still counts too.
- **If the model cannot be asked** (omnia-infer is off, the model is not installed, it is too slow),
  that one listen goes on as *Robust* and nothing you said is lost. Your answer's panel says why.
- **The first answer after a break** may show **Waiting…** about 2 seconds longer, while the model
  loads. What you say meanwhile is heard.
- **On a server elsewhere** every sound has to travel there and back first, so Omnia notices the start
  and the end of your answer later. This computer's omnia-infer answers in about 1/25 of a second.

### Bias recognition

A word said on its own has no context, so the speech model guesses a commoner word: a clean
*pounce* comes back as *Pounds.* **Bias recognition**, under **Recognition**, decides
how much the model is told before it hears you. The more it is told, the more it leans toward
the answer, even when you said it wrong. One level per answer, from the least hint to the most:

| Level | What the model is told | Example, for *pounce* |
|---|---|---|
| **Off** | Nothing. | heard as *Pounds.*, graded so |
| **Acoustic check** | Nothing; then the **Scoring model** weighs your audio against what was heard and against the answer. | heard as *Pounds.*; by sounds it fits *pounce* far better, so *pounce* is graded, marked *→ by sounds* |
| **Light** | The card's context, with the answer and its word forms hidden. | *To jump forward suddenly to attack someone, after waiting. The cat … on the mouse.* |
| **Lead-in** | An example sentence of the card, cut right before the answer. | *The cat was hiding in the bushes, ready to* |
| **Sound-alikes** | The answer among words that sound like it. | *bounce, pounds, pounce, pounced.* |
| **Word list** | The answer hidden among a few everyday words; then the **Acoustic check** runs on what was heard. | *done, pounce, engine, lemon, rabbit.* |
| **Full** (the default) | The answer itself. | *pounce.* |

**Scoring method: words or sounds** (under **Bias recognition**) picks how the Acoustic check and **Fit to the
answer** weigh your audio, and the **Scoring model** under it lists that method's models on your
[endpoints](../glossary/README.md#endpoint): **By words** (the default), a Whisper model on
[omnia-infer](../glossary/README.md#omnia-infer) 1.3+, which shares Whisper's guesses; **By
sounds**, the sound recogniser *wav2vec2-phonemes-large* (omnia-infer 1.4+), which weighs only the
sounds. A note type can have its own of each.

Each level shows its own rows just under it:

- **Acoustic check**
  1. **Accept when the answer is at least** (85%, both methods): the answer replaces what was
     heard when P(answer) ÷ P(heard) reaches it (the heard word is kept only if over 1.18× as
     likely). *pounce* heard as *Pounds.*: by words ≈ 16%, kept; by sounds ≈ 335%, so the result
     says *Heard: “Pounds.” → Acoustic check: “Pounce.”* with the reason, and it is then graded as
     usual.
     By sounds, the answer must also be close to the sounds heard: a vowel moved by your accent
     costs little, another consonant costs a lot. When it is not, what was heard stays and the line
     says so: *Reason: your sounds /s oʊ s oʊ/ are too far from the answer's /s w aɪ p/.*
     A breath or a chair the speech model wrote as *Thank you.* counts as nothing said, not as a
     wrong try, when the phoneme model heard none of its sounds.
  2. For a long answer, each missed key phrase is weighed on its own too, so one misheard phrase
     can count without the whole sentence.
     A long answer without key phrases has each misheard stretch (up to four words) weighed
     the same way, in place, never adding words you left out: the answer *felt yes zebra then*,
     said *felt yes then* and heard *fell yes then*, can count as *felt yes then*.

  ![Bias recognition on Acoustic check: Scoring model and Accept when the answer is at least, indented under it](images/09-hint-acoustic.png)
- **Light**: **Context fields, in order**, on a note type's or a card's page (**Note types / cards**):
  the fields whose text hints, in order. Left blank, the fields named like *Definition*, then
  *Meaning*, then *Example*. Pick fields in the language you answer in: on an English vocabulary
  deck the English definition, not a Vietnamese meaning. On an interview deck, *Prompt* hints
  with the interviewer's question.
- **Lead-in**: **Lead-in fields, in order**, on a note type's or a card's page (**Note types / cards**):
  the fields tried in order for a sentence that holds the answer. Left blank, the fields named
  *Example*, *Example 1*, *Example 2*, *Sentence* or *Context*. The first sentence with the
  answer (or one of its word forms, *pounced* for *pounce*) is cut right before it: the model
  is told the words you would say just before the answer, never the answer.
  - Why it helps: the model reads the hint as what was said just before your answer. A
    learner's *pounce* came back as *Pounds* at every other level, and as *pounce.* after *The
    cat was hiding in the bushes, ready to*.
  - A sentence answer (an interview answer) follows its question, so the hint is the question
    whole: left blank, the fields named *Prompt* or *Question*.
  - When no field has a sentence with words before the answer, that answer is heard as
    **Light**, and the result says so: *no Lead-in field has a sentence with words before the
    answer, so it was heard at Light.*
- **Sound-alikes**: **Sound-alikes to mix in** (3): how many sound-alikes the answer is put among. They come
  from omnia-infer (1.3 or newer), English words only, for an answer of one word.

  ![Bias recognition on Sound-alikes: its Sound-alikes to mix in row, indented under it](images/10-hint-sound-alikes.png)
- **Word list**: for an answer of one English word. It shows the Acoustic check's rows, since that
  check follows.
  - What you gain: it hears the most answers right. On 27 recordings of single words where the
    **Acoustic check** alone got 20, it got 24.
  - What it costs: it lets more wrong words through when they sound close to the answer. Of 72 such
    words it accepted 9, the **Acoustic check** 5. If telling close words apart (*bend*, *band*) is
    what you practise, stay on **Acoustic check**.
  - Silence is not an answer: when the model writes the list back, or writes the answer over a
    breath or a chair, Omnia listens to the recording again without the hint and counts it as
    nothing said. Choose **By sounds** as the **Scoring method**: it is surer of this, and quicker,
    than **By words**, which has to hear every right answer twice.
  - An answer of several words, or in another language, is heard as the **Acoustic check**, and the
    result says so.
  - On the back, the word and the items that move the card on are the list.
- **Full**: if the hinted result comes back empty or under 15% sure, your answer is heard again
  without the hint and the better one is kept.

A level the card cannot use is heard as **Off**, and the result says why: Light on a card with no
context, Sound-alikes on an answer of several words (Word list is then heard as the Acoustic check). A level your models cannot use is greyed
with the reason: Light, Lead-in, Sound-alikes, Word list and Full need a speech model that reads a
hint, and the Acoustic check and Word list a model that can score ([Which models can hint and score](#which-models-can-hint-and-score)).
Like every Voice Answer setting, a note type or a card can have its own level (**Note types /
cards**).

### Which models can hint and score

Hints and scoring work only with some models. **Bias recognition**'s ⓘ and **Fit to the
answer** in the Pronunciation check link here (**Which models? →**).

| Speech model | Reads a hint (Light, Lead-in, Sound-alikes, Word list, Full) | Can score (Acoustic check, Word list, Fit to the answer) |
|---|---|---|
| Whisper on [omnia-infer](../glossary/README.md#omnia-infer), any size (*tiny* to *large-v3*, and the *.en* ones) | Yes | By words (omnia-infer 1.3 or newer) |
| Distil-Whisper *small.en* on omnia-infer | Yes | Yes |
| Distil-Whisper *medium.en* and *large-v3* on omnia-infer | No | Yes |
| Parakeet and Moonshine on omnia-infer | No | No |
| The sound recogniser (wav2vec2) | Never sent a hint: it hears sounds | By sounds (omnia-infer 1.4 or newer) |
| Cloud models (OpenAI, Groq) | Omnia sends the prompt, but cannot tell whether the model reads it | No |

- The **Scoring model** list shows only the models of the chosen **Scoring method**. It may
  differ from the speech model: a cloud model can write your answer while Whisper or the sound
  recogniser on omnia-infer scores it.
- Left empty (*By words*), the **Scoring model** is the speech model itself when that is a
  Whisper model on omnia-infer and Omnia has shown that server's model list since Anki started
  (in **AI settings** or here): your answer is sent once. A speech model on any other server
  cannot score: pick a **Scoring model** on omnia-infer.
- A **Scoring model** on another server than the speech model sends every checked answer twice.
  On a slow connection that is a wait after each answer: pick one on the same server.
- On your own omnia-infer, the model's card in **🔑 Keys** lists what it can do.

### A model per note type

A note type, or one card of it, can use its own **Speech model** and **Scoring model**: a small,
fast model for short word cards, a bigger one for long answers.

1. Press **Note types / cards** beside **Guide**, pick the note type (or card), then
   **Customise**.
2. **Speech model** and **Scoring model** (under **Recognition**) read *Same as every
   note type — …*: what the page uses. Pick another model in either.

   ![A note type's page: Scoring model and Speech model read "Same as every note type — …"](images/11-note-type-models.png)
3. It is saved as you pick it. Its answers are now heard (and scored) by that model; other note
   types keep the page's. The same model also hears its cards in Conversation View's spoken
   practice and Step-through, **Re-check with** in the Pronunciation check starts on it, and
   **Bias recognition** on the note type's page greys the levels that model cannot use.

Left on *Same as every note type*, a note type follows the page's model whenever you change it.
The list of providers and [endpoints](../glossary/README.md#endpoint) is the same for every note
type: add one in **🔑 Keys**.

### Say a word to move on

On the back of a card, say **“done”**, or one of the note's own words (a synonym, an antonym),
and the card moves on, exactly as if you pressed Enter: it is graded **Good**. If your spoken
answer on the front was measured (**Grade spoken answers**), that grade replaces Good, as the
[grading order](../glossary/README.md#grading-order) decides. The word that moves on is never
graded itself.

1. **Switch it on.** On Voice Answer's page, under **Listening**, the **How recording starts** row
   has a switch at its right: **On the question | On the answer**. Pick **On the answer**, then
   the **Round 1** tab under it, and turn on **Round 1: say a word to move on**. Like every Voice Answer setting, a note type or a card can
   have its own (**Note types / cards**).
2. **Pick how it starts** (**Mode on the answer**, the first row of the **Both rounds** tab):
   - *Auto (hands-free)*, the default: it starts listening once **all** of the back's own audio
     has finished and **Start listening after** (0.25 s) has passed. A “done” said while the
     audio still plays does not count.
   - *Manual*: press the record shortcut or the 🎤 once on the back; it then listens the same
     way.
3. **Say “done”.** Only that exact word counts (“Done.”, “okay, done” work; “down” or “dawn” do
   not), and the note's own words when its note type lists them (*Move on by saying one of the
   note's words*, below). Another word shows *Say “done” to go on — heard: “…”*, and it listens
   again straight away.

How it listens and speaks is on the **Both rounds** tab: one setting for [the two
rounds](#say-a-second-item-round-2). While Round 1 is off that tab holds only a line saying so.
**Mode on the answer** comes first, as two tabs: **Manual |
Auto (hands-free)**. **Start listening after** sits under *Auto* and shows only there. The rows
that follow act on both tabs: **End after a pause of**, **How loud “done” or an item must be**
and **Turn the mic off if you’re away for**. **Speak aloud with the items** comes last. What each
round has of its own is on its tab, **Round 1** or **Round 2**: its switch, **Answer the items by**, **Fields whose
items move on** (on a note type's page), its tries and **“done” moves on too**.

![On the answer, the Both rounds tab: Mode on the answer's two tabs on Auto (hands-free), then Start listening after](images/18-answer-mode.png)

It keeps listening until it hears “done”. It stops only when the card is answered (a key
press or Auto Flip, whichever comes first), when you leave the card, when you switch it off,
or once you have said nothing for **Turn the mic off if you’re away for** (5 min); anything you
say starts that wait over. Then it shows *Listening paused: press 🎤 to listen again*. While
the **Pronunciation check** is open it does not listen, and it starts again when you close it. A key press always works as usual.

How it listens:

- **A quiet room:** you say “done” → a short pause (**End after a pause of**, 0.8 s) → it is
  recognised → the next card.
- **Constant background noise:** it hears 3-second pieces one after another. Each piece is
  checked; a piece without “done” is followed straight away by the next; the piece with
  “done” → the next card.

#### Move on by saying one of the note's words

A note type can let one of its notes' words move on as well: say any item of the fields you
list (any synonym, any antonym) and the card goes on, so every card ends with one more word
said aloud.

1. **Open the note type.** **Note types / cards** → add the note type, **Customise**, then
   **On the answer** at the right of **How recording starts**, and the **Round 1** tab.
   **Fields whose items move on** is there on a note type's or a card's page only.
2. **Add its fields.** **+ Add a field**, then pick its **Field** (e.g. *Synonyms*). **Items**
   says how the field is cut into items and **Answer part** what of each item is said: leave
   both on **Auto**, or pick **Custom** for a **Regex** or your own **Python**. A folded card
   reads *Synonyms · 3 items*; an open one ends with *e.g.* and the items it read from one of
   your notes. Add as many fields as you like (e.g. *Antonyms* too).
3. **Other forms count.** **Other forms of a word count** (on by default)<!-- setting: voice_answer.done_word_forms -->
   takes *disturbed* for the item *disturb*. It is for the items only: the card's own answer still
   follows **Reduce words to their stem**, so it can stay strict.
4. **Keep “done” or not.** **“done” moves on too** (on by default)<!-- setting: voice_answer.done_word_too -->
   lets “done” move on beside the items. Turn it off and only an item moves on when the note
   has one, so its card ends with an answer said aloud; a note whose fields are blank still
   listens for “done”.
5. **Set how many tries.** **Tries at most** (3 by default, *No limit* at 0)<!-- setting: voice_answer.done_tries -->
   counts the words that name no item, typed ones too; a silence or a noise is no try. After the
   last one the back gives the answer, the note's first item, and moves on: the tooltip says
   *The answer is “…”*, with **Say the result and the item** on a voice says *The answer is*
   and plays that item's sound first, and typed, the item is shown against what you typed.

   ![A note type's page, On the answer, the Round 1 tab: Fields whose items move on with Hide ticked and 3 s to recall them, the Synonyms card open with 3 items (e.g. fearless · courageous · bold) and the Antonyms card folded, then Tries at most and “done” moves on too](images/17-words.png)
6. **Hide them while you recall.** Tick **Hide** on the same row (off by
   default)<!-- setting: voice_answer.done_hide_items -->: as soon as the back asks for an item (the
   moment listening starts or the typing bar opens, after the verdict, the card's audio and *Say it
   again*), each listed field's box on the card folds into a small *Show Synonyms* button. The boxes
   open by themselves after the seconds set beside the tick (**3** *s to recall them*, from 1 to
   60)<!-- setting: voice_answer.done_hide_seconds --> and stay open; click a button to look sooner.
   A right item, the answer given after the last try, or the next card shows them too.

   It works for any note type, and there is nothing to set up in the card template: Omnia marks the
   listed fields there itself, after a backup, and again whenever the template is replaced. The marks
   change nothing on the card while **Hide** is off. A field the card shows in several places has one
   button, and the other places hide and show with it. If a line says *Synonyms cannot be hidden*, a
   script or the front side of the card shows that field, and it stays in view.
7. **Hide what gives them away.** A card may repeat one of the words somewhere else: AnkiVocabulary's
   *≈* line shows one of the Synonyms again. Open the field's card: under **Answer part**, **Hide with
   it** lists what hides and shows together with that field (it is there while **Hide** is ticked).
   Press **Add** and pick the part of the card; each is named by what it says on the card. The
   AnkiVocabulary sample comes with word2mean's two picked: the *≈* line with Synonyms, the *≠* line
   with Antonyms. Press ✕ on a part to leave it in view.

Example: a *word2mean* note for *brave* lists *fearless, courageous, bold* as Synonyms and
*cowardly, timid, fearful* as Antonyms. On the back you say *courageous*: the next card. You
say *happy*: *Not one of them — heard: “happy”*, and it listens again; after three such
words, *The answer is “fearless”* and the next card.

You can also say or type several at once, with commas between them when you type: *bold, fearless,
courageous*. One right word is enough for the card to go on, as long as at least half of the list
is on the card. When you speak, say them without stopping: a short pause after a right word may
already move the card on.

Saying any item of any listed field moves on. What you said is matched against every item by
**Answer match**; the closest item is then weighed by the **Acoustic check** when it is on (**Word list** too)
(*ban* written *Bang* moves on when your sounds fit *ban*; *bang* stays *Bang*), and **Answer
match** decides: a compound joined or apart (*well known*, *well-known*) and a small slip count. A
note whose fields are blank has no items: it listens for “done”. After **When the answer is
wrong: say it again** runs out of tries, an item or *“next”* moves on.

#### Say a second item: Round 2

One card can ask for two things, one after the other: say a synonym, then an antonym, then the next
card.

1. **Switch it on.** On the note type's page, **On the answer**, open the **Round 2** tab beside
   **Round 1** and turn on **Round 2: say one more item** (off by
   default)<!-- setting: voice_answer.done2_enabled -->. It is greyed until **Round 1: say a word to move on** is on.
2. **Add its fields.** In **Fields of round 2**, press **+ Add a field**, as you did for the first
   round. For the example, keep only *Synonyms* on **Round 1** and add *Antonyms* here.
3. **Choose when it follows.** **Go on to round 2** is *Always* (by
   default)<!-- setting: voice_answer.done2_when -->: when the first round runs out of tries, the back
   gives its answer and round 2 follows. *After a right item* moves the card on instead.
4. **Set the rest as in the first round.** **Hide** with its seconds, **Tries at
   most** (3 by default)<!-- setting: voice_answer.done2_tries -->, **Other forms of a word count** (on
   by default)<!-- setting: voice_answer.done2_word_forms --> and **“done” moves on too** (on by
   default)<!-- setting: voice_answer.done2_word_too --> are round 2's own, and so is **Answer the items
   by** (as round 1 by default)<!-- setting: voice_answer.done2_answer_by -->: type a synonym, then say an
   antonym. **Answer while the card's audio plays** is its own too. How it listens
   and speaks (Manual or Auto, the loudness, **Speak aloud with the items**) is one setting for both, on
   **Both rounds**.

Example: for *brave* you say *courageous*. The card stays and a line says *Round 2: one more item, from
Antonyms*. You say *cowardly*: the next card.

Good to know:

- “done”, or a key, moves the card on at once in either round.
- A note with nothing in the fields of one round skips that round.
- **Hide** works round by round: each round hides only its own fields, when it asks, and shows them again
  after its seconds or when the round is over. In the example, *Antonyms* stay in view during the first
  round and fold when round 2 asks for one.
- An item you said in the first round does not count again in round 2, unless it is the only one there.

#### Hear the items asked for and said back

On a card whose note has items to say, a voice can speak too, so you can move on without looking
at the screen.

1. **Switch it on.** On the note type's page, on the **Both rounds** tab, turn on
   **Speak aloud with the items**. Two switches appear under it; turn on one or both:
   - **Ask for an item aloud**: about a second after the card's audio, a voice asks
     *“Say a synonym, or an antonym, or done, to move on”*, built from the names of the fields
     the note has items in, and says *or done* only while “done” moves on. Then it waits (**then
     wait** on the same row, 0.3 s by default)<!-- setting: voice_answer.done_aloud_ask_pause_seconds --> and listens. It asks only once on each card's back:
     after a word it heard, it listens again straight away, without asking. This wait takes the
     place of **Start listening after**.
   - **Say the result and the item**: say an item and you hear *Correct*, a short pause, that
     item's own sound, a short pause, then the next card. Say another word and you hear
     *Incorrect*, and it listens again. “done” moves on without a result. Turn off **Read the
     item back** under it (on by default)<!-- setting: voice_answer.done_aloud_item --> to hear the result alone, then the next card.
2. **Give the items their sound.** An item's sound is the media file **\_omnia_tts_*item*.mp3** in
   your collection's media folder: the item in lowercase, its spaces as `_`, and the characters a
   file name cannot hold left out; letters with accents stay, so *Dũng cảm* is
   *\_omnia_tts_dũng_cảm.mp3*. It is one name for all of Omnia, whatever the note type: every note
   with that word plays the same file, and it syncs with your collection. The leading \_ keeps
   Anki's Check Media from counting it as unused. With no such file the
   card moves on without a sound, unless **Make missing sounds with TTS** is on: then the item is
   spoken by the **Sound model**, in the item's own language, saved under that name, and played.
   Both are on the **Sounds** tab (dimmed while **Speak aloud with the items** is off); while
   **Say the result and the item** is off, **Make missing sounds with TTS** is greyed and says
   which switch to turn on. The question is spoken by the same model.
3. **Give a note type its own voice.** Open the note type (or one of its cards) under **Note types /
   cards**, choose **On the answer**, then the **Sounds** tab, and open the menu of **Sound
   model** (*Same as every note type* by default)<!-- setting: voice_answer.own_sound_model -->: pick a provider, a model, then a voice, for
   example *Edge TTS ▸ (default) ▸ English (UK) · Hollie · Female* for exam cards and an American
   voice for films. *Same as every note type* goes back to the shared one. Each word is then made once
   more in that voice the first time you hear it, beside the sound the other note types use.

   ![A note type's page, On the answer, the Sounds tab: the menu of Sound model open on Edge TTS and its voices, with English (UK) · Hollie · Female among them](images/20-own-voice.png)

Example: on *brave*, the voice asks *Say a synonym, or an antonym, or done, to move on*. You say
*courageous*: *Correct*, *courageous*, the next card. You say *happy*: *Incorrect*, and you can
say another word at once.

#### Type the items instead of saying them

Somewhere you cannot speak, such as an office, type the items instead. On the **Round 1** tab, set
**Answer the items by** (*Voice* by default)<!-- setting: voice_answer.done_answer_by --> to
**Keyboard**. **Round 2** has its own: until you choose one, it is as round 1.
A note type or a card can have its own: type the words of one deck, say those of another. To switch the round being asked at once, click the ⌨ / 🎙 button right after the 🎤 in Anki's
bottom bar, or press its key (**Ctrl+Shift+V** by default)<!-- setting: voice_answer.answer_by_shortcut -->: it is changed where that
card's settings are.
The button shows only on the back of a card that says a word to move on; the key works on the
question too, so you can switch round 1 before you turn the card over.

Example: round 1 typed, round 2 said. You type *courageous* and press Enter; the bar goes, the microphone
opens, and you say *cowardly*.

**Auto: type a new word, say an old one.** Set **Answer the items by** to **Auto**, and **Type up to review number**
shows under it (1 by default)<!-- setting: voice_answer.done_typed_reviews -->. Round 2 has its own (1 by
default)<!-- setting: voice_answer.done2_typed_reviews -->.

| Number | You type | You say |
|---|---|---|
| 0 | while the card is still being learned | from its first review on |
| 1 | while it is being learned, and at its first review | from its second review on |
| 3 | up to its third review | from its fourth on |

Learning a forgotten card again adds no review. The number can differ for a note type or a card. The ⌨ / 🎙 button and
its key still switch, for the card on screen and this review only; the next card is Auto's again.

With Keyboard, the microphone never opens for that round. When it would start listening (after the
card's audio), a bar appears under the card,
ready to type in. Press Enter: what you typed has to be spelt right (*fre* is not *free*; capitals do not matter, and **Answer
match** and other forms are for your voice only), and is shown under
the bar letter by letter against the closest item, as Anki shows a typed answer (green right, red
wrong, grey missing). Of several words with commas between them, each has its own colour: green when
it is on the card, red when it is not, and one of the green ones, picked at random, is read back. A right item (or “done”) moves on as before; a wrong one says *Incorrect*
when the result is said aloud, and the bar empties for another try. While you type, Space, Enter
and the digits stay in the bar; **Esc** hands them back to Anki, and a click on the bar takes
them again. **When the answer is wrong: say it again** still listens.

### Hear the verdict when the answer shows

With a headset you can review without looking: as the back of the card shows, a voice says
whether your spoken answer was right, then the card's own answer audio plays.

1. **Switch it on.** On Voice Answer's page, under **Listening**, pick **On the answer** at the
   right of **How recording starts**, then on its **Your answer** tab turn on **Say the verdict
   when the answer shows**. Like every Voice Answer setting, a note type or a card can have its
   own (**Note types / cards**).
2. **Set the pause.** **Pause before the answer audio** (1.0 s by default, 0.3 to 3 s)<!-- setting: voice_answer.verdict_pause_seconds --> is the
   silence between the verdict and the card's audio.
3. **Choose what is said.** Off by default, **Also say when correct** keeps right answers quiet:
   only a wrong or a missing answer is said. Turn it on to hear right answers too.

   ![On the answer, the Your answer tab: Say the verdict when the answer shows on, with Pause before the answer audio and Also say when correct under it](images/12-verdict.png)

What you hear:

- **Wrong:** *Incorrect*, *Wrong*, *Not quite*, *That's not it*, *Nope* or *Missed it*.
- **Right** (with **Also say when correct**): *Correct*, *Right*, *That's right*, *Exactly*,
  *Yes* or *Well done*.
- **Nothing heard:** *No answer* or *I didn't hear an answer*.

The words change at random each time and never repeat twice in a row. An answer is right when
said word for word, or when Answer match or the key phrases are right (see [How a spoken
answer is judged and graded](#how-a-spoken-answer-is-judged-and-graded)); with **Reduce words to their stem**
off, *pounced* for *pounce* is not right. A card not answered by voice says nothing. It plays even on a deck that does not play audio by itself, on every note type, and
never changes your card templates. A template that plays its own audio (an audio player in the
card, as AnkiVocabulary's) waits for the verdict and the pause too, a few seconds at most.

### A note type without key phrases

Pick **None** in a note type's **Key phrases field** (**Note types / cards**): its page hides what
only acts on key phrases (**Key phrases ›** and the grace per extra key phrase). On the shared
page those rows read *Only for note types with key phrases*.

![A note type's page: Key phrases field reads None, and Grading shows no Key phrases group](images/15-key-phrases-none.png)

### Move on by voice

After a spoken answer, the back of the card can move on without a key. Voice Answer judges your
first answer as the spoken verdict does (right, wrong, or nothing heard), then does what its
switch says:

1. **Switch them on.** On Voice Answer's page, under **Listening**, in **How recording starts** →
   **On the answer**, on the **Your answer** tab, under the verdict's rows:
   - **When the answer is right: move on**: a right first answer moves on at once, once the
     verdict and the card's own audio have played. Off, the card stays: **Round 1** (or
     a key) moves it on.
   - **When the answer is wrong: say it again**: after a wrong answer, it listens for the
     answer again (say nothing at all and there is nothing to say again: it goes to the next
     step). The 🎤 reads *Say it again…*; hover over it to see which try this is, *Try 2 of 3*. A miss says *Not quite* and listens again. **Tries at most** (3 by default)<!-- setting: voice_answer.say_again_tries -->
     stops it after that many tries; switched off, there is no limit. A match says *Correct*,
     and saying it again is over: a right answer is never asked for twice.
     **Stay on the card after saying it right** (off by default)<!-- setting: voice_answer.say_again_practise -->
     decides what follows: off, the next card comes; on, the card stays, and **Say a word to
     move on** listens (with that off, the card waits for a key). The first rule (right: move
     on) has no say here. Off, a wrong answer keeps the card: **Round 1** (or a key) moves it on.

   Like every Voice Answer setting, a note type or a card can have its own (**Note types /
   cards**).

   ![On the answer, the Your answer tab: When the answer is right: move on and When the answer is wrong: say it again on, Tries at most 3](images/14-move-on.png)
2. **Answer the card aloud**, as always. The back shows, the verdict is said (with **Say the
   verdict when the answer shows**), the card's audio plays.
3. **Right:** the next card comes (with **When the answer is right: move on** off, the card stays
   until you move on by voice or a key). **Wrong:** say the answer again until you hear *Correct*,
   and the next card comes. With **Stay on the card after saying it right** on, or once the tries
   run out, the 🎤 changes to *Say an item…* (or *Say “done”…*) instead, and you say one of the
   note's words, or *“done”*, for the next card.

Example, with **Stay on the card after saying it right** on: the card asks for *pounce*. You say *pounds*: the back shows, *Not quite*, the card's
audio. You say *pounce*: *Correct*. The 🎤 asks for an item; you say *leap*: the next card.

- **The grade is your first answer's:** moving on is Enter; saying it again is practice.
- **One step, then the next:** with **Round 1: say a word to move on** on, “done” (or an item) is listened
  for after a right answer with **When the answer is right: move on** off, after no answer, and
  after a wrong one once **When the answer is wrong: say it again** is over (at once with it
  off), never during it. Out of tries, the word is *“next”* instead of *“done”*
  (an item still counts): the answer was not got, so you skip on. Otherwise the card waits for
  a key or Auto Flip.
- **Between tries** only the clip is said, the card's audio is not replayed; silence is no try.
- **Auto Flip** is not paused: whichever moves on first wins, even while you say the answer again.
  If it moves on too soon, lengthen its answer time or use *Semi-auto: flip only* to leave the
  answer side to your voice.

**Say it again while the audio plays.** On the **When the answer is wrong: say it again** row, a tick
box sits just left of the switch while the switch is on: **while the audio plays**
(on by default)<!-- setting: voice_answer.say_again_overlap -->. Ticked, the order is:
*Correct* or *Not quite* is said to its end, then the card's audio plays, and it listens while that
audio plays. The audio is never stopped, and nothing is said over it. A miss shows ✗ and what was heard on the 🎤 and counts as a try; a match shows ✓. What
comes next (the next card, or **Round 1: say a word to move on**) waits for the audio to end, and a
*Correct* or *Not quite* skipped meanwhile is not said later. **Round 1: say a word to move on** waits
too, unless [its round is answered over the audio](#answer-a-round-while-the-cards-audio-plays). The box is greyed, with the reason under the row, when your
sound goes to speakers: then it listens after the audio, as before.

### Speak as soon as ✓ or ✗ shows

After each try on the back, the microphone opens together with the ✓ or ✗, while Omnia still tells you
the result or reads the word back. If you know the next word, say it: Omnia stops talking and listens.

Example, with *disturb* asked in round 1 and *calm* in round 2: you say *disturb*, ✓ shows, and
while *disturb* is read back you already say *calm*. ✓, *calm* is read back, and the next card comes.

Three settings are on the **Advanced** tab of **On the answer**, and a note type or a card can have its own
(**Note types / cards**):

- **How right and wrong are told**: **Voice** (by default)<!-- setting: voice_answer.retry_told_by -->
  says *Correct* or *Not quite*; **Short tone** plays a high tone for right and a low one for wrong,
  a third of a second each. On the items you hear it with **Say the result and the item** on.
- **Speak as soon as ✓ or ✗ shows** (on by default)<!-- setting: voice_answer.speak_at_once -->:
  off, it listens only once Omnia has finished speaking.
- **Wait before the next card** (0 s by default)<!-- setting: voice_answer.done_next_after_seconds -->: how long the card
  stays before Voice Answer goes to the next one, whatever moved it on: a right answer, a right word, “done”, or
  tries that ran out. At 0.5 s you get half a second to look at it once more.

![On the answer, the Advanced tab: How right and wrong are told on Voice, Speak as soon as ✓ or ✗ shows on, and Wait before the next card](images/19-advanced.png)

Good to know:

- They are all about saying the answer again and saying a word to move on. Your answer to the question,
  and the verdict said when the answer shows, do not change.
- Speaking as soon as ✓ or ✗ shows needs headphones. On speakers the setting is greyed, and it listens once Omnia has finished.
- While the card's own audio plays (**R** too), saying a word to move on waits for its end, unless
  its round is answered over the audio (next section).
- A breath or a noise does not stop the reading and is no try. Pressing the 🎤 stops it.
- After the last word the microphone stays shut: the word is read back, then the next card comes.

### Answer a round while the card's audio plays

You need not wait for a long example to end before you say, or type, a synonym.

1. Open the note type (**Note types / cards**), **On the answer**, then the **Round 1** tab.
2. Turn on **Answer while the card's audio plays** (off by default)<!-- setting: voice_answer.done_over_audio -->, under
   **Answer the items by**.
3. Do the same on **Round 2** (off by default)<!-- setting: voice_answer.done2_over_audio --> if you want it there too.

Example, with both on: the back of *disturb* shows and its example starts. You type *bother*: ✓. Round 2's bar
comes at once, you type *calm*: ✓. The example plays to its end, then the next card comes.

Good to know:

- The card's audio is never stopped, and the card moves on only once it has ended. Press Enter or Space to go sooner.
- Omnia says nothing over it. *Say a synonym…*, *Correct* and the word read back pass in silence, in their usual
  time; ✓ or ✗ still shows. Once the audio is over, Omnia speaks again.
- **Said**, it needs headphones the microphone cannot hear; on speakers the round waits for the audio, and a line
  under the setting says why. **Typed**, it works on speakers too.

## How a spoken answer is judged and graded

How a spoken answer becomes *Correct* or *Not quite*, and a score. The settings in bold change it.

What was heard comes from the speech model, leaning toward the answer as much as **Bias
recognition** says; at **Acoustic check** and **Word list**, the **Scoring model** may put the answer in its place
(**Accept when the answer is at least**). **Reduce words to their stem** lets a word for word
answer use another form of a word (*pounced* for *pounce*). **Answer match ›** looks for a short answer
(**How a short answer is matched**, **Word match (spelling + sound)**, **Compare sounds by**, **Share of a sentence to
say**, **Tries allowed per word**, **Extra words per answer word**). **Key phrases ›** checks
each key phrase (**Share of a key phrase to say**, **Also check meaning**). With **Grade spoken
answers** on, **Grade bands for spoken answers** turn the score into a grade. The whole logic:

```text
heard = what the speech model writes down          # leaning toward the answer: Bias recognition
if Bias recognition is Acoustic check or Word list, and the answer is likely enough:
    heard = the answer                             # Accept when the answer is at least
if heard is empty:
    verdict = No answer, grade = Again, stop

if heard is the answer word for word:              # fillers, case, punctuation aside;
    verdict = Correct, correctness = 100%          # word forms too while Stem is on;
    go to GRADE                                    # "nail brush" = "nailbrush"

if the answer is one line of at most 15 words:     # Answer match
    look for the answer in heard
    if more tries than allowed, or too many extra words:
        verdict = Not quite (a guess), correctness = 0, go to GRADE
    found = enough of its words heard, in order, each at Word match or above
    right = found and the words found ARE the answer
    score = its pairs added up ÷ its words if found, else 0

parts = the key phrases, or the whole answer when it is long and has none
if there are parts:                                # key-phrase check
    for each part:
        line its words up with heard, in order; a pair counts at Word match or above
        part score = its pairs added up ÷ its words
        if Also check meaning hears it in other words: part score = 100%
        else if part score < Share: part score = 0, the part is missed
    right = no part missed, score = the average of the part scores

verdict     = Correct if ANY check is right, else Not quite
correctness = the HIGHER score of the checks
# the whole answer's meaning similarity (Also check meaning) is only shown, never judged

GRADE (only with Grade spoken answers):
    score = correctness × speed × (1 − hesitation) × (1 − self-correction)
    grade = Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy    # the grade bands

ITEMS ON THE BACK (Fields whose items move on), nothing graded:
    item = the item heard fits best, by Answer match
    if Acoustic check or Word list, and the take was said, not typed: check heard against that item alone
    judge heard against that item as above; Correct: move on
```

*Share* is **Share of a key phrase to say** (60%) for a key phrase, **Share of a sentence to
say** (90%) for a whole answer. An answer judged by neither (a language written without spaces)
is shown, never judged. The grade's parts are in [How the spoken score is worked out](#how-the-spoken-score-is-worked-out).

### What each result is for

- The verdict, *Correct* or *Not quite*: the clip, **When the answer is wrong: say it again**,
  the early accept at a pause, and the items of **Fields whose items move on**.
- The score: Hard, Good or Easy.
- The whole answer's meaning similarity (**Also check meaning**): shown on the panel only; it
  decides neither the verdict nor the score.

### Worked examples

Default settings. A grade is shown where it helps: said within the grace period (2 s, + 0.5 s
for each key phrase after the first), speed is 1.00; later it falls toward 0.75 at 6 s.

| | Card | Heard | What decides | Verdict, correctness | Grade |
|---|---|---|---|---|---|
| a | *pounce* | *um, Pounce.* | word for word (*um* aside): the shortcut | Correct, 100% | at 1 s: 100% → Easy. *um… pounce* at 4 s: 100% × 0.875 × (1 − 0.05) = 83% → Good |
| b | *she recommended a quiet restaurant* | *she recomended a quiet restaurant* | Answer match finds it (*recomended* 0.95): (1 + 0.95 + 1 + 1 + 1) ÷ 5 = 99%, but the words found are not the answer itself | Not quite, 99% | |
| c | *pounce* | *pounced* | **Reduce words to their stem** on: the same stem, the shortcut. Off: another form of the word scores 0, Answer match does not find it | on: Correct, 100%; off: Not quite, 0% | |
| d | *pounce* | *pounds* | Answer match does not find it | Not quite, 0% | Again |
| e | *allege* | *Alleged.*, at **Acoustic check** | the Scoring model finds *allege* at least 85% as likely as *Alleged*: heard becomes *allege*, the shortcut (marked *→ by sounds*). Without the check, *Alleged* is right only while Stem is on | Correct, 100% | |
| f | *we moved the meeting to friday because two of the team were travelling and needed more time* (17 words, no key phrases) | all of it but *more* | the whole answer is one part: 16 ÷ 17 = 94%, at least 90% | Correct, 94% | at 3 s: speed 0.94, 94% × 0.94 = 88% → Good |
| | the same card | *we moved the meeting to friday* | 6 ÷ 17 = 35%, under 90%: 0, missed | Not quite, 0% | Again |
| g | a long answer with the key phrases *postpone the picnic*, *heavy rain*, *next saturday* | *we postponed the picnic since they said heavy rain, so it is next saturday now* | over 15 words, so no Answer match. Key phrases: 97% (*postponed* 0.90), 100%, 100%; none missed | Correct, 99% | three key phrases, grace 3 s; at 4 s: speed 0.92, 99% × 0.92 = 91% → Good |
| h | *a quiet table by the window*, key phrases *quiet table*, *window seat* | *um, a quiet table by the window, please* | *please* is extra, so not word for word. Answer match finds the answer itself: right, 100%. Key phrases: 100%, *window seat* 50% → 0, missed: not right, 50%. ANY check right; the HIGHER score | Correct, 100% | |
| i | *book a table for two at seven*, key phrases *book a table*, *for two*, *at seven* | *book a table at seven* | Answer match: 5 of 7 words, under 90%: not found, 0. Key phrases: 100%, *for two* missed (0), 100%: 67% | Not quite, 67% | at 1.5 s: 67% → Hard |
| j | a long answer with the key phrases *skilled staff*, *teach them* | *we hire staff who are skilled and teach them* | in order, only one word of *skilled staff* lines up: 50%, under 60%: 0, missed. *teach them* 100%: 50% | Not quite, 50% | |
| k | *pounce* | *bounce, pounds, ounce, pounce* | four tries, more than **Tries allowed per word** (3): a guess | Not quite, 0% | Again |
| l | any | nothing | nothing heard | No answer | Again |

Items: the field named in **Fields whose items move on** holds *ban, prohibit, forbid*.

| Heard | Best item | What decides | Result |
|---|---|---|---|
| *forbid* | *forbid* | word for word | Correct: the card moves on |
| *permit* | *prohibit* | not word for word, not found | Not quite: no item |
| *Bang* (you said *ban*) | *ban* | at **Acoustic check**, your sounds fit *ban*: heard becomes *ban*, word for word | Correct: the card moves on |
| *Bang* (you said *bang*) | *ban* | the check keeps *Bang*: not found | Not quite: no item |
| typed *forbidd* | *forbid* | typed, so no Acoustic check. Answer match finds it (93%), but it is not the item itself | Not quite: no item |
| typed *forbid* | *forbid* | word for word | Correct: the card moves on |

## Watch out

- **It stops listening while you ask the Assistant:** opening the [💬 panel](../assistant/README.md) stops the
  microphone and nothing moves on by voice. Close the panel to go on.

- **Listening while something plays needs headphones:** with speakers the microphone would hear
  the card and Omnia, so it only runs when the sound goes to headphones (wired or Bluetooth) and the
  microphone is not that Bluetooth headset, or **Bluetooth headset** is *Keep the mic open*.
  Otherwise the box under **When the answer is wrong: say it again**, **Listen while the card's
  audio plays** and **Speak as soon as ✓ or ✗ shows** are greyed and say why, and it listens after
  the sound.

- **A Bluetooth headset switches to call mode when its microphone opens:** its sound drops to
  telephone quality for as long as Voice Answer listens or records. Pick the computer's
  built-in microphone in **Microphone** to keep the headset for listening only, or, when you need
  the headset's microphone, keep **Bluetooth headset** on *Wait for the switch* (the default) so
  what plays after each answer is not cut.
- **A Bluetooth headset connected to two devices** (multipoint, a phone and this computer) or
  with Speak-to-Chat on may send no sound at all: Voice Answer then says so and offers your
  computer's own microphone. **Check level…** under **Microphone** tells you before you review.
- **Far from the microphone,** with **How noise is handled** on *Robust*, set **How strict the voice check is** to
  *Medium* or *Low*: *High* can take a quiet, far voice over a fan for noise. The dots after
  **Listening…** show whether it hears you.
- **A constant noise can keep a listen open:** with *Standard*, a fan or hiss as loud as your
  voice sounds like you are still speaking, so the answer only ends at **Longest answer it records**. Set
  **How noise is handled** to *Robust*, or to *AI*.
- **A microphone picked on another computer** is not carried over: **Microphone** is set on each
  computer, and one that is not connected now is replaced by the system default.
- **Auto Flip:** in *Manual* mode its timer keeps running while you record. Pause it with
  `Ctrl+J`, or use *Auto (hands-free)*, which holds Auto Flip until you have answered.
- **A card asked in steps** (a lesson card, [Idea by Idea](../idea-by-idea/README.md)) is answered step by
  step, each heard, said again and moved on from by these same settings. Auto Flip is not held there.
- **Typing cards** are measured twice: by Answer Grading (the box) and by Voice Answer (the key
  phrases). Only the one lower in the [grading order](../glossary/README.md#grading-order) counts.
- **Overdue Guard** keeps a [coverage](terms.md#coverage) grade on an overdue card while **Spoken answers keep their grade** is ticked
  among its [trusted answers](../glossary/README.md#trusted-answers). [Grading order](../glossary/README.md#grading-order): see [Grading Status](../grading-status/README.md).
- **Without key phrases** a card is graded by how closely you said its answer; a long one (over
  15 words) is taken whole. Japanese, Chinese or Thai answers get no score.
- **Your recording goes to the speech-recognition provider you picked:** a cloud one, or your
  own [endpoint](../glossary/README.md#endpoint) (on this computer, [omnia-infer](../glossary/README.md#omnia-infer) keeps it here).
- **The meaning check needs a Sentence embedding model:** turn on **Also check meaning**, then pick
  one in **Sentence embedding model** just below it ([Omnia’s default](../glossary/README.md#omnias-default) until you do). It lists the
  models installed on your [endpoints](../glossary/README.md#endpoint): install one on the endpoint's card in **🔑 Keys** first.
- **Endpoints and keys are per computer.** Add them on each computer you review on.
- **A model per note type can make omnia-infer swap models:** when two note types you review in
  one session use different models on the same omnia-infer, it may unload one to load the other,
  a few seconds each time it changes. Keep one model where speed matters.
- **A narrow window** or Anki's **Hide bottom bar during review** hides the 🎤: the shortcut
  still works. The 🗣 is in the bar only while the 🎤 is.
- **Recognising a word said on its own:** use the computer's built-in microphone rather than a
  Bluetooth headset's. A headset microphone sends low-quality sound that blurs sounds like *s*
  and *f*, so "surf" can come out as another word. Then pick a [Bias recognition](#bias-recognition):
  the more the model is told, the more it leans toward the answer even when you said it wrong.
  The Pronunciation check has its own **Hint the expected answer**, in its window.
- **Capitals and end marks from speech:** with **Ignore capitalisation and end punctuation from
  speech** on (the default, under **Recognition**), what you say goes into a typing box with the
  card's own capitals and without the full stop, ! or ? the speech model adds, so "Knitting
  needle." is not counted wrong against "knitting needle". Typed answers are never changed.
- **After transcribing:** under **After answering**, **Show the answer after transcribing** (on
  by default) turns the card
  once your words are written down. **When still nothing is heard**, shown only while it is on,
  decides what Auto mode does when you say nothing, once listening again is over: **Show the
  answer anyway** (the default), or **Stay on the question** until you press to answer again.
  A wrong answer still shows the answer and is graded. Customise them for one note type or card with **Note types / cards**.
- **Settings appear with their switch:** a setting that only acts under another (the Auto
  settings under **How recording starts**) is hidden while that switch is off,
  and keeps its value. **Start listening after** goes from 0 s in steps of 0.25 s.
- **“done” on the back** listens in English whatever the card's **Language you answer in**, and tells the
  speech model to expect “done” only while **Bias recognition** is **Light**, **Lead-in**,
  **Sound-alikes**, **Word list** or **Full**. Its rows (**On the answer** → **Both rounds**) are separate from the question's.
- **Items on the back are heard in their own language** (English or Vietnamese, told from the
  items; otherwise the card's **Language you answer in**): English synonyms move on even on a
  card you answer in Vietnamese. Only on a card Voice Answer is switched on for.
  Only the items move on: nothing said on the back is graded.
- **Spoken items:** the question is asked in English, and each wording is made once and kept on
  this computer. A new item sound takes a moment and one request to the **Sound model**; Auto Flip
  waits while an item is said, and the card never moves on before its sound has ended.
- **Python rules stay on this computer:** a field read by your own **Python** is read the
  **Auto** way on another computer, and its card says so.
- **Headphones are not needed in Auto mode:** it starts listening only after the card's own
  audio has finished (and **Start listening after**, 0.25 s), unless **Listen while the card's
  audio plays** is on. They help only if you replay the
  audio while it listens, or a template starts its audio late; for the latter, raise **Start
  listening after**.

## When something looks wrong

| You see | What to do |
|---|---|
| *"… now runs in omnia-infer: install it …"* | A choice from an older version named the deleted local engine. Pick a speech-recognition model (step 1). |
| *"No sentence-embedding model is chosen"* | Pick one in **Sentence embedding model**, just below **Also check meaning** on Voice Answer's page. It lists none? Install one on your [omnia-infer](../glossary/README.md#omnia-infer) [endpoint](../glossary/README.md#endpoint)'s card in **🔑 Keys**. Or turn the meaning check off. |
| *"Could not open the microphone"* | Check the system's microphone permission for Anki, and that a microphone is connected. |
| *"Nothing was heard"* | The recording was silent or too quiet. Move closer to the microphone. When the line adds that the microphone sends very little, push its plug all the way in, check the mute switch on its cable, or pick another under **Microphone**. |
| *"… sends no sound to this computer"* | The microphone delivers nothing. Click **Use** *(your computer's own microphone)*, or check its input meter in the system's sound settings; a Bluetooth headset: disconnect it from your phone, or turn off multipoint and Speak-to-Chat. |
| *Nothing heard*, then it listens again | You said nothing in time; it listens again at once. Press Esc to stop it, or turn off **When nothing is heard, listen again**. |
| No 🎤 after **Edit** | The window is too narrow, the bar is hidden, or **Show the 🎤 button** is off. Widen the window, or turn the button on. The shortcut works either way. |
| The shortcut does nothing | Another key already uses it; Omnia named it when you started reviewing. Pick another **Shortcut to record an answer**. |
| The card flipped by itself while you spoke | Auto Flip is timing it in *Manual* mode. Pause it (`Ctrl+J`) or switch **How recording starts** to *Auto (hands-free)*. |
| *No answer* although you spoke | It did not hear you start. Watch the dots after **Listening…**: few dots, set **How loud you must speak** to *High* or move closer; full dots with *not voice-like*, lower **How strict the voice check is**. Or raise **Wait for you to speak**. |
| An answer starts although you said nothing | A breath, a chair or chewing is as loud as speech. Set **How noise is handled** to *AI*. |
| "The AI could not tell speech from noise this time" | That answer was listened to as *Robust*. The line says why: start omnia-infer, update it, or download **Silero VAD** on its card in **🔑 Keys**. |
| The answer does not end while a fan or hiss goes on | The noise sounds like speech to *Standard*. Set **How noise is handled** to *Robust*, and raise **How strict the voice check is** if it still waits. |
| Your headset sounds like a phone call while it listens | Its microphone opened in call mode. Pick the computer's built-in microphone in **Microphone**. |
| With a Bluetooth headset, the start of the verdict or of the card's audio is cut after you answer | The headset is switching back from call mode. Check that **Bluetooth headset** is on *Wait for the switch* and that the line under it names your headset. If it still is cut, pick *Keep the mic open*. |
| It switched to *press to stop* | Omnia could not hear the microphone live. Check the input device, or try another (a Bluetooth headset can do this), then press the shortcut or the 🎤 to finish the answer: it is still recorded and graded as usual. |
| *"Voice Answer is off for this card"* | The card, or its note type, is switched off in **Note types / cards**. Open it there and switch it on with its **On/Off** icon. |
| A card is never graded | **Grade spoken answers** is off for it, or its language is written without spaces. Open **Note types / cards**, add its note type and check its **Language you answer in**. |
| A word form you said is marked ✗ | The card's **Reduce words to their stem** is off: only the exact word counts. Turn it on, if a form should count. |
| What you said is compared with the wrong text | Open **Note types / cards**, add the [note type](../glossary/README.md#note-type) and choose its **Model answer fields**. |
| A word you said clearly comes out as another word | Speak into the built-in microphone, not a Bluetooth headset's, and raise **Bias recognition** (Acoustic check, Lead-in, Sound-alikes, Word list or Full). |
| It checks an answer when you said nothing, or says it heard *Thank you* | A breath or a touch of the microphone was loud enough to start it. Set **How loud you must speak** (on the question) and **How loud “done” or an item must be** (on the answer) to *Low*, and speak at your usual level. |
| A level of **Bias recognition** is greyed | Read the line under it: pick a Whisper model as the speech model, or add [omnia-infer](../glossary/README.md#omnia-infer) in **🔑 Keys**. |
| Every answer takes several seconds to be checked | Your answers go over a slow connection to the server. Pick a **Speech model** on this computer, and a **Scoring model** on the same server as the **Speech model**. |
| The **Scoring model** list is empty | By words: install a Whisper model (omnia-infer 1.3 or newer); by sounds: the sound recogniser (1.4 or newer), on omnia-infer's card in **🔑 Keys**. |
| A note type is heard by the wrong model | Open **Note types / cards**, pick it: its **Speech model** reads *Same as every note type* or the model it uses. |
| The first answer after changing note type takes long | omnia-infer is loading that note type's own model. Use one model for both, or wait: later answers take seconds. |
| *"… so it was heard without a hint"* | The card cannot use its level (no context for Light, several words for Sound-alikes). Pick its **Context fields, in order**, or another level for its note type. |
| *"… so it was heard as the Acoustic check"* | The card cannot use Word list: its answer has several words, or is not English. Nothing to do, or pick another level for its note type. |
| *"… so it was heard at Light"* | No **Lead-in field** of the card has a sentence with words before the answer. Pick its **Lead-in fields, in order**, or add an example sentence to the note. |
| A wrong answer was *accepted by acoustic check* | Raise **Accept when the answer is at least**, go from *Word list* to *Acoustic check*, or set **Bias recognition** to *Off*. |
| A [key phrase](../glossary/README.md#key-phrases) you said is marked ✗ | The model may have misheard: open the **Pronunciation check**. Or lower **Share of a key phrase to say** a little. |
| *Self-corrected* although you said the answer once | A word before it counted as a try. Say only the answer, or set **How a short answer is matched** to *Exact*. |
| Graded Again although you said the answer | It came after too many tries or words. Say it alone, or raise **Tries allowed per word** or **Extra words per answer word**. |
| Saying “done” does nothing | **Round 1: say a word to move on** is off for this card (Mode → **On the answer** → **Round 1**), or it showed *Listening paused* after 5 min of silence: press the 🎤. In *Manual*, press the 🎤 once on the back first. |
| *Not one of them — heard: “…”* although you said an item | Open the note type in **Note types / cards**, **On the answer** → **Round 1**: is the field in **Fields whose items move on**, and does its *e.g.* line show the item? If not, change its **Items** rule. Check the card's **Language you answer in** too. |
| An item does not move on, only “done” does | The note's listed fields are blank, or the card's own settings (**Note types / cards**) have no fields listed. |
| *Correct* but no item sound | There is no *\_omnia_tts_…mp3* file for that item yet. Turn on **Make missing sounds with TTS**, or check the **Sound model**, both on **On the answer** → **Sounds**. |
| No question is asked before it listens | Turn on **Speak aloud with the items** and **Ask for an item aloud** for the card's note type (**Note types / cards**); the note needs items in its listed fields. |
| The first transcription takes long | Your own server is loading the model. Later ones take seconds. |

## Where

- *Tools → Omnia* → **Voice Answer**, under **Reviewing**: its switch and settings, top to
  bottom in the order an answer flows: **Listening**, **Recognition**, **The card's answer**,
  **Grading** (**Answer match ›** and **Key phrases ›**, which also decide the spoken verdict
  and moving on by voice, then **Grade spoken answers** with **Spoken score ›** and **Grade
  bands** under it, shown only while it is on) and **After answering**. A group with › opens by
  its title and stays as you left it.
- **Note types / cards**, beside **Guide** on its page: a note type's or a card's own settings,
  its own **Speech model** and **Scoring model** included.
- Grading Status › **Grading order**: whether Answer Grading or Voice Answer decides.
- *Tools → Omnia* → ⚙ **AI settings** → **Speech**: [Omnia's default](../glossary/README.md#omnias-default) speech model; **🔑 Keys**: your [endpoints](../glossary/README.md#endpoint) and their models.
- In the reviewer: `Ctrl+Shift+R`, or the 🎤 after **Edit**.
- [Voice Answer terms](terms.md): the words only it uses; the ones it shares are in the
  [glossary](../glossary/README.md).

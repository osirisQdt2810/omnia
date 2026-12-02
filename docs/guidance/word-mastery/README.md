# Word Mastery

A card's interval says how long Anki waited last time, not how well you know the word today. If
you study for a month, stop for six weeks and come back, every interval is still long, and a
template that switches from the definition to an example sentence at "interval 4 days or more"
treats the word as well known.

Word Mastery measures something else: the chance you would recall the card **right now**. With
FSRS this is the card's *retrievability*, and it falls every day you are away. Word Mastery uses it
for three things:

- **It tells your card templates where you stand** with each card: its stage (meaning, usage or
  transfer) and the best way to ask it (multiple choice, a hint, or free recall). Templates can
  then show the definition while a word is shaky and the example sentence once it holds, and go
  back to the definition by themselves after a break.
- **It keeps relation cards locked until the word is secure.** Synonym, antonym, word-family
  and phrasal cards only help once you know the word itself. They stay suspended until the word
  is strong, a few words are unlocked each day, and on a day the word turns shaky they are held
  back until tomorrow.
- **It grades from your template's own quiz.** A template that runs its own check (pick the right
  meaning, fill the gap) can report the result, and the card is graded from it instead of from
  the button press. This includes the Good that Auto Flip presses for you.

Word Mastery works best with FSRS switched on (*Deck options → Advanced → FSRS*). Without it, the
card's interval stands in for stability and the results are rougher.

## Where

*Tools → Omnia* → the **Word Mastery** tile → switch it on → *Configure…*.

The settings window has three parts:

- **At the top**, your note types on the left and the card templates of the selected note type
  beside them, each with its role. A short reminder of what the roles mean sits next to them.
- **Below**, the thresholds, grouped into five sections: *Stages*, *Question format*, *Relation
  cards (wordweb): unlock & hold-back*, *Grading of interactive cards* and *Templates*. Scroll
  if the window is small.
- **In the header**, a **Glossary** button and an **EN / VI** switch.

**Every setting's name is a link.** Click it (or the small ⓘ after it) and a help window opens
beside the settings, with four parts: what the setting is, what it changes on your cards, a
worked example with real numbers, and the terms it uses. Each term is a link to its glossary
entry; **Back** returns to the previous page. The help window stays open while you change values,
so you can read and adjust side by side. The top line of each page shows the current value, the
default, and how the value is stored in Omnia's configuration.

**EN / VI** switches the whole window and its explanations between English and Vietnamese. Your
choice is remembered the next time you open it, and follows your collection to your other
computers.

Values are shown in everyday units: a chance of recall as a percentage (85 %, stored as 0.85), the
stage change margin in percentage points (3 pts), durations in days or seconds (the slow answer
limit is shown as 60 s), and the daily unlock limit in words. Decimals always use a dot. A value
you do not touch is saved exactly as it was.

## Set it up

1. **Tick the note type** of your vocabulary cards in the list on the left.
2. **Give each card template a role** on the right:
   - **Core**: a card that tests the word itself, such as word → meaning or a cloze of the
     example sentence.
   - **Truth (typed card)**: the card where you really have to produce the answer, usually the
     one where you type the word. How well you know the word is read from this card, because
     cards studied hands-free with Auto Flip are graded Good by a timer and look stronger than
     they are. Until a truth card has been reviewed, the weakest core card stands in. A note type
     you have never set up starts with its typing cards as Truth and everything else as Core.
   - **Relation**: synonym, antonym, word-family and phrasal cards. These are the ones that get
     locked.
   - **Not used**: the card is left out of the word's strength.
3. **Save.** A first check runs a couple of seconds later, and again every time you open your
   profile, after every sync, and after you answer a core or truth card.

Until a note type is ticked, nothing is locked or held back. Templates of every note type still
receive each card's own stage.

### What happens to relation cards

- A relation card that is new, not suspended and not yet handled by Word Mastery is taken over
  the first time Word Mastery sees it. This includes the thousands of cards Anki creates when
  you add a relation template to an existing note type. If the word is not secure yet, the card
  is **suspended and marked as locked**. If the word is secure and today's unlock allowance is
  not used up, the card stays active and is **marked as unlocked**.
- A word is secure when its truth card has a stability of at least **21 days** and at least an
  **85%** chance of recall right now. Each day at most **10** words are unlocked, the strongest
  first, so a large collection does not flood your new-card queue in one go.
- **Unlocked cards go to the front of the new-card queue.** When you add a relation template
  to notes you already have, Anki puts the new cards at the very end of the queue, behind every
  other new card in the deck, so an unlocked card could wait weeks before it is shown. With
  **Unlocked cards go first** on (the default), a word's relation cards move to the front when
  they unlock and come up in your next session, alongside the word's other cards. Only cards
  you have never studied move; the rest of your new cards keep their order. Cards that were
  unlocked before this option existed are moved to the front once, at the first check after the
  update. Switch the option off to leave unlocked cards where Anki put them.
- Once unlocked, a word's relation cards are never locked again. On a day when the word is shaky
  (below an **80%** chance of recall, or you just failed one of its cards) its relation cards that
  are due today are **buried until tomorrow**. Nothing is rescheduled.
- **A card you suspended yourself is never touched.** Word Mastery only unsuspends cards it marked
  as locked.
- **Switching Word Mastery off** unsuspends every card it locked and removes its marks. Cards it
  buried today come back tomorrow as usual.
- **Before you remove Omnia, switch Word Mastery off first** and wait a few seconds. Removing the
  add-on while Word Mastery is on leaves its locked relation cards suspended, with nothing left to
  unlock them; you would then have to find and unsuspend them in the Browser yourself.

Each check is one step in *Edit → Undo*, named "Omnia: Word Mastery". After you answer a card, the
changes that answer caused are part of the answer's own undo step, so one undo takes back both.

## The stages

| Stage | When | What a template usually shows |
|---|---|---|
| meaning | new, learning, just failed, or not yet strong | the definition |
| usage | stability of 4 days or more and at least an 80% chance of recall | an example sentence |
| transfer | stability of 21 days or more and at least an 85% chance of recall | harder prompts |

After a break the chance of recall drops, so a transfer card drops back to usage, and after a
long break to meaning. To keep a card from switching back and forth on alternate days, it needs
a little more than the threshold to move up and a little less than it to move down (the **Stage
change margin**, 3 percentage points).

The question format follows the chance of recall of the card on screen:

| Format | When | Meant for |
|---|---|---|
| choice | below 75%, and every new or learning card | one-click multiple choice with immediate feedback |
| cued | 75% up to 90% | a hint (first letter, a gap), or prompt, pause, answer when studying hands-free |
| produce | 90% and above | typing or saying the answer |

## Reading the numbers, with an example

- **S, stability (days):** roughly how many days until your chance of recalling the card drops
  to 90%. It grows each time you recall the card and shrinks when you forget it. Time away does
  not change it.
- **R, chance of recall (0 to 1):** your chance of recalling it right now. Close to 1 just after
  a review, then falling every day along your own forgetting curve. A long break lowers R and
  leaves S as it was.

A card you answered Again today counts as meaning until tomorrow, or until you recall it in a
review. The word as a whole (what unlocks and holds back its relation cards) is judged by its
truth card; each card's own stage and format follow that card's own numbers.

Take a truth card with **S = 30 days**:

| When | R | Format | Stage | Relation cards |
|---|---|---|---|---|
| reviewed yesterday | about 0.99 | produce | transfer | unlocked |
| 2 months away | about 0.85 | cued | at the transfer bar: stays transfer if it showed transfer last time, otherwise usage | still available |
| 6 months away | about 0.74 | choice | meaning | held back for the day |

S stays 30 days in every row; only R changed. These R values assume a fairly flat forgetting
curve (an FSRS decay of about 0.15). On a steeper curve (decay 0.5, the older FSRS default, also
assumed for a card with no decay value) R falls faster: about 0.82 after two months and 0.64
after six.

Every threshold is a **starting value**. Study with the defaults for a few weeks, then adjust
them under *Configure…*: for example, if transfer cards feel too hard, raise **Transfer stage:
stability at least** (say from 21 to 30 days); if words you know well keep getting multiple
choice, lower **Cued question from recall**. Click either name first to see what it will change.

## For template authors

Word Mastery gives the template a JavaScript object named **window.omniaMastery** on both the
question and the answer side. It is set before your template's own scripts run, so read it
directly. Word Mastery also fires a document event named **omnia:mastery** whose detail is the
same object; by the time your script runs it has already fired, so reading the object is what
works. The object is missing in the card editor, the previewer and when Word Mastery is off; give
your template a fallback for that case.

| Key | Value |
|---|---|
| card_id | the id of the card on screen; send it back with a score (below) |
| stage | "meaning", "usage" or "transfer" (the card on screen) |
| stage_index | 0, 1 or 2 |
| retrievability | the card's chance of recall now, 0 to 1 |
| stability_days | the card's stability in days |
| format | "choice", "cued" or "produce" |
| word_stage | the word's stage: from its truth card, or its weakest core card before that is reviewed |
| word_retrievability | the word's chance of recall now |
| truth_stage | the truth card's stage, or null while no truth card has been reviewed |
| truth_retrievability | the truth card's chance of recall now, or null |
| auto_flip_active | true when Auto Flip is switched on and will grade this card by timer |
| reps | how many times you have answered this card before (0 the first time you see it) |
| lapses | how many times you have forgotten this card (answered Again on a review) |

A relation card that asks one of several items (synonyms, antonyms) can use **reps** to choose
which: the first showing asks the closest pair, the next showing the next one, and so on. Unlike
the date, this moves on every time the card is shown, even twice in one day.

To report the result of your template's own check, send the bridge message
**omnia:word_mastery:score:CORRECT:TOTAL:MILLISECONDS:CARD_ID** through Anki's pycmd function,
where CARD_ID is the card_id above. For example, 3 right out of 4 in 5.2 seconds on card 1234
is omnia:word_mastery:score:3:4:5200:1234. The card id may be left off, but with it a score can
never be counted for a different card. Check that pycmd exists before calling it: it does not
in every place a card is drawn. Card Layout and the previewer also provide it, but a score sent
from there is ignored; only the reviewer's own card is graded. The card is then graded:

| Result | Grade |
|---|---|
| all correct | Good, or Hard if it took longer than **Slow answer after** (60 seconds) |
| some correct | Hard |
| none correct | Again |

The grade applies to whichever answer button is pressed next, including Auto Flip's. A report is
forgotten when the next card appears, and a card with no report is graded as usual. If Display
Interval is on, its label updates to the reported grade.

The time counts from the moment the card appears, its audio included. The default became 60
seconds because a quiz with several blanks, some with several right answers, takes longer than
a single click; a value you saved before is kept.

How a reported score works with Omnia's other grading features:

- It replaces any button press, Again and Easy included, and Auto Flip's Good.
- **Typing Accuracy** measures Anki's own typing box. If one card had both a reported score and a
  typed answer, the reported score wins.
- **Overdue Guard** leaves a reported score alone, however late the card is; it only lowers a
  grade nothing measured.
- An answer key pressed while the question is still showing grades nothing, and leaves the report
  in place for the real answer.

The AnkiVocabulary sample's guide (*Samples & study guides*) has the full picture for its three
cards, card by card.

## When it looks wrong

- **Nothing is ever locked.** Check that the note type is ticked and its relation templates are set
  to Relation, and that the plugin tile reads active. A relation card you suspended yourself, or
  one you have already studied, is never locked.
- **Too many or too few relation cards unlock.** Lower or raise **Words unlocked per day**, or the
  two **Unlock relations: …** thresholds. Remember the word's strength comes from its truth card:
  if that card is new, the weakest core card decides instead.
- **A word stays at "meaning" although you know it.** Look at its truth card in the Browser: if
  you failed it recently, it is still in relearning, or its stability is still low. Hands-free
  cards graded by Auto Flip do not count while a reviewed truth card exists.
- **Cards you expected today are missing.** They were held back because the word is shaky today;
  they come back tomorrow. *Browser → search "is:buried"* lists them.
- **An unlocked relation card never comes up.** Check that **Unlocked cards go first** is on.
  Your daily new-card limit still applies, so unlocked cards share it with the other new cards
  at the front. If the relation cards live in their own subdeck, the deck option *New card
  gather order* decides which subdeck is drawn from first: with "Deck", a subdeck further down
  the list is only reached after the ones above it, whatever the card's position.
- **The template shows the same thing every time.** The template needs to read
  window.omniaMastery; check that **Tell card templates the stage** is on and that you are in the
  reviewer, not the previewer.
- **A locked card should be studied now.** Unsuspend it in the Browser as usual. Word Mastery
  does not suspend it again.

# Memory Stages for template authors

## How to use

Memory Stages lets your own [card templates](../glossary/README.md#card-template) follow a card's stage, and grade from your own quiz.

You write a card template that shows options, a first letter or nothing, by the card's format:

1. **Turn on Tell card templates the stage.** It is on Memory Stages' page, under *Templates*.
2. **Read `window.omniaMastery`.** It is set on both sides, before your template's own scripts
   run. It is missing in the card editor, the previewer and while Memory Stages is off: give your
   template a fallback.

   | Key | Value |
   |---|---|
   | `card_id` | the id of the card on screen; send it back with a score |
   | `stage` / `stage_index` | `"meaning"`, `"usage"` or `"transfer"` / `0`, `1` or `2` |
   | `retrievability` | the card's chance of recall now, 0 to 1 |
   | `stability_days` | the card's [stability](../glossary/README.md#fsrs-stability-and-retrievability) in days |
   | `format` | `"choice"`, `"cued"` or `"produce"`: always one ticked under **Formats these cards can show** |
   | `format_wanted` | the format the chance of recall alone suggests |
   | `word_stage` / `word_retrievability` | the note's stage and chance of recall, from its Truth card |
   | `truth_stage` / `truth_retrievability` | the Truth card's, or `null` before it is reviewed |
   | `auto_flip_active` | `true` when Auto Flip will grade this card by timer |
   | `reps` / `lapses` | how often you answered / forgot this card before |

3. **Switch the hint by format.** The front of *Meaning → Phrasal (typed)*:

   ```html
   <div>{{Meaning}}</div>
   <div id="hint"></div>
   {{type:Phrasal}}

   <script>
   (function () {
     var m = window.omniaMastery;            // missing in the editor and the previewer
     var format = m ? m.format : "produce";  // missing: the card looks as it always did
     var answer = "{{text:Phrasal}}";
     var hint = document.getElementById("hint");
     if (format === "choice") {
       var options = [answer].concat("{{text:Family}}".split(" · ")).sort();
       hint.textContent = "One of: " + options.join(" · ");
     } else if (format === "cued") {
       hint.textContent = "Starts with: " + answer.charAt(0) + "…";
     }
   })();
   </script>
   ```

4. **Report your own quiz's score.** Send `omnia:word_mastery:score:CORRECT:TOTAL:MILLISECONDS:CARD_ID`
   through `pycmd` (check that `pycmd` exists first). For example, 3 right of 4 in 5.2 seconds on
   card 1234: `omnia:word_mastery:score:3:4:5200:1234`.

   | Result | Grade |
   |---|---|
   | all correct | Good, or Hard after **Slow answer after** (60 s by default)<!-- setting: word_mastery.slow_answer_ms --> |
   | some correct | Hard |
   | none correct | Again |
   | nothing asked: `0:0` (a hint only this time) | your button |

## Watch out

- **The names never change.** Everything a [template](../glossary/README.md#card-template) reads still says *word_mastery* or *mastery*:
  `window.omniaMastery`, the `omnia:mastery` event, the `omnia:word_mastery:` prefix. Keys may be
  added; none is renamed or removed.
- **A reported score replaces any button**, Again, Easy and Auto Flip's Good included. It wins over
  a Typing Accuracy score on the same card. On an overdue card, Overdue Guard keeps it only when
  the share right reaches its [trust mark](../glossary/README.md#trust-mark) (100% by default)<!-- setting: overdue_guard.trust_measured_from -->, and never turns it into Again.
- **A score sent from the previewer or Card Layout is ignored.** Only the reviewer's card is graded.
- **A report is forgotten** when the next card appears. An answer key pressed on the question side
  grades nothing and keeps the report.
- **A format the cards cannot show** is replaced by the nearest ticked one; `format_wanted` keeps
  what the chance of recall alone suggests.

## When something looks wrong

| You see | What to do |
|---|---|
| The [template](../glossary/README.md#card-template) shows the same thing every time | Turn on **Tell card templates the stage**, and test in the reviewer, not the previewer. |
| Your quiz's score is not used | Send the card's `card_id` with it, from the reviewer. A report is forgotten at the next card. |
| Grading Status does not list Memory Stages for your quiz | It is listed once your template reports a score. |
| Grading Status says it is waiting for a quiz on a card that asks none | Send `0:0` when this showing asks nothing to score. |

"""The IELTS Writing lesson notes the tests of their cards open: demo text, never shipped.

``REPORT`` is a Task 1 question with its figure (Plan 1, Frame 1, Fix 1, Draft 1); ``ESSAY`` a
Task 2 question (Plan 2, Frame 2, Fix 2, Draft 2).
"""

from __future__ import annotations

from tests.plugins.samples.library.speaking_lesson import clips


def _lines(*lines: str) -> str:
    return "<br>".join(lines)


_CHART = (
    '<svg viewBox="0 0 460 226" role="img" aria-label="Line graph: visitors to three museums, '
    '2010 to 2024"><g font-family="Arial, sans-serif" font-size="13.5" fill="#3a352c">'
    '<text x="8" y="14" font-weight="700">Visitors a year (thousands)</text>'
    '<path d="M36 40H370M36 80H370M36 120H370M36 160H370" stroke="#d9d0bd"/>'
    '<path d="M36 200H370" stroke="#6d6557"/>'
    '<text x="8" y="44">200</text><text x="8" y="84">150</text><text x="8" y="124">100</text>'
    '<text x="14" y="164">50</text><text x="20" y="204">0</text><text x="26" y="219">2010</text>'
    '<text x="180" y="219">2017</text><text x="342" y="219">2024</text>'
    '<g fill="none" stroke-width="3" stroke-linejoin="round">'
    '<path d="M38 152L120 136L202 104L284 72L366 48" stroke="#6b3fd1"/>'
    '<path d="M38 72L120 84L202 104L284 120L366 128" stroke="#c4541c"/>'
    '<path d="M38 168L120 166L202 168L284 164L366 166" stroke="#0e7a6d"/></g>'
    '<g font-weight="700"><text x="376" y="52" fill="#6b3fd1">Science</text>'
    '<text x="376" y="132" fill="#a8430f">History</text>'
    '<text x="376" y="170" fill="#0b6156">Toy</text></g></g></svg>'
)

#: A Task 1 lesson: a line graph, its four parts and three key sentences.
REPORT = {
    "ID": "W1-90",
    "Kind": "lesson",
    "Task": "1",
    "Type": "line",
    "Title": "Visitors to three museums",
    "Context": "One line graph, from 2010 to 2024.",
    "Prompt": "The line graph shows how many people visited three museums in one city between "
    "2010 and 2024. || Summarise the information by selecting and reporting the main features, "
    "and make comparisons where relevant.",
    "Figure": _CHART,
    "Ideas": _lines(
        "## Introduction | introduction",
        "job: One sentence: what the graph shows, in your own words.",
        "plan: visitor numbers, three museums, 2010 to 2024",
        "say: The graph [[compares the number of visitors to]] three museums in one city "
        "[[between 2010 and 2024]].",
        "why: One sentence is enough. The marks are in the overview and the details.",
        "vi: Biểu đồ so sánh lượng khách của ba bảo tàng.",
        "## Overview | overview",
        "plan: science up and first, history down, toy flat",
        "say: Overall, the science museum [[overtook the history museum]] to become the most "
        "popular of the three, while [[numbers at the toy museum barely changed]].",
        "why: Two features, no figure: the reader sees the whole graph at once.",
        "## Details 1 | details",
        "job: The two museums that changed places. Figures and years.",
        "plan: 60 against 160 in 2010, crossing in 2017, 190 against 90 in 2024",
        "say: In 2010 the history museum drew 160,000 people, [[well over twice as many as]] "
        "the science museum, which had only 60,000. The two then moved in opposite directions: "
        "visits to the science museum climbed steadily, whereas the history museum lost ground "
        "year after year. The lines [[crossed in 2017]], at about 120,000 visitors each, and by "
        "2024 the positions were reversed: science had reached 190,000, [[while history had "
        "slipped to]] 90,000.",
        "why: It follows the most interesting moment, the crossing, instead of every year.",
        "## Details 2 | details",
        "job: What is left: the museum that did not change.",
        "plan: toy: about 40 all the time, the smallest",
        "say: The toy museum, meanwhile, [[remained at around 40,000]] visitors a year. In 2010 "
        "it was not far behind the science museum, but by the end of the period more than four "
        "times as many people were choosing science, which left the toy museum [[by far the "
        "smallest of the three]].",
        "why: No conclusion is needed in Task 1. The overview has already done that job.",
    ),
    "Sentences": _lines(
        "## Overview | overview",
        "frame: Overall, [one] became the most popular, while [another] lost [what], and "
        "[the third] hardly changed.",
        "say: Overall, the science museum [[became the most popular]], while the history "
        "museum lost many of its visitors, and the toy museum hardly changed.",
        "why: Three museums, three verbs, no figures.",
        "weak: Overall, the science museum is increased and the history museum is decreased.",
        "fix: is increased -&gt; grew | no “is” before a past verb",
        "fix: and -&gt; whereas | it shows the contrast",
        "fix: is decreased -&gt; declined",
        "## The biggest rise | details",
        "job: Say how much it grew. Two figures and two years.",
        "frame: [What] rose [steadily / sharply] from [figure] in [year] to [figure] in "
        "[year].",
        "say: Visitor numbers at the science museum [[rose steadily]] from about 60,000 in "
        "2010 to 190,000 in 2024, [[more than tripling over the period]].",
        "check: A verb of change",
        "check: How it changed",
        "check: Both figures with their years",
        "why: “More than tripling” saves the reader the arithmetic.",
        "weak: The science museum rised a lot from 60,000 at 2010 to 190,000 at 2024.",
        "fix: The science museum -&gt; Visitor numbers at the science museum | a museum does "
        "not rise",
        "fix: rised a lot -&gt; rose sharply",
        "fix: at 2010 … at 2024 -&gt; in 2010 … in 2024",
        "## The fall | details",
        "job: Put the opposite change beside the rise.",
        "frame: By contrast, [what] fell from [figure] to [figure], losing [how much].",
        "say: [[By contrast]], the history museum fell from 160,000 visitors to 90,000, "
        "[[losing over a third of them]].",
        "why: The two figures are read once, and the loss is said in words.",
        "weak: But the history museum it was down to 90,000 visitor.",
        "fix: But -&gt; By contrast, | formal writing",
        "fix: it was down -&gt; fell",
        "fix: visitor -&gt; visitors",
    ),
    "Opening": _lines(
        "## Plan 1",
        "This is a Task 1 question: a line graph of three museums, from 2010 to 2024.",
        "Look at the graph for a moment. Which line rises, which one falls, which one stays "
        "flat?",
        "Plan the four parts of the report, one after the other.",
        "## Frame 1",
        "You know this graph: three museums, from 2010 to 2024.",
        "Now write its key sentences, one at a time.",
        "## Fix 1",
        "Another student wrote three sentences about this graph.",
        "The ideas are right, the English is not. Correct them as a teacher would.",
        "## Draft 1",
        "This is the graph you know: three museums, from 2010 to 2024.",
        "Write the report in four parts: introduction, overview, and two parts with details.",
        "After each part, compare it with the teacher&#39;s.",
    ),
    "Opening audio": clips(*(f"ielts-w{n}.mp3" for n in range(10))),
    "Source": "original; data: illustrative",
    "Tags": "topic::writing::t1::line",
}

#: A Task 2 lesson: its four paragraphs and two key sentences.
ESSAY = {
    "ID": "W2-90",
    "Kind": "lesson",
    "Task": "2",
    "Type": "advantages",
    "Title": "Cities without cars",
    "Context": "An essay on the advantages and disadvantages of one idea.",
    "Prompt": "More and more cities are closing their centres to private cars. || Do the "
    "advantages of this outweigh the disadvantages?",
    "Ideas": _lines(
        "## Introduction | introduction",
        "plan: Cities are shutting cars out; I think the gains are bigger than the losses.",
        "say: [[A growing number of cities no longer allow]] private cars into their centres. "
        "Although this makes life harder for some residents and shopkeepers, I believe the "
        "benefits for health and public space [[clearly outweigh these drawbacks]].",
        "why: Two sentences: the topic reworded, then a view that already names both sides.",
        "vi: Ngày càng nhiều thành phố không cho xe riêng vào trung tâm.",
        "## Body 1 | body",
        "job: The side you do not support: one problem, who it hurts, and why it can be "
        "solved.",
        "plan: Costs: people far from buses, small shops. Can be eased: exceptions, cheap "
        "parking outside.",
        "say: [[Admittedly, a ban has real costs]]. People who live far from a bus route may "
        "find the centre [[almost out of reach]], and small shops worry about losing the "
        "customers who used to drive there. A plumber with a van full of tools cannot simply change to a "
        "bicycle or a crowded bus. These problems are serious, but they [[can be reduced with]] exceptions for "
        "disabled drivers and deliveries, and with cheap parking at the edge of the centre, "
        "from where a short bus ride takes people the rest of the way.",
        "why: It admits the weak point, then shows that it can be handled.",
        "## Body 2 | body",
        "job: The side you support: the strongest gain, explained, with one example.",
        "plan: Gains reach everyone: clean air, quiet, space for markets. Example: a street "
        "closed one summer.",
        "say: The advantages, by contrast, [[reach everyone who uses the centre]]. With fewer "
        "engines running, the air is cleaner and the streets are quieter, [[which matters most "
        "to]] children and older people. The space that parked cars used to fill can become "
        "trees, benches and markets, so people have a reason to stay longer. When my own town "
        "closed two streets one summer, many shopkeepers expected to lose money. Instead, the "
        "two streets were soon the busiest in the centre, and they have stayed closed to cars "
        "ever since.",
        "why: One idea, everyone gains, holds the paragraph together, and the example proves "
        "it.",
        "## Conclusion | conclusion",
        "plan: Problems can be planned for; clean air and lively streets last.",
        "say: In conclusion, closing a city centre to cars creates difficulties that [[careful "
        "planning can ease]], whereas cleaner air and livelier streets are [[gains that "
        "last]]. For me, the choice between the two is not a hard one.",
        "why: It weighs the two sides against each other, then says again which one wins.",
    ),
    "Sentences": _lines(
        "## A clear view | introduction",
        "job: Say which side is stronger, and name both sides.",
        "frame: Although this [harms whom / costs what], I believe the benefits for [what] "
        "outweigh these drawbacks.",
        "say: [[Although this makes life harder for]] some shopkeepers, I believe the benefits "
        "for health and public space [[outweigh these drawbacks]].",
        "why: Both sides are there, and the reader knows yours.",
        "weak: In my opinion, I think it have more advantages than disadvantages.",
        "fix: In my opinion, I think it -&gt; I believe it | one of the two is enough",
        "fix: have -&gt; has",
        "## The other side | body",
        "job: Admit one real cost, and who pays it.",
        "frame: Admittedly, [who] may find [what] [harder / out of reach].",
        "say: [[Admittedly]], people who live far from a bus route may find the centre "
        "[[almost out of reach]].",
        "why: “May” keeps it true: not everybody does.",
        "weak: Everybody can not go to the centre and all shops will be close.",
        "fix: Everybody can not go -&gt; Some people cannot easily go | too strong",
        "fix: all shops will be close -&gt; some shops may close",
    ),
    "Opening": _lines(
        "## Plan 2",
        "This is a Task 2 question. In the test you have forty minutes for it.",
        "Read the question on the sheet. It asks you to weigh two sides and decide.",
        "Plan the four paragraphs, one after the other.",
        "## Frame 2",
        "You have planned this essay. Now write two of its key sentences.",
        "## Fix 2",
        "Another student answered the same question.",
        "Correct two of the sentences as a teacher would.",
        "## Draft 2",
        "This is the question you planned: are cities better without private cars?",
        "Write the four paragraphs, one after the other. Your essay grows on the left.",
    ),
    "Opening audio": clips(*(f"ielts-e{n}.mp3" for n in range(8))),
    "Source": "original",
    "Verified": "yes",
    "Tags": "topic::writing::t2::advantages",
}

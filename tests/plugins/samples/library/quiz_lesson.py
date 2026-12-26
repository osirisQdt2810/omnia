"""The Learning Quiz notes the tests of its card open: demo text, never shipped.

``ROUND`` is the first round of a lesson, with a question of every kind; ``SECOND`` the round
after it: what the first one taught, worked steps and pictures.
"""

from __future__ import annotations


def _lines(*lines: str) -> str:
    return "<br>".join(lines)


ROUND = {
    "ID": "PY-03-1",
    "Track": "Python",
    "Module": "03 Dictionaries",
    "Round": "1/2",
    "Title": "How a dictionary finds a key",
    "Context": "A contact list holds 100,000 names, and your program looks one of them up "
    "again and again.",
    "Opening": "Picture a contact list with a hundred thousand names. || Your program needs one "
    "of them, hundreds of times a second. || Five questions show how a dictionary copes, and "
    "what it asks of your keys.",
    "Opening audio": "".join(
        f'<audio src="quiz-o{n}.mp3" preload="none"></audio>' for n in range(3)
    ),
    "Ideas": _lines(
        "## Looking up | You look up one name among 100,000. What does a dictionary do?",
        "* Works out the name&#39;s place and looks there",
        "because: The place comes from the name itself.",
        "- Reads the names one by one until the right one turns up",
        "because: That is what a list does.",
        "- Sorts the names first, then searches the sorted list",
        "because: Nothing is sorted; no order is needed.",
        "- Copies the names, then searches the copy instead",
        "because: A copy would have to be read as well.",
        "why: The work does not grow with the number of names.",
        "recap: A dictionary goes to the key&#39;s place instead of searching for it.",
        "## Writing twice | What does this print?",
        "```python",
        'ages = {<span class="s2">"Ana"</span>: 31}',
        'ages["Ana"] = 32',
        "if ages:",
        "&nbsp;&nbsp;&nbsp;&nbsp;print(len(ages) / 4)",
        "```",
        "answer: 0.25 of a dictionary",
        "value: 0.25",
        "near: 1%",
        "also: one quarter",
        "why: Writing to a key that is there replaces its value.",
        "recap: A key is there once; writing to it again replaces its value.",
        "## Reading a value | What happens when you read `ages[&quot;Ana&quot;]`?",
        "1. The hash of the key is worked out",
        "2. The hash points to a slot",
        "3. The key in that slot is compared",
        "4. Its value is handed back",
        "why: The comparison is needed because two keys can point to one slot.",
        "recap: Hash, slot, compare, value.",
        "## A missing key | What does `ages[&quot;Ben&quot;]` do when Ben is not there?",
        "- Returns `None` and carries on",
        "because: That is what `ages.get(&quot;Ben&quot;)` does.",
        "- Adds Ben, with `None` for a value",
        "because: Only writing adds a key.",
        "* Raises `KeyError`",
        "because: Square brackets promise a value, so a missing one is an error.",
        "why: Use `get` where a missing key is normal.",
        "recap: Square brackets raise, `get` returns None.",
        "## What can be a key | Why can a list not be a key?",
        "say: A key&#39;s place comes from its hash. A list can change, so its hash would "
        "change too, and the dictionary would look in the wrong place.",
        "check: The place comes from the hash",
        "check: A list can change",
        "check: A changed key would be looked for in the wrong place",
        "why: That is why Python gives lists no hash at all.",
        "recap: A key must never change, so its hash never does.",
    ),
    "Source": "original",
}

SECOND = {
    **ROUND,
    "ID": "PY-03-2",
    "Round": "2/2",
    "Title": "When a dictionary fills up",
    "Ideas": _lines(
        "before: A dictionary goes to the key&#39;s place instead of searching for it.",
        "before: Hash, slot, compare, value.",
        r"## Nearly full | A lookup is \(O(1)\). What goes in the empty step?",
        "step: Before | two thirds of the slots are taken",
        "step: Then | ?",
        "step: Last | every key is put in its new slot",
        "figure: 1",
        "* A larger table is made",
        "- The oldest key is dropped to make room",
        "after: 2",
        "why: More room keeps two keys from meeting in one slot.",
        "recap: Before it is full, a dictionary moves to a larger table.",
        "## Order | A dictionary keeps the order its keys were added in.",
        "answer: True",
        "why: Since Python 3.7 this is a promise of the language.",
    ),
    "Figures": '<img src="slots.png" alt="Eight slots, six taken"><img src="grown.png" '
    'alt="Sixteen slots, six taken">',
}

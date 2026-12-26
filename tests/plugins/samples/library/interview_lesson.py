"""The Interview Speaking note the tests of its cards open: demo text, never shipped.

``CALL`` is a conversation of four questions: the first opened by the interviewer's greeting, each
later one by what she says of the answer before; answers of one, two and three parts, a picture
with a question and one with an answer, and what she may ask next.
"""

from __future__ import annotations


def _lines(*lines: str) -> str:
    return "<br>".join(lines)


def _clips(name: str, count: int) -> str:
    return "".join(
        f'<audio src="call-{name}{n}.mp3" preload="none"></audio>' for n in range(count)
    )


#: How many of its fields hold a question.
QUESTIONS = 4

CALL = {
    "ID": "IV-APP-01",
    "Section": "Mobile apps",
    "Title": "Photos that vanish on the train",
    "Context": "A video interview for a job on a photo app. Users lose photos on the way to work.",
    "With": "Maya | leads the app team | she",
    "Opening": "Hi, thanks for joining. || I&#39;m Maya, and I look after our photo app. || Every "
    "morning some photos that people share on the train never arrive.",
    "Question 1": _lines(
        "Where you start | Some photos never arrive. Where would you start?",
        "aim: whether you look before you change anything",
        "## The headline | What would you check before you change the app?",
        "say: I&#39;d first find out [[where the photo is lost]]: on the phone, on the way, or on "
        "our server.",
        "fact: Finds out where the photo is lost",
        "why: One question first, before any idea of a repair.",
        "## How you find out | What do you look at?",
        "say: Every photo gets [[a number of its own]], and each step writes that number down. The "
        "first step without it is the one that loses photos.",
        "fact: Each photo has a number of its own",
        "fact: Each step writes it down",
        "why: It gives a way to be sure, not a guess.",
        "follow: What if only some phones lose photos? || Who else would you ask?",
    ),
    "Question 2": _lines(
        "Sending again | How would you get the photo through?",
        "link: Good. Say the numbers show that the phone gives up in the tunnel.",
        "aim: whether you plan for a line that breaks",
        "figure: 1",
        "## The headline | What does the phone do with the photo?",
        "say: The phone [[keeps the photo until we confirm it]], and tries again when the signal "
        "is back.",
        "fact: The phone keeps the photo until it is confirmed",
        "fact: It tries again when the signal is back",
        "## The details | How does it try again?",
        "say: It [[sends small pieces]], so a tunnel costs one piece and not the whole photo.",
        "fact: Sends the photo in small pieces",
        "## What it costs | What is the price of that?",
        "say: It takes [[more battery and some storage]], so I&#39;d stop after a day and tell the "
        "user.",
        "fact: It costs battery or storage",
        "fact: It stops at some point",
        "after: 2",
    ),
    "Question 3": _lines(
        "Arriving twice | What happens when the same photo arrives twice?",
        "link: Fine, the phone tries again. Now our answer gets lost, not the photo.",
        "## The headline | What does the server do?",
        "say: Nothing bad: the server [[knows the photo by its number]] and only says yes again.",
        "fact: The server knows the photo by its number",
        "fact: It answers yes again without storing it twice",
    ),
    "Question 4": _lines(
        "Knowing it works | How do you know that it is better now?",
        "link: All right. We ship it on Monday.",
        "## The headline | What do you measure?",
        "say: I&#39;d compare [[the share of photos that arrive]] before and after, on the same "
        "train hours.",
        "fact: Compares the share that arrives before and after",
    ),
    "Figures": '<img src="tunnel.png" alt="The signal drops for two minutes in the tunnel">'
    '<img src="pieces.png" alt="Eight pieces, the fourth sent again">',
    "Opening audio": _clips("o", 3),
    "Question audio": _clips("q", 7),
    "Model audio": _clips("m", 7),
    "Source": "An invented example",
    "Verified": "yes",
}

#: The same with its question ``n`` emptied in the middle, its audio made again.
WITHOUT = {
    n: {
        f"Question {n}": "",
        "Question audio": _clips("q", 5),
        "Model audio": _clips("m", 7 - parts),
    }
    for n, parts in ((2, 3), (3, 1))
}

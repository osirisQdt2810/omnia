"""The words that say a question is about Omnia, about Anki or about a language (the scope
guard's lexicon).

Two lists of TERMS, in the tokenizer's form (folded words, and ``a+b`` pairs):

* **Omnia's**: "omnia" and its own surfaces, every registered feature's name and id, every
  sample's title. A feature named with two words counts only as the pair ("memory+stage"), so
  "memory" alone in a question about something else is not a hit.
* **Anki's**: Anki's own names and nouns (deck, FSRS, cloze, note type…), and the distinctive
  terms of the Anki manual's links (:meth:`~..knowledge.AnkiManualLinks.vocabulary`).

Generic words that happen to be a button's name ("hard", "good") or a feature's ("check") are
not here: they are as likely in a question about anything else. Coverage and the BM25 score
decide for those.

And **what a question about a language looks like** (:meth:`ScopeLexicon.language`, ADR-146), read
as phrases on the guard's normalised text (lowercase, folded), EN and VI, in three strengths:

* **clear**: nothing else is asked that way ("a synonym of", "which tense", "in a sentence",
  "translate … into Japanese", "đồng nghĩa", "đặt câu với");
* **loose**: also how a setting or a button is asked about ("what does X mean", "the difference
  between A and B", "X nghĩa là gì"), and a word asked by itself ("viable là gì", "what is
  viable", "define viable"; :data:`_WORD_ALONE`). The guard counts one only when nothing in the
  question points at Omnia or Anki, their guides included;
* **maybe**: a Vietnamese question with a foreign word in it ("viable đọc sao"), two words side by
  side ("viable vs feasible"), how to practise a skill. Never refused on this computer: the
  model reads it beside the guides, and says itself when it is about something else.

:attr:`LanguageCues.on_screen` says the question uses a word of the two programs' own screens
("field", "button", "Again and Hard", "cài đặt"): not one of their names, but enough that their
guides must be looked at before the model answers from what it knows.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import ClassVar

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer

#: Omnia's own names beyond the registry: the add-on, its windows and its companions.
_OMNIA_PHRASES = (
    "omnia",
    "omnia-infer",
    # Its name before 0.4: a learner may still ask about it by that name.
    "omnia-llm",
    "sync",
    "đồng bộ",
    "ai settings",
    "native runtime",
    # Its name on screen since the clippers got their own page beside it.
    "local model",
    "model trên máy",
    "per feature",
    "clipper",
    "web clipper",
    "desktop clipper",
    "kokoro",
    "piper",
    "trợ lý omnia",
    "cài đặt ai",
)

#: Registered names that are everyday words too: "Translate this script to Java" does not name
#: the feature. Coverage and the BM25 score decide for a question that does.
_EVERYDAY_NAMES = frozenset({"translate"})

#: Anki's own names and nouns, EN and VI.
_ANKI_PHRASES = (
    "anki",
    "ankiweb",
    "ankidroid",
    "ankimobile",
    "ankiconnect",
    "flashcard",
    "flashcards",
    "deck",
    "subdeck",
    "fsrs",
    "cloze",
    "apkg",
    "reviewer",
    "note type",
    "card type",
    "card template",
    "answer button",
    "due card",
    "new card",
    "review card",
    "learning card",
    "spaced repetition",
    "bộ thẻ",
    "thẻ ghi nhớ",
    "lượt ôn",
    "ôn tập",
    "thẻ mới",
    "thẻ đến hạn",
)

#: Languages a question may name, folded: English names, and the word after "tiếng".
_NAMES_EN = (
    r"(?:english|vietnamese|japanese|chinese|mandarin|cantonese|korean|french|german|spanish"
    r"|italian|portuguese|russian|thai|indonesian|arabic|hindi|dutch|swedish|polish|turkish"
    r"|greek|latin)"
)
_NAMES_VI = (
    r"tieng (?:anh|viet|nhat|trung|hoa|han|phap|duc|tay ban nha|bo dao nha|y|nga|thai"
    r"|indonesia|a rap|ha lan)"
)
#: What a question about words is about.
_UNIT = r"(?:word|phrase|expression|idiom|sentence|verb|noun|adjective|adverb)"
_UNIT_VI = r"(?:tu|cum tu|cau|thanh ngu)"

#: Nothing but a question about a language is asked that way.
_CLEAR = re.compile(
    "|".join(
        (
            # --- English
            r"\b(?:synonyms?|antonyms?|collocations?|collocates?|homophones?|homonyms?|idioms?"
            r"|idiomatic(?:ally)?|phrasal verbs?|prepositions?|conjugat\w+|gerunds?"
            r"|infinitives?|participles?|part of speech|parts of speech|connotations?"
            r"|clauses?|pronouns?|passive voice|reported speech|word (?:family|families|forms?"
            r"|stress|order|choice)|intonation|(?:present|past|future) (?:simple|perfect"
            r"|continuous|progressive)"
            r"|etymology|nouns?|verbs?|adjectives?|adverbs?|slang|syllables?|tenses"
            r"|(?:un)?grammatical(?:ly)?|grammar)\b",
            r"\b(?:which|what|verb|past|present|future|perfect|continuous|simple|correct"
            r"|right|the) tense\b",
            r"\b(?:in|into|using) (?:a|one|some|\d+) (?:\w+ ){0,2}sentences?\b",
            r"\bsentences? (?:with|using|for)\b|\bexample sentences?\b",
            r"\banother (?:word|way to say)\b|\bother words? (?:for|to say)\b",
            r"\bnative(?: \w+)? speakers?\b|\bsounds? (?:more )?(?:un)?natural\b",
            rf"\b(?:the|this|that|these) {_UNIT}s?\b(?: \w+){{0,6}} means?\b",
            rf"\b(?:meaning|definition|plural|opposite) of (?:the |this |that )?{_UNIT}\b",
            rf"\b(?:define|use|using|explain) (?:the|this|that) {_UNIT}\b",
            rf"\b(?:correct|check|fix|proofread|rewrite|improve) (?:my|this|the) "
            rf"(?:{_UNIT}|{_NAMES_EN}|grammar|writing|paragraph)\b",
            rf"\b(?:say|write|call|called|word for)\b(?: \w+){{0,8}} in {_NAMES_EN}\b",
            rf"\btranslate\b(?: \w+){{0,40}} (?:in|into|to) {_NAMES_EN}\b",
            rf"\btranslate (?:the|this|that|my|these) (?:\w+ )?(?:{_UNIT}s?|paragraph)\b",
            rf"\b{_NAMES_EN} (?:{_UNIT}s?|grammar)\b",
            r"\bhow (?:do|would) (?:you|i) spell\b",
            # --- Vietnamese, accents folded
            r"\b(?:dong nghia|trai nghia|ngu phap|tu loai|gioi tu|dong tu|danh tu|tinh tu"
            r"|trang tu|dai tu|lien tu|mao tu|menh de|cau (?:bi dong|chu dong|dieu kien"
            r"|tuong thuat|gian tiep|ghep|don)|dao ngu|trong am|ngu dieu|phien am"
            r"|goc tu|ho tu|thanh ngu|nguoi ban xu|nguoi ban ngu)\b",
            r"\bthi (?:hien tai|qua khu|tuong lai)\b",
            r"\bdat (?:mot |hai |ba |vai |\d+ )?cau\b(?! hoi)",
            rf"\b{_UNIT_VI} (?:\w+ ){{1,6}}(?:co )?nghia (?:la )?(?:gi|the nao)\b",
            rf"\bnghia cua {_UNIT_VI}\b",
            rf"(?<!giao )\bdich (?:giup |ho |gium |cho )?(?:toi |minh )?"
            rf"(?:{_UNIT_VI}|doan van|doan nay)\b(?! (?:\w+ ){{0,3}}code\b)",
            rf"(?<!giao )\bdich\b(?: \w+){{0,40}} (?:sang|ra|qua|bang) {_NAMES_VI}\b",
            rf"\b(?:noi|viet|goi)\b(?: \w+){{0,8}} (?:bang|trong) {_NAMES_VI}\b",
            rf"\b{_NAMES_VI} (?:\w+ ){{0,3}}(?:noi|goi|viet) (?:la gi|the nao|sao)\b",
            r"\btu (?:\w+ ){0,6}(?:doc|phat am) (?:la gi|the nao|nhu the nao|ra sao|sao)\b",
        )
    )
)
#: How a word is asked about, and a setting too.
_LOOSE = re.compile(
    r"\bwhat (?:do|does|did|is|s)\b(?: \w+){1,8} (?:mean|meant)\b"
    r"|\bpronounced?\b|\bhow (?:do|would|should|can) (?:you|i|we) say\b"
    r"|\bdifferences? between\b"
    r"|\bnghia la gi\b|\bkhac nhau\b|\bkhac gi\b|\bphan biet\b"
    r"|\bphat am\b(?: \w+){0,4} (?:the nao|nhu the nao|ra sao|sao|dung)\b"
)
#: A foreign word or a short phrase: up to four words with no Vietnamese letter in them, so "Thủ
#: đô của Pháp là gì" asks for a fact and "get along with là gì" for a meaning.
_FOREIGN = r"[a-z][a-z'’-]*(?: [a-z][a-z'’-]*){0,3}"
#: The whole question is one word, asked by itself, on the text as typed, lowercase. After "what
#: is" it is a single word: "what is quantum computing" asks about a topic.
_WORD_ALONE = re.compile(
    rf"(?:(?:từ|cụm từ|chữ) )?{_FOREIGN} (?:có |co )?(?:nghĩa |nghia )?(?:là |la )?(?:gì|gi|j)"
    r"(?: (?:vậy|thế|nhỉ|ạ|vay|the|nhi))?"
    rf"|(?:nghĩa|nghĩa của|nghĩa từ|giải thích|giải nghĩa|dịch) (?:từ )?{_FOREIGN}"
    r"|what(?: is|['’]s|s) (?:an? |the )?[a-z][a-z'’-]*"
    rf"|(?:define|definition of|meaning of|explain the word) {_FOREIGN}"
    r"|[a-z][a-z'’-]* (?:meaning|definition)"
)
#: The same, about something the learner put in quotes: words, not a topic ("the meaning of life").
_ABOUT_QUOTED = re.compile(
    r"\b(?:meaning|means?|define|definition|correct|wrong|right|natural|nghia|dung|sai"
    r"|tu nhien)\b"
)
#: Two of them compared.
_COMPARED = re.compile(r"\b(?:differences?|different|khac|phan biet)\b")
_QUOTED = re.compile(
    r"[\"“”«»*][^\"“”«»*\n]{1,80}[\"“”«»*]|(?<!\w)['‘][^'’\n]{1,60}['’](?!\w)"
)
#: Two words side by side, and nothing else: "viable vs feasible", "viable hay feasible".
_SIDE_BY_SIDE = re.compile(r"(?:is it )?[a-z'-]+ (?:vs|versus|or|hay|hoac|va) [a-z'-]+")
#: How to practise a skill of a language, and how a word or a sentence sounds.
_SKILL = re.compile(
    r"\b(?:improve|practi[sc]e|learn|study|memori[sz]e|remember|better at)\b(?: \w+){0,4} "
    r"(?:listening|speaking|reading|writing|pronunciation|vocabulary|words|english)\b"
    r"|\b(?:luyen|hoc|tap|cai thien|nho|on)\b(?: \w+){0,3} (?:nghe|noi|doc|viet|tu vung|tu moi"
    r"|phat am|tieng \w+)\b"
    r"|\bhow (?:to|do i|do you|can i|should i) use [a-z'-]+(?: (?:and|or) [a-z'-]+)?\W*$"
    r"|\b(?:formal|informal|polite|rude|casual|old fashioned)\b"
    r"|\bcau nay\b(?: \w+){0,3} (?:dung|sai|tu nhien|nghia)\b"
)
#: One Vietnamese syllable, accents folded.
_SYLLABLE = re.compile(
    r"(?:ngh?|nh|ch|tr|th|ph|kh|gh?|gi|qu|[bcdhklmnprstvx])?[aeiouy]{1,3}(?:ng|nh|ch|[cmnpt])?"
)
#: Foreign words a Vietnamese question uses for the thing itself, not as a word to learn.
_NAMES_A_THING = frozenset(
    [
        "code",
        "coding",
        "python",
        "java",
        "javascript",
        "typescript",
        "html",
        "css",
        "sql",
        "react",
        "android",
        "iphone",
        "ipad",
        "laptop",
        "macbook",
        "website",
        "web",
        "app",
        "email",
        "server",
        "bitcoin",
        "crypto",
        "facebook",
        "google",
        "youtube",
        "tiktok",
        "excel",
        "game",
        "video",
        "script",
        "file",
    ]
)
#: Anki's answer buttons: asked alone, the button is as likely as the word.
_ANSWER_BUTTONS = frozenset({"again", "hard", "good", "easy"})
#: A letter only Vietnamese writes (after NFC).
_VIETNAMESE = re.compile(
    "[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]"
)
#: The marks around a quoted word.
_QUOTES = re.compile(r"[\"“”«»*]")
#: Words of Omnia's and Anki's screens and of scheduling. English ones only where folded
#: Vietnamese would not write the same ("the", thẻ, is an English article).
_ON_SCREEN = re.compile(
    r"\b(?:settings?|features?|buttons?|shortcuts?|panels?|tabs?|menus?|screens?|timers?"
    r"|badges?|icons?|templates?|decks?|plugins?|add ons?|addons?|profiles?|backups?"
    r"|api keys?|endpoints?|providers?|tokens?|microphones?"
    r"|intervals?|ease|lapses?|leech(?:es)?|retention|stability|retrievability|schedul\w+"
    r"|relearning|overdue|grad(?:e|es|ing)|tinh nang|cai dat|phim tat|man hinh|bieu tuong"
    r"|cham diem|nut)\b"
    r"|\b(?:again|hard|good|easy)\b(?: \w+){0,4} (?:again|hard|good|easy)\b"
)
#: Those that name the learner's own material: with a card on the screen, they mean that card.
_OF_A_CARD = re.compile(r"\b(?:cards?|notes?|fields?|reviews?|learning|due)\b")

#: Asked with a card on the screen: how to study or practise what is on it, and why the learner's
#: answer to it was wrong (folded). A teacher's questions, whatever guide has a like title. The
#: words between are few and unbroken on purpose: with any gap, a question on the schedule that
#: also says "learn" is taken for one of these.
_STUDIES_IT = re.compile(
    r"\b(?:study|learn|practi[sc]e|train|drill|improve)(?: \w+){0,6} (?:this|these|it|part|kind|"
    r"saying|speaking|hearing|listening|reading|writing|pronouncing)\b"
    r"|\b(?:tap|luyen)(?: \w+){0,6} nay\b"
    r"|\b(?:tap|luyen|hoc)(?: \w+){0,6} (?:the nao|nhu nao|nhu the nao|ra sao|sao|cach nao)\b"
    r"|\b(?:why|how come)(?: \w+){0,8} (?:wrong|miss(?:ed)?|incorrect)\b"
    r"|\b(?:vi sao|tai sao|sao)(?: \w+){0,8} sai\b"
)
#: With a card on the screen: what is asked of the learner's own history with it, its schedule,
#: or what the two programs do by themselves. No field of the note says it, and no model knows.
_OF_ITS_HISTORY = re.compile(
    "|".join(
        (
            # --- English
            r"\bdue\b(?! to)|\b(?:next|last|first|previous) (?:review|time)\b|\breview(?:s|ed)\b",
            r"\bhow (?:many times|often|many days|long ago) (?:have|did|do|had|has|was|were) "
            r"(?:i|this card|the card|it)\b",
            r"\b(?:have|did|had) i (?:\w+ ){0,3}(?:learn(?:ed|t)?|stud(?:y|ied)|see|seen|review"
            r"|fail(?:ed)?|answer(?:ed)?|forg[eo]t(?:ten)?|miss(?:ed)?|remember(?:ed)?"
            r"|press(?:ed)?|pass(?:ed)?|get|got|gotten|know|known|met)\b",
            r"\bwhen (?:did|will|should) (?:i|this card|the card)\b",
            r"\bwill (?:i|this card|the card|it) (?:\w+ ){0,3}(?:again|back|come|appear)\b",
            r"\b(?:what|which) stage\b|\bstage (?:is|of) (?:this|the) (?:card|word|note)\b",
            r"\b(?:streaks?|suspended|buried|mature|history|statistics|stats)\b",
            r"\b(?:how|am) (?:well |am )?i (?:\w+ )?doing\b|\bmy (?:\w+ )?(?:level|progress"
            r"|answers?|scores?|recall)\b",
            r"\bflip(?:s|ped|ping)?\b|\bautomatic(?:ally)?\b|\bby itself\b",
            r"\b(?:language|ai|speech) models?\b|\baudio\b|\bsamples?\b",
            # --- Vietnamese, accents folded
            r"\b(?:bao nhieu|may) (?:lan|ngay)\b|\bden han\b",
            r"\blan (?:on|hoc|toi|tiep|sau|cuoi|dau|gan nhat|truoc)\b",
            r"\b(?:toi|minh|em) (?:da |tung |co |hay |se |phai )+(?:\w+ ){0,2}(?:hoc|on|sai"
            r"|quen|gap|tra loi|nho|thuoc|bam)\b",
            r"\b(?:khi nao|bao gio|chung nao) (?:\w+ ){0,5}(?:on lai|gap lai|hien lai|on tiep)\b",
            r"\b(?:giai doan|tien do|lich on|lich su|thong ke|trinh do)\b",
            r"\btu (?:dong )?(?:lat|chuyen|qua the|phat)\b|\btu dong\b|\bam thanh\b",
        )
    )
)


@dataclass(frozen=True)
class LanguageCues:
    """What of a question asks about a language (see the module docstring).

    Attributes:
        clear: How many of its phrases ask nothing else.
        loose: It is asked the way a word is, and a setting too.
        maybe: It may be about a language: the model is to say, beside the guides.
        on_screen: It uses a word of Omnia's or Anki's own screens or, with a card on the
            screen, asks about the learner's history with it.
    """

    clear: int = 0
    loose: bool = False
    maybe: bool = False
    on_screen: bool = False


class ScopeLexicon:
    """Counts a question's Omnia and Anki terms, and reads whether it asks about a language.

    Args:
        tokenizer: Cuts the phrases the way it cuts a question.
        names: Omnia's registered names: feature names and ids, sample titles.
        anki_terms: More of Anki's terms, already in the tokenizer's form (the manual links').
    """

    #: The most words of a question about one word: a longer one says itself what it is about.
    SHORT: ClassVar[int] = 12

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        names: Iterable[str] = (),
        anki_terms: Iterable[str] = (),
    ) -> None:
        own = [name for name in names if name.casefold() not in _EVERYDAY_NAMES]
        self._omnia = self._terms(tokenizer, [*_OMNIA_PHRASES, *own])
        self._anki = self._terms(tokenizer, _ANKI_PHRASES) | frozenset(anki_terms)

    @property
    def omnia_terms(self) -> frozenset[str]:
        """Every term that names Omnia or a part of it."""
        return self._omnia

    def hits(self, terms: Sequence[str]) -> tuple[int, int]:
        """``(omnia_hits, anki_hits)``: how many distinct terms of each list ``terms`` has."""
        present = set(terms)
        return len(present & self._omnia), len(present & self._anki)

    @staticmethod
    def language(text: str, normalised: str, *, card: bool = False) -> LanguageCues:
        """What of a question asks about a language.

        Args:
            text: The question as typed (its quotes are read).
            normalised: It as the guard reads it: lowercase, folded, one space.
            card: A card is on the screen: "this card" and "the Meaning field" are the
                card's, not Omnia's or Anki's, and so is how to study it; when it is due and
                how often it was failed are Anki's to say.
        """
        studies = card and bool(_STUDIES_IT.search(normalised))
        on_screen = bool(_ON_SCREEN.search(normalised)) or (
            not studies
            and bool((_OF_ITS_HISTORY if card else _OF_A_CARD).search(normalised))
        )
        quoted = len(_QUOTED.findall(text))
        clear = len({match.group(0) for match in _CLEAR.finditer(normalised)})
        if quoted > 1 and not on_screen and _COMPARED.search(normalised):
            clear += 1
        if studies and not on_screen:
            clear += 1
        return LanguageCues(
            clear=clear,
            loose=bool(_LOOSE.search(normalised))
            or ScopeLexicon._word_alone(text)
            or bool(quoted and _ABOUT_QUOTED.search(normalised)),
            maybe=bool(
                _SKILL.search(normalised)
                or _SIDE_BY_SIDE.fullmatch(normalised.strip(" ?!."))
                or ScopeLexicon._names_a_word(text)
            ),
            on_screen=on_screen,
        )

    @staticmethod
    def _names_a_word(text: str) -> bool:
        """Whether ``text`` is Vietnamese with a foreign word in it ("viable đọc sao"), or one
        foreign word and nothing else."""
        words = unicodedata.normalize("NFC", text.lower()).split()
        words = [word.strip("\"“”«»*'‘’?!.,:;()…") for word in words]
        if len(words) > ScopeLexicon.SHORT:
            return False
        foreign = [
            word
            for word in words
            if len(word) > 2 and word.isascii() and word.isalpha()
            if not _SYLLABLE.fullmatch(word)
        ]
        vietnamese = any(_VIETNAMESE.search(word) for word in words)
        if not foreign or _NAMES_A_THING & set(words):
            return False
        return vietnamese or len(words) == 1

    @staticmethod
    def _word_alone(text: str) -> bool:
        """Whether ``text`` is nothing but a word asked about ("viable là gì")."""
        asked = " ".join(_QUOTES.sub(" ", text.lower()).split()).strip(" ?!.…:")
        return not _ANSWER_BUTTONS & set(asked.split()) and bool(
            _WORD_ALONE.fullmatch(unicodedata.normalize("NFC", asked))
        )

    @staticmethod
    def _terms(tokenizer: Tokenizer, phrases: Iterable[str]) -> frozenset[str]:
        found: set[str] = set()
        for phrase in phrases:
            # As written and folded, so a question typed either way meets it.
            for words in (tokenizer.words(phrase), tokenizer.folded_words(phrase)):
                if len(words) == 1:
                    found.add(words[0])
                elif words:
                    found.update(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))
        return frozenset(found)

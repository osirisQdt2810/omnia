"""A number said aloud, read back as a number: English and Vietnamese (pure).

A speech recogniser writes a number either way: ``"0.25"`` and ``"1/4"`` as digits, or ``"zero
point two five"``, ``"one quarter"``, ``"không phẩy hai lăm"``, ``"một phần tư"`` as words.
:class:`SpokenNumber` reads all of these, and nothing else: an utterance with a word that is not
part of a number is not a number (``"about five"`` is not 5), because a typed answer filled with
the wrong value is worse than one left as said.

What it reads:

* digits, with a sign, a decimal point, thousands separators and ``a/b`` fractions. A comma is a
  decimal mark in Vietnamese (``0,25``) and a thousands separator in English (``1,000``);
* English words: ``zero`` … ``nineteen``, the tens, ``hundred``, ``thousand``, ``million``,
  ``and`` inside them (``one hundred and five``), ``point`` then digits one by one, ``minus`` /
  ``negative``, fractions (``a half``, ``three quarters``, ``two thirds``, ``one fifth`` …) and
  ``x over y``;
* Vietnamese words: ``không`` … ``chín`` with their spoken forms (``mốt``, ``tư``, ``lăm``,
  ``nhăm``), ``mười`` / ``mươi``, ``trăm``, ``nghìn`` / ``ngàn``, ``triệu``, ``lẻ`` / ``linh``,
  ``phẩy`` / ``chấm`` then digits, ``âm`` / ``trừ``, ``nửa`` and ``x phần y``. Words without
  their accents are read too (``mot``, ``hai``, ``ba``), as some recognisers write them.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Optional

#: The digit words, by the value they stand for.
_DIGITS = {
    # English
    "zero": 0,
    "oh": 0,
    "nought": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    # Vietnamese, with the forms a digit takes inside a number, and without accents
    "không": 0,
    "khong": 0,
    "linh": 0,
    "một": 1,
    "mốt": 1,
    "mot": 1,
    "hai": 2,
    "ba": 3,
    "bốn": 4,
    "tư": 4,
    "bon": 4,
    "tu": 4,
    "năm": 5,
    "lăm": 5,
    "nhăm": 5,
    "nam": 5,
    "lam": 5,
    "sáu": 6,
    "sau": 6,
    "bảy": 7,
    "bẩy": 7,
    "bay": 7,
    "tám": 8,
    "tam": 8,
    "chín": 9,
    "chin": 9,
}
_TEENS = {
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
#: Vietnamese "ten": ``mười`` alone or first, ``mươi`` after a digit (``hai mươi`` = 20).
_VI_TEN = {"mười", "mươi", "muoi", "chục"}
_HUNDRED = {"hundred", "trăm", "tram"}
_SCALES = {
    "thousand": 1_000,
    "nghìn": 1_000,
    "ngàn": 1_000,
    "nghin": 1_000,
    "ngan": 1_000,
    "million": 1_000_000,
    "triệu": 1_000_000,
    "trieu": 1_000_000,
}
#: Words that join the parts of a number and mean nothing on their own.
_FILLER = {"and", "lẻ", "le"}
_POINT = {"point", "dot", "phẩy", "phay", "chấm", "cham"}
_MINUS = {"minus", "negative", "âm", "trừ", "am", "tru"}
_OVER = {"over", "phần", "phan"}
#: English fraction words, by denominator (``a quarter``, ``three quarters``).
_FRACTIONS = {
    "half": 2,
    "halves": 2,
    "third": 3,
    "thirds": 3,
    "quarter": 4,
    "quarters": 4,
    "fourth": 4,
    "fourths": 4,
    "fifth": 5,
    "fifths": 5,
    "sixth": 6,
    "sixths": 6,
    "eighth": 8,
    "eighths": 8,
    "tenth": 10,
    "tenths": 10,
}
#: A half on its own (``nửa``, ``một nửa``), and a half more (``hai rưỡi`` = 2.5).
_HALF = {"nửa", "nua"}
_AND_A_HALF = {"rưỡi", "ruoi"}
#: "One" as an article before a fraction: "a quarter", "một nửa".
_ONE_WORD = {("a",), ("an",), ("một",), ("mot",)}

_WORD = re.compile(r"[^\W_]+|[-+]?\d[\d.,]*(?:/\d[\d.,]*)?", re.UNICODE)
_DIGIT_NUMBER = re.compile(r"[-+]?(?:\d+(?:[.,]\d+)*|[.,]\d+)")
#: A whole part written with a thousands separator: groups of three after the first.
_GROUPED = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_SPACED_SLASH = re.compile(r"\s*/\s*")
_SPACED_SIGN = re.compile(r"^([-+])\s+")
_SPACED_THOUSANDS = re.compile(r"[-+]?\d{1,3}(?: \d{3})+(?:[.,]\d+)?")


class SpokenNumber:
    """Reads a number from what was said, or says it is not one.

    Args:
        language: The answer's language (``"vi"`` reads a comma as a decimal mark); any other,
            or ``""``, as English. Words of both languages are read either way.
    """

    def __init__(self, language: str = "") -> None:
        self._vietnamese = language.strip().casefold().startswith("vi")

    def parse(self, text: str) -> Optional[float]:
        """The number ``text`` says, or None when it says something else too."""
        cleaned = unicodedata.normalize("NFC", text).casefold().strip()
        cleaned = cleaned.strip(" \t\n.!?;:\"'“”")
        if not cleaned:
            return None
        digits = self._digits(_compact(cleaned))
        if digits is not None:
            return digits
        words = _WORD.findall(cleaned)
        return self._words(words) if words else None

    # --- digits -----------------------------------------------------------------------------
    def _digits(self, text: str) -> Optional[float]:
        if "/" in text:
            top, _, bottom = text.partition("/")
            numerator, denominator = self._plain(top), self._plain(bottom)
            if numerator is None or not denominator:
                return None
            return numerator / denominator
        return self._plain(text)

    def _plain(self, text: str) -> Optional[float]:
        if not _DIGIT_NUMBER.fullmatch(text):
            return None
        decimal, grouping = (",", ".") if self._vietnamese else (".", ",")
        whole, _, fraction = text.partition(decimal)
        if decimal in fraction or grouping in fraction:
            return None
        if grouping in whole and not _GROUPED.fullmatch(whole.lstrip("+-")):
            # Not thousands ("1,5", or "0.25" in Vietnamese): the other mark is the decimal
            # one, as recognisers write either.
            if fraction or whole.count(grouping) > 1:
                return None
            whole, _, fraction = whole.partition(grouping)
        number = whole.replace(grouping, "") + ("." + fraction if fraction else "")
        try:
            return float(number)
        except ValueError:
            return None

    # --- words ------------------------------------------------------------------------------
    def _words(self, words: list[str]) -> Optional[float]:
        sign = 1.0
        if words[0] in _MINUS:
            sign, words = -1.0, words[1:]
        if not words:
            return None
        value = self._fraction(words)
        if value is None:
            value = self._decimal(words)
        return None if value is None else sign * value

    def _fraction(self, words: list[str]) -> Optional[float]:
        """``three quarters``, ``two and a half``, ``x over y``, ``một phần tư``, ``hai rưỡi``."""
        last, before = words[-1], words[:-1]
        if last in _HALF and (not before or tuple(before) in _ONE_WORD):
            return 0.5  # "nửa", "một nửa": a half
        if last in _AND_A_HALF and before:
            units = self._decimal(before)
            return None if units is None else units + 0.5
        if last in _FRACTIONS:
            whole: Optional[float] = 0.0
            if "and" in before:  # "two and three quarters"
                at = before.index("and")
                whole, before = self._decimal(before[:at]), before[at + 1 :]
            count = (
                1.0
                if not before or tuple(before) in _ONE_WORD
                else self._decimal(before)
            )
            if whole is None or count is None:
                return None
            return whole + count / _FRACTIONS[last]
        for at, word in enumerate(words):
            if word in _OVER and 0 < at < len(words) - 1:
                numerator = self._decimal(words[:at])
                denominator = self._decimal(words[at + 1 :])
                if numerator is None or not denominator:
                    return None
                return numerator / denominator
        return None

    def _decimal(self, words: list[str]) -> Optional[float]:
        """A whole number, then ``point`` and its digits one by one."""
        point = next((at for at, word in enumerate(words) if word in _POINT), None)
        if point is None:
            whole = self._whole(words)
            return None if whole is None else float(whole)
        whole = self._whole(words[:point]) if point else 0
        after = words[point + 1 :]
        if whole is None or not after:
            return None
        decimals = self._decimal_digits(after)
        return None if decimals is None else float(f"{whole}.{decimals}")

    def _decimal_digits(self, words: list[str]) -> Optional[str]:
        """``two five`` -> ``"25"``; ``hai lăm`` and ``hai mươi lăm`` -> ``"25"`` (Vietnamese
        reads the decimals as a number too)."""
        if all(word in _DIGITS for word in words):
            return "".join(str(_DIGITS[word]) for word in words)
        value = self._whole(words)
        return None if value is None else str(value)

    def _whole(self, words: list[str]) -> Optional[int]:
        """A whole number in words of either language (or digits among them)."""
        total, group = 0, 0
        last = ""  # what the previous word was: "digit", "ten", "hundred", "scale"
        seen = False
        for at, word in enumerate(words):
            if word in _FILLER:
                continue
            if word.isdigit():
                if last == "digit":
                    return None  # "1 5" is two numbers
                group, last = group + int(word), "digit"
            elif word in _DIGITS:
                digit = _DIGITS[word]
                if last == "digit" and not self._joins(words, at):
                    return None  # "two three" is not a number (a list, or a decimal's digits)
                group, last = group + digit, "digit"
            elif word in _TEENS:
                group, last = group + _TEENS[word], "ten"
            elif word in _TENS:
                group, last = group + _TENS[word], "ten"
            elif word in _VI_TEN:
                # "mười" = 10 (first); "hai mươi" = 2 x 10.
                if last == "digit" and group % 10:
                    group = group - group % 10 + (group % 10) * 10
                else:
                    group += 10
                last = "ten"
            elif word in _HUNDRED:
                group, last = (group or 1) * 100, "hundred"
            elif word in _SCALES:
                total, group, last = total + (group or 1) * _SCALES[word], 0, "scale"
            else:
                return None
            seen = True
        return total + group if seen else None

    @staticmethod
    def _joins(words: list[str], at: int) -> bool:
        """A digit after a digit belongs to one number only after a Vietnamese tens word.

        ``hai mươi lăm``: ``lăm`` follows ``mươi``, already handled; ``một trăm lẻ năm``:
        ``năm`` follows ``lẻ``. Anything else is two numbers.
        """
        before = words[at - 1] if at else ""
        return before in _FILLER


def _compact(text: str) -> str:
    """``"1 / 4"`` -> ``"1/4"``, ``"- 3"`` -> ``"-3"``, ``"10 000"`` -> ``"10000"``.

    Spaces between digits are dropped only where they group thousands: ``"3 1 2"`` stays
    three numbers.
    """
    text = _SPACED_SLASH.sub("/", text)
    text = _SPACED_SIGN.sub(r"\1", text)
    if _SPACED_THOUSANDS.fullmatch(text):
        text = text.replace(" ", "")
    return text

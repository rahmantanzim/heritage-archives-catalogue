"""Recover English text that was wrongly converted into Bengali letters.

Some catalogue cells were English (e.g. "Rajshahi University"), but at some
point every cell went through a Bijoy-to-Unicode converter, English included.
Each English letter became a Bengali letter, giving "জধলংযধযর টহরাবৎংরঃু".

The mistake can be run backwards: we know which Bengali letter each English
letter turns into, so we map them back. We accept the result only when both
are true:

1. It reads as English. "রাজশাহী" maps to "ivRkvnx", which doesn't.
2. The Bengali itself shows signs of garbling (`_looks_garbled`). Without
   this, real words are destroyed, because some of them map to letters that
   happen to look English: "উৎসব" -> "Drme", "জুন" -> "Ryb".

When unsure, the text is left alone. Garbled text that is missed can still be
found and fixed later; real Bengali that is overwritten misleads the reader.
"""

from __future__ import annotations

import re
import string
from functools import lru_cache

from bijoy2unicode import converter

from ha_catalogue.english import reads_as_english

_BENGALI = re.compile("[\u0980-\u09ff]")
_BENGALI_LETTER = re.compile("[\u0985-\u09b9\u09dc-\u09df]")  # অ-হ, ড়-য়
_ASCII_LETTER = re.compile("[A-Za-z]")
_I_KAR = "\u09bf"  # ি — the converter moved it after the next letter

# --- Signs of garbling ---
_BENGALI_WORD = re.compile("[\u0980-\u09e5\u09f0-\u09ff]+")  # no digits
_DECOMPOSED_LETTERS = (  # letter + nukta dot -> the single character
    ("\u09a1\u09bc", "\u09dc"),  # ড়
    ("\u09a2\u09bc", "\u09dd"),  # ঢ়
    ("\u09af\u09bc", "\u09df"),  # য়
)
# Spellings that are impossible in Bengali but common in garbled English.
_IMPOSSIBLE_BENGALI = re.compile(
    "^[\u09dc\u09dd\u09ce\u0981-\u0983]"  # starts with ড় ঢ় ৎ ঁ ং ঃ ("on", "run", "tale")
    "|^[\u0995-\u09b9]\u0983."  # ঃ ("t") as the second letter ("Star", "Steps")
    "|(?<=.)[\u0985\u098a]"  # অ or ঊ ("A", "E") after the first letter
    "|[\u0985-\u0994\u0981-\u0983\u09ce][\u09be-\u09cc]"  # vowel sign on a vowel, ঁ ং ঃ ৎ
    "|[\u0981-\u0983][\u0981-\u0983\u09ce]"  # two of ঁ ং ঃ ৎ in a row ("st", "ss", "ur")
    "|\u09c1\u09c1"  # ুু ("zz")
)
# Real Bengali words of some length nearly always have a vowel sign (া ি ে ...)
# or a joined letter. English vowels became ordinary letters instead.
_VOWEL_SIGN_OR_HASANTA = re.compile("[\u09be-\u09cd\u09d7]")
_ENGLISH_VOWELS = frozenset("\u09a7\u09ac\u09b0\u09dc\u0981")  # ধ ব র ড় ঁ = a e i o u
_MIN_SIGNLESS_LETTERS = 5
_MIN_ENGLISH_VOWEL_SHARE = 0.25
# An acronym of 4+ capitals with an A, E, I or O ("ALRD"). "U" doesn't count:
# "টকটক" (bright red) maps to "UKUK".
_ACRONYM = re.compile(r"\b(?=[A-Z]*[AEIO])[A-Z]{4,}\b")
# "MYKei" (গণকবর): capitals running into small letters is not an English shape.
_CAPITALS_THEN_SMALL = re.compile(r"[A-Z]{2}[a-z]{2}")
# Words that no real Bengali word turns into, for short texts ("The Flag").
_COMMON_ENGLISH = re.compile(
    r"\b(?:The|the|and|of|for|with|World|Day|Bank|Daily"
    r"|Jan|Feb|Mar|Apr|May|Jul|Aug|Sep|Oct|Nov|Dec"
    r"|January|February|March|April|June|July|August"
    r"|September|October|November|December)\b"
)


@lru_cache(maxsize=1)
def _bengali_to_latin() -> dict[str, str]:
    """Build the reverse map from the converter's own letter table."""
    lib = converter.Unicode()
    mapping: dict[str, str] = {}
    for letter in string.ascii_letters:
        bengali = lib.convertBijoyToUnicode(letter)
        if bengali != letter:
            mapping.setdefault(bengali, letter)
    # Both "y" and "z" become ু (U+09C1). "y" is far more common in English.
    mapping["\u09c1"] = "y"
    # ...but a doubled ু was "zz" ("Razzaque"); "yy" is rare in English.
    mapping["\u09c1\u09c1"] = "zz"
    # ড় ঢ় য় can also be stored as letter + nukta dot (U+09BC).
    mapping["\u09a1\u09bc"] = "o"
    mapping["\u09a2\u09bc"] = "p"
    mapping["\u09af\u09bc"] = "q"
    # Digits were converted too: "3rd" became "৩ৎফ". ০ is U+09E6.
    for digit in range(10):
        mapping[chr(0x09E6 + digit)] = str(digit)
    return mapping


def _reverse(text: str) -> str:
    mapping = _bengali_to_latin()
    keys = sorted(mapping, key=len, reverse=True)
    out: list[str] = []
    i = 0
    while i < len(text):
        for key in keys:
            if text.startswith(key, i):
                latin = mapping[key]
                i += len(key)
                # "Newspaper" came out as ঘবংি: the ি ("w") was moved after
                # "s". If ি follows a letter, the "w" belongs before it.
                if text.startswith(_I_KAR, i) and key != _I_KAR:
                    out.append("w")
                    i += len(_I_KAR)
                out.append(latin)
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _looks_garbled(text: str, candidate: str) -> bool:
    """True if `text` has letter patterns that real Bengali doesn't."""
    if _CAPITALS_THEN_SMALL.search(candidate):
        return False
    if _COMMON_ENGLISH.search(candidate) or _ACRONYM.search(candidate):
        return True
    for decomposed, single in _DECOMPOSED_LETTERS:
        text = text.replace(decomposed, single)
    for word in _BENGALI_WORD.findall(text):
        if _IMPOSSIBLE_BENGALI.search(word):
            return True
        if len(word) >= _MIN_SIGNLESS_LETTERS and not _VOWEL_SIGN_OR_HASANTA.search(word):
            vowels = sum(letter in _ENGLISH_VOWELS for letter in word)
            if vowels / len(word) >= _MIN_ENGLISH_VOWEL_SHARE:
                return True
    return False


def recover_english(text: str) -> str | None:
    """Return the original English if `text` is garbled English, else None."""
    # The converter garbled whole cells. Real English letters next to the
    # Bengali ("Art and Artist অভিধান") mean the Bengali is real Bengali.
    if _ASCII_LETTER.search(text):
        return None
    # Bengali digits alone ("২১০৭") are not evidence of garbled English.
    if not _BENGALI_LETTER.search(text):
        return None
    candidate = _reverse(text.strip())
    if _BENGALI.search(candidate):  # some letters had no English source
        return None
    if not reads_as_english(candidate) or not _looks_garbled(text, candidate):
        return None
    return candidate

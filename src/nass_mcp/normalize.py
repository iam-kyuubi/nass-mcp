"""Arabic normalization. Every step is a plain function so it can be switched
off, tested and measured on its own (see bench/retrieval.py for the ablation)."""

from __future__ import annotations

import re
from collections.abc import Iterator

# Harakat U+064B..U+0652, Quranic small marks U+0610..U+061A, dagger alef U+0670,
# Quranic annotation marks U+06D6..U+06ED.
_DIACRITICS = re.compile("[ؐ-ًؚ-ْٰۖ-ۭ]")
_TATWEEL = "ـ"
_ALEF = re.compile("[آأإٱ]")  # آ أ إ ٱ
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_ARABIC_INDIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_PUNCT = str.maketrans({"،": ",", "؛": ";", "؟": "?"})
_REPEAT = re.compile(r"([^\d\s])\1{2,}")  # "هلااااا" -> "هلا", digits untouched
_WS = re.compile(r"\s+")
_TOKEN_CHAR = r"[^\W_]"
_TOKEN = re.compile(rf"{_TOKEN_CHAR}+", re.UNICODE)
_SOURCE_TOKEN = re.compile(rf"(?:{_TOKEN_CHAR}|{_DIACRITICS.pattern})+")

_PREFIXES = ("وبال", "وال", "بال", "كال", "فال", "لل", "ال")
_MIN_STEM = 2

STOPWORDS = frozenset(
    "في من علي الي عن مع هل ما ماذا او و ثم ان انا هو هي هذا هذه ذلك التي الذي "
    "لا لم كل اي قد كان يا عند بعد قبل اذا لو ده دي اللي ايش وش ايه انه لي بس".split()
)


def strip_diacritics(text: str) -> str:
    """Remove harakat, tanween, shadda, sukun, dagger alef and Quranic marks."""
    return _DIACRITICS.sub("", text)


def remove_tatweel(text: str) -> str:
    return text.replace(_TATWEEL, "")


def normalize_alef(text: str) -> str:
    return _ALEF.sub("ا", text)


def normalize_yeh(text: str) -> str:
    return text.replace("ى", "ي")


def normalize_teh_marbuta(text: str) -> str:
    return text.replace("ة", "ه")


def normalize_hamza_seats(text: str) -> str:
    return text.replace("ؤ", "و").replace("ئ", "ي")


def normalize_digits(text: str) -> str:
    return text.translate(_DIGITS)


def to_arabic_digits(text: str, persian: bool = False) -> str:
    return text.translate(_PERSIAN_DIGITS if persian else _ARABIC_INDIC_DIGITS)


def collapse_repeats(text: str) -> str:
    return _REPEAT.sub(r"\1", text)


def normalize(
    text: str,
    *,
    diacritics: bool = True,
    tatweel: bool = True,
    alef: bool = True,
    yeh: bool = True,
    teh_marbuta: bool = True,
    hamza_seats: bool = True,
    digits: bool = True,
    repeats: bool = True,
) -> str:
    """Full pipeline used for search; each step can be turned off."""
    if diacritics:
        text = strip_diacritics(text)
    if tatweel:
        text = remove_tatweel(text)
    if alef:
        text = normalize_alef(text)
    if yeh:
        text = normalize_yeh(text)
    if teh_marbuta:
        text = normalize_teh_marbuta(text)
    if hamza_seats:
        text = normalize_hamza_seats(text)
    if digits:
        text = normalize_digits(text)
    if repeats:
        text = collapse_repeats(text)
    text = text.translate(_PUNCT)
    return _WS.sub(" ", text).strip().lower()


def strip_prefix(token: str) -> str:
    for p in _PREFIXES:
        if token.startswith(p) and len(token) - len(p) >= _MIN_STEM + 1:
            return token[len(p) :]
    return token


def iter_token_spans(text: str, *, norm: bool = True) -> Iterator[re.Match[str]]:
    """Find raw token spans, keeping removable marks for normalized tokenization."""
    return (_SOURCE_TOKEN if norm else _TOKEN).finditer(text)


def tokenize(text: str, *, norm: bool = True, stem: bool = True, stopwords: bool = True) -> list[str]:
    tokens = _TOKEN.findall(normalize(text) if norm else text.lower())
    return [strip_prefix(t) if stem else t for t in tokens if not (stopwords and t in STOPWORDS)]

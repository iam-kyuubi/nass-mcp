"""Numbers to Arabic words for invoices and cheques.

Written here instead of wrapping num2words: num2words 0.5.14 gives "ألفا" for
2000 and splits the conjunction ("و عشرون"). Masculine counted noun, MSA.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

ONES = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة", "عشرة"]
ONES_FEM_NOUN = ["", "إحدى", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثماني", "تسع", "عشر"]
TEENS = {11: "أحد عشر", 12: "اثنا عشر"}
TEENS_FEM_NOUN = {11: "إحدى عشرة", 12: "اثنتا عشرة"}
TENS = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
HUNDREDS = [
    "",
    "مائة",
    "مئتان",
    "ثلاثمائة",
    "أربعمائة",
    "خمسمائة",
    "ستمائة",
    "سبعمائة",
    "ثمانمائة",
    "تسعمائة",
]
# (singular, dual, plural 3-10, accusative singular 11-99)
SCALES = [
    (10**9, ("مليار", "ملياران", "مليارات", "مليارًا")),
    (10**6, ("مليون", "مليونان", "ملايين", "مليونًا")),
    (10**3, ("ألف", "ألفان", "آلاف", "ألفًا")),
]
CURRENCIES = {  # code: ((unit, plural, feminine), (subunit, plural, feminine), subunits per unit)
    "SAR": (("ريال", "ريالات", False), ("هللة", "هللات", True), 100),
    "EGP": (("جنيه", "جنيهات", False), ("قرش", "قروش", False), 100),
    "AED": (("درهم", "دراهم", False), ("فلس", "فلوس", False), 100),
    "KWD": (("دينار", "دنانير", False), ("فلس", "فلوس", False), 1000),
    "BHD": (("دينار", "دنانير", False), ("فلس", "فلوس", False), 1000),
    "OMR": (("ريال", "ريالات", False), ("بيسة", "بيسات", True), 1000),
    "USD": (("دولار", "دولارات", False), ("سنت", "سنتات", False), 100),
    "QAR": (("ريال", "ريالات", False), ("درهم", "دراهم", False), 100),
    "JOD": (("دينار", "دنانير", False), ("فلس", "فلوس", False), 1000),
    "SDG": (("جنيه", "جنيهات", False), ("قرش", "قروش", False), 100),
    "MAD": (("درهم", "دراهم", False), ("سنتيم", "سنتيمات", False), 100),
    "IQD": (("دينار", "دنانير", False), ("فلس", "فلوس", False), 1000),
}
MAX = 10**12 - 1


def _below_100(n: int, feminine: bool = False) -> str:
    ones = ONES_FEM_NOUN if feminine else ONES
    teens = TEENS_FEM_NOUN if feminine else TEENS
    ten_word = "عشرة" if feminine else "عشر"
    if n == 1 and feminine:
        return "واحدة"
    if n <= 10:
        return ones[n]
    if n in teens:
        return teens[n]
    if n < 20:
        return f"{ones[n - 10]} {ten_word}"
    t, u = divmod(n, 10)
    unit = "ثمانٍ" if feminine and u == 8 else ones[u]
    return f"{unit} و{TENS[t]}" if u else TENS[t]


def _below_1000(n: int, feminine: bool = False) -> str:
    h, r = divmod(n, 100)
    parts = [HUNDREDS[h]] if h else []
    if r:
        parts.append(_below_100(r, feminine=feminine))
    return " و".join(parts)


def integer_to_words(n: int, feminine: bool = False) -> str:
    if n < 0:
        return f"سالب {integer_to_words(-n, feminine=feminine)}"
    if n == 0:
        return "صفر"
    if n > MAX:
        raise ValueError(f"number too large (max {MAX})")
    parts: list[str] = []
    for size, (one, two, plural, acc) in SCALES:
        count, n = divmod(n, size)
        if not count:
            continue
        if count == 1:
            parts.append(one)
        elif count == 2:
            parts.append(two)
        elif 3 <= count <= 10:
            parts.append(f"{ONES[count]} {plural}")
        else:
            words = _below_1000(count)
            if words.endswith("مئتان"):  # construct state: مئتا ألف
                words = words[:-1]
            parts.append(f"{words} {acc if 11 <= count % 100 <= 99 else one}")
    if n:
        parts.append(_below_1000(n, feminine=feminine))
    return " و".join(parts)


def _currency_noun(n: int, forms: tuple[str, str, bool]) -> str:
    singular, plural, feminine = forms
    last_two = n % 100
    if 3 <= last_two <= 10:
        return plural
    if 11 <= last_two <= 99:
        return singular + ("ً" if feminine else "ًا")
    return singular


def _dual(singular: str, feminine: bool) -> str:
    return f"{singular[:-1]}تان" if feminine and singular.endswith("ة") else f"{singular}ان"


def _format_counted(n: int, forms: tuple[str, str, bool]) -> str:
    singular, _plural, feminine = forms
    if n == 1:
        return f"{singular} واحدة" if feminine else f"{singular} واحد"
    if n == 2:
        return _dual(singular, feminine)
    return f"{integer_to_words(n, feminine=feminine)} {_currency_noun(n, forms)}"


def number_to_words(number: float | str, currency: str | None = None) -> str:
    """1250 -> 'ألف ومائتان وخمسون'; 99.5 with SAR -> '... ريالًا وخمسون هللةً'."""
    try:
        d = Decimal(str(number))
    except InvalidOperation as e:
        raise ValueError(f"not a number: {number!r}") from e
    sign = "سالب " if d < 0 else ""
    d = abs(d)
    whole = int(d)
    frac = d - whole
    if currency:
        code = currency.upper()
        if code not in CURRENCIES:
            raise ValueError(f"currency must be one of {sorted(CURRENCIES)}")
        unit, sub, per = CURRENCIES[code]
        subs = int((frac * per).quantize(Decimal(1)))
        if subs == per:
            whole, subs = whole + 1, 0
        text = _format_counted(whole, unit)
        if subs:
            text += f" و{_format_counted(subs, sub)}"
        return sign + text
    text = integer_to_words(whole)
    if frac:
        digits = format(frac, "f").split(".")[1].rstrip("0")
        lead = "صفر " * (len(digits) - len(digits.lstrip("0")))
        text += f" فاصلة {lead}{integer_to_words(int(digits))}"
    return sign + text

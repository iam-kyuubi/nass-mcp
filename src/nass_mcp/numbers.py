"""Numbers to Arabic words for invoices and cheques.

Written here instead of wrapping num2words: num2words 0.5.14 gives "ألفا" for
2000 and splits the conjunction ("و عشرون"). Masculine counted noun, MSA.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

ONES = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة", "عشرة"]
TEENS = {11: "أحد عشر", 12: "اثنا عشر"}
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
CURRENCIES = {  # code: (unit, subunit, subunits per unit)
    "SAR": ("ريال", "هللة", 100),
    "EGP": ("جنيه", "قرش", 100),
    "AED": ("درهم", "فلس", 100),
    "KWD": ("دينار", "فلس", 1000),
    "BHD": ("دينار", "فلس", 1000),
    "OMR": ("ريال", "بيسة", 1000),
    "USD": ("دولار", "سنت", 100),
    "QAR": ("ريال", "درهم", 100),
    "JOD": ("دينار", "فلس", 1000),
    "SDG": ("جنيه", "قرش", 100),
    "MAD": ("درهم", "سنتيم", 100),
    "IQD": ("دينار", "فلس", 1000),
}
MAX = 10**12 - 1


def _below_100(n: int) -> str:
    if n <= 10:
        return ONES[n]
    if n in TEENS:
        return TEENS[n]
    if n < 20:
        return f"{ONES[n - 10]} عشر"
    t, u = divmod(n, 10)
    return f"{ONES[u]} و{TENS[t]}" if u else TENS[t]


def _below_1000(n: int) -> str:
    h, r = divmod(n, 100)
    parts = [HUNDREDS[h]] if h else []
    if r:
        parts.append(_below_100(r))
    return " و".join(parts)


def integer_to_words(n: int) -> str:
    if n < 0:
        return f"سالب {integer_to_words(-n)}"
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
        parts.append(_below_1000(n))
    return " و".join(parts)


def number_to_words(number: float | str, currency: str | None = None) -> str:
    """1250 -> 'ألف ومائتان وخمسون'; 99.5 with SAR -> '... ريال وخمسون هللة'."""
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
        text = f"{integer_to_words(whole)} {unit}"
        if subs:
            text += f" و{integer_to_words(subs)} {sub}"
        return sign + text
    text = integer_to_words(whole)
    if frac:
        digits = format(frac, "f").split(".")[1].rstrip("0")
        lead = "صفر " * (len(digits) - len(digits.lstrip("0")))
        text += f" فاصلة {lead}{integer_to_words(int(digits))}"
    return sign + text

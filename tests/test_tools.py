import pytest

from nass_mcp import dates, dialect, normalize, numbers, search, translit


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("أَحْمَدُ", "احمد"),
        ("إسلام آمنة", "اسلام امنه"),
        ("مستشفى", "مستشفي"),
        ("سؤال مسائل", "سوال مسايل"),
        ("هلااااا", "هلا"),
        ("رقم ١٢٣", "رقم 123"),
        ("الــعربية", "العربيه"),
        ("99999", "99999"),
    ],
)
def test_normalize(raw, expected):
    assert normalize.normalize(raw) == expected


def test_normalize_options_keep_steps():
    assert normalize.normalize("مدرسةٌ", diacritics=False, teh_marbuta=False) == "مدرسةٌ"


def test_strip_diacritics_keeps_letters():
    assert normalize.strip_diacritics("بِسْمِ اللَّهِ الرَّحْمَٰنِ") == "بسم الله الرحمن"


def test_to_arabic_digits_and_round_trip():
    sample = "Order 2026-12 / رقم 45"
    arabic = normalize.to_arabic_digits(sample)
    persian = normalize.to_arabic_digits(sample, persian=True)
    assert arabic == "Order ٢٠٢٦-١٢ / رقم ٤٥"
    assert persian == "Order ۲۰۲۶-۱۲ / رقم ۴۵"
    assert normalize.normalize_digits(arabic) == sample
    assert normalize.normalize_digits(persian) == sample


def test_tokenize_strips_prefix_and_stopwords():
    assert normalize.tokenize("في المدرسة والكتاب") == ["مدرسه", "كتاب"]


@pytest.mark.parametrize(
    "text,label",
    [
        ("انا عايز اروح دلوقتي", "egyptian"),
        ("مش عارف اعمل ايه كده", "egyptian"),
        ("مبيعرفش حاجة", "egyptian"),
        ("وش تبي الحين", "gulf"),
        ("هالشي واجد زين", "gulf"),
        ("ذهب الطالب إلى المدرسة صباحا", "msa"),
        ("", "msa"),
    ],
)
def test_detect_dialect(text, label):
    assert dialect.detect_dialect(text)["dialect"] == label


def test_detect_dialect_returns_markers():
    r = dialect.detect_dialect("وش تبي الحين")
    assert "الحين" in r["markers"]["gulf"]


def test_buckwalter_round_trip():
    s = "مُحَمَّدٌ قرأ الكِتابَ في المسجدِ"
    assert translit.from_buckwalter(translit.to_buckwalter(s)) == s
    assert translit.to_buckwalter("كتب") == "ktb"


def test_readable():
    assert translit.transliterate("شمس") == "shms"
    assert translit.transliterate("محمّد") == "mhmmd"
    with pytest.raises(ValueError):
        translit.transliterate("x", "nope")


def test_search_folder(tmp_path):
    (tmp_path / "contract.md").write_text("يحق للطرف الأول فَسْخُ العقدِ عند الإخلال", encoding="utf-8")
    (tmp_path / "menu.txt").write_text("قائمة الطعام والمشروبات", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"\x89PNG")
    hits = search.search_folder(str(tmp_path), "الفسخ والعقد")
    assert hits and hits[0]["file"] == "contract.md"
    assert all(h["file"] != "menu.txt" for h in hits)


def test_search_folder_rejects_missing(tmp_path):
    with pytest.raises(ValueError):
        search.search_folder(str(tmp_path / "nope"), "x")


@pytest.mark.parametrize(
    "h,g",
    [((1447, 9, 1), "2026-02-18"), ((1446, 1, 1), "2024-07-07"), ((1445, 10, 1), "2024-04-10")],
)
def test_hijri_to_gregorian(h, g):
    assert dates.hijri_to_gregorian(*h)["gregorian"] == g


def test_gregorian_to_hijri_round_trip():
    r = dates.gregorian_to_hijri(2026, 2, 18)
    assert r["hijri"] == "1447-09-01"
    assert r["text_ar"] == "1 رمضان 1447 هـ"
    assert r["weekday_ar"] == "الأربعاء"


@pytest.mark.parametrize(
    "n,words",
    [
        (0, "صفر"),
        (11, "أحد عشر"),
        (15, "خمسة عشر"),
        (21, "واحد وعشرون"),
        (200, "مئتان"),
        (1250, "ألف ومئتان وخمسون"),
        (2000, "ألفان"),
        (3000, "ثلاثة آلاف"),
        (11000, "أحد عشر ألفًا"),
        (200000, "مئتا ألف"),
        (2500000, "مليونان وخمسمائة ألف"),
        (12.5, "اثنا عشر فاصلة خمسة"),
        (0.05, "صفر فاصلة صفر خمسة"),
        (-7, "سالب سبعة"),
    ],
)
def test_number_to_words(n, words):
    assert numbers.number_to_words(n) == words


def test_number_to_words_currency():
    assert numbers.number_to_words(99.5, "SAR") == "تسعة وتسعون ريال وخمسون هللة"
    assert numbers.number_to_words(10.999, "sar") == "أحد عشر ريال"
    with pytest.raises(ValueError):
        numbers.number_to_words(1, "XYZ")
    with pytest.raises(ValueError):
        numbers.number_to_words(10**12)


def test_number_to_words_qar():
    assert numbers.number_to_words(1.5, "QAR") == "واحد ريال وخمسون درهم"


def test_number_to_words_jod():
    assert numbers.number_to_words(1.5, "JOD") == "واحد دينار وخمسمائة فلس"


def test_number_to_words_sdg():
    assert numbers.number_to_words(1.5, "SDG") == "واحد جنيه وخمسون قرش"


def test_number_to_words_mad():
    assert numbers.number_to_words(1.5, "MAD") == "واحد درهم وخمسون سنتيم"


def test_number_to_words_iqd():
    assert numbers.number_to_words(1.5, "IQD") == "واحد دينار وخمسمائة فلس"


@pytest.mark.parametrize(
    "amount,currency,expected",
    [
        (3.250, "KWD", "ثلاثة دينار ومئتان وخمسون فلس"),
        ("3.005", "kwd", "ثلاثة دينار وخمسة فلس"),
        (10.999, "KWD", "عشرة دينار وتسعمائة وتسعة وتسعون فلس"),
        (10.9999, "KWD", "أحد عشر دينار"),
        (2.500, "BHD", "اثنان دينار وخمسمائة فلس"),
        (1.050, "BHD", "واحد دينار وخمسون فلس"),
        (5.750, "OMR", "خمسة ريال وسبعمائة وخمسون بيسة"),
        (10.9999, "omr", "أحد عشر ريال"),
        (4, "OMR", "أربعة ريال"),
    ],
)
def test_number_to_words_1000_based_currencies(amount, currency, expected):
    assert numbers.number_to_words(amount, currency) == expected

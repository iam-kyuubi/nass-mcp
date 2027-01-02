from concurrent.futures import ThreadPoolExecutor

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


def test_detect_dialect_confidence_with_no_markers_is_full_msa():
    r = dialect.detect_dialect("ذهب الطالب إلى المدرسة صباحا")
    assert r["dialect"] == "msa"
    assert r["confidence"] == 1.0


def test_detect_dialect_confidence_grows_with_markers():
    one = dialect.detect_dialect("الحين")
    many = dialect.detect_dialect("وش تبي الحين واجد زين")
    assert one["dialect"] == many["dialect"] == "gulf"
    assert one["scores"]["gulf"] == 1.0
    assert one["confidence"] == 0.5
    assert many["confidence"] == round(5 / 6, 2)
    assert many["confidence"] > one["confidence"]


def test_detect_dialect_confidence_drops_when_the_other_dialect_has_markers():
    r = dialect.detect_dialect("وش تبي الحين دلوقتي")
    assert r["dialect"] == "gulf"
    assert r["scores"] == {"egyptian": 1.0, "gulf": 3.0}
    assert r["confidence"] == round(3 / 4 * 2 / 3, 2)


def test_detect_dialect_tie_is_msa_with_low_confidence():
    r = dialect.detect_dialect("الحين دلوقتي")
    assert r["dialect"] == "msa"
    assert r["scores"] == {"egyptian": 1.0, "gulf": 1.0}
    assert r["confidence"] == round(1 / 3, 2)


def test_detect_dialect_keeps_its_existing_keys():
    r = dialect.detect_dialect("وش تبي الحين")
    assert set(r) == {"dialect", "confidence", "scores", "markers"}
    assert 0 <= r["confidence"] <= 1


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


def test_search_folder_docx(tmp_path):
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("يحق للطرف الأول فَسْخُ العقدِ عند الإخلال")
    doc.save(tmp_path / "contract.docx")
    hits = search.search_folder(str(tmp_path), "الفسخ والعقد")
    assert hits and hits[0]["file"] == "contract.docx"


def test_search_folder_skips_docx_without_extra(tmp_path, monkeypatch):
    import builtins

    real_import = builtins.__import__

    def block_docx(name, *args, **kwargs):
        if name == "docx":
            raise ImportError("No module named 'docx'")
        return real_import(name, *args, **kwargs)

    (tmp_path / "a_contract.docx").write_bytes(b"not-a-docx")
    (tmp_path / "notes.txt").write_text("قائمة الطعام والمشروبات", encoding="utf-8")
    monkeypatch.setattr(builtins, "__import__", block_docx)
    monkeypatch.setattr(search, "MAX_FILES", 1)
    docs = search.load_folder(tmp_path)
    assert [name for name, _ in docs] == ["notes.txt"]
    hits = search.search_folder(str(tmp_path), "الطعام")
    assert hits and hits[0]["file"] == "notes.txt"


def test_search_folder_skips_unreadable_docx(tmp_path):
    import zipfile

    pytest.importorskip("docx")
    search._FOLDER_CACHE.clear()
    (tmp_path / "broken.docx").write_bytes(b"not-a-docx")
    with zipfile.ZipFile(tmp_path / "not_word.docx", "w") as zf:
        zf.writestr("hello.txt", "plain zip")
    (tmp_path / "~$open.docx").write_bytes(b"owner-lock")
    (tmp_path / "notes.txt").write_text("قائمة الطعام والمشروبات", encoding="utf-8")
    assert [name for name, _ in search.load_folder(tmp_path)] == ["notes.txt"]
    hits = search.search_folder(str(tmp_path), "الطعام")
    assert hits and hits[0]["file"] == "notes.txt"
    assert tmp_path.resolve() in search._FOLDER_CACHE


def test_search_folder_skips_docx_over_decompressed_limit(tmp_path, monkeypatch):
    docx = pytest.importorskip("docx")
    search._FOLDER_CACHE.clear()
    doc = docx.Document()
    doc.add_paragraph("يحق للطرف الأول فَسْخُ العقدِ عند الإخلال")
    doc.save(tmp_path / "contract.docx")
    oversized = docx.Document()
    oversized.add_paragraph("A" * 500_000)
    oversized_path = tmp_path / "oversized.docx"
    oversized.save(oversized_path)
    assert oversized_path.stat().st_size < search.MAX_BYTES
    text, failed = search._read_docx(oversized_path)
    assert text is not None and not failed
    monkeypatch.setattr(search, "MAX_DOCX_BYTES", 1_000_000)
    assert search._read_docx(oversized_path) == (None, False)
    hits = search.search_folder(str(tmp_path), "العقد")
    assert hits and hits[0]["file"] == "contract.docx"
    assert tmp_path.resolve() in search._FOLDER_CACHE


def test_search_folder_does_not_cache_docx_read_failure(tmp_path, monkeypatch):
    docx = pytest.importorskip("docx")
    search._FOLDER_CACHE.clear()
    doc = docx.Document()
    doc.add_paragraph("يحق للطرف الأول فَسْخُ العقدِ عند الإخلال")
    doc.save(tmp_path / "contract.docx")
    (tmp_path / "notes.txt").write_text("قائمة الطعام والمشروبات", encoding="utf-8")

    real_document = docx.Document
    calls = 0

    def flaky_document(path):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise PermissionError("temporary read failure")
        return real_document(path)

    monkeypatch.setattr(docx, "Document", flaky_document)

    hits = search.search_folder(str(tmp_path), "الطعام")
    assert hits and hits[0]["file"] == "notes.txt"
    assert tmp_path.resolve() not in search._FOLDER_CACHE

    hits = search.search_folder(str(tmp_path), "الفسخ والعقد")
    assert hits and hits[0]["file"] == "contract.docx"
    assert tmp_path.resolve() in search._FOLDER_CACHE


@pytest.mark.parametrize(
    "before,after,left_cut,right_cut",
    [(0, 16, False, True), (8, 8, True, True), (16, 0, True, False)],
)
def test_search_folder_snippet_centers_match(tmp_path, before, after, left_cut, right_cut):
    filler = "هذا وصف طويل لموضوع مختلف. "
    match = "وَبِالْمَكْتَبَةِ"
    text = (filler * before + f"وجدت الكتاب {match}. " + filler * after).strip()
    (tmp_path / "article.txt").write_text(text, encoding="utf-8")

    hits = search.search_folder(str(tmp_path), "مكتبة")
    assert len(hits) == 1
    snippet = hits[0]["snippet"]
    assert match in snippet
    assert len(snippet) == 300
    assert snippet.startswith("…") == left_cut
    assert snippet.endswith("…") == right_cut


def test_search_folder_caches_index_and_invalidates_on_change(tmp_path, monkeypatch):
    search._FOLDER_CACHE.clear()
    built = 0
    real_index = search.Index

    def counting_index(docs, **tok):
        nonlocal built
        built += 1
        return real_index(docs, **tok)

    monkeypatch.setattr(search, "Index", counting_index)

    doc = tmp_path / "notes.md"
    doc.write_text("يحق للطرف الأول فسخ العقد", encoding="utf-8")

    assert search.search_folder(str(tmp_path), "العقد")[0]["file"] == "notes.md"
    assert search.search_folder(str(tmp_path), "الفسخ")[0]["file"] == "notes.md"
    assert built == 1

    # Editing a file invalidates the cached index.
    doc.write_text("قائمة الطعام والمشروبات اليومية", encoding="utf-8")
    hits = search.search_folder(str(tmp_path), "الطعام")
    assert hits and hits[0]["file"] == "notes.md"
    assert built == 2

    # Adding and removing files also invalidate the cache.
    extra = tmp_path / "extra.txt"
    extra.write_text("وثيقة إضافية عن التأمين", encoding="utf-8")
    assert search.search_folder(str(tmp_path), "التأمين")[0]["file"] == "extra.txt"
    assert built == 3

    extra.unlink()
    assert search.search_folder(str(tmp_path), "التأمين") == []
    assert built == 4


def test_search_folder_cache_is_bounded(tmp_path):
    search._FOLDER_CACHE.clear()
    for i in range(search.CACHE_MAX_FOLDERS + 2):
        folder = tmp_path / f"f{i}"
        folder.mkdir()
        (folder / "a.txt").write_text(f"كتاب رقم {i}", encoding="utf-8")
        search.search_folder(str(folder), "كتاب")
    assert len(search._FOLDER_CACHE) == search.CACHE_MAX_FOLDERS
    assert (tmp_path / "f0").resolve() not in search._FOLDER_CACHE
    assert (tmp_path / f"f{search.CACHE_MAX_FOLDERS + 1}").resolve() in search._FOLDER_CACHE


def test_search_folder_concurrent_eviction_is_thread_safe(tmp_path):
    search._FOLDER_CACHE.clear()
    folders = []
    for i in range(search.CACHE_MAX_FOLDERS + 2):
        folder = tmp_path / f"c{i}"
        folder.mkdir()
        (folder / "a.txt").write_text(f"كتاب رقم {i}", encoding="utf-8")
        folders.append(str(folder))

    def run(idx):
        folder = folders[idx % len(folders)]
        hits = search.search_folder(folder, "كتاب")
        assert hits and hits[0]["file"] == "a.txt"

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(run, range(80)))

    assert len(search._FOLDER_CACHE) <= search.CACHE_MAX_FOLDERS


def test_search_snippet_uses_index_tokenization():
    # With normalization disabled, the diacritized word is not the query token.
    text = "كِتاب طويل عن موضوع مختلف. " * 16 + "كتاب"
    hits = search.search_texts([("article", text)], "كتاب", norm=False, stem=False, stopwords=False)
    snippet = hits[0]["snippet"]
    assert snippet.startswith("…")
    assert snippet.endswith("كتاب")


def test_search_snippet_short_text_unchanged(tmp_path):
    text = "وجدت الكتاب في المكتبة."
    (tmp_path / "article.txt").write_text(text, encoding="utf-8")
    assert search.search_folder(str(tmp_path), "مكتبة")[0]["snippet"] == text


def test_search_snippet_uses_first_match():
    text = "مكتبة " + "هذا وصف طويل لموضوع مختلف. " * 16 + "المكتبة"
    snippet = search.search_texts([("article", text)], "مكتبة")[0]["snippet"]
    assert snippet.startswith("مكتبة ")
    assert snippet.endswith("…")


def test_search_snippet_no_token_match_fallback():
    text = "كتابات عن موضوع مختلف. " * 20
    query_tokens = set(normalize.tokenize("كتاب"))
    assert search._snippet(text, query_tokens) == text[:300]


def test_search_snippet_match_in_punctuation_separated_text():
    # Arabic punctuation can separate tokens even when there are no spaces.
    text = "مختلف،" * 120 + "وَبِالْمَكْتَبَةِ."
    snippet = search.search_texts([("article", text)], "مكتبة")[0]["snippet"]
    assert snippet.startswith("…")
    assert snippet.endswith("وَبِالْمَكْتَبَةِ.")


def test_search_folder_rejects_missing(tmp_path):
    with pytest.raises(ValueError):
        search.search_folder(str(tmp_path / "nope"), "x")


@pytest.mark.parametrize(
    "h,g",
    [((1447, 9, 1), "2026-02-18"), ((1446, 1, 1), "2024-07-07"), ((1445, 10, 1), "2024-04-10")],
)
def test_hijri_to_gregorian(h, g):
    assert dates.hijri_to_gregorian(*h)["gregorian"] == g


def test_dates_formatted_in_words():
    # 15 Ramadan 1447 is 4 March 2026; each direction formats its result date.
    assert dates.hijri_to_gregorian(1447, 9, 15)["formatted"] == "4 مارس 2026 م"
    assert dates.gregorian_to_hijri(2026, 3, 4)["formatted"] == "15 رمضان 1447 هـ"


def test_dates_formatted_first_and_last_hijri_months():
    assert dates.gregorian_to_hijri(2024, 7, 7)["formatted"] == "1 محرم 1446 هـ"
    assert dates.gregorian_to_hijri(2024, 6, 7)["formatted"] == "1 ذو الحجة 1445 هـ"
    assert dates.hijri_to_gregorian(1446, 1, 1)["formatted"] == "7 يوليو 2024 م"
    assert dates.hijri_to_gregorian(1445, 12, 1)["formatted"] == "7 يونيو 2024 م"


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
    assert numbers.number_to_words(99.5, "SAR") == "تسعة وتسعون ريالًا وخمسون هللةً"
    assert numbers.number_to_words(10.999, "sar") == "أحد عشر ريالًا"
    with pytest.raises(ValueError):
        numbers.number_to_words(1, "XYZ")
    with pytest.raises(ValueError):
        numbers.number_to_words(10**12)


def test_number_to_words_qar():
    assert numbers.number_to_words(1.5, "QAR") == "ريال واحد وخمسون درهمًا"


def test_number_to_words_jod():
    assert numbers.number_to_words(1.5, "JOD") == "دينار واحد وخمسمائة فلس"


def test_number_to_words_sdg():
    assert numbers.number_to_words(1.5, "SDG") == "جنيه واحد وخمسون قرشًا"


def test_number_to_words_mad():
    assert numbers.number_to_words(1.5, "MAD") == "درهم واحد وخمسون سنتيمًا"


def test_number_to_words_iqd():
    assert numbers.number_to_words(1.5, "IQD") == "دينار واحد وخمسمائة فلس"


@pytest.mark.parametrize(
    "amount,currency,expected",
    [
        (3.250, "KWD", "ثلاثة دنانير ومئتان وخمسون فلسًا"),
        ("3.005", "kwd", "ثلاثة دنانير وخمسة فلوس"),
        (10.999, "KWD", "عشرة دنانير وتسعمائة وتسعة وتسعون فلسًا"),
        (10.9999, "KWD", "أحد عشر دينارًا"),
        (2.500, "BHD", "ديناران وخمسمائة فلس"),
        (1.050, "BHD", "دينار واحد وخمسون فلسًا"),
        (5.750, "OMR", "خمسة ريالات وسبعمائة وخمسون بيسةً"),
        (10.9999, "omr", "أحد عشر ريالًا"),
        (4, "OMR", "أربعة ريالات"),
    ],
)
def test_number_to_words_1000_based_currencies(amount, currency, expected):
    assert numbers.number_to_words(amount, currency) == expected


@pytest.mark.parametrize(
    "amount,expected",
    [
        (1, "ريال واحد"),
        (2, "ريالان"),
        (3, "ثلاثة ريالات"),
        (10, "عشرة ريالات"),
        (11, "أحد عشر ريالًا"),
        (99, "تسعة وتسعون ريالًا"),
        (100, "مائة ريال"),
        (103, "مائة وثلاثة ريالات"),
        (1000, "ألف ريال"),
        (-15, "سالب خمسة عشر ريالًا"),
        ("10.999", "أحد عشر ريالًا"),
        ("0.01", "صفر ريال وهللة واحدة"),
        ("0.02", "صفر ريال وهللتان"),
    ],
)
def test_currency_counted_noun_agreement(amount, expected):
    assert numbers.number_to_words(amount, "SAR") == expected


@pytest.mark.parametrize(
    "code,plural,sub_plural,sub_accusative",
    [
        ("SAR", "ريالات", "هللات", "هللةً"),
        ("EGP", "جنيهات", "قروش", "قرشًا"),
        ("AED", "دراهم", "فلوس", "فلسًا"),
        ("KWD", "دنانير", "فلوس", "فلسًا"),
        ("BHD", "دنانير", "فلوس", "فلسًا"),
        ("OMR", "ريالات", "بيسات", "بيسةً"),
        ("USD", "دولارات", "سنتات", "سنتًا"),
        ("QAR", "ريالات", "دراهم", "درهمًا"),
        ("JOD", "دنانير", "فلوس", "فلسًا"),
        ("SDG", "جنيهات", "قروش", "قرشًا"),
        ("MAD", "دراهم", "سنتيمات", "سنتيمًا"),
        ("IQD", "دنانير", "فلوس", "فلسًا"),
    ],
)
def test_currency_and_subunit_inflection(code, plural, sub_plural, sub_accusative):
    assert numbers.number_to_words(3, code).endswith(" " + plural)
    # Use the currency's own precision to represent three and fifteen subunits.
    per = 1000 if code in {"KWD", "BHD", "OMR", "JOD", "IQD"} else 100
    assert numbers.number_to_words(str(3 / per), code).endswith(" " + sub_plural)
    assert numbers.number_to_words(str(15 / per), code).endswith(" " + sub_accusative)


@pytest.mark.parametrize(
    "amount,currency,expected",
    [
        ("3.03", "SAR", "ثلاثة ريالات وثلاث هللات"),
        ("1.10", "SAR", "ريال واحد وعشر هللات"),
        ("1.11", "SAR", "ريال واحد وإحدى عشرة هللةً"),
        ("1.12", "SAR", "ريال واحد واثنتا عشرة هللةً"),
        ("1.15", "SAR", "ريال واحد وخمس عشرة هللةً"),
        ("1.23", "SAR", "ريال واحد وثلاث وعشرون هللةً"),
        ("1.08", "SAR", "ريال واحد وثماني هللات"),
        ("1.18", "SAR", "ريال واحد وثماني عشرة هللةً"),
        ("1.21", "SAR", "ريال واحد وإحدى وعشرون هللةً"),
        ("1.28", "SAR", "ريال واحد وثمانٍ وعشرون هللةً"),
        ("1.003", "OMR", "ريال واحد وثلاث بيسات"),
        ("1.010", "OMR", "ريال واحد وعشر بيسات"),
        ("1.011", "OMR", "ريال واحد وإحدى عشرة بيسةً"),
        ("1.012", "OMR", "ريال واحد واثنتا عشرة بيسةً"),
        ("1.015", "OMR", "ريال واحد وخمس عشرة بيسةً"),
        ("1.023", "OMR", "ريال واحد وثلاث وعشرون بيسةً"),
        ("1.103", "OMR", "ريال واحد ومائة وثلاث بيسات"),
        ("1.128", "OMR", "ريال واحد ومائة وثمانٍ وعشرون بيسةً"),
    ],
)
def test_feminine_subunit_number_agreement(amount, currency, expected):
    assert numbers.number_to_words(amount, currency) == expected


def test_integer_to_words_feminine():
    assert numbers.integer_to_words(1, feminine=True) == "واحدة"
    assert numbers.integer_to_words(3, feminine=True) == "ثلاث"
    assert numbers.integer_to_words(10, feminine=True) == "عشر"
    assert numbers.integer_to_words(11, feminine=True) == "إحدى عشرة"
    assert numbers.integer_to_words(12, feminine=True) == "اثنتا عشرة"
    assert numbers.integer_to_words(15, feminine=True) == "خمس عشرة"
    assert numbers.integer_to_words(21, feminine=True) == "إحدى وعشرون"
    assert numbers.integer_to_words(23, feminine=True) == "ثلاث وعشرون"
    assert numbers.integer_to_words(28, feminine=True) == "ثمانٍ وعشرون"
    assert numbers.integer_to_words(101, feminine=True) == "مائة وواحدة"
    assert numbers.integer_to_words(103, feminine=True) == "مائة وثلاث"
    assert numbers.integer_to_words(3000, feminine=True) == "ثلاثة آلاف"
    assert numbers.integer_to_words(3) == "ثلاثة"

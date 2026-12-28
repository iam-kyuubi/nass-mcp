"""MCP server exposing the Arabic text tools over stdio."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from . import dates, dialect, numbers, search, translit
from . import normalize as norm

mcp = MCPServer(
    "nass-mcp",
    instructions="Arabic text tools. Benchmarks for each tool: https://github.com/iam-kyuubi/nass-mcp",
)


@mcp.tool()
def normalize_arabic(text: str, remove_diacritics: bool = True, unify_teh_marbuta: bool = True) -> str:
    """Normalize Arabic text for search/comparison: unify alef forms (أ إ آ -> ا),
    ى -> ي, ؤ/ئ -> و/ي, Arabic-Indic digits -> 0-9, drop tatweel and letter
    stretching ('هلااا' -> 'هلا'). Optionally keep diacritics or ة."""
    return norm.normalize(text, diacritics=remove_diacritics, teh_marbuta=unify_teh_marbuta)


@mcp.tool()
def to_arabic_digits(text: str, persian: bool = False) -> str:
    """Convert ASCII digits 0-9 to Arabic-Indic digits (٠١٢٣٤٥٦٧٨٩), or to
    Persian digits (۰۱۲۳۴۵۶۷۸۹) when persian=True."""
    return norm.to_arabic_digits(text, persian=persian)


@mcp.tool()
def strip_diacritics(text: str) -> str:
    """Remove tashkeel (fatha, damma, kasra, tanween, shadda, sukun) and Quranic marks;
    letters are left unchanged."""
    return norm.strip_diacritics(text)


@mcp.tool()
def detect_dialect(text: str) -> dict:
    """Classify Arabic text as 'msa', 'egyptian' or 'gulf' and return the marker
    words found. Rule-based: macro-F1 is published in the project README; treat
    short texts with no markers as MSA."""
    return dialect.detect_dialect(text)


@mcp.tool()
def transliterate(text: str, scheme: str = "readable") -> str:
    """Arabic -> Latin. scheme='readable' (e.g. for names, lossy) or 'buckwalter'
    (lossless, reversible with from_buckwalter)."""
    return translit.transliterate(text, scheme)


@mcp.tool()
def from_buckwalter(text: str) -> str:
    """Buckwalter transliteration -> Arabic script."""
    return translit.from_buckwalter(text)


@mcp.tool()
def search_folder(folder: str, query: str, k: int = 5) -> list[dict]:
    """BM25 search over .txt/.md files in a local folder (recursively), with Arabic
    normalization and ال/وال/بال prefix stripping, so 'الفسخ' matches 'فسخ' and
    diacritized text matches plain queries. Returns file, score and snippet."""
    return search.search_folder(folder, query, k)


@mcp.tool()
def hijri_to_gregorian(year: int, month: int, day: int) -> dict:
    """Umm al-Qura Hijri date -> Gregorian ISO date plus Arabic weekday.
    Supported range: 1343-1500 AH."""
    return dates.hijri_to_gregorian(year, month, day)


@mcp.tool()
def gregorian_to_hijri(year: int, month: int, day: int) -> dict:
    """Gregorian date -> Umm al-Qura Hijri date (numeric and Arabic text).
    Supported range: 1924-2077."""
    return dates.gregorian_to_hijri(year, month, day)


@mcp.tool()
def number_to_words(number: float, currency: str | None = None) -> str:
    """Write a number in Arabic words, e.g. for invoices and cheques.
    Optional currency: SAR, EGP, AED, KWD, BHD, OMR, QAR, JOD, SDG, MAD, IQD, USD."""
    return numbers.number_to_words(number, currency)


@mcp.tool()
def text_stats(text: str) -> dict:
    """Count Arabic words, characters and diacritics, and give a rough token
    estimate (Arabic usually costs more tokens per word than English)."""
    words = norm.tokenize(text, stem=False, stopwords=False)
    dia = len(text) - len(norm.strip_diacritics(text))
    return {
        "words": len(words),
        "chars": len(text),
        "diacritics": dia,
        "rough_tokens_estimate": round(len(text) / 2.5),
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()

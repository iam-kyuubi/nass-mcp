import asyncio

from nass_mcp.server import mcp

EXPECTED = {
    "normalize_arabic",
    "to_arabic_digits",
    "strip_diacritics",
    "detect_dialect",
    "transliterate",
    "from_buckwalter",
    "search_folder",
    "hijri_to_gregorian",
    "gregorian_to_hijri",
    "number_to_words",
    "text_stats",
}


def test_tools_registered_with_descriptions():
    tools = asyncio.run(mcp.list_tools())
    assert {t.name for t in tools} == EXPECTED
    assert all(t.description and len(t.description) > 30 for t in tools)


def test_call_tool():
    result = asyncio.run(mcp.call_tool("number_to_words", {"number": 2000}))
    assert "ألفان" in str(result)

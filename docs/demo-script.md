# Demo GIF script (about 20 seconds)

Setup: Claude Desktop with nass-mcp in `claude_desktop_config.json`, and a folder `demo-contracts/` holding `contract.md` ("يحق للطرف الأول فَسْخُ العقدِ عند الإخلال بأي بند") plus two unrelated files. Record with ScreenToGif (free) at 800 px wide and 12 fps.

| # | Prompt | Tool shown | Expected on screen |
| --- | --- | --- | --- |
| 1 | وش لهجة هذا النص: "والله الحين ما أقدر أجي، وش تبي؟" | detect_dialect | gulf, markers الحين / وش / تبي |
| 2 | اكتب 1250.50 ريال بالحروف للفاتورة | number_to_words | ألف ومئتان وخمسون ريالًا وخمسون هللةً |
| 3 | متى يبدأ رمضان 1447؟ | hijri_to_gregorian | 2026-02-18، الأربعاء |
| 4 | ابحث في demo-contracts عن الفسخ | search_folder | contract.md first: the query has no diacritics and an ال prefix; the file has both differences |

Cut each step to the tool-call card and the answer. End frame: `uvx nass-mcp` plus the repo URL.

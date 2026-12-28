# nass-mcp: Arabic text tools for any MCP client, with measured accuracy

[العربية](README.ar.md)

[![ci](https://github.com/iam-kyuubi/nass-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/iam-kyuubi/nass-mcp/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue) [![pypi](https://img.shields.io/pypi/v/nass-mcp)](https://pypi.org/project/nass-mcp/) ![license](https://img.shields.io/badge/license-MIT-green)

`nass` (نص) gives Claude Desktop, Cursor or any MCP client 10 Arabic text tools: normalization, diacritics removal, MSA/Egyptian/Gulf dialect detection, transliteration, Arabic-aware BM25 search over a local folder, Hijri↔Gregorian dates, numbers to words (with SAR/EGP/AED/KWD/BHD/OMR/QAR/JOD/SDG/MAD/IQD/USD) and text stats. It is pure Python, downloads no model and needs no API key. **Every tool that can be measured on public data has its number below, and CI recomputes it on each push.**

<!-- mcp-name: io.github.Cavendish02/nass-mcp -->

## Demo

```text
You:    وش لهجة هذا النص: "والله الحين ما أقدر أجي، وش تبي؟"
Claude: [detect_dialect] → gulf · markers: الحين، وش، تبي

You:    اكتب 1250.50 ريال بالحروف للفاتورة
Claude: [number_to_words] → ألف ومئتان وخمسون ريالًا وخمسون هللةً

You:    متى يبدأ رمضان 1447؟
Claude: [hijri_to_gregorian] → 2026-02-18، الأربعاء

You:    ابحث في مجلد العقود عن الفسخ
Claude: [search_folder] → contract.md: "يحق للطرف الأول فَسْخُ العقدِ عند الإخلال…"
```

GIF recording script: [docs/demo-script.md](docs/demo-script.md).

## Results

All numbers come from [`eval/results.md`](eval/results.md), which `python -m bench.run_all` generates. CI runs it with `--check` and fails if any number changes.

**detect_dialect** on [AOC-ALDi](https://huggingface.co/datasets/arbml/AOC_ALDi): reader comments where every annotator agreed, MSA / Egyptian / Gulf. The marker lists were tuned on the validation split only. The test split was run once, after tuning stopped.

| Split | n | Method | Macro-F1 | F1 MSA | F1 Egyptian | F1 Gulf |
| --- | --- | --- | --- | --- | --- | --- |
| dev (validation) | 6783 | nass-mcp rules | 0.686 | 0.973 | 0.697 | 0.389 |
| **hidden (test)** | 7298 | **nass-mcp rules** | **0.688** | 0.974 | 0.670 | 0.419 |
| hidden (test) | 7298 | majority class | 0.320 | 0.960 | 0.000 | 0.000 |

**search_folder pipeline** on [ARCD](https://huggingface.co/datasets/hsseinmz/arcd) validation: 702 questions, each must find its own paragraph among 234. The ranker is BM25 in every row; only the Arabic text processing changes.

| Pipeline | Recall@5 | MRR@10 |
| --- | --- | --- |
| raw tokens | 0.843 | 0.703 |
| + normalize | 0.899 | 0.770 |
| + stopwords | 0.897 | 0.769 |
| **+ prefix stripping (shipped)** | **0.917** | **0.793** |

**transliterate (Buckwalter)**: 69,351 Arabic words from ARCD round-trip with 1.0000 exact match. This checks that the implementation is lossless, nothing more.

Not benchmarked on a public dataset, and so not given a number: Hijri dates (wraps [`hijridate`](https://pypi.org/project/hijridate/), Umm al-Qura), number_to_words (hand-checked unit tests) and readable transliteration (no gold standard exists).

## How it works

```text
MCP client (Claude Desktop / Cursor)
        │  stdio (JSON-RPC)
        ▼
nass_mcp.server ── MCPServer, 10 tools with typed args and descriptions
        ├─ normalize.py  alef/yeh/teh-marbuta/hamza/digits/tatweel/stretching, each step a switch
        ├─ dialect.py    weighted marker lexicon + Egyptian م…ش and Gulf هال patterns, MSA by default
        ├─ search.py     .txt/.md → 120-word chunks → normalize + prefix strip → BM25
        ├─ translit.py   Buckwalter (reversible) and readable Latin
        ├─ dates.py      Umm al-Qura via hijridate
        └─ numbers.py    own Arabic number speller (dual, 3–10 plural, 11–99 accusative)
bench/  downloads the public parquet files, writes eval/results.{md,json}
```

## Engineering highlights

- **Numbers you can reproduce.** `bench/` pulls public Hugging Face parquet files, and CI fails the build if any number drifts from `eval/results.md`. The README numbers are copied from that file.
- **Dev/hidden discipline.** The dialect markers were tuned on AOC validation only. Hidden test macro-F1 (0.688) landed next to dev (0.686), which suggests the lexicon did not overfit.
- **Ablation, not a single score.** The retrieval table shows what each normalization step buys: normalization adds 5.6 points of recall@5 and prefix stripping 2.0 more.
- **Replaced a dependency when it was wrong.** `num2words` 0.5.14 writes 2000 as "ألفا" and splits "و عشرون". The own speller handles duals, the 3–10 plural, the 11–99 accusative and the construct state ("مئتا ألف"), with tests for each.
- **Tested as a real server.** One test launches the server over stdio and calls a tool through the MCP client, the way Claude Desktop does. CI also installs the built wheel with `uvx` and checks the MCP handshake.
- **Light.** Two runtime dependencies (`mcp`, `hijridate`), a 12 KB wheel, and no model download.

## What didn't work

- **Gulf F1 is 0.419 on hidden.** Many Gulf-labelled AOC comments contain no Gulf-specific word ("ماله خبره في المباريات الكبيره"), and some read as Egyptian or Levantine. A word list cannot see these. A trained classifier is the next step, measured on the same splits.
- **Stopword removal cost 0.002 recall@5** on ARCD (0.899 → 0.897). It stays in the shipped pipeline only because prefix stripping on top of it scored best. The two were not tested in the other order.
- **The first marker lists flagged MSA as dialect.** Words such as "لا", "هو", "يا", "نعم" and "اول" fired on MSA hundreds of times on dev. They were removed or down-weighted, and only on dev.
- **Counted-noun agreement for currencies** is simplified: it returns "واحد دينار" rather than "دينار واحد", and still uses masculine number forms for feminine subunits.
- **Levantine, Maghrebi and Iraqi are out of scope.** Such text is labelled MSA or the nearest of the three classes.

## Try it on Glama

[![nass-mcp on Glama](https://glama.ai/mcp/servers/iam-kyuubi/nass-mcp/badge)](https://glama.ai/mcp/servers/iam-kyuubi/nass-mcp)

The [Glama listing](https://glama.ai/mcp/servers/iam-kyuubi/nass-mcp) lets you browse the tools, check the server's quality score and test it online with the [MCP Inspector](https://glama.ai/mcp/inspector) before installing.

## Install

```bash
uvx nass-mcp
```

Listed on [PyPI](https://pypi.org/project/nass-mcp/) and the [official MCP registry](https://registry.modelcontextprotocol.io/v0/servers?search=nass-mcp) as `io.github.Cavendish02/nass-mcp`.

Claude Desktop (`claude_desktop_config.json`) or Cursor (`.cursor/mcp.json`):

```json
{ "mcpServers": { "nass": { "command": "uvx", "args": ["nass-mcp"] } } }
```

From source:

```bash
git clone https://github.com/iam-kyuubi/nass-mcp && cd nass-mcp
pip install -e ".[dev]" && pytest && python -m bench.run_all --check
```

## My role

I built it alone: the tool design, the normalization and dialect code (adapted from my earlier Arabic RAG work), the number speller, the benchmark harness and the CI gate.

## Contributing

Contributions are welcome, especially from native speakers of any Arabic dialect. Start with [CONTRIBUTING.md](CONTRIBUTING.md), the [good first issues](https://github.com/iam-kyuubi/nass-mcp/labels/good%20first%20issue) and the [roadmap](ROADMAP.md).

### Contributors

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<table>
  <tr>
    <td align="center"><a href="https://github.com/moaedsamer"><img src="https://avatars.githubusercontent.com/moaedsamer?s=80" width="80px;" alt=""/><br /><sub><b>moaedsamer</b></sub></a><br />💻 ⚠️</td>
    <td align="center"><a href="https://github.com/aaqilmohamedkt"><img src="https://avatars.githubusercontent.com/aaqilmohamedkt?s=80" width="80px;" alt=""/><br /><sub><b>aaqilmohamedkt</b></sub></a><br />💻 ⚠️</td>
  </tr>
</table>
<!-- ALL-CONTRIBUTORS-LIST:END -->

## Author

Mohammed Abdullah, Full-Stack & AI Engineer: I build AI features and measure whether they actually work. [GitHub](https://github.com/iam-kyuubi) · [Website](https://cavendish02.github.io)

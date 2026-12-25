# Contributing to nass-mcp

Thanks for helping. Arabic speakers who know a dialect well are the most useful contributors here, even with little Python.

## Quick start

```bash
git clone https://github.com/<you>/nass-mcp && cd nass-mcp
pip install -e ".[dev]"
pytest                          # unit + stdio server tests
ruff check .                    # lint
python -m bench.run_all --check # only if you changed dialect/search/translit
```

## Where to start

- Issues labelled [`good first issue`](https://github.com/iam-kyuubi/nass-mcp/labels/good%20first%20issue) are scoped to one file and come with the expected test.
- [`dialect-data`](https://github.com/iam-kyuubi/nass-mcp/labels/dialect-data) issues need native-speaker knowledge more than code.
- See [ROADMAP.md](ROADMAP.md) for bigger pieces. Comment on an issue before starting so two people don't do the same work.

## Rules that keep the numbers honest

1. **Never tune on the hidden test split.** Dialect markers are tuned on AOC *validation* only. If your change moves a number in `eval/results.md`, regenerate it with `python -m bench.run_all` and include the diff; CI fails otherwise.
2. **Every new marker word needs a reason**: a short note on which dialect uses it and that it is rare in MSA.
3. **Add a test** for each behaviour you add or fix (`tests/test_tools.py`).
4. Keep runtime dependencies at two (`mcp`, `hijridate`) unless discussed in an issue first.

## Pull requests

- One topic per PR, small is better. Fill in the PR template.
- Expect a first review within 48 hours. If I ask for changes and you're busy, say so; I can finish it and keep you as co-author.
- Write commit messages in English; comments and docstrings in English, examples may be Arabic.

## Recognition

Every merged contributor is listed in the README contributors section and in release notes.

## Code of conduct

Be kind and specific. Disagreements about dialects are normal: bring examples, not opinions about people.

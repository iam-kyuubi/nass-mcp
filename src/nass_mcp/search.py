"""Arabic-aware BM25 search over a folder of .txt / .md files."""

from __future__ import annotations

from pathlib import Path

from .bm25 import BM25
from .normalize import iter_token_spans, tokenize

EXTS = {".txt", ".md"}
MAX_FILES = 5000
MAX_BYTES = 2_000_000
CHUNK_WORDS = 120
SNIPPET_CHARS = 300


def _chunks(text: str, size: int = CHUNK_WORDS) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)] or [""]


def load_folder(folder: str | Path) -> list[tuple[str, str]]:
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"not a folder: {root}")
    docs: list[tuple[str, str]] = []
    files = [p for p in sorted(root.rglob("*")) if p.suffix.lower() in EXTS and p.is_file()]
    for p in files[:MAX_FILES]:
        if p.stat().st_size <= MAX_BYTES:
            text = p.read_text(encoding="utf-8", errors="replace")
            docs += [(str(p.relative_to(root)), c) for c in _chunks(text)]
    return docs


def _snippet(text: str, query_tokens: set[str], **tok) -> str:
    """Center a bounded excerpt on the first matching word in the original text."""
    if len(text) <= SNIPPET_CHARS:
        return text
    # Tokenize original word spans with the index's settings so normalization
    # does not shift the character offsets used to slice the source.
    for word in iter_token_spans(text, norm=tok.get("norm", True)):
        if query_tokens.isdisjoint(tokenize(word.group(), **tok)):
            continue
        center = (word.start() + word.end()) // 2
        start = max(0, min(center - SNIPPET_CHARS // 2, len(text) - SNIPPET_CHARS))
        end = start + SNIPPET_CHARS
        excerpt = text[start:end]
        if start:
            excerpt = "…" + excerpt[1:]
        if end < len(text):
            excerpt = excerpt[:-1] + "…"
        return excerpt
    return text[:SNIPPET_CHARS]


class Index:
    """BM25 over (name, text) chunks; build once, query many times."""

    def __init__(self, docs: list[tuple[str, str]], **tok):
        self.docs, self.tok = docs, tok
        self.bm25 = BM25([tokenize(text, **tok) for _, text in docs]) if docs else None

    def search(self, query: str, k: int = 5) -> list[dict]:
        if self.bm25 is None:
            return []
        query_tokens = tokenize(query, **self.tok)
        query_set = set(query_tokens)
        return [
            {
                "file": self.docs[i][0],
                "score": round(s, 3),
                "snippet": _snippet(self.docs[i][1], query_set, **self.tok),
            }
            for i, s in self.bm25.top_k(query_tokens, k)
        ]


def search_texts(docs: list[tuple[str, str]], query: str, k: int = 5, **tok) -> list[dict]:
    return Index(docs, **tok).search(query, k)


def search_folder(folder: str, query: str, k: int = 5) -> list[dict]:
    return search_texts(load_folder(folder), query, k)

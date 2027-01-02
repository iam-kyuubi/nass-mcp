"""Arabic-aware BM25 search over a folder of .txt / .md (and optional .docx) files."""

from __future__ import annotations

import io
import threading
import zipfile
from collections import OrderedDict
from pathlib import Path

from .bm25 import BM25
from .normalize import iter_token_spans, tokenize

EXTS = {".txt", ".md", ".docx"}
MAX_FILES = 5000
MAX_BYTES = 2_000_000
MAX_DOCX_BYTES = MAX_BYTES * 5
CHUNK_WORDS = 120
SNIPPET_CHARS = 300
CACHE_MAX_FOLDERS = 4

_FOLDER_CACHE: OrderedDict[Path, tuple[tuple[tuple[str, int, int], ...], Index]] = OrderedDict()
_FOLDER_CACHE_LOCK = threading.Lock()


def _chunks(text: str, size: int = CHUNK_WORDS) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)] or [""]


def _active_exts() -> set[str]:
    try:
        from docx import Document  # noqa: F401
    except ImportError:
        return EXTS - {".docx"}
    return EXTS


def _scan_folder(root: Path) -> tuple[list[Path], tuple[tuple[str, int, int], ...]]:
    if not root.is_dir():
        raise ValueError(f"not a folder: {root}")
    exts = _active_exts()
    files = [
        p
        for p in sorted(root.rglob("*"))
        if p.suffix.lower() in exts
        and not (p.suffix.lower() == ".docx" and p.name.startswith("~$"))
        and p.is_file()
    ][:MAX_FILES]
    sig = tuple((str(p.relative_to(root)), st.st_mtime_ns, st.st_size) for p in files for st in (p.stat(),))
    return files, sig


def _read_docx(path: Path) -> tuple[str | None, bool]:
    try:
        from docx import Document
    except ImportError:
        return None, False
    try:
        with path.open("rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return None, False
        # Stream every member so attacker-controlled ZIP file_size headers cannot bypass the cap.
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            total = 0
            for info in zf.infolist():
                with zf.open(info) as member:
                    while chunk := member.read(65_536):
                        total += len(chunk)
                        if total > MAX_DOCX_BYTES:
                            return None, False
        doc = Document(io.BytesIO(raw))
        return "\n".join(p.text for p in doc.paragraphs), False
    except OSError:
        return None, True
    except MemoryError:
        raise
    except Exception:
        return None, False


def _load_files(
    files: list[Path], sig: tuple[tuple[str, int, int], ...]
) -> tuple[list[tuple[str, str]], bool]:
    docs: list[tuple[str, str]] = []
    incomplete = False
    for p, (rel, _, size) in zip(files, sig, strict=True):
        if size <= MAX_BYTES:
            if p.suffix.lower() == ".docx":
                text, failed = _read_docx(p)
                if text is None:
                    incomplete = incomplete or failed
                    continue
            else:
                text = p.read_text(encoding="utf-8", errors="replace")
            docs += [(rel, c) for c in _chunks(text)]
    return docs, incomplete


def load_folder(folder: str | Path) -> list[tuple[str, str]]:
    root = Path(folder).expanduser().resolve()
    files, sig = _scan_folder(root)
    docs, _ = _load_files(files, sig)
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
    root = Path(folder).expanduser().resolve()
    files, sig = _scan_folder(root)
    with _FOLDER_CACHE_LOCK:
        cached = _FOLDER_CACHE.get(root)
        if cached is not None and cached[0] == sig:
            _FOLDER_CACHE.move_to_end(root)
            index = cached[1]
        else:
            index = None
    if index is None:
        docs, incomplete = _load_files(files, sig)
        index = Index(docs)
        if not incomplete:
            with _FOLDER_CACHE_LOCK:
                _FOLDER_CACHE[root] = (sig, index)
                _FOLDER_CACHE.move_to_end(root)
                while len(_FOLDER_CACHE) > CACHE_MAX_FOLDERS:
                    _FOLDER_CACHE.popitem(last=False)
    return index.search(query, k)

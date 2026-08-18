"""Knowledge corpus + TF-IDF retrieval for the grounded copilot.

The corpus is a set of platform fact documents (markdown) shipped under
``knowledge/``. At startup they are chunked, embedded with a TF-IDF vectorizer
(offline, no network), and cached on disk. Retrieval returns the top-k chunks
with source citations so every copilot answer can be traced to a document.
"""

from __future__ import annotations

import hashlib
import json
import logging
import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.llm.knowledge")

CHUNK_CHARS = 900
CHUNK_OVERLAP = 150


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    title: str
    section: str
    text: str
    chunk_id: str


def _chunk_markdown(doc_id: str, title: str, text: str) -> list[Chunk]:
    """Split a doc on headings, then into overlapping character chunks."""
    chunks: list[Chunk] = []
    section = "overview"
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if not body:
            return
        for start in range(0, len(body), CHUNK_CHARS - CHUNK_OVERLAP):
            piece = body[start : start + CHUNK_CHARS].strip()
            if not piece:
                continue
            cid = hashlib.sha1(f"{doc_id}:{section}:{start}".encode()).hexdigest()[:12]
            chunks.append(Chunk(doc_id, title, section, piece, cid))

    for line in text.splitlines():
        if line.startswith("#"):
            flush()
            buf = []
            section = line.lstrip("#").strip().lower() or "overview"
            continue
        buf.append(line)
    flush()
    return chunks


def load_corpus(knowledge_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    if not knowledge_dir.exists():
        return chunks
    for md in sorted(knowledge_dir.glob("*.md")):
        raw = md.read_text(encoding="utf-8")
        title = next(
            (line.lstrip("#").strip() for line in raw.splitlines() if line.startswith("#")), md.stem
        )
        chunks.extend(_chunk_markdown(md.stem, title, raw))
    return chunks


class KnowledgeIndex:
    """TF-IDF index over the corpus, cached to ``vector_dir``."""

    def __init__(self, settings: Settings = default_settings):
        self.settings = settings
        self.knowledge_dir = settings.data_dir.parent / "knowledge"
        self.cache = settings.vector_dir
        self.chunks: list[Chunk] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None

    def _cache_key(self) -> str:
        stamp = hashlib.sha1()
        for md in sorted(self.knowledge_dir.glob("*.md")) if self.knowledge_dir.exists() else []:
            stamp.update(md.read_bytes())
        return stamp.hexdigest()[:12]

    def build(self, force: bool = False) -> KnowledgeIndex:
        key = self._cache_key()
        model_path = self.cache / f"tfidf_{key}.pkl"
        chunks_path = self.cache / f"chunks_{key}.json"
        matrix_path = self.cache / f"matrix_{key}.npy"
        if not force and model_path.exists() and chunks_path.exists():
            self._vectorizer = pickle.loads(model_path.read_bytes())
            raw = json.loads(chunks_path.read_text(encoding="utf-8"))
            self.chunks = [Chunk(**c) for c in raw]
            if matrix_path.exists():
                self._matrix = np.load(matrix_path)
            else:
                self._matrix = self._vectorizer.transform([c.text for c in self.chunks])
            return self
        self.chunks = load_corpus(self.knowledge_dir)
        if not self.chunks:
            log.warning("Knowledge corpus is empty (%s)", self.knowledge_dir)
            return self
        self._vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
        )
        self._matrix = self._vectorizer.fit_transform([c.text for c in self.chunks])
        self.cache.mkdir(parents=True, exist_ok=True)
        model_path.write_bytes(pickle.dumps(self._vectorizer))
        chunks_path.write_text(
            json.dumps([c.__dict__ for c in self.chunks], indent=2), encoding="utf-8"
        )
        np.save(matrix_path, self._matrix.toarray())
        log.info(
            "Built knowledge index: %d chunks from %d docs",
            len(self.chunks),
            len({c.doc_id for c in self.chunks}),
        )
        return self

    def retrieve(self, query: str, top_k: int = 4, min_score: float = 0.05) -> list[dict]:
        if self._vectorizer is None or self._matrix is None:
            return []
        qv = self._vectorizer.transform([query])
        scores = (
            (self._matrix @ qv.T).toarray().ravel()
            if hasattr(self._matrix, "toarray")
            else (self._matrix @ qv.T).ravel()
        )
        scores = np.asarray(scores).ravel()
        order = np.argsort(scores)[::-1][:top_k]
        results = []
        for i in order:
            if scores[i] < min_score:
                continue
            c = self.chunks[i]
            results.append(
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "title": c.title,
                    "section": c.section,
                    "text": c.text,
                    "score": float(scores[i]),
                }
            )
        return results

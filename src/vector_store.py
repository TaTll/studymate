from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any

from src.config import CHROMA_DIR, EMBEDDING_MODEL, RERANK_CANDIDATES, RERANKER_MODEL, ensure_directories
from src.database import get_setting_value, list_chunks
from src.retrieval_modes import DEFAULT_RETRIEVAL_MODE, should_use_reranker


TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-zA-Z0-9_]+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def keyword_cosine_score(query_tokens: list[str], text: str) -> float:
    q = Counter(query_tokens)
    d = Counter(tokenize(text))
    if not q or not d:
        return 0.0
    overlap = set(q) & set(d)
    dot = sum(q[t] * d[t] for t in overlap)
    q_norm = math.sqrt(sum(v * v for v in q.values()))
    d_norm = math.sqrt(sum(v * v for v in d.values()))
    return dot / (q_norm * d_norm) if q_norm and d_norm else 0.0


def vector_dot_score(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


@lru_cache(maxsize=1)
def _load_embedding_model():
    from sentence_transformers import SentenceTransformer

    try:
        return SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)
    except Exception:
        return SentenceTransformer(EMBEDDING_MODEL)


def _encode_texts(texts: list[str]) -> list[list[float]]:
    model = _load_embedding_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return [[float(value) for value in embedding] for embedding in embeddings]


@lru_cache(maxsize=1)
def _load_reranker_model():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(RERANKER_MODEL, local_files_only=True)


def warm_up_models(use_reranker: bool = False) -> None:
    _load_embedding_model()
    if use_reranker:
        _load_reranker_model()


class LocalVectorStore:
    """Local retrieval layer: embedding recall, reranker sorting, keyword fallback."""

    def __init__(self) -> None:
        ensure_directories()
        self.index_path = CHROMA_DIR / "local_index.json"

    def index_exists(self) -> bool:
        return self.index_path.exists()

    def ensure_index_ready(self) -> None:
        self._load()

    def rebuild_from_sqlite(self) -> None:
        chunks = list_chunks()
        items = [
            {
                "id": str(chunk["id"]),
                "document_id": chunk["document_id"],
                "content": chunk["content"],
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
            }
            for chunk in chunks
        ]
        self._attach_embeddings(items)
        self._save(items)

    def search(self, query: str, top_k: int = 5, document_id: int | None = None, retrieval_mode: str | None = None) -> list[dict[str, Any]]:
        candidates = self._load()
        if document_id:
            candidates = [item for item in candidates if int(item.get("document_id", 0)) == int(document_id)]

        effective_mode = retrieval_mode or get_setting_value("retrieval_mode", DEFAULT_RETRIEVAL_MODE)
        reranker_enabled = should_use_reranker(effective_mode)
        try:
            rerank_candidates = int(get_setting_value("rerank_candidates", str(RERANK_CANDIDATES)))
        except ValueError:
            rerank_candidates = RERANK_CANDIDATES
        recall_k = max(top_k, rerank_candidates) if reranker_enabled else top_k
        embedding_hits = self._embedding_search(query, candidates, recall_k)
        if embedding_hits:
            if reranker_enabled:
                return self._rerank_hits(query, embedding_hits, top_k)
            return embedding_hits[:top_k]
        return self._keyword_search(query, candidates, top_k)

    def _embedding_search(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        embedded = [item for item in candidates if item.get("embedding_model") == EMBEDDING_MODEL and item.get("embedding")]
        if not embedded:
            return []
        try:
            query_embedding = _encode_texts([query])[0]
        except Exception:
            return []

        scored = []
        for item in embedded:
            score = vector_dot_score(query_embedding, item["embedding"])
            scored.append({self._public_field_key(key): value for key, value in item.items() if key != "embedding"} | {"score": round(score, 4), "retrieval_mode": "embedding"})
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    def _rerank_hits(self, query: str, hits: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        if not hits:
            return []
        try:
            reranker = _load_reranker_model()
            pairs = [[query, hit["content"]] for hit in hits]
            rerank_scores = reranker.predict(pairs)
        except Exception:
            return hits[:top_k]

        reranked = []
        for hit, rerank_score in zip(hits, rerank_scores):
            final_score = round(float(rerank_score), 4)
            reranked.append(
                {
                    **hit,
                    "embedding_score": hit.get("score"),
                    "score": final_score,
                    "rerank_score": final_score,
                    "retrieval_mode": "embedding+reranker",
                    "reranker_model": RERANKER_MODEL,
                }
            )
        reranked.sort(key=lambda item: item["rerank_score"], reverse=True)
        return reranked[:top_k]

    def _keyword_search(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_tokens = tokenize(query)
        scored = []
        for item in candidates:
            score = keyword_cosine_score(query_tokens, item["content"])
            if score > 0:
                scored.append({self._public_field_key(key): value for key, value in item.items() if key != "embedding"} | {"score": round(score, 4), "retrieval_mode": "keyword"})
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    def _attach_embeddings(self, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        try:
            embeddings = _encode_texts([item["content"] for item in items])
        except Exception:
            return
        for item, embedding in zip(items, embeddings):
            item["embedding"] = embedding
            item["embedding_model"] = EMBEDDING_MODEL

    def _load(self) -> list[dict[str, Any]]:
        if not self.index_path.exists():
            self.rebuild_from_sqlite()
        try:
            items = json.loads(self.index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        if any(item.get("embedding_model") != EMBEDDING_MODEL or not item.get("embedding") for item in items):
            self._attach_embeddings(items)
            self._save(items)
        return items

    def _save(self, items: list[dict[str, Any]]) -> None:
        self.index_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _public_field_key(key: str) -> str:
        return key


def get_vector_store() -> LocalVectorStore:
    return LocalVectorStore()

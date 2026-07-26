from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any

from src.config import CHROMA_DIR, DASHSCOPE_API_KEY, EMBEDDING_MODEL, RERANK_CANDIDATES, RERANKER_MODEL, ensure_directories
from src.database import get_setting_value, list_chunks
from src.retrieval_modes import DEFAULT_RETRIEVAL_MODE, should_use_reranker


def _embed_api_key() -> str:
    saved = get_setting_value("embedding_api_key", "").strip()
    return saved or DASHSCOPE_API_KEY


TOKEN_RE_CH = re.compile(r"[\u4e00-\u9fff]+")
TOKEN_RE_EN = re.compile(r"[a-zA-Z0-9_]+")
STOP_WORDS = {"的", "了", "是", "在", "和", "也", "就", "都", "而", "及", "与", "着", "或", "有", "为", "被", "从", "到", "让", "对",
              "哪些", "如何", "怎么", "为什么", "可以", "能够", "应该", "需要", "什么", "这个", "那个", "其中", "之间",
              "如果", "因为", "所以", "但是", "虽然", "不过", "然后", "并且", "而且", "或者",
              "用于", "通过", "进行", "使用", "具有", "包括", "主要", "重要", "相关", "不同", "存在", "一个",
              "我们", "你们", "他们", "这个", "那个", "一些", "这种", "一种", "其中", "其他"}


def _extract_chinese_ngrams(text: str, n: int = 2) -> list[str]:
    """Extract n-gram substrings from Chinese text blocks."""
    chinese_blocks = TOKEN_RE_CH.findall(text.lower())
    result = []
    for block in chinese_blocks:
        for i in range(len(block) - n + 1):
            result.append(block[i:i + n])
    return result


def tokenize(text: str) -> list[str]:
    """Tokenize with: English words + Chinese 2-gram substrings. Filters stop words."""
    tokens = [t.lower() for t in TOKEN_RE_EN.findall(text)]
    tokens.extend(_extract_chinese_ngrams(text, 2))
    return [t for t in tokens if t not in STOP_WORDS and len(t) > 1]


def keyword_match_ratio(query_tokens: list[str], text: str) -> float:
    """Fraction of query tokens found in the text. Favors exact term matches."""
    if not query_tokens:
        return 0.0
    text_lower = text.lower()
    matched = sum(1 for t in query_tokens if t in text_lower)
    return matched / len(query_tokens)


def _keywords_tf(query_tokens: list[str], text: str) -> dict:
    """Count how many times each query token appears in the text."""
    text_lower = text.lower()
    return {t: text_lower.count(t) for t in query_tokens}


def combined_keyword_score(query: str, query_tokens: list[str], text: str) -> float:
    """Hybrid keyword score: match ratio + phrase presence."""
    if not query_tokens:
        return 0.0
    match_ratio = keyword_match_ratio(query_tokens, text)
    query_lower = query.lower()
    text_lower = text.lower()
    # Boost if entire query or key sub-phrases appear verbatim
    phrase_bonus = 0.0
    if query_lower in text_lower:
        phrase_bonus = 1.0
    elif len(query_tokens) >= 3:
        # Check if big chunks of the query appear
        ngs = _extract_chinese_ngrams(query, 3)
        if ngs:
            phrase_bonus = sum(1 for ng in ngs if ng in text_lower) / len(ngs)
    return match_ratio * 0.5 + phrase_bonus * 0.5


def keyword_cosine_score(query_tokens: list[str], text: str) -> float:
    """Retained for keyword-only fallback mode."""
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


def _encode_texts_api(texts: list[str]) -> list[list[float]]:
    """Encode texts via DashScope text-embedding-v3 API. Batching up to 10 texts per call."""
    import requests
    BATCH = 10
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), BATCH):
        batch = texts[i:i + BATCH]
        resp = requests.post(
            "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding",
            headers={"Authorization": f"Bearer {_embed_api_key()}", "Content-Type": "application/json"},
            json={"model": "text-embedding-v3", "input": {"texts": batch}, "parameters": {"text_type": "document"}},
            timeout=60,
        )
        if resp.status_code == 429:
            import time
            time.sleep(2)
            resp = requests.post(
                "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding",
                headers={"Authorization": f"Bearer {_embed_api_key()}", "Content-Type": "application/json"},
                json={"model": "text-embedding-v3", "input": {"texts": batch}, "parameters": {"text_type": "document"}},
                timeout=60,
            )
        if not resp.ok:
            raise RuntimeError(f"Embedding API {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        for emb in data["output"]["embeddings"]:
            all_embeddings.append([float(v) for v in emb["embedding"]])
    return all_embeddings


def _encode_query_api(query: str) -> list[float]:
    """Encode a single query via DashScope API with query text_type."""
    import requests
    resp = requests.post(
        "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding",
        headers={"Authorization": f"Bearer {_embed_api_key()}", "Content-Type": "application/json"},
        json={"model": "text-embedding-v3", "input": {"texts": [query]}, "parameters": {"text_type": "query"}},
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"Embedding API {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    return [float(v) for v in data["output"]["embeddings"][0]["embedding"]]


@lru_cache(maxsize=1)
def _load_reranker_model():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANKER_MODEL, local_files_only=True)


def warm_up_models(use_reranker: bool = False) -> None:
    if use_reranker:
        _load_reranker_model()


class LocalVectorStore:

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
                hits = self._rerank_hits(query, embedding_hits, top_k)
            else:
                hits = embedding_hits[:top_k]
        else:
            hits = self._keyword_search(query, candidates, top_k)

        hits = self._expand_with_neighbors(hits, candidates, max_expand=6)
        return hits

    # -----------------------------------------------------------------------
    # Embedding search with hybrid keyword boosting
    # -----------------------------------------------------------------------

    def _embedding_search(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        embedded = [item for item in candidates if item.get("embedding_model") == EMBEDDING_MODEL and item.get("embedding")]
        if not embedded:
            return []
        try:
            query_embedding = _encode_query_api(query)
        except Exception:
            return []

        query_tokens = tokenize(query)
        scored = []
        for item in embedded:
            emb_score = vector_dot_score(query_embedding, item["embedding"])
            kw_score = combined_keyword_score(query, query_tokens, item["content"])
            hybrid_score = emb_score * 0.50 + kw_score * 0.50
            scored.append(
                {self._public_field_key(key): value for key, value in item.items() if key != "embedding"}
                | {
                    "score": round(hybrid_score, 4),
                    "embedding_score": round(emb_score, 4),
                    "keyword_score": round(kw_score, 4),
                    "retrieval_mode": "embedding+keyword",
                }
            )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    # -----------------------------------------------------------------------
    # Reranker
    # -----------------------------------------------------------------------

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
                    "score": final_score,
                    "rerank_score": final_score,
                    "retrieval_mode": "embedding+reranker",
                    "reranker_model": RERANKER_MODEL,
                }
            )
        reranked.sort(key=lambda item: item["rerank_score"], reverse=True)
        return reranked[:top_k]

    # -----------------------------------------------------------------------
    # Keyword fallback
    # -----------------------------------------------------------------------

    def _keyword_search(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_tokens = tokenize(query)
        scored = []
        for item in candidates:
            score = keyword_cosine_score(query_tokens, item["content"])
            if score > 0:
                scored.append(
                    {self._public_field_key(key): value for key, value in item.items() if key != "embedding"}
                    | {"score": round(score, 4), "retrieval_mode": "keyword"}
                )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    # -----------------------------------------------------------------------
    # Neighbor chunk expansion
    # -----------------------------------------------------------------------

    def _expand_with_neighbors(self, hits: list[dict[str, Any]], candidates: list[dict[str, Any]], max_expand: int = 6) -> list[dict[str, Any]]:
        if not hits:
            return hits

        existing_ids = {str(hit.get("id")) for hit in hits}
        expanded = list(hits)
        neighbor_count = 0

        for hit in hits:
            if neighbor_count >= max_expand:
                break
            doc_id = int(hit.get("document_id", 0))
            chunk_idx = int(hit.get("chunk_index", -1))
            if chunk_idx < 0:
                continue

            neighbors = [
                c for c in candidates
                if int(c.get("document_id", 0)) == doc_id
                and int(c.get("chunk_index", -1)) in (chunk_idx - 1, chunk_idx + 1)
                and str(c.get("id")) not in existing_ids
            ]
            for nb in neighbors:
                if neighbor_count >= max_expand:
                    break
                neighbor = {
                    self._public_field_key(key): value for key, value in nb.items() if key != "embedding"
                }
                neighbor["score"] = round(hit.get("score", 0) * 0.6, 4)
                neighbor["retrieval_mode"] = hit.get("retrieval_mode", "keyword")
                neighbor["is_neighbor"] = True
                neighbor["neighbor_of"] = hit.get("content", "")[:40]
                expanded.append(neighbor)
                existing_ids.add(str(neighbor.get("id")))
                neighbor_count += 1

        return expanded

    # -----------------------------------------------------------------------
    # Index management
    # -----------------------------------------------------------------------

    def _attach_embeddings(self, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        embeddings = _encode_texts_api([item["content"] for item in items])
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

from __future__ import annotations


RETRIEVAL_MODE_FAST = "快速模式"
RETRIEVAL_MODE_PRECISE = "精准模式"
DEFAULT_RETRIEVAL_MODE = RETRIEVAL_MODE_FAST

RETRIEVAL_MODE_DESCRIPTIONS = {
    RETRIEVAL_MODE_FAST: "仅使用 Embedding 检索，启动和问答更快，适合日常演示。",
    RETRIEVAL_MODE_PRECISE: "使用 Embedding 召回 + Reranker 重排，答案引用更准，但首次加载更慢。",
}


def should_use_reranker(mode: str) -> bool:
    return mode == RETRIEVAL_MODE_PRECISE

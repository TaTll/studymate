from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.database import add_card, get_document, list_chunks
from src.llm_client import LLMClient


MAX_DOCUMENT_CHARS_FOR_CARDS = 18000


@dataclass
class CardGenerationResult:
    card_ids: list[int]
    used_llm: bool
    message: str


def save_answer_as_card(question: str, answer: str, citations: list[dict[str, Any]]) -> int:
    title = _title_from_question(question)
    source = citations[0]["document_name"] if citations else "AI 问答"
    source_chunk = _safe_int(citations[0].get("id")) if citations else None
    explanation = answer[:500]
    return add_card(
        title=title,
        explanation=explanation,
        example="可以回到 AI 问答中的引用来源查看原文上下文。",
        review_question=f"请用自己的话回答：{question}",
        source_document=source,
        source_chunk=source_chunk,
        tags="AI 问答",
        generation_method="ai_answer",
    )


def generate_cards_from_document_result(document_id: int, limit: int = 6) -> CardGenerationResult:
    doc = get_document(document_id)
    if not doc:
        return CardGenerationResult([], False, "没有找到对应文档。")
    chunks = list_chunks(document_id)
    if not chunks:
        return CardGenerationResult([], False, "文档还没有可用于生成卡片的内容片段。")

    document_text = _build_document_context(chunks)
    draft_result = LLMClient().generate_card_drafts(doc["file_name"], document_text, limit=limit)
    if draft_result.cards:
        cards = []
        for index, draft in enumerate(draft_result.cards, start=1):
            source_chunk = chunks[min(index - 1, len(chunks) - 1)]["id"]
            cards.append(
                add_card(
                    title=draft["title"],
                    explanation=draft["explanation"],
                    example=draft.get("example", "") or f"可回到《{doc['file_name']}》中查找相关段落，结合上下文理解。",
                    review_question=draft.get("review_question", "") or f"{draft['title']} 的核心含义是什么？",
                    source_document=doc["file_name"],
                    source_chunk=source_chunk,
                    tags=draft.get("tags", "AI 提炼"),
                    generation_method="ai_document",
                )
            )
        return CardGenerationResult(cards, True, f"已由大模型理解文档后生成 {len(cards)} 张知识卡片。")

    return CardGenerationResult([], False, draft_result.error_message or "AI 没有返回可用知识卡片，请检查 API Key 后重试。")


def generate_cards_from_document(document_id: int, limit: int = 6) -> list[int]:
    return generate_cards_from_document_result(document_id, limit).card_ids


def _build_document_context(chunks: list[dict[str, Any]]) -> str:
    parts = []
    total = 0
    for chunk in chunks:
        content = str(chunk.get("content", "")).strip()
        if not content:
            continue
        header = f"[片段 {chunk.get('chunk_index', len(parts) + 1)}]"
        part = f"{header}\n{content}"
        if total + len(part) > MAX_DOCUMENT_CHARS_FOR_CARDS:
            remaining = MAX_DOCUMENT_CHARS_FOR_CARDS - total
            if remaining > 600:
                parts.append(part[:remaining])
            break
        parts.append(part)
        total += len(part)
    return "\n\n".join(parts)


def _title_from_question(question: str) -> str:
    clean = question.strip(" ?？。")
    return clean[:24] or "知识卡片"


def _safe_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

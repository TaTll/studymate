from __future__ import annotations

from typing import Any

from src.database import add_qa_record, fetch_one
from src.llm_client import LLMClient
from src.vector_store import get_vector_store


def answer_question(question: str, top_k: int = 5, document_id: int | None = None, retrieval_mode: str = "快速模式") -> dict[str, Any]:
    try:
        store = get_vector_store()
        hits = store.search(question, top_k=top_k, document_id=document_id, retrieval_mode=retrieval_mode)
        enriched = []
        for hit in hits:
            doc = fetch_one("SELECT file_name FROM documents WHERE id = ?", (hit["document_id"],))
            enriched.append({**hit, "document_name": doc["file_name"] if doc else "未知文档"})

        mode_text = enriched[0].get("retrieval_mode", retrieval_mode) if enriched else retrieval_mode

        llm_result = LLMClient().generate(question, enriched)
        if not llm_result.used_llm:
            return {
                "record_id": None,
                "answer": llm_result.error_message,
                "citations": [],
                "mode_text": mode_text,
                "used_llm": False,
                "error_message": llm_result.error_message,
            }
        record_id = add_qa_record(question, llm_result.answer, enriched)
        return {
            "record_id": record_id,
            "answer": llm_result.answer,
            "citations": enriched,
            "mode_text": mode_text,
            "used_llm": llm_result.used_llm,
            "error_message": llm_result.error_message,
        }
    except Exception as exc:
        message = str(exc).strip() or exc.__class__.__name__
        return {
            "record_id": None,
            "answer": f"AI 问答没有成功执行：{message[:180]}。请检查资料是否已完成解析，并确认设置页已填写有效 API Key。",
            "citations": [],
            "used_llm": False,
            "error_message": f"问答执行失败：{message[:180]}",
        }

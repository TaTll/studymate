from __future__ import annotations

from src.config import UPLOAD_DIR, ensure_directories
from src.database import add_card, add_chunks, add_document, fetch_one, update_document_status
from src.document_loader import detect_language
from src.text_splitter import split_pages


DEMO_TEXT = """
Retrieval-Augmented Generation, also known as RAG, is a method that combines information retrieval with text generation.
Instead of asking a language model to answer only from its internal parameters, the system first retrieves relevant passages from a knowledge base.
Then the language model generates an answer based on those passages.

对于大学生学习场景，RAG 的价值在于让 AI 回答能够引用自己的论文、课程笔记和复习资料。
当用户提问“这篇论文主要解决什么问题”时，系统会先检索相关段落，再生成带来源的解释。
这样可以降低大模型幻觉，也能帮助用户回到原文继续阅读。

Knowledge cards turn long documents into small review units. A useful card should include a concept, a short explanation, an example, and a review question.
"""


def ensure_demo_data() -> None:
    ensure_directories()
    existing = fetch_one("SELECT COUNT(*) AS c FROM documents")
    if existing and existing["c"] > 0:
        return

    sample_path = UPLOAD_DIR / "sample_rag_notes.md"
    sample_path.write_text(DEMO_TEXT, encoding="utf-8")
    doc_id = add_document("sample_rag_notes.md", sample_path, "Markdown", status="处理中")
    pages = [{"text": DEMO_TEXT, "page_number": None}]
    chunks = split_pages(pages, chunk_size=420, overlap=60)
    rows = []
    for chunk in chunks:
        vector_id = f"doc-{doc_id}-chunk-{chunk['chunk_index']}"
        rows.append({**chunk, "vector_id": vector_id})
    add_chunks(doc_id, rows)
    update_document_status(doc_id, "已完成", len(rows), detect_language(DEMO_TEXT))

    add_card(
        title="RAG",
        explanation="RAG 是一种先检索外部资料，再让大模型基于资料生成答案的方法。",
        example="用户问论文观点时，系统先找到论文相关段落，再生成回答。",
        review_question="RAG 为什么可以减少大模型幻觉？",
        source_document="sample_rag_notes.md",
        source_chunk=None,
        tags="AI 学习",
    )
    add_card(
        title="知识卡片",
        explanation="知识卡片把长文档拆成概念、解释、例子和复习问题，便于后续复习。",
        example="把一篇论文中的关键术语提取成一张可翻阅的卡片。",
        review_question="一张有效的知识卡片应该包含哪些内容？",
        source_document="sample_rag_notes.md",
        source_chunk=None,
        tags="复习方法",
    )

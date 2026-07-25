from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src import database
from src.config import TOP_K, UPLOAD_DIR
from src.document_loader import detect_language, load_document
from src.learning_agent import build_agent_workspace
from src.learning_modes import DEFAULT_LEARNING_MODE, get_learning_mode_settings, normalize_learning_mode
from src.llm_client import LLMClient
from src.question_recommender import recommend_questions
from src.rag_engine import answer_question
from src.retrieval_modes import DEFAULT_RETRIEVAL_MODE
from src.startup import run_startup_loader
from src.text_splitter import split_pages
from src.vector_store import get_vector_store

app = FastAPI(title="StudyMate AI")

STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
def on_startup() -> None:
    run_startup_loader()


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

@app.get("/api/stats")
def api_stats() -> JSONResponse:
    stats = database.get_stats()
    return JSONResponse(stats)


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

@app.get("/api/documents")
def api_list_documents() -> JSONResponse:
    docs = database.list_documents()
    return JSONResponse([{**d, "file_path": ""} for d in docs])


@app.post("/api/documents/upload")
def api_upload_document(file: UploadFile = File(...)) -> JSONResponse:
    if not file.filename:
        return JSONResponse({"ok": False, "error": "未提供文件名。"}, status_code=400)
    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".pdf", ".txt", ".md", ".markdown"}:
        return JSONResponse({"ok": False, "error": "暂不支持该文件格式，请上传 PDF、TXT 或 Markdown。"}, status_code=400)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    save_path = UPLOAD_DIR / file.filename
    save_path.write_bytes(file.file.read())

    doc_id = database.add_document(file.filename, save_path, suffix.replace(".", "").upper(), status="处理中")
    try:
        pages = load_document(save_path)
        all_text = "\n".join(p["text"] for p in pages)
        learning_mode = normalize_learning_mode(database.get_setting_value("learning_mode", DEFAULT_LEARNING_MODE))
        mode = get_learning_mode_settings(learning_mode)
        chunks = split_pages(pages, chunk_size=int(mode["chunk_size"]), overlap=int(mode["chunk_overlap"]))
        rows = [{"content": c["content"], "page_number": c.get("page_number"), "chunk_index": c["chunk_index"],
                 "vector_id": f"doc-{doc_id}-chunk-{c['chunk_index']}"} for c in chunks]
        database.add_chunks(doc_id, rows)
        database.update_document_status(doc_id, "已完成", len(rows), detect_language(all_text))
        get_vector_store().rebuild_from_sqlite()
        return JSONResponse({"ok": True, "doc_id": doc_id, "chunk_count": len(rows), "learning_mode": learning_mode})
    except Exception as exc:
        database.update_document_status(doc_id, "失败", 0, "unknown")
        return JSONResponse({"ok": False, "error": f"文档解析失败：{exc}"}, status_code=500)


@app.delete("/api/documents/{doc_id}")
def api_delete_document(doc_id: int) -> JSONResponse:
    ok = database.delete_document(doc_id)
    if ok:
        get_vector_store().rebuild_from_sqlite()
    return JSONResponse({"ok": ok})


# ---------------------------------------------------------------------------
# AI Q&A
# ---------------------------------------------------------------------------

@app.post("/api/query")
def api_query(payload: dict) -> JSONResponse:
    question = (payload.get("question") or "").strip()
    document_id = payload.get("document_id")
    top_k = payload.get("top_k", TOP_K)

    if not question:
        return JSONResponse({"ok": False, "error": "请输入问题。"}, status_code=400)

    result = answer_question(question, document_id=document_id, top_k=top_k)
    return JSONResponse({
        "ok": True,
        "answer": result.get("answer", ""),
        "citations": result.get("citations", []),
        "mode_text": result.get("mode_text", ""),
        "used_llm": result.get("used_llm", False),
        "error_message": result.get("error_message", ""),
    })


@app.get("/api/qa/recent")
def api_recent_qa(limit: int = 5) -> JSONResponse:
    records = database.list_qa_records(limit=limit)
    return JSONResponse(records)


@app.delete("/api/qa/{record_id}")
def api_delete_qa(record_id: int) -> JSONResponse:
    ok = database.delete_qa_record(record_id)
    return JSONResponse({"ok": ok})


# ---------------------------------------------------------------------------
# Recommend questions
# ---------------------------------------------------------------------------

@app.get("/api/questions/recommend")
def api_recommend_questions(document_id: int | None = None) -> JSONResponse:
    if document_id:
        chunks = database.list_chunks(document_id)
        doc = database.get_document(document_id)
        doc_name = doc["file_name"] if doc else ""
    else:
        chunks = database.list_chunks()
        doc_name = ""
    questions = recommend_questions(chunks, document_name=doc_name, limit=3)
    return JSONResponse(questions)


# ---------------------------------------------------------------------------
# Learning Agent
# ---------------------------------------------------------------------------

@app.post("/api/agent/build")
def api_build_agent(payload: dict) -> JSONResponse:
    document_id = payload.get("document_id")
    goal = payload.get("goal", "快速理解")
    try:
        doc = database.get_document(int(document_id))
        if not doc:
            return JSONResponse({"ok": False, "error": "未找到对应资料。"}, status_code=404)

        chunks = database.list_chunks(int(document_id))
        full_text = "\n\n".join(c["content"] for c in chunks)
        doc_name = str(doc.get("file_name") or "当前资料")

        llm = LLMClient()

        if goal == "快速理解":
            result = llm.summarize_document(full_text, doc_name)
            if result.used_llm and result.answer:
                return JSONResponse({
                    "ok": True,
                    "mode": "llm",
                    "document_name": doc_name,
                    "goal": goal,
                    "text": result.answer,
                    "key_points": [],
                })
            else:
                return JSONResponse({
                    "ok": True,
                    "mode": "fallback",
                    "document_name": doc_name,
                    "goal": goal,
                    "text": "未配置 API Key，无法使用大模型进行理解。请在设置页填写 DeepSeek API Key。",
                    "error": result.error_message,
                    "key_points": [],
                })

        elif goal == "考试复习":
            result = llm.extract_terminology(full_text, doc_name)
            if result.used_llm and result.answer:
                return JSONResponse({
                    "ok": True,
                    "mode": "llm",
                    "document_name": doc_name,
                    "goal": goal,
                    "text": result.answer,
                    "key_points": [],
                })
            else:
                return JSONResponse({
                    "ok": True,
                    "mode": "fallback",
                    "document_name": doc_name,
                    "goal": goal,
                    "text": "未配置 API Key，无法使用大模型进行复习分析。请在设置页填写 DeepSeek API Key。",
                    "error": result.error_message,
                    "key_points": [],
                })

        else:
            # 论文精读：保留原有 rule-based 逻辑
            workspace = build_agent_workspace(int(document_id), goal)
            return JSONResponse({
                "ok": True,
                "mode": "rule",
                "document_name": workspace.plan.document_name,
                "goal": workspace.plan.goal,
                "key_points": [{
                    "title": p.title,
                    "explanation": p.explanation,
                    "example": p.example,
                    "review_question": p.review_question,
                    "source_chunk": p.source_chunk,
                } for p in workspace.key_points],
                "reading_report": workspace.reading_report or {},
                "message": workspace.message,
            })

    except Exception as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

@app.get("/api/settings")
def api_get_settings() -> JSONResponse:
    keys = ["api_key", "model_name", "base_url", "learning_mode", "retrieval_mode", "top_k"]
    result = {}
    for key in keys:
        result[key] = database.get_setting_value(key, "")
    return JSONResponse(result)


@app.post("/api/settings")
def api_save_setting(payload: dict) -> JSONResponse:
    key = payload.get("key")
    value = payload.get("value", "")
    if not key:
        return JSONResponse({"ok": False, "error": "缺少 key"}, status_code=400)
    database.set_setting_value(key, str(value))
    return JSONResponse({"ok": True})


# ---------------------------------------------------------------------------
# Index rebuild
# ---------------------------------------------------------------------------

@app.post("/api/index/rebuild")
def api_rebuild_index() -> JSONResponse:
    try:
        get_vector_store().rebuild_from_sqlite()
        return JSONResponse({"ok": True})
    except Exception as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Static files (mounted AFTER all API routes)
# ---------------------------------------------------------------------------

app.mount("/css", StaticFiles(directory=STATIC_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=STATIC_DIR / "js"), name="js")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8520, reload=False)

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from src.config import DB_PATH, ensure_directories


LEGACY_LABELS = {
    "澶勭悊涓?": "处理中",
    "宸插畬鎴?": "已完成",
    "澶辫触": "失败",
    "鍏ㄩ儴": "全部",
    "鑰冪偣澶嶄範": "考点复习",
    "鏃ュ父鐞嗚В": "日常理解",
    "璇︾粏瑙ｈ?": "详细解读",
    "蹇€熸ā寮?": "快速模式",
    "绮惧噯妯″紡": "精准模式",
}


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_conn():
    ensure_directories()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    ensure_directories()
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'unknown',
                upload_time TEXT NOT NULL,
                process_status TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                page_number INTEGER,
                chunk_index INTEGER NOT NULL,
                vector_id TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id)
            );

            CREATE TABLE IF NOT EXISTS qa_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                cited_chunks TEXT NOT NULL,
                feedback TEXT,
                created_time TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        _normalize_legacy_labels(conn)


def _normalize_legacy_labels(conn: sqlite3.Connection) -> None:
    for old, new in LEGACY_LABELS.items():
        conn.execute("UPDATE documents SET process_status = ? WHERE process_status = ?", (new, old))
        conn.execute("UPDATE settings SET value = ? WHERE value = ?", (new, old))


def execute(query: str, params: Iterable[Any] = ()) -> None:
    with get_conn() as conn:
        conn.execute(query, tuple(params))


def fetch_all(query: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(query, tuple(params)).fetchall()


def fetch_one(query: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
    with get_conn() as conn:
        return conn.execute(query, tuple(params)).fetchone()


def add_document(file_name: str, file_path: Path, file_type: str, status: str = "处理中") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (file_name, file_path, file_type, language, upload_time, process_status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (file_name, str(file_path), file_type, "unknown", now(), status),
        )
        return int(cur.lastrowid)


def update_document_status(document_id: int, status: str, chunk_count: int = 0, language: str = "unknown") -> None:
    execute(
        """
        UPDATE documents
        SET process_status = ?, chunk_count = ?, language = ?
        WHERE id = ?
        """,
        (status, chunk_count, language, document_id),
    )


def add_chunks(document_id: int, chunks: list[dict[str, Any]]) -> None:
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO chunks (document_id, content, page_number, chunk_index, vector_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(document_id, item["content"], item.get("page_number"), item["chunk_index"], item["vector_id"]) for item in chunks],
        )


def list_documents() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM documents ORDER BY id DESC")
    result = []
    for row in rows:
        item = dict(row)
        item["card_count"] = 0
        result.append(item)
    return result


def list_chunks(document_id: int | None = None) -> list[dict[str, Any]]:
    if document_id:
        rows = fetch_all("SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index", (document_id,))
    else:
        rows = fetch_all("SELECT * FROM chunks ORDER BY id DESC")
    return [dict(row) for row in rows]


def get_document(document_id: int) -> dict[str, Any] | None:
    row = fetch_one("SELECT * FROM documents WHERE id = ?", (document_id,))
    return dict(row) if row else None


def delete_document(document_id: int, remove_file: bool = True) -> bool:
    document = get_document(document_id)
    if not document:
        return False

    with get_conn() as conn:
        conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    if remove_file:
        try:
            Path(str(document["file_path"])).unlink(missing_ok=True)
        except OSError:
            pass
    return True


def add_qa_record(question: str, answer: str, cited_chunks: list[dict[str, Any]]) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO qa_records (question, answer, cited_chunks, created_time)
            VALUES (?, ?, ?, ?)
            """,
            (question, answer, json.dumps(cited_chunks, ensure_ascii=False), now()),
        )
        return int(cur.lastrowid)


def list_qa_records(limit: int = 20) -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM qa_records ORDER BY id DESC LIMIT ?", (limit,))
    records = []
    for row in rows:
        item = dict(row)
        item["cited_chunks"] = json.loads(item["cited_chunks"] or "[]")
        records.append(item)
    return records


def delete_qa_record(record_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM qa_records WHERE id = ?", (record_id,))
        return cur.rowcount > 0


def get_stats() -> dict[str, int]:
    docs = fetch_one("SELECT COUNT(*) AS c FROM documents")
    chunks = fetch_one("SELECT COUNT(*) AS c FROM chunks")
    qa = fetch_one("SELECT COUNT(*) AS c FROM qa_records")
    return {
        "documents": int(docs["c"] if docs else 0),
        "agent_count": int(docs["c"] if docs else 0),
        "qa_count": int(qa["c"] if qa else 0),
        "chunk_count": int(chunks["c"] if chunks else 0),
    }


def get_setting_value(key: str, default: str) -> str:
    row = fetch_one("SELECT value FROM settings WHERE key = ?", (key,))
    return str(row["value"]) if row else default


def set_setting_value(key: str, value: str) -> None:
    execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )

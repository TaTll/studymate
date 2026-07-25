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
    "鏈涔?": "未复习",
    "涓嶇啛": "不熟",
    "妯＄硦": "模糊",
    "宸叉帉鎻?": "已掌握",
    "鍏ㄩ儴": "全部",
    "鑰冪偣澶嶄範": "考点复习",
    "鏃ュ父鐞嗚В": "日常理解",
    "璇︾粏瑙ｈ": "详细解读",
    "蹇€熸ā寮?": "快速模式",
    "绮惧噯妯″紡": "精准模式",
}

AI_CARD_METHODS = ("ai_document", "ai_answer", "ai_agent")
AI_CARD_METHODS_SQL = "'ai_document', 'ai_answer', 'ai_agent'"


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

            CREATE TABLE IF NOT EXISTS knowledge_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                explanation TEXT NOT NULL,
                example TEXT,
                review_question TEXT,
                source_document TEXT,
                source_chunk INTEGER,
                tags TEXT,
                generation_method TEXT NOT NULL DEFAULT 'manual',
                mastery_status TEXT NOT NULL DEFAULT '未复习',
                created_time TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS review_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_id INTEGER NOT NULL,
                review_time TEXT NOT NULL,
                feedback TEXT NOT NULL,
                next_priority INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY(card_id) REFERENCES knowledge_cards(id)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        _ensure_generation_method_column(conn)
        _mark_existing_ai_cards(conn)
        _delete_non_ai_cards(conn)
        _normalize_legacy_labels(conn)


def _ensure_generation_method_column(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(knowledge_cards)").fetchall()}
    if "generation_method" not in columns:
        conn.execute("ALTER TABLE knowledge_cards ADD COLUMN generation_method TEXT NOT NULL DEFAULT 'manual'")


def _mark_existing_ai_cards(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        UPDATE knowledge_cards
        SET generation_method = 'ai_document'
        WHERE generation_method = 'manual'
          AND (tags LIKE '%,%' OR tags LIKE '%，%')
          AND example NOT LIKE '在《%中，这个知识点出现在相关段落里，可结合原文理解。'
          AND review_question NOT LIKE title || ' 的核心含义是什么？'
        """
    )
    conn.execute(
        """
        UPDATE knowledge_cards
        SET generation_method = 'ai_answer'
        WHERE generation_method = 'manual'
          AND tags = 'AI 问答'
          AND explanation NOT LIKE '基于当前资料，和%'
        """
    )


def _delete_non_ai_cards(conn: sqlite3.Connection) -> None:
    conn.execute(
        f"""
        DELETE FROM review_logs
        WHERE card_id IN (
            SELECT id FROM knowledge_cards
            WHERE generation_method NOT IN ({AI_CARD_METHODS_SQL})
        )
        """
    )
    conn.execute(
        f"""
        DELETE FROM knowledge_cards
        WHERE generation_method NOT IN ({AI_CARD_METHODS_SQL})
        """
    )


def _normalize_legacy_labels(conn: sqlite3.Connection) -> None:
    for old, new in LEGACY_LABELS.items():
        conn.execute("UPDATE documents SET process_status = ? WHERE process_status = ?", (new, old))
        conn.execute("UPDATE knowledge_cards SET mastery_status = ? WHERE mastery_status = ?", (new, old))
        conn.execute("UPDATE settings SET value = ? WHERE value = ?", (new, old))
        conn.execute("UPDATE review_logs SET feedback = ? WHERE feedback = ?", (new, old))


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
    rows = fetch_all(
        f"""
        SELECT d.*, COALESCE(k.card_count, 0) AS card_count
        FROM documents d
        LEFT JOIN (
            SELECT source_document, COUNT(*) AS card_count
            FROM knowledge_cards
            WHERE generation_method IN ({AI_CARD_METHODS_SQL})
            GROUP BY source_document
        ) k ON k.source_document = d.file_name
        ORDER BY d.id DESC
        """
    )
    return [dict(row) for row in rows]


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
        card_rows = conn.execute(
            """
            SELECT id FROM knowledge_cards
            WHERE source_document = ?
              AND generation_method IN ({methods})
            """.format(methods=AI_CARD_METHODS_SQL),
            (document["file_name"],),
        ).fetchall()
        card_ids = [int(row["id"]) for row in card_rows]
        if card_ids:
            placeholders = ",".join("?" for _ in card_ids)
            conn.execute(f"DELETE FROM review_logs WHERE card_id IN ({placeholders})", card_ids)
            conn.execute(f"DELETE FROM knowledge_cards WHERE id IN ({placeholders})", card_ids)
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


def add_card(
    title: str,
    explanation: str,
    example: str = "",
    review_question: str = "",
    source_document: str = "",
    source_chunk: int | None = None,
    tags: str = "",
    mastery_status: str = "未复习",
    generation_method: str = "manual",
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO knowledge_cards
            (title, explanation, example, review_question, source_document, source_chunk, tags, generation_method, mastery_status, created_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, explanation, example, review_question, source_document, source_chunk, tags, generation_method, mastery_status, now()),
        )
        return int(cur.lastrowid)


def list_cards(status: str | None = None, keyword: str = "") -> list[dict[str, Any]]:
    query = "SELECT * FROM knowledge_cards"
    params: list[Any] = []
    clauses = [f"generation_method IN ({AI_CARD_METHODS_SQL})"]
    if status and status != "全部":
        clauses.append("mastery_status = ?")
        params.append(status)
    if keyword:
        clauses.append("(title LIKE ? OR explanation LIKE ? OR tags LIKE ?)")
        like = f"%{keyword}%"
        params.extend([like, like, like])
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"
    return [dict(row) for row in fetch_all(query, params)]


def update_card_status(card_id: int, status: str) -> None:
    execute("UPDATE knowledge_cards SET mastery_status = ? WHERE id = ?", (status, card_id))


def add_review_log(card_id: int, feedback: str, next_priority: int) -> None:
    execute(
        "INSERT INTO review_logs (card_id, review_time, feedback, next_priority) VALUES (?, ?, ?, ?)",
        (card_id, now(), feedback, next_priority),
    )


def get_stats() -> dict[str, int]:
    docs = fetch_one("SELECT COUNT(*) AS c FROM documents")
    cards = fetch_one(f"SELECT COUNT(*) AS c FROM knowledge_cards WHERE generation_method IN ({AI_CARD_METHODS_SQL})")
    due = fetch_one(f"SELECT COUNT(*) AS c FROM knowledge_cards WHERE generation_method IN ({AI_CARD_METHODS_SQL}) AND mastery_status != '已掌握'")
    mastered = fetch_one(f"SELECT COUNT(*) AS c FROM knowledge_cards WHERE generation_method IN ({AI_CARD_METHODS_SQL}) AND mastery_status = '已掌握'")
    return {
        "documents": int(docs["c"] if docs else 0),
        "cards": int(cards["c"] if cards else 0),
        "due": int(due["c"] if due else 0),
        "mastered": int(mastered["c"] if mastered else 0),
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


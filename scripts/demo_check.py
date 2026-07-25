r"""StudyMate AI 演示前的只读检查工具。

运行方式：
    .venv\Scripts\python.exe scripts\demo_check.py

该脚本不会调用大模型，也不会写入数据库，适合演示前快速确认核心数据已准备好。
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "data" / "studymate.db"


def count_rows(connection: sqlite3.Connection, table_name: str) -> int:
    return int(connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])


def main() -> int:
    if not DATABASE_PATH.exists():
        print("[失败] 未找到 data/studymate.db，请先启动一次应用。")
        return 1

    with sqlite3.connect(DATABASE_PATH) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        required_tables = {"documents", "chunks", "knowledge_cards", "settings"}
        missing_tables = required_tables - tables
        if missing_tables:
            print(f"[失败] 数据库缺少数据表：{', '.join(sorted(missing_tables))}")
            return 1

        documents = count_rows(connection, "documents")
        chunks = count_rows(connection, "chunks")
        cards = count_rows(connection, "knowledge_cards")

    print("StudyMate AI 演示就绪检查")
    print(f"[通过] 已导入资料：{documents} 份")
    print(f"[通过] 可检索片段：{chunks} 条")
    print(f"[通过] 知识卡片：{cards} 张")

    if documents == 0 or chunks == 0:
        print("[提示] 请先在资料库上传或处理一份资料，再进行 AI 问答演示。")
        return 1

    print("[通过] 可以演示：资料库 -> 学习 Agent -> 学习成果 -> 复习中心")
    return 0


if __name__ == "__main__":
    sys.exit(main())

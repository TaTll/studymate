import tempfile
import unittest
from pathlib import Path

from src import database


class DatabaseTest(unittest.TestCase):
    def test_delete_document_removes_document_chunks_cards_logs_and_file(self):
        original_db_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            database.DB_PATH = Path(tmpdir) / "studymate.db"
            upload = Path(tmpdir) / "notes.md"
            upload.write_text("# notes", encoding="utf-8")
            database.init_db()

            document_id = database.add_document("notes.md", upload, "MD", status="已完成")
            database.add_chunks(
                document_id,
                [{"content": "标题：notes", "page_number": None, "chunk_index": 0, "vector_id": "doc-1-chunk-0"}],
            )
            card_id = database.add_card(
                "RAG",
                "explanation",
                source_document="notes.md",
                generation_method="ai_agent",
            )
            database.add_review_log(card_id, "模糊", 2)

            deleted = database.delete_document(document_id)

            self.assertTrue(deleted)
            self.assertFalse(upload.exists())
            self.assertEqual(database.get_document(document_id), None)
            self.assertEqual(database.list_chunks(document_id), [])
            self.assertEqual(database.list_cards(), [])
            self.assertEqual(database.fetch_all("SELECT * FROM review_logs"), [])
        database.DB_PATH = original_db_path

    def test_delete_document_returns_false_when_missing(self):
        original_db_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            database.DB_PATH = Path(tmpdir) / "studymate.db"
            database.init_db()

            deleted = database.delete_document(999)

            self.assertFalse(deleted)
        database.DB_PATH = original_db_path

    def test_delete_qa_record_removes_only_selected_record(self):
        original_db_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            database.DB_PATH = Path(tmpdir) / "studymate.db"
            database.init_db()

            first_id = database.add_qa_record("first question", "first answer", [])
            second_id = database.add_qa_record("second question", "second answer", [])

            self.assertTrue(database.delete_qa_record(first_id))
            self.assertFalse(database.delete_qa_record(999))
            self.assertEqual([record["id"] for record in database.list_qa_records()], [second_id])
        database.DB_PATH = original_db_path


if __name__ == "__main__":
    unittest.main()

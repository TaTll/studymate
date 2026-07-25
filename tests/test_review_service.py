import tempfile
import unittest
from pathlib import Path

from src import database, review_service


class ReviewServiceTest(unittest.TestCase):
    def test_due_cards_excludes_mastered_cards(self):
        original_db_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            database.DB_PATH = Path(tmpdir) / "studymate.db"
            database.init_db()

            due_id = database.add_card(
                "待复习概念",
                "explanation",
                generation_method="ai_agent",
                mastery_status="未复习",
            )
            weak_id = database.add_card(
                "不熟概念",
                "explanation",
                generation_method="ai_agent",
                mastery_status="不熟",
            )
            database.add_card(
                "已掌握概念",
                "explanation",
                generation_method="ai_agent",
                mastery_status="已掌握",
            )

            due_cards = review_service.get_due_cards()

            self.assertEqual([card["id"] for card in due_cards], [weak_id, due_id])
        database.DB_PATH = original_db_path


if __name__ == "__main__":
    unittest.main()

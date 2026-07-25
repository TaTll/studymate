from __future__ import annotations

from src.database import add_review_log, list_cards, update_card_status


STATUS_PRIORITY = {
    "不会": ("不熟", 3),
    "模糊": ("模糊", 2),
    "记住了": ("已掌握", 1),
}


def get_due_cards(limit: int = 20) -> list[dict]:
    cards = [card for card in list_cards() if (card.get("mastery_status") or "未复习") != "已掌握"]
    priority = {"不熟": 0, "未复习": 1, "模糊": 2}
    cards.sort(key=lambda item: priority.get(item["mastery_status"], 9))
    return cards[:limit]


def review_card(card_id: int, feedback: str) -> None:
    status, next_priority = STATUS_PRIORITY.get(feedback, ("模糊", 2))
    update_card_status(card_id, status)
    add_review_log(card_id, feedback, next_priority)

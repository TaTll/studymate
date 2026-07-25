from __future__ import annotations

import re
from collections import Counter
from typing import Any


GENERIC_QUESTIONS = [
    "这份资料主要讲了什么？",
    "这份资料里最重要的概念有哪些？",
    "我应该优先追问哪些问题？",
]

STOPWORDS = {
    "包括",
    "研究",
    "发现",
    "指出",
    "需要",
    "同时",
    "提高",
    "影响",
    "能力",
    "要求",
    "资料",
    "问题",
    "结论",
    "学生",
}


def recommend_questions(chunks: list[dict[str, Any]], document_name: str = "", limit: int = 3) -> list[str]:
    if not chunks:
        return GENERIC_QUESTIONS[:limit]

    text = _build_context_text(chunks, document_name)
    topic = _extract_topic(document_name, text)
    keywords = _extract_keywords(text, limit=4)

    questions = [
        f"这份资料主要讨论了{topic}的哪些问题？",
        _question_from_keywords(keywords, topic),
        f"资料中的结论有哪些依据，和{topic}有什么关系？",
        f"如果用这份资料复习，最应该掌握{topic}里的哪些要点？",
    ]
    return _dedupe_questions(questions)[:limit]


def _build_context_text(chunks: list[dict[str, Any]], document_name: str) -> str:
    parts = [document_name]
    for chunk in chunks[:6]:
        content = str(chunk.get("content", "")).strip()
        if content:
            parts.append(content[:260])
    return "\n".join(parts)


def _extract_topic(document_name: str, text: str) -> str:
    clean_name = re.sub(r"\.(pdf|md|markdown|txt)$", "", document_name, flags=re.IGNORECASE)
    clean_name = re.sub(r"[_\-]+", " ", clean_name).strip()
    if clean_name:
        title = re.sub(r"^\d+\s*", "", clean_name)
        return title[:28]
    keywords = _extract_keywords(text, limit=2)
    return "、".join(keywords) if keywords else "当前资料"


def _extract_keywords(text: str, limit: int = 4) -> list[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9-]{1,24}|[\u4e00-\u9fff]{2,8}", text)
    counter: Counter[str] = Counter()
    for token in tokens:
        normalized = token.strip()
        if not normalized or normalized in STOPWORDS:
            continue
        if len(normalized) <= 1:
            continue
        counter[normalized] += 1
    ranked = sorted(counter.items(), key=lambda item: (item[1], len(item[0])), reverse=True)
    return [item[0] for item in ranked[:limit]]


def _question_from_keywords(keywords: list[str], topic: str) -> str:
    if len(keywords) >= 2:
        return f"{keywords[0]}和{keywords[1]}在这份资料中是什么关系？"
    if keywords:
        return f"{keywords[0]}为什么是理解{topic}的关键？"
    return f"理解{topic}时最容易忽略什么？"


def _dedupe_questions(questions: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for question in questions:
        cleaned = question.strip()
        if not cleaned.endswith("？"):
            cleaned += "？"
        if cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result

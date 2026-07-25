from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from src.database import add_card, get_document, list_chunks
from src.learning_skills import run_exam_review_skill, run_paper_reading_skill, run_quick_understanding_skill


GOAL_OPTIONS = ["快速理解", "考试复习", "论文精读"]


@dataclass
class AgentStep:
    name: str
    output: str
    status: str = "待确认"


@dataclass
class LearningPlan:
    document_id: int
    document_name: str
    goal: str
    steps: list[AgentStep]


@dataclass
class KeyPoint:
    title: str
    explanation: str
    example: str
    review_question: str
    source_chunk: int | None = None


@dataclass
class AgentWorkspace:
    plan: LearningPlan
    key_points: list[KeyPoint]
    message: str
    reading_report: dict[str, Any] | None = None


def normalize_goal(goal: str) -> str:
    goal = (goal or "").strip()
    return goal if goal in GOAL_OPTIONS else GOAL_OPTIONS[0]


def build_learning_plan(document: dict[str, Any], goal: str) -> LearningPlan:
    goal = normalize_goal(goal)
    document_name = str(document.get("file_name") or "当前资料")
    document_id = int(document.get("id") or 0)
    file_type = str(document.get("file_type") or "未知格式")
    chunk_count = int(document.get("chunk_count") or 0)

    if goal == "论文精读":
        paper_steps = run_paper_reading_skill(document, [], limit=0).steps
        return LearningPlan(
            document_id=document_id,
            document_name=document_name,
            goal=goal,
            steps=[AgentStep(step.name, step.output, step.status) for step in paper_steps],
        )
    if goal == "快速理解":
        quick_steps = run_quick_understanding_skill(document, [], limit=0).steps
        return LearningPlan(
            document_id=document_id,
            document_name=document_name,
            goal=goal,
            steps=[AgentStep(step.name, step.output, step.status) for step in quick_steps],
        )
    if goal == "考试复习":
        exam_steps = run_exam_review_skill(document, [], limit=0).steps
        return LearningPlan(
            document_id=document_id,
            document_name=document_name,
            goal=goal,
            steps=[AgentStep(step.name, step.output, step.status) for step in exam_steps],
        )

    goal_focus = {
        "快速理解": "先建立整体框架，再抓住 3-5 个关键概念。",
        "考试复习": "优先提炼可能出题的概念、定义、区别和应用题。",
        "论文精读": "重点梳理研究问题、方法、核心结论和可追问点。",
    }[goal]

    steps = [
        AgentStep("资料识别", f"识别《{document_name}》为 {file_type} 资料，已解析 {chunk_count} 个可检索片段。", "已完成"),
        AgentStep("学习目标", f"本轮目标是“{goal}”：{goal_focus}", "待确认"),
        AgentStep("学习计划", "按“整体理解 -> 核心知识点 -> 卡片沉淀 -> 自测复习”的顺序推进。", "待执行"),
        AgentStep("知识提取", "从资料片段中提取可复习的独立知识点，并保留来源片段。", "待执行"),
        AgentStep("复习安排", "将确认后的知识点保存为学习成果，后续进入复习中心标记掌握程度。", "待执行"),
    ]
    return LearningPlan(document_id=document_id, document_name=document_name, goal=goal, steps=steps)


def build_agent_workspace(document_id: int, goal: str, limit: int = 5) -> AgentWorkspace:
    document = get_document(document_id)
    if not document:
        empty_plan = LearningPlan(document_id=document_id, document_name="未知资料", goal=normalize_goal(goal), steps=[])
        return AgentWorkspace(empty_plan, [], "没有找到对应资料。")

    chunks = list_chunks(document_id)
    return build_workspace_from_parts(document, chunks, goal, limit=limit)


def build_workspace_from_parts(document: dict[str, Any], chunks: list[dict[str, Any]], goal: str, limit: int = 5) -> AgentWorkspace:
    plan = build_learning_plan(document, goal)
    if not chunks:
        return AgentWorkspace(plan, [], "这份资料还没有可用于 Agent 分析的片段，请先在资料库完成解析。")

    key_points = extract_key_points(document, chunks, goal, limit=limit)
    if not key_points:
        return AgentWorkspace(plan, [], "Agent 没有从资料中提取到足够清晰的知识点，可以换一份资料或补充内容。")
    reading_report = build_reading_report(document, chunks, goal, limit=limit)
    message = f"已生成学习计划，并提取 {len(key_points)} 个候选知识点。"
    if reading_report:
        message = f"已生成{reading_report.get('title', '学习报告')}，并提取 {len(key_points)} 个候选学习成果。"
    return AgentWorkspace(plan, key_points, message, reading_report=reading_report)


def build_reading_report(document: dict[str, Any], chunks: list[dict[str, Any]], goal: str, limit: int = 6) -> dict[str, Any] | None:
    if normalize_goal(goal) != "论文精读":
        if normalize_goal(goal) == "快速理解":
            return run_quick_understanding_skill(document, chunks, limit=limit).reading_report
        if normalize_goal(goal) == "考试复习":
            return run_exam_review_skill(document, chunks, limit=limit).reading_report
        return None
    return run_paper_reading_skill(document, chunks, limit=limit).reading_report


def extract_key_points(document: dict[str, Any], chunks: list[dict[str, Any]], goal: str, limit: int = 5) -> list[KeyPoint]:
    goal = normalize_goal(goal)
    if goal == "论文精读":
        paper_result = run_paper_reading_skill(document, chunks, limit=limit)
        return [
            KeyPoint(
                title=point.title,
                explanation=point.explanation,
                example=point.example,
                review_question=point.review_question,
                source_chunk=point.source_chunk,
            )
            for point in paper_result.key_points
        ]
    if goal == "快速理解":
        quick_result = run_quick_understanding_skill(document, chunks, limit=limit)
        return [
            KeyPoint(
                title=point.title,
                explanation=point.explanation,
                example=point.example,
                review_question=point.review_question,
                source_chunk=point.source_chunk,
            )
            for point in quick_result.key_points
        ]
    if goal == "考试复习":
        exam_result = run_exam_review_skill(document, chunks, limit=limit)
        return [
            KeyPoint(
                title=point.title,
                explanation=point.explanation,
                example=point.example,
                review_question=point.review_question,
                source_chunk=point.source_chunk,
            )
            for point in exam_result.key_points
        ]

    candidates: list[tuple[int, int | None, str]] = []
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        if not content:
            continue
        sentences = _split_sentences(content)
        if not sentences:
            sentences = [content[:180]]
        for sentence in sentences:
            score = _score_sentence(sentence, goal)
            if score > 0:
                candidates.append((score, _safe_int(chunk.get("id")), sentence))

    candidates.sort(key=lambda item: (item[0], len(item[2])), reverse=True)

    points: list[KeyPoint] = []
    seen_titles: set[str] = set()
    for _, source_chunk, sentence in candidates:
        title = _title_from_sentence(sentence)
        if not title or title in seen_titles:
            continue
        seen_titles.add(title)
        points.append(
            KeyPoint(
                title=title,
                explanation=_explanation_from_sentence(sentence, goal),
                example=f"可回到《{document.get('file_name', '当前资料')}》的相关片段，结合上下文理解这个知识点。",
                review_question=f"{title} 的核心含义是什么？",
                source_chunk=source_chunk,
            )
        )
        if len(points) >= limit:
            break
    return points


def save_key_points_as_cards(document_name: str, key_points: list[KeyPoint]) -> list[int]:
    card_ids: list[int] = []
    for point in key_points:
        card_ids.append(
            add_card(
                title=point.title,
                explanation=point.explanation,
                example=point.example,
                review_question=point.review_question,
                source_document=document_name,
                source_chunk=point.source_chunk,
                tags="学习 Agent",
                generation_method="ai_agent",
            )
        )
    return card_ids


def build_review_questions(key_points: list[KeyPoint], limit: int = 3) -> list[str]:
    return [point.review_question for point in key_points[:limit]]


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？；.!?])\s+|[。\n\r]+", text)
    return [_clean_text(part) for part in parts if 18 <= len(_clean_text(part)) <= 220]


def _score_sentence(sentence: str, goal: str) -> int:
    score = 1
    common_keywords = ["AI", "RAG", "Agent", "模型", "检索", "生成", "资料", "知识", "复习", "问题", "方法", "结论"]
    goal_keywords = {
        "快速理解": ["核心", "主要", "概念", "价值", "作用"],
        "考试复习": ["定义", "区别", "影响", "步骤", "原因", "问题", "复习"],
        "论文精读": ["研究", "方法", "结论", "问题", "证据", "实验"],
    }[goal]
    for keyword in common_keywords + goal_keywords:
        if keyword.lower() in sentence.lower():
            score += 2
    if 35 <= len(sentence) <= 160:
        score += 1
    return score


def _title_from_sentence(sentence: str) -> str:
    acronym = re.search(r"\b[A-Z][A-Z0-9-]{1,12}\b", sentence)
    if acronym:
        return acronym.group(0)
    english_term = re.search(r"\b[A-Za-z][A-Za-z0-9-]{2,24}\b", sentence)
    if english_term:
        return english_term.group(0)
    clean = re.sub(r"^(因此|所以|其中|当|如果|通过|系统|用户|资料|这个|一种)", "", sentence)
    clean = re.sub(r"[，,:：；。].*$", "", clean).strip()
    clean = re.sub(r"\s+", "", clean)
    return clean[:14] or "核心知识点"


def _explanation_from_sentence(sentence: str, goal: str) -> str:
    prefix = {
        "快速理解": "可以先这样理解：",
        "考试复习": "复习时需要重点掌握：",
        "论文精读": "精读时可以关注：",
    }[normalize_goal(goal)]
    sentence = sentence.rstrip("。；;")
    return f"{prefix}{sentence}。"


def _clean_text(value: Any) -> str:
    text = "" if value is None else str(value)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _safe_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

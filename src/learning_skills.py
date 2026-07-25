from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class SkillStep:
    name: str
    output: str
    status: str = "待执行"


@dataclass
class SkillKeyPoint:
    title: str
    explanation: str
    example: str
    review_question: str
    source_chunk: int | None = None


@dataclass
class SkillResult:
    steps: list[SkillStep]
    key_points: list[SkillKeyPoint]
    reading_report: dict[str, Any] | None = None


PAPER_SECTIONS = {
    "研究问题": ["abstract", "introduction", "research question", "problem", "motivation", "研究问题", "问题", "动机"],
    "方法思路": ["method", "approach", "pipeline", "framework", "model", "方法", "流程", "框架"],
    "证据与实验": ["experiment", "result", "evaluation", "baseline", "metric", "实验", "结果", "评估", "对比"],
    "核心贡献": ["contribution", "propose", "novel", "贡献", "提出", "创新"],
    "局限与追问": ["limitation", "future work", "discussion", "局限", "不足", "未来"],
}

QUICK_CONCEPT_KEYWORDS = ["RAG", "Agent", "Embedding", "Token", "模型", "检索", "引用", "知识卡片", "复习", "资料"]
EXAM_REVIEW_KEYWORDS = ["重点", "考点", "定义", "区别", "对比", "公式", "步骤", "原因", "易错", "应用题", "RAG", "Embedding", "向量检索"]
DEFINITION_MARKERS = ["定义", "概念", "是指", "指的是", "所谓", "通常指", "可以理解为", "称为", "内涵"]


def build_paper_reading_steps(document: dict[str, Any]) -> list[SkillStep]:
    name = str(document.get("file_name") or "当前论文")
    file_type = str(document.get("file_type") or "未知格式")
    chunk_count = int(document.get("chunk_count") or 0)
    return [
        SkillStep("论文识别", f"将《{name}》按论文精读路径处理；格式为 {file_type}，已解析 {chunk_count} 个片段。", "已完成"),
        SkillStep("元信息定位", "先定位标题、摘要、作者、年份、领域和论文类型，帮助建立阅读上下文。", "待确认"),
        SkillStep("研究问题", "从 Abstract / Introduction 中提取论文想解决的问题、动机和核心假设。", "待执行"),
        SkillStep("方法拆解", "拆解模型、框架、流程或实验设计，用学生能理解的话解释方法。", "待执行"),
        SkillStep("证据核对", "把论文的结论和实验、数据、基线或案例证据对应起来，避免只看摘要。", "待执行"),
        SkillStep("局限与追问", "标记论文局限、适用边界和后续可追问问题，形成精读后的主动思考。", "待执行"),
        SkillStep("知识沉淀", "把确认后的研究问题、方法和关键概念保存为学习成果，并进入复习中心。", "待执行"),
    ]


def run_paper_reading_skill(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 6) -> SkillResult:
    key_points = extract_paper_key_points(document, chunks, limit=limit)
    return SkillResult(
        steps=build_paper_reading_steps(document),
        key_points=key_points,
        reading_report=build_paper_reading_report(document, chunks, key_points),
    )


def build_quick_understanding_steps(document: dict[str, Any]) -> list[SkillStep]:
    name = str(document.get("file_name") or "当前资料")
    file_type = str(document.get("file_type") or "未知格式")
    chunk_count = int(document.get("chunk_count") or 0)
    return [
        SkillStep("资料识别", f"将《{name}》按快速理解路径处理；格式为 {file_type}，已解析 {chunk_count} 个片段。", "已完成"),
        SkillStep("整体摘要", "先用三句话建立资料的主题、用途和关键结论。", "待确认"),
        SkillStep("概念提取", "提取最影响理解的核心概念，并保留原文依据。", "待执行"),
        SkillStep("阅读路径", "给出先读什么、再读什么、最后追问什么的阅读顺序。", "待执行"),
        SkillStep("继续追问", "生成可继续问 AI 的问题，帮助用户把资料读深一层。", "待执行"),
        SkillStep("学习成果", "把确认后的核心概念保存为学习成果，后续可进入复习中心。", "待执行"),
    ]


def run_quick_understanding_skill(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 5) -> SkillResult:
    key_points = extract_quick_key_points(document, chunks, limit=limit)
    return SkillResult(
        steps=build_quick_understanding_steps(document),
        key_points=key_points,
        reading_report=build_quick_understanding_report(document, chunks, key_points),
    )


def build_exam_review_steps(document: dict[str, Any]) -> list[SkillStep]:
    name = str(document.get("file_name") or "当前资料")
    file_type = str(document.get("file_type") or "未知格式")
    chunk_count = int(document.get("chunk_count") or 0)
    return [
        SkillStep("资料识别", f"将《{name}》按期末复习路径处理；格式为 {file_type}，已解析 {chunk_count} 个片段。", "已完成"),
        SkillStep("考点提取", "优先提取定义、区别、步骤、原因和应用场景。", "待确认"),
        SkillStep("题型拆分", "把内容拆成定义题、对比题、应用题和易错点。", "待执行"),
        SkillStep("自测生成", "为高优先级考点生成主动回忆问题。", "待执行"),
        SkillStep("复习优先级", "按不会/易错/高频概念安排进入复习中心的顺序。", "待执行"),
        SkillStep("学习成果", "把确认后的考点保存为学习成果，后续按掌握状态复习。", "待执行"),
    ]


def run_exam_review_skill(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 6) -> SkillResult:
    key_points = extract_exam_key_points(document, chunks, limit=limit)
    return SkillResult(
        steps=build_exam_review_steps(document),
        key_points=key_points,
        reading_report=build_exam_review_report(document, chunks, key_points),
    )


def extract_exam_key_points(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 6) -> list[SkillKeyPoint]:
    candidates: list[tuple[int, int | None, str]] = []
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        sentences = _split_sentences(content)
        for index, sentence in enumerate(sentences):
            candidate_sentence = sentence
            if _needs_definition_context(sentence) and index + 1 < len(sentences):
                candidate_sentence = f"{sentence} {sentences[index + 1]}"
            score = _definition_sentence_score(candidate_sentence)
            if score <= 0:
                continue
            candidates.append((score, _safe_int(chunk.get("id")), candidate_sentence))
    candidates.sort(key=lambda item: (item[0], len(item[2])), reverse=True)

    points: list[SkillKeyPoint] = []
    seen: set[str] = set()
    for _, source_chunk, sentence in candidates:
        title = _definition_title(sentence)
        if not title or title in seen:
            continue
        seen.add(title)
        definition = _definition_explanation(title, sentence)
        points.append(
            SkillKeyPoint(
                title=title,
                explanation=definition,
                example=f"名词解释答题时，先写清“{title}是什么”，再补一句它在本文或课程中的作用。",
                review_question=f"{title}的定义是什么？",
                source_chunk=source_chunk,
            )
        )
        if len(points) >= limit:
            break
    return points


def build_exam_review_report(document: dict[str, Any], chunks: list[dict[str, Any]], key_points: list[SkillKeyPoint]) -> dict[str, Any]:
    exam_points = [f"{point.title}：{point.explanation}" for point in key_points]
    pitfalls = _collect_sentences_by_markers(chunks, ["易错", "误区", "注意", "不是"])
    quiz_questions = [point.review_question for point in key_points[:5]]
    return {
        "title": "期末复习报告",
        "basic_info": {
            "document_name": str(document.get("file_name") or "当前资料"),
            "file_type": str(document.get("file_type") or "未知格式"),
            "chunk_count": int(document.get("chunk_count") or len(chunks) or 0),
        },
        "exam_points": exam_points,
        "question_types": {
            "定义题": exam_points,
        },
        "pitfalls": pitfalls,
        "quiz_questions": quiz_questions,
        "review_priority": _review_priority(key_points, pitfalls),
    }


def extract_quick_key_points(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 5) -> list[SkillKeyPoint]:
    candidates: list[tuple[int, int | None, str]] = []
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        for sentence in _split_sentences(content):
            score = _quick_sentence_score(sentence)
            if score <= 0:
                continue
            candidates.append((score, _safe_int(chunk.get("id")), sentence))
    candidates.sort(key=lambda item: (item[0], len(item[2])), reverse=True)

    points: list[SkillKeyPoint] = []
    seen: set[str] = set()
    for _, source_chunk, sentence in candidates:
        title = _quick_title(sentence)
        if not title or title in seen:
            continue
        seen.add(title)
        points.append(
            SkillKeyPoint(
                title=title,
                explanation=f"可以先这样理解：{sentence.rstrip('。；;')}。",
                example=f"可回到《{document.get('file_name', '当前资料')}》的相关片段，结合上下文理解。",
                review_question=f"{title} 为什么是理解这份资料的关键？",
                source_chunk=source_chunk,
            )
        )
        if len(points) >= limit:
            break
    return points


def build_quick_understanding_report(document: dict[str, Any], chunks: list[dict[str, Any]], key_points: list[SkillKeyPoint]) -> dict[str, Any]:
    summary = _three_sentence_summary(chunks)
    concepts = [point.title for point in key_points]
    return {
        "title": "快速理解报告",
        "basic_info": {
            "document_name": str(document.get("file_name") or "当前资料"),
            "file_type": str(document.get("file_type") or "未知格式"),
            "chunk_count": int(document.get("chunk_count") or len(chunks) or 0),
        },
        "three_sentence_summary": summary,
        "core_concepts": concepts,
        "reading_order": [
            "先读整体摘要，确认这份资料在讲什么。",
            "再读核心概念，优先理解会影响后续阅读的术语。",
            "最后带着追问问题回到原文，核对关键结论和例子。",
        ],
        "follow_up_questions": _follow_up_questions(concepts),
    }


def extract_paper_key_points(document: dict[str, Any], chunks: list[dict[str, Any]], limit: int = 6) -> list[SkillKeyPoint]:
    points: list[SkillKeyPoint] = []
    for title in ["研究问题", "方法思路", "证据与实验", "核心贡献", "局限与追问"]:
        match = _find_section_sentence(chunks, PAPER_SECTIONS[title])
        if not match:
            continue
        source_chunk, sentence = match
        points.append(
            SkillKeyPoint(
                title=title,
                explanation=_paper_section_explanation(title, sentence, chunks),
                example=_paper_section_example(title, document),
                review_question=_review_question_for(title),
                source_chunk=source_chunk,
            )
        )
        if len(points) >= limit:
            break
    return points


def build_paper_reading_report(document: dict[str, Any], chunks: list[dict[str, Any]], key_points: list[SkillKeyPoint]) -> dict[str, Any]:
    sections = {point.title: point.explanation for point in key_points}
    reading_order = [
        "先读 Abstract 和 Introduction，确认研究问题和动机。",
        "再读 Method，把方法拆成输入、处理流程和输出。",
        "接着读 Experiments / Results，核对结论是否有证据支持。",
        "最后读 Discussion / Limitations，记录适用边界和可追问问题。",
    ]
    return {
        "title": "论文精读报告",
        "basic_info": {
            "document_name": str(document.get("file_name") or "当前论文"),
            "file_type": str(document.get("file_type") or "未知格式"),
            "chunk_count": int(document.get("chunk_count") or len(chunks) or 0),
        },
        "one_sentence_summary": _build_one_sentence_summary(sections),
        "one_sentence_detail": _build_one_sentence_detail(sections),
        "sections": sections,
        "formula_markdown": build_formula_markdown(chunks),
        "formula_notes": extract_formula_notes(chunks),
        "reading_order": reading_order,
        "self_checklist": [
            "我是否知道论文解决什么问题？",
            "我是否能用自己的话讲清楚方法流程？",
            "我是否知道哪些实验或证据支撑了主要结论？",
            "我是否标记了至少一个关键公式或核心模块？",
            "我是否知道论文的局限，以及读完后还可以追问什么？",
        ],
    }


def _build_one_sentence_summary(sections: dict[str, str]) -> str:
    research = sections.get("研究问题", "")
    contribution = sections.get("核心贡献", "")
    if research and contribution:
        return f"这篇论文围绕“{_summary_seed(research, 72)}”展开，可按“研究问题 -> 方法设计 -> 证据检验 -> 贡献与局限”理解。"
    if research:
        return f"这篇论文的精读入口是“{_summary_seed(research, 90)}”，再判断方法和证据是否支撑结论。"
    return "这篇论文需要先从研究问题、方法、实验和局限四个角度建立阅读框架。"


def _summary_seed(text: str, limit: int) -> str:
    text = _clean_text(text)
    text = re.sub(r"^(核心判断：|为什么重要：|精读时怎么拆：)", "", text)
    text = re.sub(r"这部分要先确认论文到底想回答什么问题。当前可抓住的线索是：", "", text)
    text = re.sub(r"。.*$", "", text)
    return _shorten(text, limit)


def _build_one_sentence_detail(sections: dict[str, str]) -> list[str]:
    detail: list[str] = []
    mapping = [
        ("研究问题", "它想回答什么"),
        ("方法思路", "它如何回答"),
        ("证据与实验", "它用什么支撑"),
        ("核心贡献", "它新增了什么"),
        ("局限与追问", "它还没解决什么"),
    ]
    for key, label in mapping:
        content = sections.get(key)
        if content:
            detail.append(f"{label}：{_shorten(content, 180)}")
    return detail


def _three_sentence_summary(chunks: list[dict[str, Any]]) -> list[str]:
    sentences: list[str] = []
    for chunk in chunks:
        for sentence in _split_sentences(_clean_text(chunk.get("content", ""))):
            if not _is_content_sentence(sentence):
                continue
            if sentence not in sentences:
                sentences.append(sentence.rstrip("。；;") + "。")
            if len(sentences) >= 3:
                return sentences
    while len(sentences) < 3:
        fallback = [
            "这份资料需要先建立整体主题，再进入概念和细节。",
            "建议优先理解反复出现的关键词和核心结论。",
            "读完摘要后，可以带着追问回到原文核对依据。",
        ][len(sentences)]
        sentences.append(fallback)
    return sentences


def _quick_sentence_score(sentence: str) -> int:
    score = 0
    for keyword in QUICK_CONCEPT_KEYWORDS:
        if keyword.lower() in sentence.lower():
            score += 3
    if 35 <= len(sentence) <= 180:
        score += 1
    return score


def _quick_title(sentence: str) -> str:
    for keyword in QUICK_CONCEPT_KEYWORDS:
        if keyword.lower() in sentence.lower():
            return keyword
    acronym = re.search(r"\b[A-Z][A-Z0-9-]{1,12}\b", sentence)
    if acronym:
        return acronym.group(0)
    clean = re.sub(r"[，,:：；。].*$", "", sentence).strip()
    clean = re.sub(r"\s+", "", clean)
    return clean[:14] or "核心概念"


def _follow_up_questions(concepts: list[str]) -> list[str]:
    if concepts:
        return [f"{concept} 在这份资料中具体起什么作用？" for concept in concepts[:3]]
    return [
        "这份资料最核心的结论是什么？",
        "哪些概念需要先理解，才能继续读后面的内容？",
        "我应该回到原文重点核对哪些段落？",
    ]


def _exam_sentence_score(sentence: str) -> int:
    score = 0
    for keyword in EXAM_REVIEW_KEYWORDS:
        if keyword.lower() in sentence.lower():
            score += 3
    if 18 <= len(sentence) <= 180:
        score += 1
    return score


def _definition_sentence_score(sentence: str) -> int:
    if not any(marker.lower() in sentence.lower() for marker in DEFINITION_MARKERS):
        return 0
    score = 4
    if any(keyword.lower() in sentence.lower() for keyword in EXAM_REVIEW_KEYWORDS):
        score += 2
    if 12 <= len(sentence) <= 220:
        score += 1
    return score


def _definition_title(sentence: str) -> str:
    clean = re.sub(r"^(重点|考点|定义题|名词解释)[：:]\s*", "", sentence).strip()
    known_terms = ["RAG", "Embedding", "向量检索", "关键词检索", "知识卡片", "Agent", "Token", "大数据"]
    for term in known_terms:
        if term.lower() in clean.lower() and any(marker in clean for marker in DEFINITION_MARKERS):
            return term

    patterns = [
        r"[“\"']([^”\"']{2,24})[”\"']\s*(?:的)?(?:定义|概念)",
        r"(?:定义|界定)[“\"']?([^”\"'，。；;、（）()]{2,24})",
        r"([\u4e00-\u9fffA-Za-z0-9（）()·\- ]{2,24})\s*(?:的)?(?:定义|概念)?(?:是指|指的是|通常指|可以理解为|称为|是)",
    ]
    for pattern in patterns:
        match = re.search(pattern, clean)
        if not match:
            continue
        title = re.sub(r"\s+", "", match.group(1)).strip(" ：:，,。；;“”\"'")
        title = re.sub(r"^(本文|资料|它|其|所谓|首先需要清晰地定义)", "", title)
        if 2 <= len(title) <= 18:
            return title
    return _exam_title(clean)


def _needs_definition_context(sentence: str) -> bool:
    return "定义" in sentence and not any(marker in sentence for marker in ["是指", "指的是", "通常指", "可以理解为", "称为"])


def _definition_explanation(title: str, sentence: str) -> str:
    clean = re.sub(r"^(重点|考点|定义题|名词解释)[：:]\s*", "", sentence).strip()
    clean = clean.rstrip("。；;") + "。"
    clean = re.sub(rf"^.*?定义[“\"']?{re.escape(title)}[”\"']?\s*", "", clean).strip(" ：:，,。")
    if f"定义“{title}”" in clean and "。" in clean:
        clean = clean.split("。", 1)[1].strip()
    if f'定义"{title}"' in clean and "。" in clean:
        clean = clean.split("。", 1)[1].strip()
    prefixes = [
        rf"^{re.escape(title)}\s*的定义是",
        rf"^{re.escape(title)}\s*是指",
        rf"^{re.escape(title)}\s*指的是",
        rf"^本文首先需要清晰地定义[“\"']?{re.escape(title)}[”\"']?[：:，,]?",
    ]
    for pattern in prefixes:
        clean = re.sub(pattern, "", clean).strip(" ：:，,")
    if clean.startswith(title):
        clean = clean[len(title):].strip(" 的是指：:，,")
    return clean or sentence.rstrip("。；;") + "。"


def _exam_title(sentence: str) -> str:
    for keyword in ["RAG", "Embedding", "向量检索", "关键词检索", "知识卡片", "Agent"]:
        if keyword.lower() in sentence.lower():
            return keyword
    if "定义" in sentence:
        return "定义考点"
    if "对比" in sentence or "区别" in sentence:
        return "对比考点"
    if "易错" in sentence:
        return "易错点"
    if "应用题" in sentence or "如果" in sentence:
        return "应用题"
    clean = re.sub(r"^(重点|考点|易错点|对比题|应用题)[：:]", "", sentence)
    clean = re.sub(r"[，,:：；。].*$", "", clean).strip()
    clean = re.sub(r"\s+", "", clean)
    return clean[:14] or "复习考点"


def _exam_question(title: str, sentence: str) -> str:
    if "对比" in sentence or "区别" in sentence:
        return f"{title} 和相关概念的区别是什么？"
    if "应用题" in sentence or "如果" in sentence:
        return f"遇到应用场景时，如何使用 {title} 解决问题？"
    if "易错" in sentence or "不是" in sentence:
        return f"{title} 最容易混淆的地方是什么？"
    return f"{title} 的定义、作用和典型考法是什么？"


def _collect_sentences_by_markers(chunks: list[dict[str, Any]], markers: list[str], limit: int = 4) -> list[str]:
    items: list[str] = []
    for chunk in chunks:
        for sentence in _split_sentences(_clean_text(chunk.get("content", ""))):
            if any(marker.lower() in sentence.lower() for marker in markers):
                items.append(sentence.rstrip("。；;") + "。")
            if len(items) >= limit:
                return items
    return items


def _review_priority(key_points: list[SkillKeyPoint], pitfalls: list[str]) -> list[str]:
    priority = []
    if pitfalls:
        priority.append("优先复习易错点，因为它们最容易在考试中造成失分。")
    if key_points:
        priority.append(f"优先复习 {key_points[0].title}，并用主动回忆回答对应自测题。")
    priority.append("将不会/模糊的学习成果放入复习中心，按掌握状态循环复习。")
    return priority


def extract_formula_notes(chunks: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        if not _looks_like_formula(content):
            continue
        formula = _extract_formula_expression(content)
        if not formula:
            continue
        notes.append(
            {
                "formula": formula,
                "variables": _extract_formula_variables(formula, content),
                "source_text": _shorten(content, 260),
            }
        )
        if len(notes) >= limit:
            break
    return notes


def build_formula_markdown(chunks: list[dict[str, Any]], limit: int = 3) -> str:
    items: list[str] = []
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        if not _looks_like_formula(content):
            continue
        formula = _extract_formula_expression(content)
        if not formula:
            continue
        latex_formula = _formula_to_latex(formula)
        variables = _extract_formula_variables(formula, content)
        lines = [f"### {len(items) + 1}. 核心公式", "", "$$", latex_formula, "$$", ""]
        if variables:
            lines.append("**符号说明**")
            for name, meaning in variables.items():
                lines.append(f"- `${_formula_token_to_latex(name)}`：{meaning}")
            lines.append("")
        lines.extend(["**用途说明**", _formula_usage_hint(content), ""])
        items.append("\n".join(lines))
        if len(items) >= limit:
            break
    if not items:
        return ""
    return "## 关键公式整理\n\n" + "\n\n".join(items)


def _formula_usage_hint(source_text: str) -> str:
    text = _shorten(source_text, 180)
    return f"这条公式用于说明模型或实证设定中的关键关系；读公式时重点看被解释对象、核心变量和控制项如何共同影响结论。相关上下文：{text}"


def _formula_token_to_latex(token: str) -> str:
    return _formula_to_latex(token)


def _looks_like_formula(text: str) -> bool:
    if not text:
        return False
    formula_markers = ["=", "\\", "$", "lambda", "alpha", "beta", "loss", "objective", "function", "公式", "目标函数", "损失"]
    marker_hits = sum(1 for marker in formula_markers if marker.lower() in text.lower())
    has_math_symbol = bool(re.search(r"[A-Za-z]_\w+|[A-Za-z]\s*=\s*|[+\-*/∑Σλ]", text))
    return marker_hits >= 1 and has_math_symbol


def _shorten(text: str, limit: int) -> str:
    text = _clean_text(text)
    return text[: limit - 1].rstrip() + "…" if len(text) > limit else text


def _find_section_sentence(chunks: list[dict[str, Any]], keywords: list[str]) -> tuple[int | None, str] | None:
    best: tuple[int, int | None, str] | None = None
    for chunk in chunks:
        content = _clean_text(chunk.get("content", ""))
        if not content:
            continue
        for sentence in _split_sentences(content):
            score = sum(_keyword_weight(keyword) for keyword in keywords if keyword.lower() in sentence.lower())
            if score <= 0:
                continue
            source_chunk = _safe_int(chunk.get("id"))
            candidate = (score, source_chunk, sentence)
            if not best or candidate[0] > best[0]:
                best = candidate
    if not best:
        return None
    return best[1], best[2]


def _keyword_weight(keyword: str) -> int:
    strong_keywords = {
        "research question",
        "method",
        "approach",
        "experiment",
        "result",
        "contribution",
        "limitation",
        "研究问题",
        "方法",
        "实验",
        "结果",
        "贡献",
        "局限",
    }
    return 3 if keyword.lower() in strong_keywords else 1


def _student_friendly_explanation(title: str, sentence: str) -> str:
    sentence = sentence.rstrip("。；;")
    prefixes = {
        "研究问题": "这篇论文需要先看懂它想回答什么问题：",
        "方法思路": "方法部分可以拆成“它先做什么、再做什么、为什么这样做”：",
        "证据与实验": "读实验时要检查结论是否真的有证据支撑：",
        "核心贡献": "贡献部分要分清楚作者真正新增了什么：",
        "局限与追问": "精读时不要只看结论，也要记录它没有解决什么：",
    }
    return f"{prefixes[title]}{sentence}。"


def _paper_section_explanation(title: str, sentence: str, chunks: list[dict[str, Any]]) -> str:
    sentence = sentence.rstrip("。；;")
    supporting = _supporting_sentences(title, sentence, chunks)
    if title == "研究问题":
        lines = [
            f"核心判断：这部分要先确认论文到底想回答什么问题。当前可抓住的线索是：{sentence}。",
            "为什么重要：如果研究问题没有先看清，后面的模型、变量和实验都会变成孤立信息，很难判断作者是在证明什么。",
            "精读时怎么拆：先找论文讨论的对象，再找它关心的因果关系或机制，最后确认作者为什么认为这个问题值得研究。",
        ]
    elif title == "方法思路":
        lines = [
            f"核心判断：方法部分不能只记方法名，而要拆成步骤。当前可抓住的线索是：{sentence}。",
            "它先做什么：先确定被解释变量、核心解释变量和样本范围。",
            "再做什么：再用回归、工具变量、分组检验或稳健性检验去验证关系是否成立。",
            "为什么这样做：方法设计通常是为了解决识别、内生性、遗漏变量或结论稳健性问题。",
        ]
    elif title == "证据与实验":
        lines = [
            f"核心判断：实验和结果部分要看证据链，而不是只看作者说结论成立。当前可抓住的线索是：{sentence}。",
            "应该检查什么：看主要回归是否支持核心假设，稳健性检验是否改变结论，异质性分析是否解释了边界条件。",
            "读完要能回答：哪些证据直接支撑主结论，哪些只是补充说明，哪些地方仍可能存在替代解释。",
        ]
    elif title == "核心贡献":
        lines = [
            f"核心判断：贡献部分要区分作者真正新增的东西和普通背景描述。当前可抓住的线索是：{sentence}。",
            "可以从三层看：第一，是否提出了新的度量或数据；第二，是否验证了新的关系或机制；第三，是否拓展了已有研究的适用场景。",
            "判断标准：如果去掉这部分，论文相对已有研究还剩什么差异，这就是贡献是否成立的关键。",
        ]
    else:
        lines = [
            f"核心判断：局限部分要记录论文没有解决什么，而不是只接受结论。当前可抓住的线索是：{sentence}。",
            "需要追问什么：样本是否有限、变量度量是否粗糙、识别策略是否仍有争议、结论能否推广到其他场景。",
            "读完后的价值：这些局限可以转化成后续研究问题，也能帮助判断论文结论的边界。",
        ]
    for item in supporting[:2]:
        lines.append(f"补充线索：{item.rstrip('。；;')}。")
    return "\n\n".join(lines)


def _supporting_sentences(title: str, anchor: str, chunks: list[dict[str, Any]], limit: int = 2) -> list[str]:
    keywords = PAPER_SECTIONS.get(title, [])
    scored: list[tuple[int, str]] = []
    anchor_clean = _clean_text(anchor)
    for chunk in chunks:
        for sentence in _split_sentences(_clean_text(chunk.get("content", ""))):
            if sentence == anchor_clean:
                continue
            score = sum(1 for keyword in keywords if keyword.lower() in sentence.lower())
            if score > 0:
                scored.append((score, sentence))
    scored.sort(key=lambda item: (item[0], len(item[1])), reverse=True)
    result: list[str] = []
    seen: set[str] = set()
    for _, sentence in scored:
        if sentence in seen:
            continue
        seen.add(sentence)
        result.append(sentence)
        if len(result) >= limit:
            break
    return result


def _paper_section_example(title: str, document: dict[str, Any]) -> str:
    name = document.get("file_name", "当前论文")
    examples = {
        "研究问题": f"回到《{name}》的引言部分，找出作者提出问题、说明研究缺口和交代研究对象的段落。",
        "方法思路": f"回到《{name}》的方法或模型设定部分，把变量、样本、模型和识别策略分开记录。",
        "证据与实验": f"回到《{name}》的实证结果部分，把主回归、稳健性检验和异质性分析分别对应到结论。",
        "核心贡献": f"回到《{name}》的创新点或贡献段落，判断作者新增的是数据、方法、机制还是应用场景。",
        "局限与追问": f"回到《{name}》的讨论、结论或稳健性部分，记录结论不能覆盖的场景和还能继续追问的问题。",
    }
    return examples.get(title, f"回到《{name}》中对应段落，结合上下文复核这个判断。")


def _review_question_for(title: str) -> str:
    return {
        "研究问题": "这篇论文试图解决的核心研究问题是什么？",
        "方法思路": "论文的方法流程可以拆成哪几个关键步骤？",
        "证据与实验": "论文用哪些实验或证据支撑它的主要结论？",
        "核心贡献": "这篇论文相对已有工作真正新增了什么？",
        "局限与追问": "这篇论文的局限是什么，读完后还可以追问什么？",
    }[title]


def _split_sentences(text: str) -> list[str]:
    text = text.replace("\n", "。")
    parts = re.split(r"(?<=[。！？；.!?])\s+|[。\n\r]+", text)
    return [_clean_text(part) for part in parts if 18 <= len(_clean_text(part)) <= 260]


def _is_content_sentence(sentence: str) -> bool:
    if not sentence:
        return False
    noisy_markers = ["###", "|", "概念 / 说明", "执行-生成图表", "---"]
    if any(marker in sentence for marker in noisy_markers):
        return False
    cjk = sum(1 for ch in sentence if "\u4e00" <= ch <= "\u9fff")
    ascii_letters = sum(1 for ch in sentence if ch.isascii() and ch.isalpha())
    return cjk + ascii_letters >= 8


def _clean_text(value: Any) -> str:
    text = "" if value is None else str(value)
    return re.sub(r"\s+", " ", text).strip()


def _safe_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _extract_formula_expression(text: str) -> str:
    function_match = re.search(r"([A-Za-z][A-Za-z0-9_]*\s*\([^.;\n]{0,220}?\)\s*=\s*[^.;\n]+)", text)
    if function_match:
        return re.sub(r"\s+", " ", function_match.group(1)).strip()
    match = re.search(r"([A-Za-z][A-Za-z0-9_{}^\\-]*\s*=\s*[^,.;\n]+)", text)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()


def _formula_to_latex(formula: str) -> str:
    latex = formula.replace("*", r" \cdot ")
    latex = latex.replace("|", r"\mid")
    latex = re.sub(r"\blambda\b", r"\\lambda", latex, flags=re.IGNORECASE)
    latex = re.sub(r"\balpha\b", r"\\alpha", latex, flags=re.IGNORECASE)
    latex = re.sub(r"\bbeta\b", r"\\beta", latex, flags=re.IGNORECASE)
    latex = re.sub(r"\bPhi\b", r"\\Phi", latex)
    latex = re.sub(r"\b([A-Za-z]+)_([A-Za-z0-9]+)\b", r"\1_{\2}", latex)
    return re.sub(r"\s+", " ", latex).strip()


def _extract_formula_variables(formula: str, source_text: str) -> dict[str, str]:
    raw_tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", formula)
    ignored = {
        "where",
        "and",
        "or",
        "is",
        "the",
        "objective",
        "prob",
        "phi",
        "lambda",
        "alpha",
        "beta",
    }
    variables: dict[str, str] = {}
    for token in raw_tokens:
        normalized = _normalize_formula_token(token)
        if not normalized or normalized.lower() in ignored or normalized in variables:
            continue
        if re.fullmatch(r"(beta|alpha|gamma|delta)\d*", normalized, flags=re.IGNORECASE):
            continue
        if re.fullmatch(r"[ijktp]", normalized, flags=re.IGNORECASE):
            continue
        variables[normalized] = _describe_formula_variable(normalized, source_text)
    index_meanings = _infer_index_meanings(formula, source_text)
    variables.update(index_meanings)
    return variables


def _normalize_formula_token(token: str) -> str:
    if not token:
        return ""
    if "_" not in token:
        return token
    head, tail = token.split("_", 1)
    if len(head) == 1:
        return head
    return f"{head}_{tail}"


def _describe_formula_variable(variable: str, source_text: str) -> str:
    lower = variable.lower()
    if lower in {"bigdata_dummy", "bigdatadummy"}:
        return "虚拟变量：年报提及大数据时取 1，否则取 0。"
    if lower.startswith("lnbigdata"):
        return "被解释变量：大数据应用程度，通常为大数据关键词频次加 1 后取对数。"
    if lower.startswith("bigdata") and "dummy" not in lower:
        return "大数据应用相关变量，需结合原文确认具体口径。"
    if lower.startswith("x"):
        return "控制变量：滞后一期的企业特征控制变量。"
    if lower.startswith("ind"):
        return "行业固定效应，用来控制不同行业之间的系统性差异。"
    if lower.startswith("year"):
        return "年份固定效应，用来控制不同年份的宏观冲击或共同趋势。"
    explicit = _extract_explicit_variable_meaning(variable, source_text)
    if explicit:
        return explicit
    if lower.startswith("control"):
        return "控制变量集合，用来排除企业规模、杠杆率、固定资产占比等因素的影响。"
    if lower in {"l", "loss"}:
        return "目标函数或损失函数，用来衡量模型优化目标。"
    return "原文未给出明确释义，建议结合变量表或模型设定部分确认。"


def _extract_explicit_variable_meaning(variable: str, source_text: str) -> str:
    aliases = _variable_aliases(variable)
    for alias in aliases:
        pattern = rf"\b{re.escape(alias)}\b\s+(is|are|indicates|represents|denotes|measures|controls|optimizes|encourages)\s+([^.;]+)"
        match = re.search(pattern, source_text, flags=re.IGNORECASE)
        if match:
            return _translate_variable_meaning(match.group(2).strip())
        cn_pattern = rf"{re.escape(alias)}\s*(?:表示|代表|衡量|为|是|控制)\s*([^。；;]+)"
        cn_match = re.search(cn_pattern, source_text)
        if cn_match:
            return cn_match.group(1).strip(" ：:，,。；;")
    return ""


def _variable_aliases(variable: str) -> list[str]:
    aliases = {variable, variable.replace("_", "")}
    if "_" in variable:
        aliases.add(_formula_token_to_latex(variable).replace("{", "").replace("}", ""))
    return [alias for alias in aliases if alias]


def _translate_variable_meaning(text: str) -> str:
    lower = text.lower()
    if "dummy variable" in lower:
        if "big data" in lower:
            return "虚拟变量：年报提及大数据时取 1，否则取 0。"
        return f"虚拟变量：{text}"
    if "lagged" in lower and "control" in lower:
        return "控制变量：滞后一期的企业特征控制变量。"
    if "industry" in lower and "year" in lower and "fixed effects" in lower:
        return "固定效应：包含行业固定效应和年份固定效应。"
    if "industry" in lower and "fixed" in lower:
        return "行业固定效应，用来控制不同行业之间的系统性差异。"
    if "year" in lower and "fixed" in lower:
        return "年份固定效应，用来控制不同年份的宏观冲击或共同趋势。"
    if "logarithm" in lower and "big data" in lower:
        return "被解释变量：大数据应用程度，通常为大数据关键词频次加 1 后取对数。"
    return text


def _infer_index_meanings(formula: str, source_text: str) -> dict[str, str]:
    meanings: dict[str, str] = {}
    lower = source_text.lower()
    if "firm" in lower or "enterprise" in lower or "company" in lower:
        meanings["i"] = "企业个体下标，表示第 i 个企业。"
    if "province" in lower:
        meanings["p"] = "省份下标，表示企业所在省份。"
    if "industry" in lower:
        meanings["j"] = "行业下标，表示企业所属行业。"
    if "year" in lower or "time" in lower:
        meanings["t"] = "年份或时间下标，表示第 t 年/期。"
    if "ijpt" in formula.lower():
        meanings.setdefault("i", "企业个体下标。")
        meanings.setdefault("j", "行业下标。")
        meanings.setdefault("p", "省份下标。")
        meanings.setdefault("t", "年份或时间下标。")
    return meanings

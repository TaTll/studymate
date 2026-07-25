from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, cast

from src.config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from src.database import get_setting_value


@dataclass
class LLMResult:
    answer: str
    used_llm: bool
    error_message: str = ""


class LLMClient:
    def __init__(self) -> None:
        saved_key = get_setting_value("api_key", "").strip()
        saved_model = get_setting_value("model_name", "").strip()
        saved_base_url = get_setting_value("base_url", "").strip()

        self.api_key = saved_key or os.getenv("DEEPSEEK_API_KEY", "").strip()
        self.model = saved_model or os.getenv("DEEPSEEK_MODEL", DEEPSEEK_MODEL)
        self.base_url = (saved_base_url or os.getenv("DEEPSEEK_BASE_URL", DEEPSEEK_BASE_URL)).rstrip("/")

    def generate(self, question: str, contexts: list[dict[str, Any]]) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 DeepSeek API Key。请先到\u201c设置\u201d页面填写 API Key 后再提问。")
        try:
            return LLMResult(answer=self._call_deepseek(question, contexts), used_llm=True)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。请检查 API Key、模型名称、余额或 Base URL。")

    # ========================================================================
    # 快速理解
    # ========================================================================

    def quick_understanding(self, document_text: str, document_name: str) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 API Key。")
        try:
            prompt = QUICK_UNDERSTANDING_PROMPT.format(document_name=document_name, document_text=document_text[:10000])
            return self._call_llm(prompt, temperature=0.15)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。")

    # ========================================================================
    # 考试复习
    # ========================================================================

    def exam_review(self, document_text: str, document_name: str) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 API Key。")
        try:
            prompt = EXAM_REVIEW_PROMPT.format(document_name=document_name, document_text=document_text[:10000])
            return self._call_llm(prompt, temperature=0.15)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。")

    # ========================================================================
    # 论文精读
    # ========================================================================

    def paper_reading(self, document_text: str, document_name: str) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 API Key。")
        try:
            prompt = PAPER_READING_PROMPT.format(document_name=document_name, document_text=document_text[:10000])
            return self._call_llm(prompt, temperature=0.15)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。")

    # ========================================================================
    # Internal
    # ========================================================================

    def _call_llm(self, prompt: str, temperature: float = 0.15) -> LLMResult:
        import requests
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": temperature,
                },
                timeout=90,
            )
            if not response.ok:
                detail = response.text.strip().replace("\n", " ")[:220]
                raise RuntimeError(f"DeepSeek 返回 {response.status_code}。{detail}")
            return LLMResult(answer=cast(str, response.json()["choices"][0]["message"]["content"].strip()), used_llm=True)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。")

    def _call_deepseek(self, question: str, contexts: list[dict[str, Any]]) -> str:
        import requests
        context_text = "\n\n".join(
            f"[来源 {idx + 1}] 文档：{item.get('document_name', '未知文档')}；片段：{item['content']}"
            for idx, item in enumerate(contexts)
        )
        if not context_text:
            context_text = "当前没有检索到可用资料。"

        prompt = f"""你是 StudyMate AI，一名适合大学生使用的学习助手。
请严格基于"资料片段"回答用户问题。资料不足时要明确说明，不要编造。

资料片段：
{context_text}

用户问题：
{question}

请用中文输出，并按以下结构回答：
1. 简明结论：用 1-2 句话直接回答。
2. 通俗解释：用大学生容易理解的话解释。
3. 依据来源：说明你主要依据了哪些资料片段。
4. 后续可追问：给出 2 个用户可以继续问的问题。
"""
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            timeout=45,
        )
        if not response.ok:
            detail = response.text.strip().replace("\n", " ")[:220]
            raise RuntimeError(f"DeepSeek 返回 {response.status_code}。{detail}")
        return cast(str, response.json()["choices"][0]["message"]["content"].strip())


# ========================================================================
# PROMPT 模板
# ========================================================================

QUICK_UNDERSTANDING_PROMPT = """你是 StudyMate AI，一名专业的学习助手。你的任务是快速理解一份文档，并输出一份结构固定、内容精准的理解报告。

请逐字阅读以下文档内容，然后严格按照下面的格式输出。不要添加任何额外说明或开场白，直接从 # 文档摘要 开始。

文档名称：{document_name}

文档内容：
{document_text}

【输出格式 - 必须严格遵循】
# 文档摘要
用150-250 字概括文档的核心内容：本文研究了什么问题、使用了什么方法（如有）、得出了什么主要结论。

# 核心观点
逐一列出文档中最重要观点。每个观点单独一行，以 "-" 开头。至少 3 条，最多 8 条。每条观点应是一句完整的陈述，而非短语。

# 关键概念
列出文档中最重要的专业术语或概念。每个概念单独一行，格式为：
- **概念名**：用 1-3 句话解释该概念在文档中的含义。
至少列出 3 个，最多 8 个。只列出对理解文档内容至关重要的概念。

# 逻辑结构
用简短的要点描述文档的行文逻辑或章节结构。2-5 个要点，每条以 "-" 开头。

# 阅读建议
为这份文档的读者提供 2-3 条具体的阅读或学习建议，每条以 "-" 开头。

【重要约束】
- 所有内容必须基于文档，不要编造文档中没有的信息。
- 不要复述文档标题或元数据。
- 保持客观、精炼，避免评价性语言。"""

EXAM_REVIEW_PROMPT = """你是 StudyMate AI，一名专业的考试复习助手。你的任务是分析一份学习资料，提取考试重点和专业知识，输出一份结构固定、内容精准的复习报告。

请逐字阅读以下文档内容，然后严格按照下面的格式输出。不要添加任何额外说明或开场白，直接从 # 考试概要 开始。

文档名称：{document_name}

文档内容：
{document_text}

【输出格式 - 必须严格遵循】
# 考试概要
用 80-150 字评价这份资料在考试中的重要性：它是基础型、应用型还是研究型内容，适合什么类型的考试。

# 专业术语表
列出文档中出现的所有重要专业名词和术语。每个术语按照以下格式输出一行：
- **术语**：属于哪个领域（如：经济学、计算机科学、法学等），1-3 句简明解释。必须包括该术语在文档上下文中的具体含义。
至少列出 5 个术语，最多 12 个。优先列出在文档中反复出现、对理解文档不可或缺的术语。不要重复同样含义的术语。

# 高频关键词
列出文档中频繁出现的关键词及其出现特征：
- **关键词A**：在文档中多次出现，是核心讨论对象。
- **关键词B**：贯穿全文，与多个观点相关联。
至少列出 4 个，最多 8 个。

# 核心考点
列出 5-8 个明确的考试重点，每个考点格式为：
### 考点 N：考点名称
- 考点内容：描述该考点的具体内容。
- 考察形式：预测可能的考察形式（如：名词解释、简答、论述、计算、案例分析）。
- 重点程度：高 / 中

# 易混淆点
如果有容易混淆的概念或对比组合，列出 2-4 组，格式为：
- **概念A** vs **概念B**：区别在于...

# 自测题
生成 3 道自测题，每题一行，以 "- " 开头。题目应覆盖文档的核心内容。

【重要约束】
- 所有内容必须严格基于文档，不要编造。
- 术语解释要结合文档上下文，不要给出通用词典定义。
- 考点的"重点程度"要基于该内容在文档中的篇幅和反复程度判断。"""

PAPER_READING_PROMPT = """你是 StudyMate AI，一名专业的学术论文阅读助手。你的任务是深度分析一篇学术论文，输出一份结构固定、内容精准的精读报告。

请逐字阅读以下文档内容，然后严格按照下面的格式输出。不要添加任何额外说明或开场白，直接从 # 论文概要 开始。

文档名称：{document_name}

文档内容：
{document_text}

【输出格式 - 必须严格遵循】
# 论文概要
用 100-180 字概括：这篇论文研究的核心问题是什么，采用了什么方法或模型，得出了什么样的主要结论。必须指明论文的类型（如：实证研究、理论分析、综述、案例研究）。

# 研究问题
用 2-5 个自然段回答以下问题：
- 论文试图解决什么问题？问题的背景和动机是什么？
- 作者提出了什么假设或研究目标？
- 这个问题在当前领域中的位置如何？（前人做了什么，本文有什么不同）

# 研究方法
依次说明论文的研究方法，按以下条目输出，每条以 "- " 开头：
- **研究设计**：采用了什么研究设计（如：实验、准实验、回归分析、案例研究等）。
- **数据来源**：数据从哪里来，样本量是多少，时间跨度如何。
- **变量定义**：核心因变量和自变量分别是什么，如何度量。
- **模型/方法**：使用了什么统计模型或分析方法，为什么选择这种方法。

# 核心发现
逐一列出论文的核心发现和结论。每条以 "- " 开头，格式为：
- **发现 N**：具体发现内容。如果有数据支撑，包含关键的系数、显著性水平或效应大小。
至少列出 3 个发现，最多 8 个。

# 证据与论证
评估论文的论证质量：
- **证据充分性**：证据是否足够支撑结论？实验设计是否有明显漏洞？
- **稳健性**：作者是否做了稳健性检验或异质性分析？结果是稳健的吗？
- **因果推断**（如适用）：论文是否声称因果效应？识别策略是否可信？

# 关键公式/模型
如果文档中包含数学公式、统计模型或核心方程，请用文字描述它们的功能和含义。如果文档中没有公式，输出"本文未涉及核心数学公式。"。每个公式说明以 "- " 开头。

# 关键变量说明
如果文档中定义了关键变量，列出变量名及其含义。每个变量单独一行，格式为：
- **变量名（缩写）**：变量的含义和度量方式。
如果没有明确的变量定义，输出"本文未明确定义变量缩写。"。

# 局限与追问
- **局限**：列出论文的 2-4 个局限性。
- **可追问方向**：列出 3 个基于本文可以继续深入探讨的问题。

# 阅读路径
建议的阅读顺序，用编号列表（1. 2. 3.）给出，包含先读什么、再读什么、最后关注什么的建议。

【重要约束】
- 所有内容必须严格基于论文原文，不要编造论文中不存在的方法或结论。
- 如果论文确实缺少某些部分（如没有公式），如实说明，不要编造。
- 保持学术严谨的语气，避免过度通俗化。
- 区分"作者的观点"和"你的评价"，在证据与论证部分可以给出你的评价。"""


def _format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return text[:180] if text else exc.__class__.__name__

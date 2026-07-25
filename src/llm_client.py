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
            return LLMResult(
                answer="",
                used_llm=False,
                error_message="未配置 DeepSeek API Key。请先到\u201c设置\u201d页面填写 API Key 后再提问。",
            )
        try:
            return LLMResult(answer=self._call_deepseek(question, contexts), used_llm=True)
        except Exception as exc:
            return LLMResult(
                answer="",
                used_llm=False,
                error_message=f"AI 调用失败：{_format_error(exc)}。请检查 API Key、模型名称、余额或 Base URL。",
            )

    def summarize_document(self, document_text: str, document_name: str) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 API Key。")
        try:
            prompt = """你是 StudyMate AI 的学习助手。请通读以下文档内容，输出一份完整的理解报告。

文档名：""" + document_name + """

文档内容：
""" + document_text[:8000] + """

请按以下结构输出（用中文）：

# 文档摘要
用一段话概括文档的核心内容和目的。

# 核心观点
列出文档中最重要的 3-5 个观点或结论。

# 关键概念
提取文档中反复出现的专业术语或关键概念，每个概念用 1-2 句话解释。

# 阅读建议
给读者一个简短的阅读或学习建议。
"""
            import requests
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.25},
                timeout=60,
            )
            if not response.ok:
                detail = response.text.strip().replace("\n", " ")[:220]
                raise RuntimeError(f"DeepSeek 返回 {response.status_code}。{detail}")
            return LLMResult(answer=cast(str, response.json()["choices"][0]["message"]["content"].strip()), used_llm=True)
        except Exception as exc:
            return LLMResult(answer="", used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。")

    def extract_terminology(self, document_text: str, document_name: str) -> LLMResult:
        if not self.api_key:
            return LLMResult(answer="", used_llm=False, error_message="未配置 API Key。")
        try:
            prompt = """你是 StudyMate AI 的学习助手。请分析以下文档，重点提取专业名词和术语。

文档名：""" + document_name + """

文档内容：
""" + document_text[:8000] + """

请输出（用中文）：

# 专业术语
提取文档中反复出现的专业名词和术语。每个术语包含：
- 术语名
- 简明解释（1-3 句话）
- 在文档中出现的位置或上下文（可选）

只列出最重要的术语，优先列出高频、核心概念。不要列章节标题或元数据信息。

# 高频关键词
列出文档中出现次数最多的 5-8 个关键词，并标注大致出现的频率（如：多次出现 / 频繁出现）。

# 考点预测
基于文档内容，预测 3 个可能的考试重点或自测问题。
"""
            import requests
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.25},
                timeout=60,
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
请严格基于\u201c资料片段\u201d回答用户问题。资料不足时要明确说明，不要编造。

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
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
            timeout=45,
        )
        if not response.ok:
            detail = response.text.strip().replace("\n", " ")[:220]
            raise RuntimeError(f"DeepSeek 返回 {response.status_code}，请检查 API Key、模型名称、余额或 Base URL。{detail}")
        return cast(str, response.json()["choices"][0]["message"]["content"].strip())


def _format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return text[:180] if text else exc.__class__.__name__

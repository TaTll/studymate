from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from src.config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from src.database import get_setting_value


@dataclass
class LLMResult:
    answer: str
    used_llm: bool
    error_message: str = ""


@dataclass
class CardDraftResult:
    cards: list[dict[str, str]]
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
                error_message="未配置 DeepSeek API Key。请先到“设置”页面填写 API Key 后再提问。",
            )
        try:
            return LLMResult(answer=self._call_deepseek(question, contexts), used_llm=True)
        except Exception as exc:
            return LLMResult(
                answer="",
                used_llm=False,
                error_message=f"AI 调用失败：{_format_error(exc)}。请检查 API Key、模型名称、余额或 Base URL。",
            )

    def generate_card_drafts(self, document_name: str, document_text: str, limit: int = 6) -> CardDraftResult:
        if not self.api_key:
            return CardDraftResult(cards=[], used_llm=False, error_message="未配置 DeepSeek API Key。请先到“设置”页面填写 API Key 后再生成知识卡片。")
        try:
            cards = self._call_deepseek_for_cards(document_name, document_text, limit)
            return CardDraftResult(cards=cards, used_llm=True)
        except Exception as exc:
            return CardDraftResult(cards=[], used_llm=False, error_message=f"AI 调用失败：{_format_error(exc)}。请检查 API Key、模型名称、余额或 Base URL。")

    def _call_deepseek(self, question: str, contexts: list[dict[str, Any]]) -> str:
        import requests

        context_text = "\n\n".join(
            f"[来源 {idx + 1}] 文档：{item.get('document_name', '未知文档')}；片段：{item['content']}"
            for idx, item in enumerate(contexts)
        )
        if not context_text:
            context_text = "当前没有检索到可用资料。"

        prompt = f"""你是 StudyMate AI，一名适合大学生使用的学习助手。
请严格基于“资料片段”回答用户问题。资料不足时要明确说明，不要编造。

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
        return response.json()["choices"][0]["message"]["content"].strip()

    def _call_deepseek_for_cards(self, document_name: str, document_text: str, limit: int) -> list[dict[str, str]]:
        import requests

        prompt = f"""你是 StudyMate AI 的知识卡片生成器。
请先理解整份学习资料，再提炼最值得复习的核心知识点。不要简单截取原文句子，不要只取章节标题。

文档名：
{document_name}

资料内容：
{document_text}

请生成 {limit} 张中文知识卡片。每张卡片必须是可以用于复习的独立知识点，并满足：
- title：短概念名，2-18 个字，避免泛泛标题。
- explanation：用自己的话解释这个知识点，80-180 字。
- example：给一个贴近资料内容的例子、类比或应用场景，40-120 字。
- review_question：用于主动回忆的问题。
- tags：2-4 个中文标签，用逗号分隔。

只输出 JSON，不要输出 Markdown。格式：
{{
  "cards": [
    {{
      "title": "...",
      "explanation": "...",
      "example": "...",
      "review_question": "...",
      "tags": "..."
    }}
  ]
}}
"""
        request_body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.25,
            "response_format": {"type": "json_object"},
        }
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=request_body,
            timeout=60,
        )
        if response.status_code == 400 and "response_format" in response.text:
            request_body.pop("response_format", None)
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json=request_body,
                timeout=60,
            )
        if not response.ok:
            detail = response.text.strip().replace("\n", " ")[:220]
            raise RuntimeError(f"DeepSeek 返回 {response.status_code}，请检查 API Key、模型名称、余额或 Base URL。{detail}")
        payload = response.json()["choices"][0]["message"]["content"].strip()
        data = _loads_json_object(payload)
        raw_cards = data.get("cards", [])
        if not isinstance(raw_cards, list):
            raise RuntimeError("大模型返回的 cards 不是列表。")

        cards = []
        for item in raw_cards[:limit]:
            if not isinstance(item, dict):
                continue
            title = _clean_text(item.get("title", ""), 32)
            explanation = _clean_text(item.get("explanation", ""), 360)
            if not title or not explanation:
                continue
            cards.append(
                {
                    "title": title,
                    "explanation": explanation,
                    "example": _clean_text(item.get("example", ""), 240),
                    "review_question": _clean_text(item.get("review_question", ""), 160),
                    "tags": _clean_text(item.get("tags", "AI 提炼"), 80),
                }
            )
        if not cards:
            raise RuntimeError("大模型没有返回可用卡片。")
        return cards

def _format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return text[:180] if text else exc.__class__.__name__


def _loads_json_object(payload: str) -> dict[str, Any]:
    try:
        value = json.loads(payload)
    except json.JSONDecodeError:
        start = payload.find("{")
        end = payload.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise
        value = json.loads(payload[start : end + 1])
    if not isinstance(value, dict):
        raise RuntimeError("大模型返回的内容不是 JSON 对象。")
    return value


def _clean_text(value: Any, limit: int) -> str:
    text = str(value or "").strip()
    text = " ".join(text.split())
    return text[:limit].rstrip()

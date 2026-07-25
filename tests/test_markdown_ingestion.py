import unittest

from src.markdown_ingestion import markdown_to_llm_text


class MarkdownIngestionTest(unittest.TestCase):
    def test_converts_headings_to_semantic_labels_without_markers(self):
        markdown = """# 大模型技术底座理解

## 1.1 OpenAI API（深入理解 Chat Completions API）

OpenAI API 是目前主流的大模型调用接口。
"""

        text = markdown_to_llm_text(markdown)

        self.assertIn("标题：大模型技术底座理解", text)
        self.assertIn("章节：1.1 OpenAI API（深入理解 Chat Completions API）", text)
        self.assertIn("OpenAI API 是目前主流的大模型调用接口。", text)
        self.assertNotIn("#", text)

    def test_converts_markdown_table_to_natural_language_rows(self):
        markdown = """| 概念 | 说明 |
| --- | --- |
| Agent | 执行-生成图表 |
| Token | 模型处理文本的基本单位 |
"""

        text = markdown_to_llm_text(markdown)

        self.assertIn("表格：概念 / 说明", text)
        self.assertIn("概念：Agent；说明：执行-生成图表", text)
        self.assertIn("概念：Token；说明：模型处理文本的基本单位", text)
        self.assertNotIn("|", text)
        self.assertNotIn("---", text)

    def test_preserves_lists_and_removes_formatting_noise(self):
        markdown = """### 阅读重点

- **RAG** 可以把外部资料带入回答。
1. `Embedding` 支持语义检索。
> 注意：不要只看摘要。

```python
print("skip long code")
```
"""

        text = markdown_to_llm_text(markdown)

        self.assertIn("章节：阅读重点", text)
        self.assertIn("要点：RAG 可以把外部资料带入回答。", text)
        self.assertIn("要点：Embedding 支持语义检索。", text)
        self.assertIn("引用：注意：不要只看摘要。", text)
        self.assertNotIn("```", text)
        self.assertNotIn("print", text)
        self.assertNotIn("**", text)
        self.assertNotIn("`", text)

    def test_removes_inline_heading_markers_inside_paragraphs(self):
        markdown = "这篇资料主要回答：# 1.3 算法基础知识。## 自注意力机制 是重点。"

        text = markdown_to_llm_text(markdown)

        self.assertIn("这篇资料主要回答：1.3 算法基础知识。自注意力机制 是重点。", text)
        self.assertNotIn("#", text)


if __name__ == "__main__":
    unittest.main()

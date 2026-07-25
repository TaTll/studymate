import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import document_loader
from src.document_loader import load_document


class DocumentLoaderTest(unittest.TestCase):
    def test_load_markdown_decodes_gbk_without_garbled_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "notes.md"
            path.write_bytes("# 期末复习\n\n知识卡片可以帮助复习。".encode("gbk"))

            pages = load_document(path)

        self.assertEqual(len(pages), 1)
        self.assertIn("期末复习", pages[0]["text"])
        self.assertIn("知识卡片", pages[0]["text"])
        self.assertNotIn("锟", pages[0]["text"])

    def test_load_markdown_keeps_utf8_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "rag.md"
            path.write_text("# RAG\n\nEmbedding 支持语义检索。", encoding="utf-8")

            pages = load_document(path)

        self.assertEqual(len(pages), 1)
        self.assertIn("Embedding", pages[0]["text"])
        self.assertIn("语义检索", pages[0]["text"])

    def test_load_markdown_removes_markdown_table_and_heading_noise(self):
        markdown = """# 大模型技术底座理解

### 1.1 OpenAI API（深入理解 Chat Completions API） ### 一、是什么？

| 概念 | 说明 |
| --- | --- |
| Agent | 执行-生成图表 |

- OpenAI API 是目前主流的大模型调用接口。
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "api_notes.md"
            path.write_text(markdown, encoding="utf-8")

            pages = load_document(path)

        text = pages[0]["text"]
        self.assertIn("大模型技术底座理解", text)
        self.assertIn("OpenAI API 是目前主流的大模型调用接口。", text)
        self.assertNotIn("###", text)
        self.assertNotIn("| --- |", text)
        self.assertNotIn("执行-生成图表 |", text)

    def test_load_pdf_uses_pymupdf_text_before_ocr(self):
        with patch.object(
            document_loader,
            "_extract_pdf_text_pages",
            return_value=[{"text": "可复制文本", "page_number": 1}],
        ) as extract_text:
            with patch.object(document_loader, "extract_pdf_text_with_ocr") as extract_ocr:
                pages = document_loader._load_pdf(Path("text.pdf"))

        extract_text.assert_called_once_with(Path("text.pdf"))
        extract_ocr.assert_not_called()
        self.assertEqual(pages, [{"text": "可复制文本", "page_number": 1}])

    def test_load_pdf_falls_back_to_ocr_when_no_text_is_extracted(self):
        with patch.object(document_loader, "_extract_pdf_text_pages", return_value=[]):
            with patch.object(
                document_loader,
                "extract_pdf_text_with_ocr",
                return_value=[{"text": "扫描识别文本", "page_number": 1, "source": "ocr"}],
            ) as extract_ocr:
                pages = document_loader._load_pdf(Path("scan.pdf"))

        extract_ocr.assert_called_once_with(Path("scan.pdf"))
        self.assertEqual(pages[0]["text"], "扫描识别文本")
        self.assertEqual(pages[0]["source"], "ocr")

    def test_load_pdf_reports_clear_message_when_ocr_dependency_is_missing(self):
        with patch.object(document_loader, "_extract_pdf_text_pages", return_value=[]):
            with patch.object(
                document_loader,
                "extract_pdf_text_with_ocr",
                side_effect=RuntimeError("扫描件 PDF 需要安装 OCR 支持。"),
            ):
                with self.assertRaisesRegex(RuntimeError, "扫描件 PDF 需要安装 OCR 支持"):
                    document_loader._load_pdf(Path("scan.pdf"))


if __name__ == "__main__":
    unittest.main()

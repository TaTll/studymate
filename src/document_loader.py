from __future__ import annotations

from pathlib import Path

from src.markdown_ingestion import markdown_to_llm_text
from src.ocr import extract_pdf_text_with_ocr


def detect_language(text: str) -> str:
    sample = text[:2000]
    cjk = sum(1 for ch in sample if "\u4e00" <= ch <= "\u9fff")
    latin = sum(1 for ch in sample if ch.isascii() and ch.isalpha())
    if cjk and latin:
        return "中英混合"
    if cjk:
        return "中文"
    if latin:
        return "英文"
    return "unknown"


def load_document(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _load_pdf(path)
    if suffix in {".txt", ".md", ".markdown"}:
        text = _read_text_file(path)
        if suffix in {".md", ".markdown"}:
            text = markdown_to_llm_text(text)
        return [{"text": text, "page_number": None}]
    raise ValueError("暂不支持该文件格式，请上传 PDF、TXT 或 Markdown。")


def _read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")

    candidates = ["utf-8", "utf-8-sig", "gb18030", "gbk", "big5"]
    best_text = ""
    best_score = -1
    for encoding in candidates:
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        score = _decode_quality_score(text)
        if score > best_score:
            best_text = text
            best_score = score
    if best_text:
        return best_text
    return raw.decode("utf-8", errors="replace")


def _decode_quality_score(text: str) -> int:
    if not text:
        return 0
    replacement_penalty = text.count("\ufffd") * 10 + text.count("锟") * 10
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    ascii_letters = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    markdown = text.count("#") + text.count("- ") + text.count("```")
    return cjk * 3 + ascii_letters + markdown * 2 - replacement_penalty


def _clean_markdown_text(text: str) -> str:
    cleaned_lines: list[str] = []
    in_code_block = False
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            cleaned_lines.append("")
            continue
        if line.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        if _is_markdown_table_separator(line):
            continue
        if _is_markdown_table_line(line):
            line = _clean_markdown_table_line(line)
            if not line:
                continue
        line = _clean_markdown_line(line)
        if line:
            cleaned_lines.append(line)
    return _collapse_blank_lines("\n".join(cleaned_lines))


def _clean_markdown_line(line: str) -> str:
    line = line.strip()
    line = line.strip("#").strip()
    line = line.replace("###", " ").replace("##", " ").replace("#", " ")
    line = line.replace("**", "").replace("__", "").replace("`", "")
    line = line.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    line = line.lstrip("> ").strip()
    line = line.lstrip("-*+ ").strip()
    return " ".join(line.split())


def _is_markdown_table_line(line: str) -> bool:
    return line.startswith("|") and line.endswith("|") and line.count("|") >= 2


def _is_markdown_table_separator(line: str) -> bool:
    if not _is_markdown_table_line(line):
        return False
    compact = line.replace("|", "").replace(":", "").replace("-", "").strip()
    return compact == ""


def _clean_markdown_table_line(line: str) -> str:
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    cells = [cell for cell in cells if cell and not set(cell) <= {"-", ":"}]
    if len(cells) <= 1:
        return cells[0] if cells else ""
    if all(len(cell) <= 12 for cell in cells) and len(cells) <= 3:
        return " / ".join(cells)
    return "；".join(cells)


def _collapse_blank_lines(text: str) -> str:
    lines: list[str] = []
    previous_blank = False
    for line in text.split("\n"):
        blank = not line.strip()
        if blank and previous_blank:
            continue
        lines.append(line)
        previous_blank = blank
    return "\n".join(lines).strip()


def _load_pdf(path: Path) -> list[dict]:
    pages = _extract_pdf_text_pages(path)
    if pages:
        return pages
    return extract_pdf_text_with_ocr(path)


def _extract_pdf_text_pages(path: Path) -> list[dict]:
    try:
        import fitz
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("缺少 PyMuPDF，请先安装 requirements.txt 中的依赖。") from exc

    pages: list[dict] = []
    with fitz.open(path) as doc:
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append({"text": text, "page_number": index})
    return pages

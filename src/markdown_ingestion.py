from __future__ import annotations

import re


def markdown_to_llm_text(markdown: str) -> str:
    """Convert Markdown into semantic plain text for retrieval and LLM reading."""
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    rendered: list[str] = []
    table_lines: list[str] = []
    in_code_block = False

    for raw_line in lines:
        line = raw_line.strip()

        if line.startswith("```") or line.startswith("~~~"):
            if table_lines:
                rendered.extend(_render_table(table_lines))
                table_lines = []
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        if _is_table_line(line):
            table_lines.append(line)
            continue
        if table_lines:
            rendered.extend(_render_table(table_lines))
            table_lines = []

        if not line:
            _append_blank(rendered)
            continue

        heading = _parse_heading(line)
        if heading:
            level, title = heading
            label = "标题" if level == 1 else "章节"
            rendered.append(f"{label}：{_clean_heading_text(title)}")
            continue

        list_item = _parse_list_item(line)
        if list_item:
            rendered.append(f"要点：{_clean_inline(list_item)}")
            continue

        quote = _parse_quote(line)
        if quote:
            rendered.append(f"引用：{_clean_inline(quote)}")
            continue

        rendered.append(_clean_inline(line))

    if table_lines:
        rendered.extend(_render_table(table_lines))

    return _collapse_blank_lines("\n".join(line for line in rendered if line is not None))


def _parse_heading(line: str) -> tuple[int, str] | None:
    match = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", line)
    if not match:
        return None
    return len(match.group(1)), match.group(2).strip()


def _parse_list_item(line: str) -> str | None:
    match = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$", line)
    return match.group(1).strip() if match else None


def _parse_quote(line: str) -> str | None:
    match = re.match(r"^>\s*(.+)$", line)
    return match.group(1).strip() if match else None


def _is_table_line(line: str) -> bool:
    return line.startswith("|") and line.endswith("|") and line.count("|") >= 2


def _is_table_separator(line: str) -> bool:
    if not _is_table_line(line):
        return False
    compact = line.replace("|", "").replace(":", "").replace("-", "").strip()
    return compact == ""


def _render_table(lines: list[str]) -> list[str]:
    rows = [_split_table_row(line) for line in lines if not _is_table_separator(line)]
    rows = [row for row in rows if row]
    if not rows:
        return []

    headers = rows[0]
    rendered = [f"表格：{' / '.join(headers)}"]

    for row in rows[1:]:
        pairs = []
        for index, cell in enumerate(row):
            header = headers[index] if index < len(headers) and headers[index] else f"列{index + 1}"
            pairs.append(f"{header}：{cell}")
        if pairs:
            rendered.append("；".join(pairs))
    return rendered


def _split_table_row(line: str) -> list[str]:
    return [_clean_inline(cell.strip()) for cell in line.strip("|").split("|") if cell.strip()]


def _clean_inline(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"图片：\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")
    text = re.sub(r"\s*#{1,6}\s*", " ", text)
    text = re.sub(r"[*_`~]+", "", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"([：，。；、！？])\s+", r"\1", text)
    return text.strip()


def _clean_heading_text(text: str) -> str:
    text = re.sub(r"\s*#{1,6}\s*", " ", text)
    return _clean_inline(text)


def _append_blank(lines: list[str]) -> None:
    if lines and lines[-1] != "":
        lines.append("")


def _collapse_blank_lines(text: str) -> str:
    lines: list[str] = []
    previous_blank = False
    for line in text.split("\n"):
        blank = not line.strip()
        if blank and previous_blank:
            continue
        lines.append(line.rstrip())
        previous_blank = blank
    return "\n".join(lines).strip()

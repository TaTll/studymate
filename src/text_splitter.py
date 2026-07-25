from __future__ import annotations

from src.config import CHUNK_OVERLAP, CHUNK_SIZE


def split_pages(pages: list[dict], chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[dict]:
    chunks: list[dict] = []
    index = 0
    for page in pages:
        text = normalize_text(page["text"])
        if not text:
            continue
        start = 0
        step = max(chunk_size - overlap, 1)
        while start < len(text):
            content = text[start : start + chunk_size].strip()
            if content:
                chunks.append(
                    {
                        "content": content,
                        "page_number": page.get("page_number"),
                        "chunk_index": index,
                    }
                )
                index += 1
            start += step
    return chunks


def normalize_text(text: str) -> str:
    return " ".join(text.replace("\r", "\n").split())

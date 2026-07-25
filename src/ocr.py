from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from src.config import DATA_DIR, OCR_DPI, OCR_MAX_PAGES


class OcrDependencyError(RuntimeError):
    pass


DEFAULT_OCR_CACHE_DIR = DATA_DIR / "ocr_cache"


def extract_pdf_text_with_ocr(path: Path, max_pages: int = OCR_MAX_PAGES, dpi: int = OCR_DPI) -> list[dict[str, Any]]:
    try:
        import fitz
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("缺少 PyMuPDF，请先安装 requirements.txt 中的依赖。") from exc

    ocr = _load_paddle_ocr()
    pages: list[dict[str, Any]] = []
    with TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        with fitz.open(path) as doc:
            page_count = min(len(doc), max_pages)
            zoom = dpi / 72
            matrix = fitz.Matrix(zoom, zoom)
            for index in range(page_count):
                page = doc[index]
                image_path = tmp_path / f"page-{index + 1}.png"
                pixmap = page.get_pixmap(matrix=matrix, alpha=False)
                pixmap.save(str(image_path))
                text = collect_ocr_text(_run_ocr(ocr, image_path))
                if text:
                    pages.append({"text": text, "page_number": index + 1, "source": "ocr"})
    if not pages:
        raise ValueError("OCR 没有识别到文本，请确认 PDF 扫描页清晰且方向正确。")
    return pages


def collect_ocr_text(result: Any) -> str:
    lines: list[str] = []
    _append_ocr_text(result, lines)
    return "\n".join(line for line in lines if line).strip()


@lru_cache(maxsize=1)
def _load_paddle_ocr():
    configure_ocr_cache()
    try:
        try:
            import torch  # noqa: F401
        except Exception:
            pass
        from paddleocr import PaddleOCR
    except ImportError as exc:
        raise OcrDependencyError(
            "扫描件 PDF 需要安装 OCR 支持。请运行：.venv\\Scripts\\python.exe -m pip install -r requirements-ocr.txt"
        ) from exc

    try:
        return PaddleOCR(
            lang="ch",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
    except TypeError:
        return PaddleOCR(lang="ch", use_angle_cls=False)


def configure_ocr_cache(cache_dir: Path = DEFAULT_OCR_CACHE_DIR) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ["HOME"] = str(cache_dir)
    os.environ["USERPROFILE"] = str(cache_dir)
    os.environ["HOMEDRIVE"] = str(cache_dir.anchor.rstrip("\\/") or str(cache_dir))
    os.environ["HOMEPATH"] = str(cache_dir.relative_to(cache_dir.anchor)) if cache_dir.anchor else str(cache_dir)
    os.environ["XDG_CACHE_HOME"] = str(cache_dir)
    os.environ["PADDLE_HOME"] = str(cache_dir / "paddle")
    os.environ["PADDLEOCR_HOME"] = str(cache_dir / "paddleocr")
    os.environ["PADDLEX_HOME"] = str(cache_dir / "paddlex")


def _run_ocr(ocr: Any, image_path: Path) -> Any:
    if hasattr(ocr, "predict"):
        return ocr.predict(str(image_path))
    return ocr.ocr(str(image_path), cls=False)


def _append_ocr_text(value: Any, lines: list[str]) -> None:
    if value is None:
        return
    if isinstance(value, str):
        text = " ".join(value.split())
        if text:
            lines.append(text)
        return
    if isinstance(value, dict):
        for key in ("rec_texts", "texts"):
            if isinstance(value.get(key), list):
                for item in value[key]:
                    _append_ocr_text(item, lines)
                return
        for key in ("text", "transcription"):
            if isinstance(value.get(key), str):
                _append_ocr_text(value[key], lines)
                return
        for item in value.values():
            _append_ocr_text(item, lines)
        return
    if hasattr(value, "json"):
        payload = value.json
        if callable(payload):
            payload = payload()
        _append_ocr_text(payload, lines)
        return
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and isinstance(value[1], (list, tuple)) and value[1] and isinstance(value[1][0], str):
            _append_ocr_text(value[1][0], lines)
            return
        for item in value:
            _append_ocr_text(item, lines)

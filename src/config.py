from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_DIR = DATA_DIR / "chroma"
DB_PATH = DATA_DIR / "studymate.db"

if load_dotenv:
    load_dotenv(ROOT_DIR / ".env")


def ensure_directories() -> None:
    for path in (DATA_DIR, UPLOAD_DIR, CHROMA_DIR):
        path.mkdir(parents=True, exist_ok=True)


def get_setting(name: str, default: str) -> str:
    return os.getenv(name, default)


def get_int_setting(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


DEEPSEEK_API_KEY = get_setting("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = get_setting("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = get_setting("DEEPSEEK_MODEL", "deepseek-chat")
CHUNK_SIZE = get_int_setting("CHUNK_SIZE", 800)
CHUNK_OVERLAP = get_int_setting("CHUNK_OVERLAP", 120)
TOP_K = get_int_setting("TOP_K", 5)
EMBEDDING_MODEL = get_setting("EMBEDDING_MODEL", "text-embedding-v3")
RERANKER_MODEL = get_setting("RERANKER_MODEL", "BAAI/bge-reranker-base")
DASHSCOPE_API_KEY = get_setting("DASHSCOPE_API_KEY", "sk-ab08c69642624f7d88a5e03c2ede5ff5")
RERANK_CANDIDATES = get_int_setting("RERANK_CANDIDATES", 6)
OCR_MAX_PAGES = get_int_setting("OCR_MAX_PAGES", 30)
OCR_DPI = get_int_setting("OCR_DPI", 200)

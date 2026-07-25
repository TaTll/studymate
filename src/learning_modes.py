from __future__ import annotations


LEARNING_MODE_PRESETS = {
    "重点检索": {
        "chunk_size": 500,
        "chunk_overlap": 80,
        "description": "短片段，适合查找定义、概念、公式和具体知识点。",
    },
    "均衡检索": {
        "chunk_size": 800,
        "chunk_overlap": 120,
        "description": "默认粒度，适合大多数课程笔记、论文阅读和普通问答。",
    },
    "长文上下文": {
        "chunk_size": 1200,
        "chunk_overlap": 180,
        "description": "长片段，适合长文章、长章节总结，需要保留更多上下文。",
    },
}

LEGACY_LEARNING_MODE_ALIASES = {
    "考点复习": "重点检索",
    "日常理解": "均衡检索",
    "详细解读": "长文上下文",
}

DEFAULT_LEARNING_MODE = "均衡检索"


def get_learning_mode_settings(mode: str) -> dict[str, int | str]:
    normalized_mode = normalize_learning_mode(mode)
    return LEARNING_MODE_PRESETS.get(normalized_mode, LEARNING_MODE_PRESETS[DEFAULT_LEARNING_MODE])


def normalize_learning_mode(mode: str) -> str:
    normalized_mode = LEGACY_LEARNING_MODE_ALIASES.get(mode, mode)
    if normalized_mode in LEARNING_MODE_PRESETS:
        return normalized_mode
    return DEFAULT_LEARNING_MODE


def infer_learning_mode(chunk_size: int, chunk_overlap: int) -> str:
    for mode, settings in LEARNING_MODE_PRESETS.items():
        if settings["chunk_size"] == chunk_size and settings["chunk_overlap"] == chunk_overlap:
            return mode
    return DEFAULT_LEARNING_MODE

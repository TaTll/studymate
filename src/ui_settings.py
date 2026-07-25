from __future__ import annotations


def top_k_options(saved_value: int | str, defaults: tuple[int, ...] = (3, 5, 8)) -> list[int]:
    try:
        saved = int(saved_value)
    except (TypeError, ValueError):
        saved = defaults[1]
    return sorted({*defaults, saved})


def selected_top_k(saved_value: int | str, default: int = 5) -> int:
    try:
        return int(saved_value)
    except (TypeError, ValueError):
        return default

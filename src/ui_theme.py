from __future__ import annotations

import base64
from html import escape
import re

import streamlit as st

from src.config import ROOT_DIR


FONT_PATH = ROOT_DIR / "assets" / "fonts" / "alimama-fangyuan-regular-subset.woff2"
UI_ASSET_DIR = ROOT_DIR / "assets" / "ui"
APP_FONT_STACK = 'AlimamaFangYuan, Inter, "Microsoft YaHei", "PingFang SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'


def _font_face_css() -> str:
    try:
        encoded = base64.b64encode(FONT_PATH.read_bytes()).decode("ascii")
    except OSError:
        return ""
    return (
        "@font-face {"
        "font-family: 'AlimamaFangYuan';"
        f"src: url('data:font/woff2;base64,{encoded}') format('woff2');"
        "font-weight: 400 800;"
        "font-style: normal;"
        "font-display: swap;"
        "}"
    )


def svg_data_uri(name: str) -> str:
    path = UI_ASSET_DIR / name
    if not path.exists():
        return ""
    try:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        return ""
    return f"data:image/svg+xml;base64,{encoded}"

LIGHT = "日间"
DARK = "夜间"


PAGES = [
    ("首页", "/首页", "home"),
    ("资料库", "/资料库", "library"),
    ("学习 Agent", "/学习Agent", "agent"),
    ("自由问答", "/AI问答", "chat"),
    ("学习成果", "/知识卡片", "cards"),
    ("复习中心", "/复习中心", "review"),
    ("设置", "/设置", "settings"),
]

PAGE_FILES = {
    "首页": "app.py",
    "资料库": "pages/2_资料库.py",
    "学习 Agent": "pages/3_学习Agent.py",
    "自由问答": "pages/3_AI问答.py",
    "学习成果": "pages/4_知识卡片.py",
    "复习中心": "pages/5_复习中心.py",
    "设置": "pages/6_设置.py",
}


def h(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def plain_text(value: object, limit: int | None = None) -> str:
    text = "" if value is None else str(value)
    text = re.sub(r"[*_`>#-]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        return text[: limit - 1].rstrip() + "..."
    return text


def get_theme_choice() -> str:
    persisted = _load_persisted_theme()
    last_persisted = st.session_state.get("_theme_last_persisted")
    session_value = st.session_state.get("theme_mode")

    if last_persisted not in {LIGHT, DARK}:
        st.session_state["theme_mode"] = persisted
        st.session_state["_theme_last_persisted"] = persisted
        return persisted

    if session_value in {LIGHT, DARK} and session_value != last_persisted:
        _persist_theme_choice(session_value)
        return session_value

    if persisted != last_persisted:
        st.session_state["theme_mode"] = persisted
        st.session_state["_theme_last_persisted"] = persisted
        return persisted

    if session_value not in {LIGHT, DARK}:
        st.session_state["theme_mode"] = persisted
        st.session_state["_theme_last_persisted"] = persisted
        return persisted
    return session_value


def _load_persisted_theme() -> str:
    try:
        from src.database import get_setting_value

        value = get_setting_value("theme_mode", LIGHT)
        return value if value in {LIGHT, DARK} else LIGHT
    except Exception:
        return LIGHT


def _persist_theme_choice(value: str | None = None) -> None:
    try:
        from src.database import set_setting_value

        value = value or st.session_state.get("theme_mode", LIGHT)
        if value in {LIGHT, DARK}:
            set_setting_value("theme_mode", value)
            st.session_state["_theme_last_persisted"] = value
    except Exception:
        pass


def apply_theme(theme: str | None = None) -> None:
    theme = theme or get_theme_choice()
    is_dark = theme == DARK
    tokens = {
        "app": "#0F172A" if is_dark else "#F8FAFC",
        "surface": "#1E293B" if is_dark else "#FFFFFF",
        "surface_2": "#162033" if is_dark else "#F2F4F6",
        "surface_3": "#223047" if is_dark else "#ECEEF0",
        "text": "#F8FAFC" if is_dark else "#191C1E",
        "muted": "#CBD5E1" if is_dark else "#64748B",
        "line": "#334155" if is_dark else "#E2E8F0",
        "line_strong": "#475569" if is_dark else "#C2C6D6",
        "accent": "#ADC6FF" if is_dark else "#3B82F6",
        "accent_2": "#7EAAFF" if is_dark else "#0058BE",
        "active": "#2B3D5C" if is_dark else "#D0E1FB",
        "success": "#86EFAC" if is_dark else "#28A745",
        "warning": "#FBBF24" if is_dark else "#F59E0B",
        "danger": "#FCA5A5" if is_dark else "#BA1A1A",
        "shadow": "0 4px 12px rgba(0,0,0,.16)" if is_dark else "0 4px 6px -1px rgba(0,0,0,.05)",
        "inner_shadow": "inset 0 1px 0 rgba(255,255,255,.03)" if is_dark else "inset 0 1px 0 rgba(255,255,255,.72)",
    }
    st.markdown(
        f"""
        <style>
        {_font_face_css()}

        :root {{
            --sm-app: {tokens["app"]};
            --sm-surface: {tokens["surface"]};
            --sm-surface-2: {tokens["surface_2"]};
            --sm-surface-3: {tokens["surface_3"]};
            --sm-text: {tokens["text"]};
            --sm-muted: {tokens["muted"]};
            --sm-line: {tokens["line"]};
            --sm-line-strong: {tokens["line_strong"]};
            --sm-accent: {tokens["accent"]};
            --sm-accent-2: {tokens["accent_2"]};
            --sm-active: {tokens["active"]};
            --sm-success: {tokens["success"]};
            --sm-warning: {tokens["warning"]};
            --sm-danger: {tokens["danger"]};
            --sm-shadow: {tokens["shadow"]};
            --sm-inner-shadow: {tokens["inner_shadow"]};
            --sm-radius: 8px;
            --sm-radius-sm: 8px;
        }}

        .stApp {{
            background: var(--sm-app);
            color: var(--sm-text);
            font-family: {APP_FONT_STACK};
        }}

        footer,
        #MainMenu {{
            display: none;
        }}

        header[data-testid="stHeader"] {{
            height: 2.8rem;
            background: transparent;
            pointer-events: none;
        }}

        header[data-testid="stHeader"] [data-testid="stDecoration"] {{
            display: none;
        }}

        header[data-testid="stHeader"] [data-testid="stToolbar"] {{
            pointer-events: auto;
        }}

        header[data-testid="stHeader"] button[data-testid="stBaseButton-header"],
        header[data-testid="stHeader"] button[data-testid="stMainMenuButton"] {{
            display: none !important;
        }}

        header[data-testid="stHeader"] button[data-testid="stExpandSidebarButton"] {{
            display: inline-grid !important;
            place-items: center;
            position: fixed !important;
            left: 14px !important;
            top: 14px !important;
            width: 36px !important;
            height: 36px !important;
            opacity: 1 !important;
            visibility: visible !important;
            pointer-events: auto;
            border: 1px solid var(--sm-line);
            border-radius: 9px;
            background: var(--sm-surface);
            color: var(--sm-text);
            box-shadow: var(--sm-shadow);
            z-index: 999999;
        }}

        header[data-testid="stHeader"] button[data-testid="stExpandSidebarButton"] span {{
            color: var(--sm-accent);
            font-size: 20px;
        }}

        [data-testid="stSidebarNav"] {{
            display: none;
        }}

        [data-testid="stSidebar"] {{
            width: 260px !important;
            background: var(--sm-surface);
            border-right: 1px solid var(--sm-line);
            box-shadow: var(--sm-inner-shadow);
        }}

        [data-testid="stSidebar"] > div {{
            padding-top: 1.1rem;
        }}

        [data-testid="stSidebar"] * {{
            font-family: inherit;
        }}

        .block-container {{
            max-width: 1120px;
            padding: 2rem 2rem 3rem;
        }}

        .block-container::before {{
            content: none;
            display: none;
        }}

        h1, h2, h3, h4, h5, h6, p, label, .stMarkdown, .stText, [data-testid="stWidgetLabel"] {{
            font-family: inherit;
            letter-spacing: 0;
            color: var(--sm-text);
        }}

        h1 {{
            font-family: {APP_FONT_STACK};
            font-size: 36px;
            line-height: 44px;
            font-weight: 700;
            margin: 0 0 18px;
        }}

        .sm-sidebar-brand {{
            display: flex;
            align-items: center;
            gap: 10px;
            color: var(--sm-accent);
            font-weight: 700;
            font-size: 14px;
            margin: 4px 12px 32px;
        }}

        .sm-sidebar-brand .sm-brand-copy {{
            display: grid;
            gap: 2px;
        }}

        .sm-sidebar-brand .sm-brand-sub {{
            color: var(--sm-muted);
            font-size: 12px;
            font-weight: 600;
        }}

        .sm-brand-mark {{
            width: 24px;
            height: 24px;
            border-radius: 8px;
            display: grid;
            place-items: center;
            background: color-mix(in srgb, var(--sm-accent) 13%, transparent);
            color: var(--sm-accent);
        }}

        .sm-nav {{
            display: grid;
            gap: 8px;
            margin: 0 12px 22px;
        }}

        .sm-nav a {{
            display: flex;
            align-items: center;
            gap: 10px;
            min-height: 42px;
            padding: 0 12px;
            border: 1px solid var(--sm-line);
            border-radius: 8px;
            background: color-mix(in srgb, var(--sm-surface-2) 34%, var(--sm-surface));
            color: var(--sm-text);
            text-decoration: none;
            font-size: 14px;
            font-weight: 610;
            box-shadow: var(--sm-inner-shadow);
        }}

        .sm-nav a svg {{
            width: 17px;
            height: 17px;
            stroke-width: 1.9;
            color: currentColor;
        }}

        .sm-nav a img {{
            width: 22px;
            height: 22px;
            object-fit: contain;
            flex: 0 0 auto;
            opacity: .86;
            filter: sepia(1) saturate(4) hue-rotate(175deg) brightness(.78);
        }}

        .sm-nav a span {{
            min-width: 0;
            line-height: 1.2;
        }}

        .sm-nav a.active {{
            background: var(--sm-active);
            border-color: color-mix(in srgb, var(--sm-accent) 36%, var(--sm-line));
            color: var(--sm-accent-2);
            box-shadow: none;
            transform: scale(.98);
        }}

        .sm-nav a.active img {{
            opacity: 1;
        }}

        .sm-nav a:not(.active):hover {{
            background: color-mix(in srgb, var(--sm-accent) 8%, transparent);
            border-color: color-mix(in srgb, var(--sm-accent) 28%, var(--sm-line));
            color: var(--sm-accent);
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] {{
            margin: 0 12px 6px;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] a {{
            min-height: 38px;
            padding: 0 12px;
            border: 0;
            border-radius: 8px;
            background: transparent;
            color: var(--sm-text);
            box-shadow: none;
            justify-content: flex-start;
            font-size: 14px;
            font-weight: 610;
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{
            background: color-mix(in srgb, var(--sm-accent) 8%, transparent);
            color: var(--sm-accent);
        }}

        [data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {{
            background: var(--sm-active);
            color: var(--sm-accent-2);
            transform: scale(.98);
        }}

        [data-testid="stSidebar"] .stButton {{
            margin: 0 12px 6px;
        }}

        [data-testid="stSidebar"] .stButton > button {{
            width: 100%;
            justify-content: flex-start;
            min-height: 38px;
            padding: 0 12px;
            border-radius: 8px;
            border: 1px solid transparent;
            background: transparent;
            color: var(--sm-text);
            box-shadow: none;
            font-size: 14px;
            font-weight: 610;
        }}

        [data-testid="stSidebar"] .stButton > button:hover {{
            background: color-mix(in srgb, var(--sm-accent) 8%, transparent);
            border-color: transparent;
            color: var(--sm-accent);
        }}

        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background: var(--sm-active);
            border-color: transparent;
            color: var(--sm-accent-2);
            transform: scale(.98);
        }}

        .sm-page-title,
        .sm-workbench-head {{
            display: flex;
            align-items: end;
            justify-content: space-between;
            gap: 16px;
            margin: 0 0 32px;
            padding-bottom: 24px;
            border-bottom: 1px solid var(--sm-line);
        }}

        .sm-page-title h1,
        .sm-workbench-head h1 {{
            margin: 0;
        }}

        .sm-page-title p,
        .sm-workbench-head p {{
            margin: 8px 0 0;
            max-width: 680px;
            color: var(--sm-muted);
            font-size: 16px;
            line-height: 24px;
        }}

        .sm-head-actions {{
            display: flex;
            gap: 10px;
            align-items: center;
            flex-wrap: wrap;
        }}

        .sm-subtle {{
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 1.55;
        }}

        .sm-hero {{
            display: grid;
            grid-template-columns: minmax(0, 1fr) 210px;
            align-items: center;
            gap: 20px;
            padding: 24px 28px;
            border-radius: var(--sm-radius);
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            box-shadow: var(--sm-shadow);
            margin-bottom: 18px;
        }}

        .sm-hero h2 {{
            margin: 0 0 8px;
            font-family: {APP_FONT_STACK};
            font-size: 28px;
            line-height: 36px;
            font-weight: 600;
            color: var(--sm-accent);
        }}

        .sm-hero p {{
            margin: 0;
            color: var(--sm-text);
            font-size: 16px;
            font-weight: 650;
        }}

        .sm-hero span {{
            display: block;
            margin-top: 8px;
            color: var(--sm-muted);
            font-size: 14px;
        }}

        .sm-hero-art {{
            min-height: 94px;
            border-radius: 18px;
            display: grid;
            place-items: center;
            color: var(--sm-accent);
        }}

        .sm-hero-art svg {{
            width: 154px;
            height: 96px;
        }}

        .sm-section-title {{
            font-family: {APP_FONT_STACK};
            font-size: 20px;
            line-height: 28px;
            font-weight: 600;
            margin: 20px 0 10px;
            color: var(--sm-text);
        }}

        .sm-metric-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin: 12px 0;
        }}

        .sm-metric {{
            padding: 16px 16px 14px;
            border-radius: var(--sm-radius-sm);
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            box-shadow: var(--sm-inner-shadow);
        }}

        .sm-metric .label {{
            color: var(--sm-muted);
            font-size: 14px;
            margin-bottom: 7px;
        }}

        .sm-metric .value {{
            color: var(--sm-text);
            font-size: 28px;
            line-height: 1;
            font-weight: 780;
            font-variant-numeric: tabular-nums;
        }}

        .sm-panel {{
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            border-radius: var(--sm-radius);
            box-shadow: var(--sm-inner-shadow);
            padding: 18px;
        }}

        .sm-panel.compact {{
            padding: 14px;
        }}

        .sm-action-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px;
            margin: 0;
        }}

        .sm-action {{
            display: grid;
            place-items: center;
            min-height: 108px;
            text-align: center;
            padding: 22px 14px;
            border-radius: var(--sm-radius-sm);
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            color: var(--sm-accent);
            font-weight: 700;
            text-decoration: none;
            box-shadow: var(--sm-inner-shadow);
        }}

        .sm-action:hover {{
            border-color: var(--sm-accent);
            background: color-mix(in srgb, var(--sm-accent) 7%, var(--sm-surface));
        }}

        .sm-action.primary {{
            background: var(--sm-accent);
            color: #FFFFFF;
            border-color: var(--sm-accent);
        }}

        .sm-action.ai {{
            background: color-mix(in srgb, var(--sm-accent) 12%, var(--sm-surface));
            border-color: color-mix(in srgb, var(--sm-accent) 28%, var(--sm-line));
        }}

        .sm-two-col {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
        }}

        .sm-list {{
            display: grid;
            gap: 8px;
            margin-top: 10px;
        }}

        .sm-row {{
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            gap: 10px;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px solid var(--sm-line);
            font-size: 13px;
        }}

        .sm-row:last-child {{
            border-bottom: 0;
        }}

        .sm-row small {{
            color: var(--sm-muted);
            white-space: nowrap;
        }}

        .sm-upload {{
            min-height: 140px;
            border: 1.5px dashed color-mix(in srgb, var(--sm-accent) 55%, var(--sm-line));
            border-radius: var(--sm-radius);
            display: grid;
            place-items: center;
            text-align: center;
            background: color-mix(in srgb, var(--sm-accent) 4%, var(--sm-surface));
            margin-bottom: 18px;
        }}

        .sm-upload strong {{
            color: var(--sm-accent);
            font-size: 17px;
        }}

        .sm-upload span {{
            color: var(--sm-muted);
            display: block;
            margin-top: 5px;
            font-size: 13px;
        }}

        /* The native uploader is the interaction surface; keep it inside the
           same calm drop zone instead of rendering a second, disconnected box. */
        [data-testid="stFileUploader"] {{
            min-height: 140px;
            border: 1.5px dashed color-mix(in srgb, var(--sm-accent) 55%, var(--sm-line));
            border-radius: var(--sm-radius);
            background: color-mix(in srgb, var(--sm-accent) 4%, var(--sm-surface));
            padding: 18px 22px;
            margin: 0 0 18px;
        }}

        [data-testid="stFileUploader"] section {{
            border: 0;
            background: transparent;
            padding: 8px 0;
            position: relative;
        }}

        [data-testid="stFileUploader"] small {{
            color: var(--sm-muted);
        }}

        [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] [data-testid="stIconMaterial"],
        [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] p {{
            display: none !important;
        }}

        [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"]::after {{
            content: "\\9009\\62E9\\6587\\4EF6";
            font-family: {APP_FONT_STACK};
            font-size: 13px;
            font-weight: 700;
            color: var(--sm-accent);
        }}

        [data-testid="stFileUploaderDropzoneInstructions"] {{
            display: none !important;
        }}

        [data-testid="stFileUploaderDropzone"]::after {{
            content: "\\62D6\\653E\\6216\\70B9\\51FB\\4E0A\\4F20 PDF / TXT / Markdown";
            display: block;
            color: var(--sm-text);
            font-size: 17px;
            line-height: 28px;
            font-weight: 700;
        }}

        [data-testid="stFileUploaderDropzone"]::before {{
            content: "\\5355\\4E2A\\6587\\4EF6\\6700\\5927 200MB";
            display: block;
            position: absolute;
            left: 50%;
            bottom: 18px;
            transform: translateX(-50%);
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 20px;
        }}

        .sm-table {{
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            overflow: hidden;
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius-sm);
            background: var(--sm-surface);
            box-shadow: var(--sm-shadow);
        }}

        .sm-table th,
        .sm-table td {{
            padding: 12px 13px;
            border-bottom: 1px solid var(--sm-line);
            text-align: left;
            font-size: 13px;
        }}

        .sm-table .num {{
            text-align: right;
            font-variant-numeric: tabular-nums;
            font-family: "JetBrains Mono", Consolas, monospace;
        }}

        .sm-table th {{
            color: var(--sm-muted);
            font-weight: 720;
            background: color-mix(in srgb, var(--sm-surface-2) 80%, var(--sm-surface));
        }}

        .sm-table tr:last-child td {{
            border-bottom: 0;
        }}

        .sm-badge {{
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 3px 9px;
            font-size: 12px;
            font-weight: 700;
            border: 1px solid transparent;
        }}

        .sm-badge.success {{
            color: var(--sm-success);
            background: color-mix(in srgb, var(--sm-success) 13%, transparent);
            border-color: color-mix(in srgb, var(--sm-success) 24%, transparent);
        }}

        .sm-badge.info {{
            color: var(--sm-accent);
            background: color-mix(in srgb, var(--sm-accent) 12%, transparent);
            border-color: color-mix(in srgb, var(--sm-accent) 22%, transparent);
        }}

        .sm-badge.warn {{
            color: var(--sm-warning);
            background: color-mix(in srgb, var(--sm-warning) 13%, transparent);
            border-color: color-mix(in srgb, var(--sm-warning) 24%, transparent);
        }}

        .sm-badge.danger {{
            color: var(--sm-danger);
            background: color-mix(in srgb, var(--sm-danger) 12%, transparent);
            border-color: color-mix(in srgb, var(--sm-danger) 24%, transparent);
        }}

        .sm-status-dot {{
            width: 10px;
            height: 10px;
            border-radius: 999px;
            display: inline-block;
            vertical-align: middle;
            background: var(--sm-accent);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-accent) 14%, transparent);
        }}

        .sm-status-dot.success {{
            background: var(--sm-success);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-success) 18%, transparent);
        }}

        .sm-status-dot.warn {{
            background: var(--sm-warning);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-warning) 18%, transparent);
        }}

        .sm-status-dot.danger {{
            background: var(--sm-danger);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-danger) 16%, transparent);
        }}

        .sm-chat-shell {{
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius);
            background: var(--sm-surface);
            box-shadow: var(--sm-inner-shadow);
            padding: 16px;
            min-height: 430px;
        }}

        .sm-topbar {{
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            border-radius: var(--sm-radius);
            padding: 14px 16px;
            margin-bottom: 24px;
        }}

        .sm-question-chips {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 10px;
            margin: 10px 0 18px;
        }}

        .sm-chip {{
            padding: 16px;
            min-height: 108px;
            border-radius: 12px;
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            color: var(--sm-text);
            font-size: 14px;
            font-weight: 700;
            text-align: left;
            white-space: normal;
        }}

        .sm-chip small {{
            display: block;
            margin-top: 8px;
            color: var(--sm-muted);
            font-size: 12px;
            line-height: 16px;
            font-weight: 500;
        }}

        .sm-message {{
            display: grid;
            grid-template-columns: 42px minmax(0, 1fr);
            gap: 10px;
            align-items: start;
            margin: 14px 0;
        }}

        .sm-message.user {{
            grid-template-columns: minmax(0, 1fr) 42px;
            margin-left: 18%;
        }}

        .sm-avatar {{
            width: 38px;
            height: 38px;
            border-radius: 999px;
            display: grid;
            place-items: center;
            color: #FFFFFF;
            background: var(--sm-accent);
            font-weight: 800;
            box-shadow: none;
        }}

        .sm-avatar.user {{
            background: color-mix(in srgb, var(--sm-muted) 55%, var(--sm-surface));
        }}

        .sm-bubble {{
            border: 1px solid var(--sm-line);
            border-radius: 14px;
            padding: 13px 14px;
            color: var(--sm-text);
            background: color-mix(in srgb, var(--sm-surface-2) 70%, var(--sm-surface));
            line-height: 1.65;
            font-size: 14px;
        }}

        .sm-message.user .sm-bubble {{
            background: var(--sm-surface-2);
            color: var(--sm-text);
            border-color: var(--sm-line);
        }}

        .sm-source-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
            margin-top: 10px;
        }}

        .sm-source {{
            border: 1px solid var(--sm-line);
            border-radius: 9px;
            padding: 9px;
            background: var(--sm-surface);
            font-size: 12px;
        }}

        .sm-source strong {{
            display: block;
            margin-bottom: 3px;
        }}

        .sm-card-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-top: 12px;
        }}

        .sm-page-tabs {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            margin: 0 0 20px;
        }}

        .sm-tabs {{
            display: flex;
            gap: 18px;
            flex-wrap: wrap;
        }}

        .sm-tab {{
            border: 0;
            border-bottom: 2px solid transparent;
            background: transparent;
            color: var(--sm-muted);
            padding: 0 0 8px;
            font-size: 13px;
            font-weight: 700;
        }}

        .sm-tab.active {{
            color: var(--sm-accent-2);
            border-bottom-color: var(--sm-accent);
        }}

        .sm-study-card {{
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius-sm);
            background: var(--sm-surface);
            padding: 15px;
            min-height: 178px;
            display: flex;
            flex-direction: column;
            gap: 9px;
            box-shadow: var(--sm-inner-shadow);
        }}

        .sm-study-card h3 {{
            font-size: 16px;
            margin: 0;
        }}

        .sm-study-card p {{
            margin: 0;
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 1.55;
        }}

        .sm-card-foot {{
            margin-top: auto;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
        }}

        .sm-review-card {{
            max-width: 100%;
            margin: 14px auto 24px;
            padding: 28px 30px;
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius);
            background: var(--sm-surface);
            box-shadow: var(--sm-shadow);
            text-align: center;
        }}

        .sm-review-card .review-index {{
            color: var(--sm-muted);
            font-size: 13px;
            text-align: left;
        }}

        .sm-review-card h2 {{
            font-size: 28px;
            margin: 10px 0 22px;
        }}

        .sm-review-card .question {{
            text-align: left;
            border-top: 1px solid var(--sm-line);
            padding-top: 22px;
            margin-top: 18px;
            color: var(--sm-text);
        }}

        .sm-setting-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin-top: 10px;
        }}

        .sm-setting-card {{
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius);
            background: var(--sm-surface);
            padding: 18px;
            min-height: 220px;
            box-shadow: var(--sm-inner-shadow);
        }}

        .sm-empty-state {{
            border: 1px solid var(--sm-line);
            border-radius: 12px;
            background: var(--sm-surface);
            padding: 48px 24px;
            text-align: center;
            box-shadow: var(--sm-shadow);
        }}

        .sm-empty-state img {{
            width: min(220px, 58vw);
            height: 150px;
            object-fit: contain;
            margin: 0 auto 18px;
            display: block;
            opacity: .92;
        }}

        .sm-empty-state h3 {{
            margin: 0 0 8px;
            font-family: {APP_FONT_STACK};
            font-size: 28px;
            line-height: 36px;
        }}

        .sm-empty-state p {{
            margin: 0 auto 18px;
            max-width: 520px;
            color: var(--sm-muted);
            font-size: 15px;
            line-height: 24px;
        }}

        .sm-page-visual {{
            border: 1px solid var(--sm-line);
            border-radius: 12px;
            background: color-mix(in srgb, var(--sm-accent) 6%, var(--sm-surface));
            padding: 16px;
            display: flex;
            align-items: center;
            gap: 14px;
            margin: -10px 0 22px;
        }}

        .sm-page-visual img {{
            width: 54px;
            height: 54px;
            object-fit: contain;
            flex: 0 0 auto;
            opacity: .82;
            filter: sepia(1) saturate(4) hue-rotate(175deg) brightness(.78);
        }}

        .sm-page-visual strong {{
            display: block;
            font-size: 15px;
            line-height: 22px;
            margin-bottom: 2px;
        }}

        .sm-page-visual span {{
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 20px;
        }}

        .sm-setting-card h3 {{
            margin: 0 0 4px;
            color: var(--sm-accent);
            font-size: 17px;
        }}

        .sm-setting-card p {{
            margin: 0 0 14px;
            color: var(--sm-muted);
            font-size: 13px;
        }}

        div[data-testid="stVerticalBlockBorderWrapper"] {{
            border-color: var(--sm-line);
            border-radius: var(--sm-radius);
            background: var(--sm-surface);
        }}

        div[data-testid="stVerticalBlockBorderWrapper"] > div {{
            border-radius: var(--sm-radius);
        }}

        [data-testid="stMetric"] {{
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius-sm);
            background: var(--sm-surface);
            padding: 14px 16px;
            min-height: 88px;
        }}

        [data-testid="stMetricLabel"] {{
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 18px;
        }}

        [data-testid="stMetricValue"] {{
            color: var(--sm-text);
            font-size: 28px;
            line-height: 34px;
            font-weight: 780;
            letter-spacing: 0;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}

        .stButton > button,
        .stDownloadButton > button,
        [data-testid="stPageLink"] a {{
            min-height: 40px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            text-align: center;
            padding: 0 14px;
            border-radius: 9px;
            border: 1px solid var(--sm-line);
            background: var(--sm-surface);
            color: var(--sm-accent);
            font-weight: 720;
            box-shadow: none;
        }}

        .stButton > button *,
        .stDownloadButton > button *,
        [data-testid="stPageLink"] a * {{
            margin: 0;
            text-align: center;
            line-height: 1.2;
        }}

        .stButton > button:disabled,
        .stDownloadButton > button:disabled {{
            border-color: var(--sm-line);
            background: color-mix(in srgb, var(--sm-muted) 10%, var(--sm-surface));
            color: var(--sm-muted);
        }}

        .stButton > button:hover,
        [data-testid="stPageLink"] a:hover {{
            border-color: var(--sm-accent);
            color: var(--sm-accent);
            background: color-mix(in srgb, var(--sm-accent) 7%, var(--sm-surface));
        }}

        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"] {{
            background: var(--sm-accent);
            color: #FFFFFF;
            border-color: transparent;
        }}

        .stTextInput input,
        .stSelectbox div[data-baseweb="select"] > div,
        .stTextArea textarea,
        .stNumberInput input {{
            min-height: 40px;
            border-radius: 9px;
            border-color: var(--sm-line);
            background: var(--sm-surface);
            color: var(--sm-text);
        }}

        .stSelectbox div[data-baseweb="select"] > div {{
            align-items: center;
            padding-left: 12px;
            padding-right: 8px;
        }}

        .stSelectbox div[data-baseweb="select"] span,
        .stSelectbox div[data-baseweb="select"] div {{
            line-height: 1.3;
        }}

        [data-testid="stAlert"] {{
            border-radius: var(--sm-radius-sm);
            border: 1px solid var(--sm-line);
            background: var(--sm-surface-2);
            color: var(--sm-text);
        }}

        .stChatMessage {{
            border-radius: var(--sm-radius);
            background: var(--sm-surface);
            border: 1px solid var(--sm-line);
            box-shadow: var(--sm-inner-shadow);
            margin: 10px 0;
        }}

        .stChatMessage [data-testid="stChatMessageContent"] {{
            color: var(--sm-text);
        }}

        .st-key-qa_chat_area [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-qa_chat_area {{
            background:
                linear-gradient(180deg, color-mix(in srgb, var(--sm-accent) 3%, var(--sm-surface-2)), var(--sm-surface)) !important;
        }}

        .st-key-qa_chat_area [data-testid="stVerticalBlock"],
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.stChatMessage) {{
            background:
                linear-gradient(180deg, color-mix(in srgb, var(--sm-accent) 4%, var(--sm-surface-2)), var(--sm-surface)) !important;
            border-radius: var(--sm-radius) !important;
        }}

        [data-testid="stBottom"],
        [data-testid="stBottom"] > div,
        [data-testid="stBottomBlockContainer"],
        [data-testid="stBottomBlockContainer"] > div {{
            background: var(--sm-app) !important;
            box-shadow: none !important;
        }}

        [data-testid="stChatInput"] {{
            border: 0 !important;
            border-top: 1px solid var(--sm-line) !important;
            background: var(--sm-app);
            padding: 16px 20px 20px;
            box-shadow: none;
        }}

        [data-testid="stChatInput"] > div {{
            width: min(1120px, calc(100vw - 320px));
            max-width: 1120px;
            margin: 0 auto;
            padding: 14px;
            border: 1px solid var(--sm-line);
            border-radius: 12px;
            background: var(--sm-surface);
            box-shadow: var(--sm-shadow);
        }}

        [data-testid="stChatInput"] form,
        [data-testid="stChatInput"] > div > div,
        [data-testid="stChatInput"] form > div,
        [data-testid="stChatInput"] div[data-baseweb],
        [data-testid="stChatInput"] div[class*="st-emotion-cache"] {{
            background: transparent !important;
            box-shadow: none !important;
        }}

        [data-testid="stChatInput"] textarea,
        [data-testid="stChatInput"] [contenteditable="true"] {{
            min-height: 48px;
            border: 1.5px solid var(--sm-line-strong) !important;
            border-radius: 12px !important;
            background: var(--sm-surface) !important;
            color: var(--sm-text) !important;
            box-shadow: var(--sm-inner-shadow);
        }}

        [data-testid="stChatInput"] textarea:focus,
        [data-testid="stChatInput"] [contenteditable="true"]:focus {{
            border-color: var(--sm-accent) !important;
            box-shadow: 0 0 0 3px color-mix(in srgb, var(--sm-accent) 16%, transparent);
        }}

        [data-testid="stChatInput"] button {{
            border: 1px solid var(--sm-line);
            border-radius: 10px;
            background: var(--sm-accent);
            color: #FFFFFF;
        }}

        [data-testid="stChatInput"] button:disabled {{
            background: color-mix(in srgb, var(--sm-muted) 18%, var(--sm-surface));
            color: var(--sm-muted);
        }}

        [data-testid="stExpander"] {{
            border: 1px solid var(--sm-line);
            border-radius: var(--sm-radius-sm);
            background: var(--sm-surface);
            overflow: hidden;
        }}

        [data-testid="stExpander"] summary {{
            min-height: 44px;
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0 12px 0 16px;
        }}

        [data-testid="stExpander"] [data-testid="stIconMaterial"] {{
            font-size: 0 !important;
            width: 24px;
            min-width: 24px;
            height: 24px;
            margin: 0 4px 0 0;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border-radius: 999px;
            background: transparent;
        }}

        [data-testid="stExpander"] details:not([open]) [data-testid="stIconMaterial"]::before {{
            content: "\\203A";
            font-family: {APP_FONT_STACK};
            font-size: 18px;
            font-weight: 700;
            line-height: 24px;
            white-space: nowrap;
            color: var(--sm-muted);
        }}

        [data-testid="stExpander"] details[open] [data-testid="stIconMaterial"]::before {{
            content: "\\2304";
            font-family: {APP_FONT_STACK};
            font-size: 18px;
            font-weight: 700;
            line-height: 24px;
            white-space: nowrap;
            color: var(--sm-muted);
        }}

        @media (max-width: 900px) {{
            .block-container {{
                padding: 1rem;
            }}

            .sm-hero,
            .sm-two-col,
            .sm-setting-grid,
            .sm-workbench-head,
            .sm-page-title {{
                grid-template-columns: 1fr;
                display: grid;
                align-items: start;
            }}

            .sm-metric-grid,
            .sm-action-grid,
            .sm-card-grid,
            .sm-question-chips {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def icon(name: str) -> str:
    paths = {
        "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v10h5v-6h4v6h5V10"/>',
        "library": '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3V4Z"/><path d="M8 4v13a3 3 0 0 0 3 3"/><path d="M9 8h6"/>',
        "agent": '<path d="M12 3v3"/><path d="M5 8h14a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Z"/><path d="M8 13h.01M16 13h.01"/><path d="M9 17h6"/><path d="M7 8 5 5"/><path d="m17 8 2-3"/>',
        "chat": '<path d="M4 6.5A3.5 3.5 0 0 1 7.5 3h9A3.5 3.5 0 0 1 20 6.5v5A3.5 3.5 0 0 1 16.5 15H12l-5 4v-4A3 3 0 0 1 4 12V6.5Z"/><path d="M8 8h8M8 11h5"/>',
        "cards": '<path d="M7 3h10a2 2 0 0 1 2 2v14l-4-2-4 2-4-2-4 2V7a4 4 0 0 1 4-4Z"/><path d="M8 8h8M8 12h6"/>',
        "review": '<path d="M7 4h10v4H7z"/><path d="M5 8h14v12H5z"/><path d="m9 14 2 2 4-5"/>',
        "settings": '<path d="M12 15.5A3.5 3.5 0 1 0 12 8a3.5 3.5 0 0 0 0 7.5Z"/><path d="M19 12a7 7 0 0 0-.1-1.1l2-1.5-2-3.4-2.4 1a7.3 7.3 0 0 0-1.9-1.1L14.3 3h-4.6l-.4 2.9A7.3 7.3 0 0 0 7.4 7L5 6 3 9.4l2 1.5A7 7 0 0 0 5 12c0 .4 0 .8.1 1.1l-2 1.5 2 3.4 2.4-1a7.3 7.3 0 0 0 1.9 1.1l.4 2.9h4.6l.4-2.9a7.3 7.3 0 0 0 1.9-1.1l2.4 1 2-3.4-2-1.5c.1-.3.1-.7.1-1.1Z"/>',
        "cap": '<path d="m2 8 10-5 10 5-10 5L2 8Z"/><path d="M6 10.5V15c2.8 2 9.2 2 12 0v-4.5"/><path d="M22 8v6"/>',
    }
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">{paths.get(name, paths["home"])}</svg>'


def render_sidebar(active: str) -> None:
    current_theme = get_theme_choice()
    if current_theme not in {LIGHT, DARK}:
        current_theme = LIGHT
        st.session_state["theme_mode"] = LIGHT

    st.sidebar.markdown(
        f"""
        <div class="sm-sidebar-brand">
            <span class="sm-brand-mark">{icon("cap")}</span>
            <span class="sm-brand-copy">
                <span>StudyMate AI</span>
                <span class="sm-brand-sub">学习工作台</span>
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    nav_items = []
    for label, href, icon_name in PAGES:
        active_class = " active" if label == active else ""
        asset = svg_data_uri(f"{icon_name}.svg")
        visual = f'<img src="{asset}" alt="" />' if asset else icon(icon_name)
        nav_items.append(
            f'<a class="{active_class.strip()}" href="{h(href)}" target="_self">'
            f'{visual}<span>{h(label)}</span></a>'
        )
    st.sidebar.markdown(f'<nav class="sm-nav">{"".join(nav_items)}</nav>', unsafe_allow_html=True)
    selected_theme = st.sidebar.radio(
        "主题",
        [LIGHT, DARK],
        index=[LIGHT, DARK].index(current_theme),
        horizontal=True,
        key="theme_mode",
        label_visibility="collapsed",
    )
    _persist_theme_choice(selected_theme)


def page_title(title: str, right: str = "") -> None:
    subtitle = f"<p>{h(right)}</p>" if right else ""
    st.markdown(
        f"""
        <div class="sm-page-title">
            <div>
                <h1>{h(title)}</h1>
                {subtitle}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str, caption: str) -> None:
    st.markdown(
        f"""
        <section class="sm-hero">
            <div>
                <h2>{h(title)}</h2>
                <p>{h(subtitle)}</p>
                <span>{h(caption)}</span>
            </div>
            <div class="sm-hero-art">
                <svg viewBox="0 0 220 140" fill="none" aria-hidden="true">
                    <rect x="52" y="42" width="50" height="62" rx="8" fill="currentColor" opacity=".13"/>
                    <rect x="111" y="42" width="50" height="62" rx="8" fill="currentColor" opacity=".18"/>
                    <path d="M70 48c20 0 32 7 42 18 10-11 22-18 42-18v61c-19 0-32 6-42 16-10-10-23-16-42-16V48Z" fill="currentColor" opacity=".22"/>
                    <path d="M112 66v59" stroke="currentColor" stroke-width="4" opacity=".55"/>
                    <path d="M61 111h102" stroke="currentColor" stroke-width="5" stroke-linecap="round" opacity=".18"/>
                    <path d="M174 74c20 14 11 42-9 44 16-15 1-30 9-44Z" fill="#28A745" opacity=".85"/>
                    <path d="M187 62c17 18 4 44-15 44 16-11 4-31 15-44Z" fill="#7FD37A" opacity=".9"/>
                    <rect x="168" y="104" width="24" height="23" rx="5" fill="currentColor" opacity=".17"/>
                </svg>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def section_heading(label: str) -> None:
    st.markdown(f'<div class="sm-section-title">{h(label)}</div>', unsafe_allow_html=True)


def metric_grid(metrics: list[tuple[str, object]]) -> None:
    cards = "".join(
        f'<div class="sm-metric"><div class="label">{h(label)}</div><div class="value">{h(value)}</div></div>'
        for label, value in metrics
    )
    st.markdown(f'<div class="sm-metric-grid">{cards}</div>', unsafe_allow_html=True)


def action_grid(actions: list[tuple[str, str]]) -> None:
    links = []
    for index, (label, href) in enumerate(actions):
        cls = "sm-action"
        if index == 0:
            cls += " primary"
        elif index == 1:
            cls += " ai"
        links.append(f'<a class="{cls}" href="{h(href)}" target="_self">{h(label)}</a>')
    links = "".join(links)
    st.markdown(f'<div class="sm-action-grid">{links}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="sm-panel compact"><div class="sm-subtle">{h(text)}</div></div>', unsafe_allow_html=True)


def badge(label: str, kind: str = "info") -> str:
    return f'<span class="sm-badge {kind}">{h(label)}</span>'


def status_dot(label: str, kind: str = "info") -> str:
    safe_label = h(label)
    return f'<span class="sm-status-dot {kind}" title="{safe_label}" aria-label="{safe_label}"></span>'


def status_kind(status: str) -> str:
    return {
        "已完成": "success",
        "已掌握": "success",
        "记住了": "success",
        "处理中": "info",
        "未复习": "info",
        "模糊": "warn",
        "不熟": "warn",
        "失败": "danger",
        "不会": "danger",
    }.get(status, "info")

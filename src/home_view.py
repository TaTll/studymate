from __future__ import annotations

import base64
from pathlib import Path
import time

import streamlit as st

from src import database, ui_theme
from src.config import ROOT_DIR
from src.database import get_stats, list_documents, list_qa_records
from src.vector_store import get_vector_store


HOME_ASSET_DIR = ROOT_DIR / "assets" / "home"
UI_ASSET_DIR = ROOT_DIR / "assets" / "ui"


def _svg_data_uri(name: str) -> str:
    path = UI_ASSET_DIR / name
    if not path.exists():
        path = HOME_ASSET_DIR / name
    if not path.exists():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _stat_card(label: str, value: object, icon_name: str) -> str:
    icon = _svg_data_uri(icon_name)
    img = f'<img src="{icon}" alt="" />' if icon else ""
    return (
        '<div class="home-stat">'
        f'<div class="home-stat-icon">{img}</div>'
        f'<div><div class="home-stat-label">{ui_theme.h(label)}</div>'
        f'<div class="home-stat-value">{ui_theme.h(value)}</div></div>'
        "</div>"
    )


def _action_card(title: str, desc: str, href: str, icon_name: str, primary: bool = False) -> str:
    icon = _svg_data_uri(icon_name)
    img = f'<img src="{icon}" alt="" />' if icon else ""
    cls = "home-action primary" if primary else "home-action"
    return (
        f'<a class="{cls}" href="{ui_theme.h(href)}" target="_self">'
        f'<span class="home-action-copy"><strong>{ui_theme.h(title)}</strong><small>{ui_theme.h(desc)}</small></span>'
        f'<span class="home-action-art">{img}</span>'
        "</a>"
    )


def _status_dot(status: str) -> str:
    kind = ui_theme.status_kind(status)
    label = ui_theme.h(status)
    return f'<span class="home-status-dot {kind}" title="{label}" aria-label="{label}"></span>'


def _request_local_delete(kind: str, item_id: int) -> None:
    st.session_state["home_deleting"] = {"kind": kind, "id": item_id}


def _inject_home_styles() -> None:
    st.markdown(
        """
        <style>
        .home-shell {
            display: grid;
            gap: 26px;
        }

        .home-hero {
            display: grid;
            grid-template-columns: minmax(0, 1.35fr) minmax(280px, .65fr);
            gap: 22px;
            align-items: stretch;
        }

        .home-hero-main {
            border: 1px solid var(--sm-line);
            border-radius: 12px;
            background: var(--sm-surface);
            padding: 30px 32px;
            min-height: 210px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            box-shadow: var(--sm-inner-shadow);
        }

        .home-eyebrow {
            color: var(--sm-accent-2);
            font-size: 13px;
            font-weight: 750;
            margin-bottom: 10px;
        }

        .home-hero-main h1 {
            font-size: 38px;
            line-height: 46px;
            margin: 0 0 12px;
        }

        .home-hero-main p {
            max-width: 680px;
            color: var(--sm-muted);
            font-size: 15px;
            line-height: 25px;
            margin: 0;
        }

        .home-next {
            border: 1px solid var(--sm-line);
            border-radius: 12px;
            background: color-mix(in srgb, var(--sm-accent) 6%, var(--sm-surface));
            padding: 22px;
            display: grid;
            grid-template-rows: auto 1fr auto;
            min-height: 210px;
        }

        .home-next h2 {
            font-size: 18px;
            line-height: 26px;
            margin: 0;
        }

        .home-next p {
            color: var(--sm-muted);
            font-size: 14px;
            line-height: 22px;
            margin: 8px 0 18px;
        }

        .home-next img {
            width: 112px;
            height: 112px;
            object-fit: contain;
            justify-self: end;
            align-self: end;
        }

        .home-stats {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 14px;
        }

        .home-stat {
            min-height: 96px;
            border: 1px solid var(--sm-line);
            border-radius: 10px;
            background: var(--sm-surface);
            padding: 16px;
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .home-stat-icon {
            width: 42px;
            height: 42px;
            border-radius: 10px;
            background: color-mix(in srgb, var(--sm-accent) 10%, transparent);
            display: grid;
            place-items: center;
            flex: 0 0 auto;
        }

        .home-stat-icon img {
            width: 28px;
            height: 28px;
            object-fit: contain;
            opacity: .78;
            filter: sepia(1) saturate(4) hue-rotate(175deg) brightness(.78);
        }

        .home-stat-label {
            color: var(--sm-muted);
            font-size: 13px;
            line-height: 18px;
        }

        .home-stat-value {
            color: var(--sm-text);
            font-size: 26px;
            line-height: 32px;
            font-weight: 780;
        }

        .home-actions {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 14px;
        }

        .home-action {
            min-height: 158px;
            border: 1px solid var(--sm-line);
            border-radius: 10px;
            background: var(--sm-surface);
            padding: 16px;
            text-decoration: none;
            color: var(--sm-text);
            display: grid;
            grid-template-rows: auto 1fr;
            overflow: hidden;
        }

        .home-action,
        .home-action * {
            text-decoration: none !important;
        }

        .home-action.primary {
            background: var(--sm-accent);
            border-color: var(--sm-accent);
            color: #fff;
        }

        .home-action:hover {
            border-color: var(--sm-accent);
            background: color-mix(in srgb, var(--sm-accent) 7%, var(--sm-surface));
        }

        .home-action.primary:hover {
            background: var(--sm-accent-2);
        }

        .home-action-copy {
            display: grid;
            gap: 6px;
            min-width: 0;
        }

        .home-action-copy strong {
            font-size: 15px;
            line-height: 21px;
        }

        .home-action-copy small {
            color: var(--sm-muted);
            font-size: 12px;
            line-height: 17px;
            font-weight: 500;
        }

        .home-action.primary small {
            color: rgba(255,255,255,.82);
        }

        .home-action-art {
            display: flex;
            justify-content: flex-end;
            align-items: flex-end;
            min-height: 78px;
        }

        .home-action-art img {
            width: 72px;
            height: 72px;
            object-fit: contain;
            opacity: .72;
            filter: sepia(1) saturate(4) hue-rotate(175deg) brightness(.78);
        }

        .home-action.primary .home-action-art img {
            opacity: .9;
            filter: brightness(0) invert(1);
        }

        .home-section-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.05fr) minmax(0, .95fr);
            gap: 18px;
        }

        .home-panel {
            border: 1px solid var(--sm-line);
            border-radius: 10px;
            background: var(--sm-surface);
            padding: 20px;
        }

        .home-panel h2 {
            font-size: 22px;
            line-height: 30px;
            margin: 0 0 16px;
        }

        .home-dropdown {
            border: 1px solid var(--sm-line);
            border-radius: 10px;
            overflow: hidden;
            background: color-mix(in srgb, var(--sm-surface-2) 45%, var(--sm-surface));
        }

        .home-dropdown summary {
            min-height: 52px;
            padding: 0 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            cursor: pointer;
            font-weight: 720;
            color: var(--sm-text);
            list-style: none;
        }

        .home-dropdown summary::-webkit-details-marker {
            display: none;
        }

        .home-dropdown summary::after {
            content: "⌄";
            color: var(--sm-muted);
            font-size: 16px;
            transform: translateY(-1px);
        }

        .home-dropdown[open] summary::after {
            transform: rotate(180deg);
        }

        .home-list {
            display: grid;
            border-top: 1px solid var(--sm-line);
        }

        .home-list-row {
            min-height: 64px;
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto auto;
            gap: 12px;
            align-items: center;
            padding: 12px 14px;
            border-bottom: 1px solid var(--sm-line);
            color: var(--sm-text);
        }

        .home-list-row.is-deleting {
            opacity: .66;
            background: color-mix(in srgb, var(--sm-accent) 5%, var(--sm-surface));
        }

        .home-list-row:last-child {
            border-bottom: 0;
        }

        .home-list-row:hover {
            background: color-mix(in srgb, var(--sm-accent) 5%, var(--sm-surface));
        }

        .home-list-main {
            min-width: 0;
        }

        .home-list-main strong {
            display: block;
            font-size: 14px;
            line-height: 20px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .home-list-main small {
            display: block;
            color: var(--sm-muted);
            font-size: 12px;
            line-height: 18px;
            margin-top: 4px;
        }

        .home-delete {
            width: 26px;
            height: 26px;
            border-radius: 999px;
            display: grid;
            place-items: center;
            color: var(--sm-muted);
            text-decoration: none !important;
            opacity: 0;
            font-size: 18px;
            line-height: 1;
            transition: opacity .15s ease, background .15s ease, color .15s ease;
        }

        .home-list-row:hover .home-delete {
            opacity: 1;
        }

        .home-delete:hover {
            background: color-mix(in srgb, #DC2626 12%, transparent);
            color: #DC2626;
        }

        .home-delete-slot {
            width: 30px;
            min-height: 30px;
            display: grid;
            place-items: center;
        }

        .home-delete-slot div[data-testid="stButton"] {
            width: 30px;
            height: 30px;
        }

        .home-delete-slot div[data-testid="stButton"] > button {
            width: 28px;
            height: 28px;
            min-height: 28px;
            padding: 0;
            border-radius: 999px;
            border: 0;
            background: transparent;
            color: var(--sm-muted);
            opacity: 0;
            pointer-events: none;
            font-size: 18px;
            line-height: 1;
            box-shadow: none;
            transition: opacity .15s ease, background .15s ease, color .15s ease;
        }

        .home-delete-slot div[data-testid="stButton"] > button:hover,
        .home-delete-slot div[data-testid="stButton"] > button:focus {
            opacity: 1;
            background: color-mix(in srgb, #DC2626 12%, transparent);
            color: #DC2626;
        }

        .home-panel div[data-testid="stHorizontalBlock"] div[data-testid="column"]:last-child div[data-testid="stButton"] > button {
            width: 28px;
            height: 28px;
            min-height: 28px;
            padding: 0;
            border: 0;
            border-radius: 999px;
            background: transparent;
            color: var(--sm-muted);
            opacity: 0;
            pointer-events: none;
            box-shadow: none;
            font-size: 18px;
            line-height: 1;
            outline: 0;
            transition: opacity .15s ease, background .15s ease, color .15s ease;
        }

        .home-panel div[data-testid="stHorizontalBlock"]:hover div[data-testid="column"]:last-child div[data-testid="stButton"] > button {
            opacity: 1;
            pointer-events: auto;
        }

        .home-panel div[data-testid="stHorizontalBlock"] div[data-testid="column"]:last-child div[data-testid="stButton"] > button:focus,
        .home-panel div[data-testid="stHorizontalBlock"] div[data-testid="column"]:last-child div[data-testid="stButton"] > button:focus-visible {
            border: 0;
            outline: 0;
            box-shadow: none;
        }

        .home-panel div[data-testid="stHorizontalBlock"]:hover div[data-testid="column"]:last-child div[data-testid="stButton"] > button:hover {
            background: color-mix(in srgb, #DC2626 12%, transparent);
            color: #DC2626;
        }

        .home-delete-spinner {
            width: 18px;
            height: 18px;
            border-radius: 999px;
            border: 2px solid color-mix(in srgb, var(--sm-accent) 18%, transparent);
            border-top-color: var(--sm-accent);
            animation: homeSpin .75s linear infinite;
        }

        @keyframes homeSpin {
            to { transform: rotate(360deg); }
        }

        .home-panel .sm-table th:last-child,
        .home-panel .sm-table td:last-child {
            width: 54px;
            text-align: center;
        }

        .home-status-dot {
            width: 10px;
            height: 10px;
            border-radius: 999px;
            display: inline-block;
            vertical-align: middle;
            background: var(--sm-muted);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-muted) 14%, transparent);
        }

        .home-status-dot.success {
            background: #16A34A;
            box-shadow: 0 0 0 4px color-mix(in srgb, #16A34A 18%, transparent);
        }

        .home-status-dot.info {
            background: var(--sm-accent);
            box-shadow: 0 0 0 4px color-mix(in srgb, var(--sm-accent) 16%, transparent);
        }

        .home-status-dot.warn {
            background: #D97706;
            box-shadow: 0 0 0 4px color-mix(in srgb, #D97706 18%, transparent);
        }

        .home-status-dot.danger {
            background: #DC2626;
            box-shadow: 0 0 0 4px color-mix(in srgb, #DC2626 18%, transparent);
        }

        .home-qa-item {
            border: 1px solid var(--sm-line);
            border-radius: 8px;
            padding: 13px 14px;
            margin-bottom: 10px;
            background: color-mix(in srgb, var(--sm-surface-2) 55%, var(--sm-surface));
        }

        .home-qa-item strong {
            display: block;
            font-size: 14px;
            line-height: 20px;
            margin-bottom: 4px;
        }

        @media (max-width: 1000px) {
            .home-hero,
            .home-section-grid {
                grid-template-columns: 1fr;
            }

            .home-stats,
            .home-actions {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _deleting_matches(kind: str, item_id: int) -> bool:
    deleting = st.session_state.get("home_deleting")
    return isinstance(deleting, dict) and deleting.get("kind") == kind and deleting.get("id") == item_id


def _render_local_spinner() -> None:
    st.markdown('<span class="home-delete-spinner" aria-label="删除中"></span>', unsafe_allow_html=True)


@st.fragment
def _render_recent_documents_panel() -> None:
    docs = list_documents()[:4]
    pending_doc_id: int | None = None
    with st.expander("最近 4 个文档", expanded=True):
        if docs:
            for doc in docs:
                doc_id = int(doc["id"])
                deleting = _deleting_matches("doc", doc_id)
                row_class = "home-list-row is-deleting" if deleting else "home-list-row"
                cols = st.columns([1, 0.09, 0.08], vertical_alignment="center")
                with cols[0]:
                    st.markdown(
                        f'<div class="{row_class}"><div class="home-list-main">'
                        f'<strong>{ui_theme.h(doc["file_name"])}</strong>'
                        f'<small>{ui_theme.h(doc["upload_time"])}</small>'
                        '</div></div>',
                        unsafe_allow_html=True,
                    )
                with cols[1]:
                    st.markdown(_status_dot(doc["process_status"]), unsafe_allow_html=True)
                with cols[2]:
                    if deleting:
                        _render_local_spinner()
                        pending_doc_id = doc_id
                    elif st.button("×", key=f"home_delete_doc_{doc_id}", help="删除", use_container_width=True):
                        _request_local_delete("doc", doc_id)
                        st.rerun(scope="fragment")
        else:
            st.markdown('<div class="sm-empty-state"><h3>资料库为空</h3><p>上传第一份资料后，这里会显示最近处理记录。</p></div>', unsafe_allow_html=True)

    if pending_doc_id is not None:
        time.sleep(0.35)
        database.delete_document(pending_doc_id)
        get_vector_store().rebuild_from_sqlite()
        st.session_state.pop("home_deleting", None)
        st.rerun(scope="fragment")


@st.fragment
def _render_recent_qa_panel() -> None:
    records = list_qa_records(limit=4)
    pending_record_id: int | None = None
    with st.expander("最近 4 条问答", expanded=True):
        if records:
            for record in records:
                record_id = int(record["id"])
                deleting = _deleting_matches("qa", record_id)
                row_class = "home-list-row is-deleting" if deleting else "home-list-row"
                cols = st.columns([1, 0.08], vertical_alignment="center")
                with cols[0]:
                    st.markdown(
                        f'<div class="{row_class}"><div class="home-list-main">'
                        f'<strong>{ui_theme.h(record["question"])}</strong>'
                        f'<small>{ui_theme.h(record["created_time"])}</small>'
                        '</div></div>',
                        unsafe_allow_html=True,
                    )
                with cols[1]:
                    if deleting:
                        _render_local_spinner()
                        pending_record_id = record_id
                    elif st.button("×", key=f"home_delete_qa_{record_id}", help="删除", use_container_width=True):
                        _request_local_delete("qa", record_id)
                        st.rerun(scope="fragment")
        else:
            st.markdown('<div class="sm-empty-state"><h3>暂无问答</h3><p>开始一次基于资料的问答后，这里会显示记录。</p></div>', unsafe_allow_html=True)

    if pending_record_id is not None:
        time.sleep(0.25)
        database.delete_qa_record(pending_record_id)
        st.session_state.pop("home_deleting", None)
        st.rerun(scope="fragment")


def render_home() -> None:
    _inject_home_styles()
    stats = get_stats()

    st.markdown(
        f"""
        <div class="home-shell">
            <section class="home-hero">
                <div class="home-hero-main">
                    <div class="home-eyebrow">StudyMate AI</div>
                    <h1>学习工作台</h1>
                    <p>把资料上传、路径规划、论文精读、自由问答和复习沉淀放在同一个流程里。先选一个学习目标，再让 Agent 帮你整理成可继续追问和复习的成果。</p>
                </div>
                <aside class="home-next">
                    <div>
                        <h2>建议下一步</h2>
                        <p>从学习 Agent 开始，根据资料类型选择快速理解、考试复习或论文精读。</p>
                    </div>
                    <img src="{_svg_data_uri('agent.svg')}" alt="" />
                </aside>
            </section>
            <section class="home-stats">
                {_stat_card('已上传资料', stats['documents'], 'library.svg')}
                {_stat_card('学习成果', stats['cards'], 'agent.svg')}
                {_stat_card('今日待复习', stats['due'], 'review.svg')}
                {_stat_card('已掌握', stats['mastered'], 'home.svg')}
            </section>
            <section class="home-actions">
                {_action_card('开始学习 Agent', '按资料类型生成学习路径', '/学习Agent', 'agent.svg', True)}
                {_action_card('上传资料', '导入 PDF / TXT / Markdown', '/资料库', 'library.svg')}
                {_action_card('论文精读', '拆解问题、方法与证据', '/学习Agent', 'qa.svg')}
                {_action_card('自由问答', '围绕资料继续追问', '/AI问答', 'qa.svg')}
                {_action_card('今日复习', '回到学习成果做自测', '/复习中心', 'review.svg')}
            </section>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    left, right = st.columns([1.05, 0.95])
    with left:
        st.markdown('<section class="home-panel"><h2>最近上传</h2>', unsafe_allow_html=True)
        _render_recent_documents_panel()
        if st.button("查看资料库", key="home_open_library"):
            st.switch_page("pages/2_资料库.py")
        st.markdown("</section>", unsafe_allow_html=True)

    with right:
        st.markdown('<section class="home-panel"><h2>最近问答</h2>', unsafe_allow_html=True)
        _render_recent_qa_panel()
        if st.button("查看问答", key="home_open_qa"):
            st.switch_page("pages/3_AI问答.py")
        st.markdown("</section>", unsafe_allow_html=True)

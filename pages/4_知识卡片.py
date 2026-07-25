import re

import streamlit as st

from src.ui_theme import apply_theme, h, page_title, render_sidebar
from src import ui_theme

apply_theme = ui_theme.apply_theme
h = ui_theme.h
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar


st.set_page_config(page_title="学习成果 - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("学习成果")

from src import card_agent, database
from src.startup import run_startup_loader


run_startup_loader()

page_title("学习成果", "查看由学习 Agent 或模型提炼的知识点，并维护每项成果的掌握状态。")

st.markdown(
    """
    <style>
    .cards-grid {
        display: grid;
        gap: 12px;
    }

    .cards-card-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 8px;
    }

    .cards-card-head h3 {
        font-size: 16px;
        line-height: 22px;
        margin: 0;
    }

    .cards-card-preview {
        color: var(--sm-muted);
        font-size: 13px;
        line-height: 20px;
        min-height: 60px;
        margin: 0 0 12px;
    }

    .cards-card-meta {
        color: var(--sm-muted);
        font-size: 12px;
        line-height: 18px;
        border-top: 1px solid var(--sm-line);
        padding-top: 10px;
        margin-top: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def clean_text(value: object, limit: int | None = None) -> str:
    text = re.sub(r"[*_`>#-]+", "", "" if value is None else str(value))
    text = re.sub(r"\s+", " ", text).strip()
    return f"{text[: limit - 1].rstrip()}…" if limit and len(text) > limit else text


def status_class(status: str) -> str:
    return {
        "已掌握": "success",
        "模糊": "warn",
        "不熟": "danger",
        "未复习": "info",
    }.get(status or "未复习", "info")


def filter_cards(cards: list[dict], status: str, keyword: str) -> list[dict]:
    keyword = clean_text(keyword).lower()
    filtered = cards
    if status == "待复习":
        filtered = [card for card in filtered if (card.get("mastery_status") or "未复习") != "已掌握"]
    elif status != "全部":
        filtered = [card for card in filtered if (card.get("mastery_status") or "未复习") == status]
    if keyword:
        filtered = [
            card
            for card in filtered
            if keyword
            in " ".join(
                [
                    str(card.get("title") or ""),
                    str(card.get("explanation") or ""),
                    str(card.get("tags") or ""),
                    str(card.get("source_document") or ""),
                ]
            ).lower()
        ]
    return filtered


def render_card_grid(cards: list[dict]) -> None:
    columns = st.columns(3)
    statuses = ["未复习", "不熟", "模糊", "已掌握"]
    for index, card in enumerate(cards):
        with columns[index % 3]:
            current_status = card.get("mastery_status") or "未复习"
            current = current_status if current_status in statuses else "未复习"
            with st.container(border=True):
                st.markdown(
                    '<div class="cards-card-head">'
                    f'<h3>{h(clean_text(card["title"], 34))}</h3>'
                    f'{ui_theme.status_dot(current, status_class(current))}'
                    '</div>'
                    f'<p class="cards-card-preview">{h(clean_text(card["explanation"], 110))}</p>'
                    f'<div class="cards-card-meta">来源：{h(clean_text(card.get("source_document") or "未知来源", 34))}</div>',
                    unsafe_allow_html=True,
                )
                with st.expander("查看详细内容"):
                    st.markdown("**完整解释**")
                    st.markdown(card["explanation"] or "暂无")
                    if card["example"]:
                        st.markdown(f"**如何回到原文理解**\n\n{card['example']}")
                    st.markdown("**复习问题**")
                    st.write(card["review_question"] or "请用自己的话解释这个概念。")
                    st.markdown("**标签**")
                    st.write(card["tags"] or "未分类")
                    new_status = st.selectbox(
                        "掌握状态",
                        statuses,
                        index=statuses.index(current),
                        key=f"card_status_{card['id']}",
                    )
                    if st.button("保存状态", key=f"save_card_status_{card['id']}", use_container_width=True):
                        database.update_card_status(card["id"], new_status)
                        st.success("状态已更新。")
                        st.rerun()


docs = [doc for doc in database.list_documents() if doc["process_status"] == "已完成"]
with st.container(border=True):
    top_cols = st.columns([2, 1])
    if docs:
        options = {doc["file_name"]: doc["id"] for doc in docs}
        selected = top_cols[0].selectbox("选择文档", list(options.keys()))
        if top_cols[1].button("从文档生成学习成果", type="primary", use_container_width=True):
            with st.spinner("AI 正在理解文档并提炼知识点..."):
                result = card_agent.generate_cards_from_document_result(options[selected])
            if result.card_ids:
                if result.used_llm:
                    st.success(result.message)
                else:
                    st.warning(result.message)
            else:
                st.warning(result.message)
    else:
        st.info("你还没有可用文档，可以先到资料库上传资料。")

all_cards = database.list_cards(status="全部", keyword="")
needs_review = [card for card in all_cards if (card.get("mastery_status") or "未复习") != "已掌握"]
mastered = [card for card in all_cards if (card.get("mastery_status") or "") == "已掌握"]

if "cards_status_filter" not in st.session_state:
    st.session_state["cards_status_filter"] = "全部"

tab_cols = st.columns([1, 1, 1, 3])
tab_items = [
    ("全部卡片", "全部", len(all_cards)),
    ("待复习", "待复习", len(needs_review)),
    ("已掌握", "已掌握", len(mastered)),
]
for index, (label, value, count) in enumerate(tab_items):
    if tab_cols[index].button(
        f"{label}（{count}）",
        key=f"cards_tab_{value}",
        type="primary" if st.session_state["cards_status_filter"] == value else "secondary",
        use_container_width=True,
    ):
        st.session_state["cards_status_filter"] = value
        st.rerun()
tab_cols[3].markdown('<div class="sm-subtle" style="text-align:right;padding-top:8px;">卡片视图</div>', unsafe_allow_html=True)

with st.container(border=True):
    filter_cols = st.columns([1, 2, 1])
    status_options = ["全部", "待复习", "未复习", "不熟", "模糊", "已掌握"]
    current_filter = st.session_state.get("cards_status_filter", "全部")
    if current_filter not in status_options:
        current_filter = "全部"
    status = filter_cols[0].selectbox(
        "掌握状态",
        status_options,
        index=status_options.index(current_filter),
        key="cards_status_filter",
    )
    keyword = filter_cols[1].text_input("搜索关键词或概念标题")
    sort_order = filter_cols[2].selectbox("排序", ["最新优先", "状态优先"])

cards = filter_cards(all_cards, status, keyword)
if sort_order == "状态优先":
    priority = {"不熟": 0, "未复习": 1, "模糊": 2, "已掌握": 3}
    cards = sorted(cards, key=lambda card: priority.get(card.get("mastery_status") or "未复习", 9))

if not cards:
    st.markdown(
        '<div class="sm-empty-state"><h3>还没有学习成果</h3><p>可以先进入学习 Agent，让它拆解资料并沉淀候选知识点。</p></div>',
        unsafe_allow_html=True,
    )
else:
    render_card_grid(cards)

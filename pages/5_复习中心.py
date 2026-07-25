import re

import streamlit as st

from src.ui_theme import apply_theme, metric_grid, page_title, render_sidebar
from src import ui_theme

apply_theme = ui_theme.apply_theme
metric_grid = ui_theme.metric_grid
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar
h = ui_theme.h


st.set_page_config(page_title="复习中心 - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("复习中心")

from src.database import get_stats
from src.review_service import get_due_cards, review_card
from src.startup import run_startup_loader


run_startup_loader()

page_title("复习中心", "按照知识卡片进行自测，并记录每次复习的掌握情况。")


def clean_text(value: object, limit: int | None = None) -> str:
    text = re.sub(r"[*_`>#-]+", "", "" if value is None else str(value))
    text = re.sub(r"\s+", " ", text).strip()
    return f"{text[: limit - 1].rstrip()}…" if limit and len(text) > limit else text


stats = get_stats()
metric_grid(
    [
        ("待复习", stats["due"]),
        ("全部卡片", stats["cards"]),
        ("已掌握", stats["mastered"]),
        ("当前进度", "1 轮"),
    ]
)

cards = get_due_cards(limit=20)
if not cards:
    st.markdown(
        '<div class="sm-empty-state"><h3>今天没有待复习卡片</h3><p>当知识卡片进入复习周期时，它们会出现在这里。</p></div>',
        unsafe_allow_html=True,
    )
    st.stop()

if "review_index" not in st.session_state:
    st.session_state["review_index"] = 0
if st.session_state["review_index"] >= len(cards):
    st.session_state["review_index"] = 0

card = cards[st.session_state["review_index"]]
progress = (st.session_state["review_index"] + 1) / len(cards)
st.progress(progress)

st.markdown(
    f"""
    <section class="sm-review-card">
        <div class="review-index">第 {st.session_state['review_index'] + 1} / {len(cards)} 张</div>
        <h2>{h(clean_text(card["title"], 32))}</h2>
        <div class="question">
            <strong>复习问题</strong>
            <p>{h(clean_text(card["review_question"] or f"{card['title']} 的核心含义是什么？", 140))}</p>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

if st.toggle("查看答案", key=f"answer-{card['id']}"):
    with st.container(border=True):
        st.markdown("**简明解释**")
        st.write(card["explanation"])
        st.markdown("**例子**")
        st.write(card["example"] or "暂无")
        st.caption(f"来源：{card['source_document'] or '未知'}")

feedback_cols = st.columns(3)
for label, col in zip(["不会", "模糊", "记住了"], feedback_cols):
    if col.button(label, use_container_width=True):
        review_card(card["id"], label)
        st.session_state["review_index"] += 1
        if st.session_state["review_index"] >= len(cards):
            st.success("本轮复习完成。")
            st.session_state["review_index"] = 0
        st.rerun()

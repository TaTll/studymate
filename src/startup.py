from __future__ import annotations

import streamlit as st

from src.database import init_db
from src.demo_data import ensure_demo_data


def ensure_db_ready() -> None:
    if st.session_state.get("db_ready"):
        return
    init_db()
    st.session_state["db_ready"] = True


def run_startup_loader() -> None:
    if st.session_state.get("startup_ready"):
        ensure_db_ready()
        return

    loader = st.empty()
    with loader.container():
        st.title("StudyMate AI 正在启动")
        st.caption("正在加载本地知识库和检索模型，完成后自动进入页面。")
        progress = st.progress(0)
        status = st.empty()

        status.info("初始化本地数据库...")
        ensure_db_ready()
        progress.progress(15)

        status.info("准备演示资料...")
        ensure_demo_data()
        progress.progress(85)

        status.success("加载完成，正在进入 StudyMate AI。")
        progress.progress(100)

    st.session_state["startup_ready"] = True
    loader.empty()

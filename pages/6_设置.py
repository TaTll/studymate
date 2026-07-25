import streamlit as st

from src.ui_theme import apply_theme, page_title, render_sidebar
from src import ui_theme

apply_theme = ui_theme.apply_theme
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar


st.set_page_config(page_title="设置 - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("设置")

from src.config import CHUNK_OVERLAP, CHUNK_SIZE, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, RERANK_CANDIDATES, TOP_K
from src.database import get_setting_value, set_setting_value
from src.learning_modes import (
    DEFAULT_LEARNING_MODE,
    LEARNING_MODE_PRESETS,
    get_learning_mode_settings,
    infer_learning_mode,
    normalize_learning_mode,
)
from src.retrieval_modes import DEFAULT_RETRIEVAL_MODE, RETRIEVAL_MODE_DESCRIPTIONS
from src.startup import run_startup_loader
from src.vector_store import get_vector_store


run_startup_loader()

page_title("设置", "配置模型连接、检索粒度、检索策略和本地索引。")

settings_icon = ui_theme.svg_data_uri("settings.svg")
if settings_icon:
    st.markdown(
        f"""
        <div class="sm-page-visual">
            <img src="{settings_icon}" alt="" />
            <div>
                <strong>配置会影响 AI 回答、资料切分和检索效果</strong>
                <span>建议先完成模型连接，再根据资料类型选择检索粒度和检索方式；学习目标在学习 Agent 页面单独选择。</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

saved_key = get_setting_value("api_key", "")
saved_mode = get_setting_value(
    "learning_mode",
    infer_learning_mode(
        int(get_setting_value("chunk_size", str(CHUNK_SIZE))),
        int(get_setting_value("chunk_overlap", str(CHUNK_OVERLAP))),
    ),
)
saved_mode = normalize_learning_mode(saved_mode)
mode_options = list(LEARNING_MODE_PRESETS.keys())
retrieval_mode_options = list(RETRIEVAL_MODE_DESCRIPTIONS.keys())
saved_retrieval_mode = get_setting_value("retrieval_mode", DEFAULT_RETRIEVAL_MODE)


def save_learning_mode_choice() -> None:
    selected_mode = st.session_state.get("settings_learning_mode", DEFAULT_LEARNING_MODE)
    selected_settings = get_learning_mode_settings(selected_mode)
    set_setting_value("learning_mode", selected_mode)
    set_setting_value("chunk_size", str(selected_settings["chunk_size"]))
    set_setting_value("chunk_overlap", str(selected_settings["chunk_overlap"]))


def save_retrieval_mode_choice() -> None:
    selected_mode = st.session_state.get("settings_retrieval_mode", DEFAULT_RETRIEVAL_MODE)
    set_setting_value("retrieval_mode", selected_mode)

grid_a, grid_b = st.columns(2)
with grid_a:
    with st.container(border=True):
        st.markdown("### A. 模型连接")
        st.caption("AI 问答和知识卡片生成都依赖这里的模型连接；未配置时会直接提示错误。")
        provider = st.selectbox("大模型服务", ["DeepSeek"], index=0)
        api_key = st.text_input(
            "DeepSeek API Key",
            value=saved_key,
            type="password",
            help="保存在本地 SQLite 数据库中，仅用于本地演示。设置页配置优先于 .env。",
        )
        model_name = st.text_input(
            "模型名称",
            value=get_setting_value("model_name", DEEPSEEK_MODEL) or DEEPSEEK_MODEL,
            help="推荐使用 deepseek-chat。",
        )
        base_url = st.text_input("Base URL", value=get_setting_value("base_url", DEEPSEEK_BASE_URL))

with grid_b:
    with st.container(border=True):
        st.markdown("### B. 检索粒度")
        st.caption("这里只影响资料切分和检索片段大小，不决定学习 Agent 的学习目标。")
        learning_mode = st.radio(
            "资料切分策略",
            mode_options,
            index=mode_options.index(saved_mode) if saved_mode in mode_options else mode_options.index(DEFAULT_LEARNING_MODE),
            key="settings_learning_mode",
            on_change=save_learning_mode_choice,
            format_func=lambda value: {
                "重点检索": "重点检索：短片段，适合查定义、概念、公式",
                "均衡检索": "均衡检索：默认粒度，适合课程笔记和普通问答",
                "长文上下文": "长文上下文：长片段，适合长文章和章节总结",
            }.get(value, value),
        )
        mode_settings = get_learning_mode_settings(learning_mode)
        st.caption(
            f"当前检索粒度会立即保存：切分长度 {mode_settings['chunk_size']}，重叠 {mode_settings['chunk_overlap']}。"
        )

grid_c, grid_d = st.columns(2)
with grid_c:
    with st.container(border=True):
        st.markdown("### C. 检索方式")
        st.caption("选择检索策略，影响速度与准确度。")
        retrieval_mode = st.radio(
            "检索模式",
            retrieval_mode_options,
            index=retrieval_mode_options.index(saved_retrieval_mode)
            if saved_retrieval_mode in retrieval_mode_options
            else retrieval_mode_options.index(DEFAULT_RETRIEVAL_MODE),
            key="settings_retrieval_mode",
            on_change=save_retrieval_mode_choice,
            format_func=lambda value: {
                "快速模式": "快速模式：启动和问答更快",
                "精准模式": "精准模式：引用更准，但首次加载更慢",
            }.get(value, value),
        )
        top_k = st.slider("检索数量", 1, 10, int(get_setting_value("top_k", str(TOP_K))))
        st.caption("检索模式会立即保存；检索数量仍随底部“保存设置”一起保存。")

with grid_d:
    with st.container(border=True):
        st.markdown("### D. 数据管理")
        st.caption("管理本地知识库索引与资料。")
        if st.button("重建本地检索索引", type="primary", use_container_width=True):
            get_vector_store().rebuild_from_sqlite()
            st.success("本地检索索引已重建。")
        st.info("本地演示版暂不开放清空数据库，避免误删资料。")

st.write("")
if st.button("保存设置", type="primary"):
    set_setting_value("provider", provider)
    set_setting_value("api_key", api_key.strip())
    set_setting_value("model_name", model_name.strip() or DEEPSEEK_MODEL)
    set_setting_value("base_url", base_url.strip() or DEEPSEEK_BASE_URL)
    set_setting_value("learning_mode", learning_mode)
    set_setting_value("chunk_size", str(mode_settings["chunk_size"]))
    set_setting_value("chunk_overlap", str(mode_settings["chunk_overlap"]))
    set_setting_value("retrieval_mode", retrieval_mode)
    set_setting_value("rerank_candidates", str(RERANK_CANDIDATES))
    set_setting_value("top_k", str(top_k))
    st.success("设置已保存。现在可以回到 AI 问答页测试。")

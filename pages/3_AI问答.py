import streamlit as st

from src.ui_theme import apply_theme, page_title, render_sidebar
from src import ui_theme

apply_theme = ui_theme.apply_theme
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar


st.set_page_config(page_title="自由问答 - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("自由问答")

from src import card_agent, database, llm_client, question_recommender, rag_engine
from src.config import TOP_K
from src.startup import run_startup_loader
from src.ui_settings import selected_top_k, top_k_options


run_startup_loader()

page_title("自由问答", "围绕已上传资料临时追问；完整学习流程建议从“学习 Agent”开始。")

st.markdown(
    """
    <style>
    [data-testid="stBottom"] {
        background: transparent !important;
        box-shadow: none !important;
        pointer-events: none;
    }

    [data-testid="stBottom"]::before {
        content: "";
        position: fixed;
        left: 260px;
        right: 0;
        bottom: 0;
        height: 96px;
        pointer-events: auto;
    }

    [data-testid="stBottom"]:hover,
    [data-testid="stBottom"]:focus-within {
        pointer-events: auto;
    }

    [data-testid="stChatInput"] {
        transform: translateY(72px);
        opacity: 0;
        transition: transform 180ms ease, opacity 180ms ease !important;
        border-top: 0 !important;
        background: transparent !important;
        padding: 0 20px 16px !important;
        pointer-events: auto;
    }

    [data-testid="stBottom"]:hover [data-testid="stChatInput"],
    [data-testid="stChatInput"]:focus-within {
        transform: translateY(0);
        opacity: 1;
    }

    [data-testid="stChatInput"] > div {
        width: min(860px, calc(100vw - 340px)) !important;
        padding: 0 !important;
        border: 0 !important;
        border-radius: 0 !important;
        background: transparent !important;
        box-shadow: none !important;
    }

    [data-testid="stChatInput"] form,
    [data-testid="stChatInput"] > div > div,
    [data-testid="stChatInput"] form > div,
    [data-testid="stChatInput"] div[data-baseweb] {
        min-height: 44px !important;
        border-radius: 10px !important;
        background: transparent !important;
    }

    [data-testid="stChatInput"] textarea,
    [data-testid="stChatInput"] [contenteditable="true"] {
        min-height: 44px !important;
        padding: 11px 46px 11px 14px !important;
        border: 1px solid rgba(22, 93, 255, 0.55) !important;
        border-radius: 10px !important;
        background: rgba(255, 255, 255, 0.98) !important;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.12) !important;
    }

    [data-testid="stChatInput"] button {
        bottom: 22px !important;
    }

    @media (max-width: 780px) {
        [data-testid="stBottom"]::before {
            left: 0;
        }

        [data-testid="stChatInput"] > div {
            width: calc(100vw - 32px) !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def format_retrieval_meta(citation: dict) -> str:
    mode_labels = {
        "embedding+reranker": "向量检索 + 重排",
        "embedding": "向量检索",
        "keyword": "关键词检索",
    }
    mode = mode_labels.get(citation.get("retrieval_mode", ""), "本地检索")
    score = citation.get("rerank_score", citation.get("score"))
    if score is None:
        return mode
    return f"{mode} · 相关度 {score}"


def render_sources(citations: list[dict]) -> None:
    if not citations:
        return
    visible = citations[:3]
    for index, (col, citation) in enumerate(zip(st.columns(min(3, len(visible))), visible), start=1):
        with col.container(border=True):
            st.caption(f"来源 {index}")
            st.write(citation.get("document_name", "未知文档"))
            st.caption(format_retrieval_meta(citation))


def render_ai_message(content: str, citations: list[dict] | None = None, mode_text: str = "") -> None:
    with st.chat_message("assistant"):
        st.write(content)
        if mode_text:
            st.caption(mode_text)
        render_sources(citations or [])


def render_user_message(content: str) -> None:
    with st.chat_message("user"):
        st.write(content)


def ensure_chat_state() -> None:
    if "qa_messages" not in st.session_state:
        st.session_state["qa_messages"] = []
    if "qa_pending" not in st.session_state:
        st.session_state["qa_pending"] = None


def queue_question(question: str, top_k: int, document_id: int | None) -> None:
    question = question.strip()
    if not question or st.session_state.get("qa_pending"):
        return
    st.session_state["qa_messages"].append({"role": "user", "content": question})
    st.session_state["qa_pending"] = {
        "question": question,
        "top_k": int(top_k),
        "document_id": document_id,
    }
    st.rerun()


def mode_text_from_result(result: dict) -> str:
    if result.get("used_llm", False):
        return "已调用 DeepSeek"
    if result.get("error_message", ""):
        return result["error_message"]
    return "AI 调用失败"


ensure_chat_state()
is_generating = bool(st.session_state.get("qa_pending"))
saved_key = database.get_setting_value("api_key", "")
docs = [doc for doc in database.list_documents() if doc["process_status"] == "已完成"]
scope_options = {"全部资料": None}
scope_options.update({f"{doc['file_name']}": doc["id"] for doc in docs})
saved_top_k = selected_top_k(database.get_setting_value("top_k", str(TOP_K)), default=TOP_K)
available_top_k = top_k_options(saved_top_k)

with st.container(border=True):
    top_left, top_mid, top_right = st.columns([2, 1, 1])
    with top_left:
        selected_scope = st.selectbox("知识范围", list(scope_options.keys()), disabled=is_generating)
    with top_mid:
        top_k = st.selectbox(
            "检索数量",
            available_top_k,
            index=available_top_k.index(saved_top_k) if saved_top_k in available_top_k else 1,
            disabled=is_generating,
        )
    with top_right:
        st.selectbox("当前模式", ["DeepSeek" if saved_key else "未配置 API Key"], index=0, disabled=True)

if not saved_key:
    st.error("未配置 DeepSeek API Key。请先到“设置”页面填写 API Key，否则 AI 问答不会生成回答。")

selected_document_id = scope_options[selected_scope]
selected_document_name = selected_scope if selected_document_id else ""
examples = question_recommender.recommend_questions(
    database.list_chunks(selected_document_id) if selected_document_id else [],
    document_name=selected_document_name,
    limit=3,
)
with st.container(border=True):
    st.markdown("### 推荐问题")
    prompt_cols = st.columns(3)
    for col, example in zip(prompt_cols, examples):
        if col.button(example, use_container_width=True, disabled=is_generating):
            queue_question(example, int(top_k), selected_document_id)

assistant_wait_slot = None
with st.container(border=True, height=520, autoscroll=True, key="qa_chat_area"):
    if not st.session_state["qa_messages"]:
        st.markdown(
            '<div class="sm-empty-state"><h3>今天想学习什么？</h3>'
            '<p>输入一个和资料相关的问题，或者点击上方推荐问题开始。回答会展示引用来源，便于回到原文核对。</p></div>',
            unsafe_allow_html=True,
        )
    else:
        for message in st.session_state["qa_messages"]:
            if message["role"] == "user":
                render_user_message(message["content"])
            else:
                render_ai_message(message["content"], message.get("citations", []), message.get("mode_text", ""))
    if is_generating:
        assistant_wait_slot = st.empty()

question = st.chat_input(
    "请输入你的问题",
    disabled=is_generating,
    submit_mode="disable",
)

if question:
    queue_question(question, int(top_k), scope_options[selected_scope])

pending = st.session_state.get("qa_pending")
if pending and assistant_wait_slot is not None:
    with assistant_wait_slot.container():
        with st.chat_message("assistant"):
            with st.spinner("正在整理回答..."):
                try:
                    result = rag_engine.answer_question(
                        pending["question"],
                        top_k=int(pending["top_k"]),
                        document_id=pending["document_id"],
                    )
                except Exception as exc:
                    result = {
                        "answer": f"这次生成回答失败：{exc}。请检查设置页中的 API Key。",
                        "citations": [],
                        "used_llm": False,
                        "error_message": "回答生成失败",
                    }

    answer = result.get("answer", "这次没有生成有效回答，请稍后重试。")
    citations = result.get("citations", [])
    mode_text = mode_text_from_result(result)

    st.session_state["last_qa"] = {"question": pending["question"], **result}
    st.session_state["qa_messages"].append(
        {
            "role": "assistant",
            "content": answer,
            "citations": citations,
            "mode_text": mode_text,
        }
    )
    st.session_state["qa_pending"] = None
    st.rerun()

if st.session_state.get("last_qa") and st.session_state["last_qa"].get("used_llm"):
    with st.container(border=True):
        if st.button("将上一条回答保存为知识卡片", type="primary", disabled=is_generating):
            last = st.session_state["last_qa"]
            card_id = card_agent.save_answer_as_card(last["question"], last["answer"], last["citations"])
            st.success(f"已保存为知识卡片 #{card_id}。")

with st.container(border=True):
    st.markdown("**最近问答记录**")
    records = database.list_qa_records(limit=5)
    if records:
        for record in records:
            st.write(record["question"])
    else:
        st.write("还没有问答记录。")

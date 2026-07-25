import streamlit as st

from src import database, learning_agent, ui_theme
from src.startup import run_startup_loader


apply_theme = ui_theme.apply_theme
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar


st.set_page_config(page_title="学习 Agent - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("学习 Agent")
run_startup_loader()

page_title("学习 Agent", "根据资料和学习目标，直接生成可阅读、可沉淀的学习报告。")

st.markdown(
    """
    <style>
    .agent-action-spacer {
        height: 28px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def reset_agent_state() -> None:
    for key in ["agent_workspace", "agent_saved_card_ids"]:
        st.session_state.pop(key, None)


def render_list(title: str, items: list[str], checkbox_key_prefix: str | None = None) -> None:
    if not items:
        return
    with st.container(border=True):
        st.markdown(f"**{title}**")
        for index, item in enumerate(items, start=1):
            if checkbox_key_prefix:
                st.checkbox(str(item), key=f"{checkbox_key_prefix}_{index}_{item}")
            else:
                st.write(f"- {item}")


def render_formula_notes(notes: list[object]) -> None:
    if not notes:
        return
    with st.container(border=True):
        st.markdown("**关键公式理解**")
        for index, note in enumerate(notes, start=1):
            if isinstance(note, dict):
                st.markdown(f"**公式 {index}**")
                st.code(str(note.get("formula", "")), language="text")
                variables = note.get("variables", {})
                if variables:
                    st.markdown("参数说明")
                    for name, meaning in variables.items():
                        st.markdown(f"- `{name}`：{meaning}")
            else:
                st.write(f"- {note}")


def render_reading_report(workspace: learning_agent.AgentWorkspace) -> None:
    report = workspace.reading_report
    if not report:
        return

    st.markdown(f"### {report.get('title', '学习报告')}")
    basic_info = report.get("basic_info", {})
    info_cols = st.columns(3)
    info_cols[0].metric("文档", basic_info.get("document_name", workspace.plan.document_name))
    info_cols[1].metric("格式", basic_info.get("file_type", "未知"))
    info_cols[2].metric("片段", basic_info.get("chunk_count", 0))

    if report.get("one_sentence_summary"):
        with st.container(border=True):
            st.markdown("**一句话总览**")
            st.write(report["one_sentence_summary"])
            detail_items = report.get("one_sentence_detail", [])
            if detail_items:
                with st.expander("查看总览拆解"):
                    for item in detail_items:
                        st.write(f"- {item}")

    render_list("三句话总结", report.get("three_sentence_summary", []))

    sections = report.get("sections", {})
    for title in ["研究问题", "核心贡献", "方法思路", "证据与实验", "局限与追问"]:
        content = sections.get(title)
        if content:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.markdown(str(content))

    render_list("核心概念", [str(item) for item in report.get("core_concepts", [])])
    render_list("考点清单", report.get("exam_points", []))

    question_types = report.get("question_types", {})
    if question_types:
        with st.container(border=True):
            st.markdown("**题型拆分**")
            for label, items in question_types.items():
                if not items:
                    continue
                st.markdown(f"**{label}**")
                for item in items:
                    st.write(f"- {item}")

    render_list("易错点", report.get("pitfalls", []))
    render_list("自测题", report.get("quiz_questions", []))
    render_list("复习优先级", report.get("review_priority", []))
    formula_markdown = report.get("formula_markdown")
    if formula_markdown:
        with st.container(border=True):
            st.markdown(str(formula_markdown))
    else:
        render_formula_notes(report.get("formula_notes", []))
    render_list("可继续追问", report.get("follow_up_questions", []))


def render_key_points(workspace: learning_agent.AgentWorkspace) -> list[learning_agent.KeyPoint]:
    st.markdown("### 候选学习成果")
    selected_points = []
    for index, point in enumerate(workspace.key_points, start=1):
        with st.container(border=True):
            keep = st.checkbox(
                f"{index}. {point.title}",
                value=True,
                key=f"agent_keep_{workspace.plan.document_id}_{index}_{point.title}",
            )
            st.write(point.explanation)
            st.caption(f"复习问题：{point.review_question}")
            if keep:
                selected_points.append(point)
    return selected_points


docs = [doc for doc in database.list_documents() if doc["process_status"] == "已完成"]
if not docs:
    st.markdown(
        '<div class="sm-empty-state"><h3>还没有可用资料</h3><p>先到资料库上传并解析一份 PDF、TXT 或 Markdown，再启动学习 Agent。</p></div>',
        unsafe_allow_html=True,
    )
    st.stop()

with st.container(border=True):
    setup_cols = st.columns([2, 1, 1])
    options = {f"{doc['id']} · {doc['file_name']}": doc["id"] for doc in docs}
    default_doc_id = st.session_state.pop("agent_default_document_id", None)
    option_labels = list(options.keys())
    default_index = 0
    if default_doc_id:
        for index, label in enumerate(option_labels):
            if options[label] == default_doc_id:
                default_index = index
                break
    selected_label = setup_cols[0].selectbox("选择资料", option_labels, index=default_index)
    default_goal = st.session_state.pop("agent_default_goal", "快速理解")
    goal_index = learning_agent.GOAL_OPTIONS.index(default_goal) if default_goal in learning_agent.GOAL_OPTIONS else 0
    goal = setup_cols[1].selectbox("学习目标", learning_agent.GOAL_OPTIONS, index=goal_index)
    setup_cols[2].markdown('<div class="agent-action-spacer"></div>', unsafe_allow_html=True)
    if setup_cols[2].button("生成学习报告", type="primary", use_container_width=True):
        reset_agent_state()
        with st.spinner("Agent 正在整理学习报告..."):
            st.session_state["agent_workspace"] = learning_agent.build_agent_workspace(options[selected_label], goal)

workspace = st.session_state.get("agent_workspace")
if not workspace:
    st.markdown(
        '<div class="sm-empty-state"><h3>选择一份资料开始</h3><p>Agent 会根据学习目标生成报告，并提取可保存的候选学习成果。</p></div>',
        unsafe_allow_html=True,
    )
    st.stop()

st.info(workspace.message)

render_reading_report(workspace)
selected_points = render_key_points(workspace)

with st.container(border=True):
    st.markdown("### 下一步动作")
    st.write("确认后的知识点会保存到学习成果，后续可以进入复习中心。")
    action_cols = st.columns([1, 1, 2])
    if action_cols[0].button("保存为学习成果", type="primary", use_container_width=True, disabled=not selected_points):
        card_ids = learning_agent.save_key_points_as_cards(workspace.plan.document_name, selected_points)
        st.session_state["agent_saved_card_ids"] = card_ids
        st.success(f"已保存 {len(card_ids)} 个学习成果。")
    if action_cols[1].button("重新选择", use_container_width=True):
        reset_agent_state()
        st.rerun()

saved_ids = st.session_state.get("agent_saved_card_ids", [])
if saved_ids:
    st.success(f"本轮学习任务已完成，新增学习成果：{', '.join(f'#{card_id}' for card_id in saved_ids)}")
    with st.container(border=True):
        st.markdown("**自测预览**")
        for question in learning_agent.build_review_questions(selected_points):
            st.write(f"- {question}")

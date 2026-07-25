from pathlib import Path

import streamlit as st

from src import card_agent, database, ui_theme
from src.config import UPLOAD_DIR
from src.document_loader import detect_language, load_document
from src.learning_modes import DEFAULT_LEARNING_MODE, get_learning_mode_settings, normalize_learning_mode
from src.startup import run_startup_loader
from src.text_splitter import split_pages
from src.vector_store import get_vector_store


apply_theme = ui_theme.apply_theme
page_title = ui_theme.page_title
render_sidebar = ui_theme.render_sidebar
h = ui_theme.h
badge = ui_theme.badge
status_kind = ui_theme.status_kind
status_dot = ui_theme.status_dot


LABEL_LIBRARY = "\u8d44\u6599\u5e93"
STATUS_ALL = "\u5168\u90e8"
STATUS_DONE = "\u5df2\u5b8c\u6210"
STATUS_PROCESSING = "\u5904\u7406\u4e2d"
STATUS_FAILED = "\u5931\u8d25"
GOAL_PAPER = "\u8bba\u6587\u7cbe\u8bfb"


st.set_page_config(page_title=f"{LABEL_LIBRARY} - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar(LABEL_LIBRARY)
run_startup_loader()

page_title(LABEL_LIBRARY, "\u7ba1\u7406\u4f60\u7684\u5b66\u4e60\u8d44\u6599\uff0c\u5e76\u4ece\u5df2\u89e3\u6790\u6587\u6863\u751f\u6210\u5b66\u4e60\u6210\u679c\u3002")


def process_file(uploaded_file) -> None:
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in {".pdf", ".txt", ".md", ".markdown"}:
        st.error("\u6682\u4e0d\u652f\u6301\u8be5\u6587\u4ef6\u683c\u5f0f\uff0c\u8bf7\u4e0a\u4f20 PDF\u3001TXT \u6216 Markdown\u3002")
        return

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    save_path = UPLOAD_DIR / uploaded_file.name
    save_path.write_bytes(uploaded_file.getbuffer())

    doc_id = database.add_document(uploaded_file.name, save_path, suffix.replace(".", "").upper(), status=STATUS_PROCESSING)
    try:
        pages = load_document(save_path)
        all_text = "\n".join(page["text"] for page in pages)
        learning_mode = normalize_learning_mode(database.get_setting_value("learning_mode", DEFAULT_LEARNING_MODE))
        mode_settings = get_learning_mode_settings(learning_mode)
        chunks = split_pages(
            pages,
            chunk_size=int(mode_settings["chunk_size"]),
            overlap=int(mode_settings["chunk_overlap"]),
        )
        rows = []
        for chunk in chunks:
            vector_id = f"doc-{doc_id}-chunk-{chunk['chunk_index']}"
            rows.append({**chunk, "vector_id": vector_id})
        database.add_chunks(doc_id, rows)
        database.update_document_status(doc_id, STATUS_DONE, len(rows), detect_language(all_text))
        get_vector_store().rebuild_from_sqlite()
        st.success(f"\u6587\u6863\u5904\u7406\u5b8c\u6210\uff0c\u5df2\u6309\u201c{learning_mode}\u201d\u68c0\u7d22\u7c92\u5ea6\u5207\u5206\u8d44\u6599\u3002")
    except Exception as exc:
        database.update_document_status(doc_id, STATUS_FAILED, 0, "unknown")
        st.error(f"\u6587\u6863\u89e3\u6790\u5931\u8d25\uff1a{exc}")


uploaded = st.file_uploader(
    "\u4e0a\u4f20\u8d44\u6599",
    type=["pdf", "txt", "md", "markdown"],
    help="\u652f\u6301\u5355\u4e2a PDF\u3001TXT\u3001MD \u6216 Markdown \u6587\u4ef6\uff0c\u4e0a\u4f20\u540e\u70b9\u51fb\u5904\u7406\u3002",
)
if uploaded and st.button("\u5904\u7406\u4e0a\u4f20\u6587\u4ef6", type="primary"):
    process_file(uploaded)

st.markdown("### \u6700\u8fd1\u6587\u4ef6")
docs = database.list_documents()
status = st.radio("\u7b5b\u9009\u72b6\u6001", [STATUS_ALL, STATUS_DONE, STATUS_PROCESSING, STATUS_FAILED], horizontal=True)
filtered = [doc for doc in docs if status == STATUS_ALL or doc["process_status"] == status]

if filtered:
    rows = []
    for doc in filtered:
        rows.append(
            "<tr>"
            f"<td>{h(doc['file_name'])}</td>"
            f"<td>{h(doc['file_type'])}</td>"
            f"<td>{status_dot(doc['process_status'], status_kind(doc['process_status']))}</td>"
            f"<td class=\"num\">{h(doc['chunk_count'])}</td>"
            f"<td class=\"num\">{h(doc['card_count'])}</td>"
            f"<td>{h(doc['upload_time'])}</td>"
            "</tr>"
        )
    st.markdown(
        '<table class="sm-table"><thead><tr>'
        '<th>\u6587\u6863\u540d</th><th>\u7c7b\u578b</th><th>\u72b6\u6001</th><th class="num">\u7247\u6bb5</th><th class="num">\u5361\u7247</th><th>\u4e0a\u4f20\u65f6\u95f4</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table>',
        unsafe_allow_html=True,
    )

    st.write("")
    with st.container(border=True):
        action_left, action_mid, action_right = st.columns([2, 1, 1])
        selected = action_left.selectbox("\u9009\u62e9\u6587\u6863", [f"{doc['id']} - {doc['file_name']}" for doc in filtered])
        selected_id = int(selected.split(" - ", 1)[0])
        if action_mid.button(GOAL_PAPER, type="primary", use_container_width=True):
            st.session_state["agent_default_document_id"] = selected_id
            st.session_state["agent_default_goal"] = GOAL_PAPER
            st.switch_page("pages/3_\u5b66\u4e60Agent.py")
        if action_right.button("\u751f\u6210\u5b66\u4e60\u6210\u679c", use_container_width=True):
            card_ids = card_agent.generate_cards_from_document(selected_id)
            if card_ids:
                st.success(f"\u5df2\u751f\u6210 {len(card_ids)} \u4e2a\u5b66\u4e60\u6210\u679c\u3002")
            else:
                st.warning("\u6ca1\u6709\u751f\u6210\u5b66\u4e60\u6210\u679c\u3002\u8bf7\u786e\u8ba4\u5df2\u5728\u8bbe\u7f6e\u9875\u586b\u5199\u6709\u6548 DeepSeek API Key\u3002")

        st.divider()
        st.markdown("**\u5220\u9664\u8d44\u6599**")
        st.caption("\u5220\u9664\u540e\u4f1a\u79fb\u9664\u8be5\u6587\u6863\u3001\u68c0\u7d22\u7247\u6bb5\u3001\u7531\u5b83\u751f\u6210\u7684\u5b66\u4e60\u6210\u679c\u548c\u76f8\u5173\u590d\u4e60\u8bb0\u5f55\u3002")
        confirm_delete = st.checkbox("\u6211\u786e\u8ba4\u8981\u5220\u9664\u5f53\u524d\u9009\u4e2d\u7684\u8d44\u6599", key=f"delete_confirm_{selected_id}")
        if st.button("\u5220\u9664\u5f53\u524d\u8d44\u6599", use_container_width=True, disabled=not confirm_delete):
            if database.delete_document(selected_id):
                get_vector_store().rebuild_from_sqlite()
                st.success("\u8d44\u6599\u5df2\u5220\u9664\u3002\u9700\u8981\u7684\u8bdd\uff0c\u53ef\u4ee5\u91cd\u65b0\u4e0a\u4f20 Markdown \u6587\u4ef6\u4ee5\u4f7f\u7528\u65b0\u7684\u89e3\u6790\u5668\u3002")
                st.rerun()
            else:
                st.warning("\u6ca1\u6709\u627e\u5230\u8981\u5220\u9664\u7684\u8d44\u6599\u3002")
else:
    empty_icon = ui_theme.svg_data_uri("empty.svg")
    empty_img = f'<img src="{empty_icon}" alt="" />' if empty_icon else ""
    st.markdown(
        f'<div class="sm-empty-state">{empty_img}<h3>\u8d44\u6599\u5e93\u4e3a\u7a7a</h3><p>\u4e0a\u4f20\u7b2c\u4e00\u4efd\u6587\u6863\u540e\uff0c\u8fd9\u91cc\u4f1a\u663e\u793a\u89e3\u6790\u72b6\u6001\u3001\u7247\u6bb5\u6570\u91cf\u548c\u53ef\u751f\u6210\u5361\u7247\u6570\u91cf\u3002</p></div>',
        unsafe_allow_html=True,
    )

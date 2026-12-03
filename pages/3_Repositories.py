"""Manage saved repository indexes."""
import json
from pathlib import Path

import streamlit as st

from repository import remove_repository, repository_label
from store import read_chunks, read_meta
from ui_helpers import repository_statistics
from ui_theme import apply_theme

st.set_page_config(page_title="Repositories")
apply_theme()

chat_sessions = st.session_state.setdefault("chat_sessions", {})
active_chat_ids = st.session_state.setdefault("active_chat_ids", {})


def dismiss_remove_dialog():
    st.session_state.pop("pending_repository_removal", None)


@st.dialog(
    "Remove repository?", icon=":material/delete_outline:",
    on_dismiss=dismiss_remove_dialog)
def confirm_repository_removal(repo, label):
    st.write(f"Remove **{label}** from this app?")
    st.caption(
        "This only removes the saved index from this app. Your local folder, "
        "GitHub checkout, and remote repository will not be changed.")
    cancel_column, remove_column = st.columns(2)
    if cancel_column.button("Cancel", key="cancel_repository_removal",
                            width="stretch"):
        dismiss_remove_dialog()
        st.rerun()
    if remove_column.button(
            "Remove repository", key="confirm_repository_removal",
            type="primary", width="stretch", icon=":material/delete:"):
        try:
            remove_repository(repo)
        except (OSError, ValueError) as error:
            st.error(f"Could not remove this repository: {error}")
        else:
            chat_sessions.pop(repo, None)
            active_chat_ids.pop(repo, None)
            st.session_state.get("indexing_states", {}).pop(repo, None)
            st.session_state.get("repository_freshness", {}).pop(repo, None)
            remaining = sorted(
                path.parent.name for path in Path("data").glob("*/meta.json"))
            fallback = remaining[0] if remaining else None
            if st.session_state.get("main_repository") == repo:
                st.session_state["main_repository"] = fallback
            if st.session_state.get("active_repository") == repo:
                st.session_state["active_repository"] = fallback
            st.session_state.pop("pending_repository_removal", None)
            st.session_state["repository_removal_notice"] = (
                f"{label} was removed from this app.")
            st.rerun()


st.title("Repositories")
st.caption("Manage the codebases saved in this app.")

notice = st.session_state.pop("repository_removal_notice", None)
if notice:
    st.info(notice)

repo_folders = sorted(Path("data").glob("*/meta.json"), key=lambda path: path.parent.name)
if not repo_folders:
    st.info("No indexed repositories yet. Connect a local folder or GitHub repository first.")
else:
    st.markdown(
        f'<div class="cw-repositories-heading">'
        f'<span>Indexed repositories</span>'
        f'<span class="cw-repository-count">{len(repo_folders)}</span></div>',
        unsafe_allow_html=True)

    labels = {}
    metadata = {}
    for meta_file in repo_folders:
        repo = meta_file.parent.name
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        metadata[repo] = meta
        labels[repo] = repository_label(repo, meta)
        stats = repository_statistics(read_chunks(meta_file.parent))
        source_type = "Local folder" if meta.get("source_type") == "local" else "GitHub"
        revision_type = "Snapshot" if source_type == "Local folder" else "Commit"
        revision = str(meta.get("commit", ""))[:7]
        details = f"{source_type} · {stats['files']} indexed files"
        if revision:
            details += f" · {revision_type} {revision}"

        with st.container(border=True, key=f"repository-card-{repo}"):
            icon_column, details_column, action_column = st.columns(
                [0.75, 8, 0.8], vertical_alignment="center")
            icon_column.markdown(":material/folder_open:")
            details_column.markdown(
                f'<div class="cw-repository-name">{labels[repo]}</div>'
                f'<div class="cw-repository-details">{details}</div>',
                unsafe_allow_html=True)
            if action_column.button(
                    "×", key=f"remove-repository-{repo}",
                    help=f"Remove {labels[repo]}"):
                st.session_state["pending_repository_removal"] = repo
                st.rerun()

    pending = st.session_state.get("pending_repository_removal")
    if pending in metadata:
        confirm_repository_removal(pending, labels[pending])

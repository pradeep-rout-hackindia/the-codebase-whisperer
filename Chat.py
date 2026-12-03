"""Repository chat. Run with: python -m streamlit run Chat.py"""
import json
import time
from datetime import datetime
from html import escape
from pathlib import Path, PurePosixPath

import streamlit as st
from dotenv import load_dotenv

from answer import ask
from repository import (
    connect_github_repository,
    connect_local_repository,
    local_folder_toggle_allowed,
    local_folders_enabled,
    local_repository_id,
    repository_label,
    validate_github_url,
    validate_local_folder,
)
from store import read_chunks, read_meta
from ui_helpers import (
    add_chat_message,
    answer_markdown,
    create_chat,
    indexing_status,
    indexing_status_tone,
    migrate_legacy_chats,
    repository_chat_state,
    repository_statistics,
    source_reference,
    source_needs_refresh,
    suggested_questions,
)
from ui_theme import apply_theme

load_dotenv()
st.set_page_config(page_title="Codebase Whisperer")
apply_theme()


def choose_local_folder():
    """Open a native folder picker on the machine running Streamlit."""
    root = None
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory(title="Choose a project folder")
        if selected:
            st.session_state["local_folder_path"] = selected
    except ImportError:
        st.session_state["local_folder_picker_error"] = (
            "The folder dialog is unavailable in this environment. Enter the "
            "project directory path instead.")
    except tk.TclError:
        st.session_state["local_folder_picker_error"] = (
            "The folder dialog is unavailable in this environment. Enter the "
            "project directory path instead.")
    finally:
        if root is not None:
            root.destroy()

chat_sessions = st.session_state.setdefault("chat_sessions", {})
active_chat_ids = st.session_state.setdefault("active_chat_ids", {})
legacy_history = st.session_state.pop("history", {})
legacy_active_chats = st.session_state.pop("active_chats", {})
migrate_legacy_chats(
    chat_sessions, active_chat_ids, legacy_history, legacy_active_chats)

initial_repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
new_chat_repo = st.session_state.get("main_repository")
if new_chat_repo not in initial_repos:
    new_chat_repo = st.session_state.get("active_repository")
if new_chat_repo not in initial_repos:
    new_chat_repo = initial_repos[0] if initial_repos else None
if st.sidebar.button(
        "New chat", key="start-new-chat", icon=":material/add:",
        use_container_width=True, disabled=new_chat_repo is None):
    repo_chats = chat_sessions.setdefault(new_chat_repo, [])
    repo_chats[:] = [chat for chat in repo_chats if chat["messages"]]
    new_chat = create_chat()
    repo_chats.append(new_chat)
    active_chat_ids[new_chat_repo] = new_chat["id"]
    st.rerun()

local_folder_ui_available = local_folder_toggle_allowed()
if local_folder_ui_available:
    st.session_state.setdefault(
        "ui_local_folders_enabled", local_folders_enabled())
with st.sidebar.popover(
        "Local folders",
        help="Local filesystem access for this Streamlit session"):
    st.caption(
        "Reads files on the machine running Streamlit, not on the browser user's "
        "computer.")
    if local_folder_ui_available:
        st.checkbox(
            "Enable local folder access for this session",
            key="ui_local_folders_enabled")
        local_access_enabled = st.session_state["ui_local_folders_enabled"]
    else:
        st.checkbox(
            "Enable local folder access for this session",
            value=local_folders_enabled(),
            disabled=True)
        st.caption(
            "Locked. Set `CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE=1` on a "
            "trusted instance to enable the session toggle.")
        local_access_enabled = local_folders_enabled()

st.sidebar.markdown(
    '<div class="cw-section-label">REPOSITORY</div>', unsafe_allow_html=True)
indexing_states = st.session_state.setdefault("indexing_states", {})

connect_expander_label = (
    "Connect another repository" if initial_repos else "Connect a repository")
with st.sidebar.expander(
        connect_expander_label, expanded=not initial_repos):
    connection_type = st.radio(
        "Connection type", ["Local Folder", "GitHub Repository"],
        index=0 if local_access_enabled else 1, horizontal=True,
        format_func=lambda choice: (
            "🔒 Local Folder (locked)"
            if choice == "Local Folder" and not local_access_enabled else choice))
    if connection_type == "Local Folder":
        st.caption(
            "The folder is read by the machine running Streamlit, not your browser.")
        if not local_access_enabled:
            if local_folder_ui_available:
                st.markdown(
                    '<div class="cw-muted-note">🔒 Local folder access is off. '
                    'Enable it from the Local folders menu for this session.</div>',
                    unsafe_allow_html=True)
            else:
                st.markdown(
                    '<div class="cw-muted-note">🔒 Local folders are locked. On a '
                    'trusted local instance, set '
                    '<code>CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE=1</code> to '
                    'enable the session toggle. Hosted apps cannot access your '
                    'computer files.</div>',
                    unsafe_allow_html=True)
        else:
            path_column, browse_column = st.columns([5, 1], vertical_alignment="bottom")
            with path_column:
                local_path = st.text_input(
                    "Project directory path", key="local_folder_path",
                    placeholder="Choose a folder or enter its path")
            with browse_column:
                st.button(
                    "Browse", key="browse_local_folder", width="stretch",
                    icon=":material/folder_open:", on_click=choose_local_folder)
            picker_error = st.session_state.pop("local_folder_picker_error", None)
            if picker_error:
                st.caption(picker_error)
            local_submitted = st.button(
                "Connect and index", key="connect_local_folder",
                icon=":material/add_link:")
            if local_submitted:
                repo_id = None
                status = None
                try:
                    folder = validate_local_folder(local_path)
                    repo_id = local_repository_id(folder)
                    indexing_states[repo_id] = "indexing"
                    with st.status("Indexing local folder...",
                                   expanded=False) as status:
                        connected_repo = connect_local_repository(
                            local_path,
                            ui_enabled=(local_access_enabled
                                        if local_folder_ui_available else None))
                        status.update(label="Repository indexed", state="complete")
                except ValueError as error:
                    if repo_id:
                        indexing_states[repo_id] = "failed"
                    if status:
                        status.update(label="Indexing failed", state="error")
                    st.error(str(error))
                except Exception:
                    if repo_id:
                        indexing_states[repo_id] = "failed"
                    if status:
                        status.update(label="Indexing failed", state="error")
                    st.error(
                        "Could not connect or index this folder. Check that it exists, "
                        "is readable, and contains supported files.")
                except SystemExit as error:
                    if repo_id:
                        indexing_states[repo_id] = "failed"
                    if status:
                        status.update(label="Indexing failed", state="error")
                    st.error(str(error))
                else:
                    indexing_states.pop(connected_repo, None)
                    st.session_state["active_repository"] = connected_repo
                    st.session_state["main_repository"] = connected_repo
                    st.success("Local folder connected and indexed.")
    else:
        st.caption(
            "Public repositories work without credentials. Git credentials on this "
            "machine are used for private repositories.")
        with st.form("connect_github_repository"):
            github_url = st.text_input(
                "GitHub repository URL",
                placeholder="https://github.com/owner/repo")
            github_submitted = st.form_submit_button("Connect and index")
        if github_submitted:
            repo_id = None
            status = None
            try:
                url = validate_github_url(github_url)
                repo_id = url.removeprefix("https://github.com/").replace("/", "__")
                indexing_states[repo_id] = "indexing"
                with st.status("Connecting and indexing GitHub repository...",
                               expanded=False) as status:
                    connected_repo = connect_github_repository(url)
                    status.update(label="Repository indexed", state="complete")
            except ValueError as error:
                if repo_id:
                    indexing_states[repo_id] = "failed"
                if status:
                    status.update(label="Indexing failed", state="error")
                st.error(str(error))
            except Exception:
                if repo_id:
                    indexing_states[repo_id] = "failed"
                if status:
                    status.update(label="Indexing failed", state="error")
                st.error("Could not connect or index this GitHub repository.")
            except SystemExit as error:
                if repo_id:
                    indexing_states[repo_id] = "failed"
                if status:
                    status.update(label="Indexing failed", state="error")
                st.error(str(error))
            else:
                indexing_states.pop(connected_repo, None)
                st.session_state["active_repository"] = connected_repo
                st.session_state["main_repository"] = connected_repo
                st.success("GitHub repository connected and indexed.")

indexed_repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
repo = None
if indexed_repos:
    repository_expander = st.sidebar.expander("Repository", expanded=False)
    active_repo = st.session_state.get("active_repository")
    if active_repo not in indexed_repos:
        active_repo = indexed_repos[0]
    if st.session_state.get("main_repository") not in indexed_repos:
        st.session_state["main_repository"] = active_repo
    labels = {
        name: repository_label(
            name, json.loads((Path("data") / name / "meta.json").read_text(encoding="utf-8")))
        for name in indexed_repos
    }
    repo = repository_expander.selectbox(
        "Indexed repository", indexed_repos,
        format_func=lambda name: labels[name], key="main_repository")
    st.session_state["active_repository"] = repo
else:
    st.sidebar.caption("Connect a repository to get started.")

if repo:
    index_folder = Path("data") / repo
    meta_file = index_folder / "meta.json"
    meta = read_meta(index_folder)
    chunks = read_chunks(index_folder)
    stats = repository_statistics(chunks)
    indexed_at = meta_file.stat().st_mtime
    last_indexed = datetime.fromtimestamp(indexed_at).astimezone().strftime(
        "%Y-%m-%d %H:%M %Z")
    freshness_cache = st.session_state.setdefault("repository_freshness", {})
    cached_freshness = freshness_cache.get(repo)
    now = time.monotonic()
    if (cached_freshness and cached_freshness[0] == meta_file.stat().st_mtime_ns
            and now - cached_freshness[1] < 15):
        refresh_required = cached_freshness[2]
    else:
        refresh_required = source_needs_refresh(repo, meta, meta_file, chunks)
        freshness_cache[repo] = (
            meta_file.stat().st_mtime_ns, now, refresh_required)
    health_status = indexing_status(
        True, indexing_states.get(repo), refresh_required)
    source_name = "Local Folder" if meta.get("source_type") == "local" else "GitHub"
    if source_name == "Local Folder":
        repository_name = meta.get("name") or "Connected folder"
    else:
        repository_name = "/".join(meta.get("url", "").rstrip("/").split("/")[-2:])
        repository_name = repository_name or repo
    repo_chats, active_chat = repository_chat_state(
        chat_sessions, active_chat_ids, repo)
    active_history = active_chat["messages"] if active_chat else []

    with repository_expander.container(key="repository-health-card"):
        tone = indexing_status_tone(health_status)
        st.markdown(
            '<div class="cw-repo-card-header">'
            f'<div><div class="cw-repo-title">{escape(repository_name)}</div>'
            f'<div class="cw-repo-source">{escape(source_name)}</div></div>'
            f'<span class="cw-status-pill cw-status-{tone}">'
            f'{escape(health_status)}</span></div>',
            unsafe_allow_html=True)
        st.markdown(
            f'<div class="cw-repo-meta">Last indexed · {escape(last_indexed)}</div>'
            '<div class="cw-stat-grid">'
            f'<div class="cw-stat-tile"><div class="cw-stat-value">{stats["files"]}</div>'
            '<div class="cw-stat-label">Indexed files</div></div>'
            f'<div class="cw-stat-tile"><div class="cw-stat-value">{stats["chunks"]}</div>'
            '<div class="cw-stat-label">Code chunks</div></div></div>',
            unsafe_allow_html=True)
        st.markdown(
            '<div class="cw-language-line"><strong>Languages</strong> · '
            f'{escape(", ".join(stats["languages"]) or "Not detected")}</div>',
            unsafe_allow_html=True)
        language = st.selectbox(
            "Answer language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])
        if st.button("Refresh index", key=f"refresh-index-{repo}"):
            indexing_states[repo] = "indexing"
            status = None
            try:
                with st.status("Refreshing repository index...",
                               expanded=False) as status:
                    if meta.get("source_type") == "local":
                        refreshed_repo = connect_local_repository(
                            meta["local_path"],
                            ui_enabled=(local_access_enabled
                                        if local_folder_ui_available else None))
                    else:
                        refreshed_repo = connect_github_repository(meta["url"])
                    status.update(label="Repository refreshed", state="complete")
                if refreshed_repo != repo:
                    raise RuntimeError("The refreshed repository ID changed.")
            except ValueError as error:
                indexing_states[repo] = "failed"
                if status:
                    status.update(label="Indexing failed", state="error")
                st.error(f"Repository refresh failed: {error}")
            except Exception:
                indexing_states[repo] = "failed"
                if status:
                    status.update(label="Indexing failed", state="error")
                st.error("Repository refresh failed. Check access and try again.")
            else:
                indexing_states.pop(repo, None)
                freshness_cache.pop(repo, None)
                st.rerun()

    st.sidebar.subheader("Recent chats")
    visible_chats = [chat for chat in reversed(repo_chats) if chat["messages"]]
    if visible_chats:
        for chat in visible_chats:
            title = chat["title"]
            label = title if len(title) <= 34 else title[:31] + "..."
            if st.sidebar.button(
                    label, key=f"open-chat-{repo}-{chat['id']}",
                    help=title,
                    type="primary" if chat["id"] == active_chat_ids.get(repo)
                    else "secondary",
                    use_container_width=True):
                repo_chats.remove(chat)
                repo_chats.append(chat)
                active_chat_ids[repo] = chat["id"]
                st.rerun()
        if st.sidebar.button("Clear chats", key=f"clear-chats-{repo}"):
            repo_chats.clear()
            active_chat_ids.pop(repo, None)
            st.rerun()
    else:
        st.sidebar.caption("Chats will appear here after your first question.")

    changes_file = Path("data") / repo / "changes.md"
else:
    repo_chats = []
    active_chat = None
    active_history = []
    chunks = []
    changes_file = None
    freshness_cache = st.session_state.setdefault("repository_freshness", {})
    language = st.sidebar.selectbox(
        "Answer language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])
    st.sidebar.caption("Connect a repository to see its health and ask questions.")
    st.sidebar.subheader("Recent chats")
    st.sidebar.caption("Connect a repository to start chatting.")


def show_question(question):
    st.markdown(
        '<div class="cw-question-label">Question</div>'
        f'<div class="cw-user-bubble">{escape(str(question))}</div>',
        unsafe_allow_html=True)


def show(reply, meta):
    if not reply["found"]:
        st.info("I couldn't find this in the repository.")
    claims = reply.get("claims", [])
    st.markdown('<div class="cw-analysis-label">Analysis</div>',
                unsafe_allow_html=True)
    summary = reply.get("summary") or next(
        (claim["text"] for claim in claims
         if claim.get("status") == "quote_found" or claim.get("verified")),
        "No answer was established from the retrieved code.")
    st.markdown(f'<div class="cw-answer-summary">{escape(str(summary))}</div>',
                unsafe_allow_html=True)

    flow = []
    seen_paths = set()
    for claim in claims:
        for citation in claim.get("citations", []):
            label = str(citation.get("label", "Source"))
            source_path = label.rsplit(":", 1)[0] if ":" in label else label
            if source_path not in seen_paths:
                seen_paths.add(source_path)
                flow.append((PurePosixPath(source_path).stem,
                             citation.get("link", "")))
    if flow:
        chips = '<span class="cw-flow-label">Flow described in the answer</span>'
        for index, (name, link) in enumerate(flow):
            if index:
                chips += '<span class="cw-flow-arrow">&rarr;</span>'
            chips += source_reference(name, link)
        st.markdown(f'<div class="cw-flow-strip">{chips}</div>',
                    unsafe_allow_html=True)

    if any(claim.get("status") == "quote_found" or
           ("status" not in claim and claim.get("verified")) for claim in claims):
        st.markdown('<div class="cw-evidence-legend"><span>&#10003;</span> Quote found</div>',
                    unsafe_allow_html=True)
    if claims:
        st.markdown('<div class="cw-flow-heading">Execution flow</div>',
                    unsafe_allow_html=True)
    unknown = []
    for index, claim in enumerate(claims, 1):
        status = claim.get("status")
        if status is None:  # Chats saved before claim statuses were introduced.
            status = "quote_found" if claim.get("verified") else "inference"
        if status == "unknown":
            unknown.append(str(claim.get("text", "")))
            continue
        citations = claim.get("citations", [])
        references = "".join(
            source_reference(c.get("label", "Source"), c.get("link", ""))
            for c in citations)
        marker = ('<span class="cw-inference-marker">Inferred from code</span>'
                  if status == "inference" else "")
        reference_cell = (f'<div class="cw-step-references">{references}</div>'
                          if references else
                          '<div class="cw-step-references cw-no-reference">No quote</div>')
        st.markdown(
            '<div class="cw-answer-step">'
            f'<div class="cw-step-number">{index}</div>'
            f'<div class="cw-step-text">{escape(str(claim.get("text", "")))}'
            f'{marker}</div>{reference_cell}</div>',
            unsafe_allow_html=True)

    if unknown or reply.get("missing"):
        missing_items = [*unknown]
        if reply.get("missing"):
            missing_items.append(str(reply["missing"]))
        st.markdown(
            '<div class="cw-not-established"><div class="cw-block-title">'
            'Not established</div><ul>'
            + "".join(f"<li>{escape(item)}</li>" for item in missing_items)
            + "</ul></div>", unsafe_allow_html=True)

    source_files = {
        source.get("path") for source in reply.get("sources", [])
        if source.get("path") and source.get("kind") not in
        {"commit", "issue", "pull request"}
    }
    revision_kind = "snapshot" if meta.get("source_type") == "local" else "commit"
    revision = str(meta.get("commit", ""))[:7] or "unknown"
    st.markdown(
        '<div class="cw-answer-footer">'
        f'Based on {len(source_files)} files at {revision_kind} '
        f'<code>{escape(revision)}</code>. Static reading only; no code was '
        'executed for this answer.</div>', unsafe_allow_html=True)

    sources = reply.get("sources", [])
    with st.expander(f"Evidence ({len(sources)} retrieved sources)"):
        for index, source in enumerate(sources, 1):
            label = source["path"]
            if "url" not in source:
                label += f":{source['start']}-{source['end']}"
            reference = source_reference(label, source.get("link", ""))
            symbol = escape(str(source.get("symbol", "")))
            st.markdown(f"{index}. {reference} &middot; {symbol}",
                        unsafe_allow_html=True)


def answer_actions(question, reply, file_name, key):
    with st.popover("Answer options", key=key):
        st.download_button(
            "Download Markdown",
            answer_markdown(question, reply),
            file_name=file_name,
            mime="text/markdown",
            key=f"{key}-download")


def suggestion_grid(suggestions, repository):
    selected = None
    columns = st.columns(2)
    for index, suggestion in enumerate(suggestions):
        if columns[index % 2].button(
                suggestion, key=f"suggest-{repository}-{index}"):
            selected = suggestion
    return selected


suggested_question = None
if repo:
    suggestions = suggested_questions(chunks)
    if not active_history:
        st.markdown(
            '<section class="cw-empty-state">'
            '<p class="cw-eyebrow">ASK THE CODE</p>'
            f'<h1 class="cw-empty-heading">What do you want to know about '
            f'{escape(repository_name)}?</h1>'
            f'<p class="cw-empty-support">Ask a question about '
            f'{stats["chunks"]} indexed code chunks.</p></section>',
            unsafe_allow_html=True)
        suggested_question = suggestion_grid(suggestions, repo)
    else:
        st.markdown(
            f'<div class="cw-chat-heading">{escape(active_chat["title"])}</div>',
            unsafe_allow_html=True)
        for history_index, (question, reply) in enumerate(active_history):
            show_question(question)
            show(reply, meta)
            chat_id = active_chat["id"] if active_chat else "none"
            answer_actions(
                question, reply,
                f"answer-{repo}-{chat_id}-{history_index + 1}.md",
                f"answer-options-{repo}-{chat_id}-{history_index}")
        with st.expander("Suggested questions", expanded=False):
            suggested_question = suggestion_grid(suggestions, repo)

    if changes_file and changes_file.exists():
        with st.expander("Recent changes"):
            st.markdown(changes_file.read_text(encoding="utf-8"))
    st.markdown(
        f'<div class="cw-composer-meta"><span class="cw-repo-name">'
        f'{escape(repository_name)}</span> · Answer language: {escape(language)}</div>',
        unsafe_allow_html=True)
    question = st.chat_input("Ask about this codebase")
    question = question or suggested_question
    if question:
        show_question(question)
        try:
            with st.spinner("Reading the code..."):
                reply = ask(repo, question, language)
        except Exception as error:
            st.error(f"Request failed: {error}")
        else:
            if active_chat is None:
                active_chat = create_chat()
                repo_chats.append(active_chat)
                active_chat_ids[repo] = active_chat["id"]
            add_chat_message(active_chat, question, reply)
            repo_chats.remove(active_chat)
            repo_chats.append(active_chat)
            st.rerun()
else:
    st.markdown(
        '<section class="cw-empty-state">'
        '<p class="cw-eyebrow">GET STARTED</p>'
        '<h1 class="cw-empty-heading">Point me at a codebase.</h1>'
        '<p class="cw-empty-support">Connect and index a repository to begin asking '
        'questions.</p>'
        '<div class="cw-steps">'
        '<div class="cw-step-card"><div class="cw-step-number">01</div>'
        '<div class="cw-step-title">Connect</div>'
        '<div class="cw-step-description">Choose a local folder or GitHub repository.</div></div>'
        '<div class="cw-step-card"><div class="cw-step-number">02</div>'
        '<div class="cw-step-title">Index</div>'
        '<div class="cw-step-description">Build a searchable codebase index.</div></div>'
        '<div class="cw-step-card"><div class="cw-step-number">03</div>'
        '<div class="cw-step-title">Ask</div>'
        '<div class="cw-step-description">Ask questions and inspect cited sources.</div></div>'
        '</div></section>',
        unsafe_allow_html=True)
    st.chat_input("Connect a repository to start asking", disabled=True)

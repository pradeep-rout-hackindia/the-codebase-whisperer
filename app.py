"""Web chat.  Run with:  streamlit run app.py"""
import json
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from answer import ask
from repository import (
    connect_github_repository,
    connect_local_repository,
    local_folders_enabled,
    repository_label,
)

load_dotenv()
st.set_page_config(page_title="Codebase Whisperer")
st.title("Codebase Whisperer")

st.sidebar.header("Connect a repository")
connection_type = st.sidebar.radio(
    "Repository connection", ["Local Folder", "GitHub Repository"])

if connection_type == "Local Folder":
    st.sidebar.caption(
        "Local folders are read by the machine running Streamlit, not your browser. "
        "A hosted app cannot access files on your computer.")
    if not local_folders_enabled():
        st.sidebar.warning(
            "Local folder access is disabled by default. For a trusted local run, set "
            "CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS=0. Hosted apps cannot access your "
            "computer's files; use GitHub Repository instead.")
    else:
        with st.sidebar.form("connect_local_folder"):
            local_path = st.text_input("Project directory path")
            local_submitted = st.form_submit_button("Connect and index")
        if local_submitted:
            try:
                with st.spinner("Indexing the local folder..."):
                    connected_repo = connect_local_repository(local_path)
            except ValueError as error:
                st.sidebar.error(str(error))
            except Exception:
                st.sidebar.error(
                    "Could not connect or index this folder. Check that it exists, "
                    "is readable, and contains supported files.")
            except SystemExit as error:
                st.sidebar.error(str(error))
            else:
                st.session_state["active_repository"] = connected_repo
                st.session_state["main_repository"] = connected_repo
                st.sidebar.success("Local folder connected and indexed.")
elif connection_type == "GitHub Repository":
    st.sidebar.caption(
        "Public repositories are supported. Private repositories use credentials "
        "configured with Git on this machine.")
    with st.sidebar.form("connect_github_repository"):
        github_url = st.text_input("GitHub repository URL")
        github_submitted = st.form_submit_button("Connect and index")
    if github_submitted:
        try:
            with st.spinner("Checking GitHub access and indexing..."):
                connected_repo = connect_github_repository(github_url)
        except ValueError as error:
            st.sidebar.error(str(error))
        except Exception:
            st.sidebar.error("Could not connect or index this GitHub repository.")
        except SystemExit as error:
            st.sidebar.error(str(error))
        else:
            st.session_state["active_repository"] = connected_repo
            st.session_state["main_repository"] = connected_repo
            st.sidebar.success("GitHub repository connected and indexed.")

indexed_repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
repo = None
if indexed_repos:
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
    repo = st.sidebar.selectbox(
        "Indexed repository", indexed_repos,
        format_func=lambda name: labels[name], key="main_repository")
    st.session_state["active_repository"] = repo
else:
    st.sidebar.info("Connect a repository to begin.")

language = st.sidebar.selectbox("Answer language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])
st.sidebar.caption("✅ Verified: the quoted code exists at the cited lines.\n\n"
                   "⚠️ Assumption: no matching quote was found.\n\n"
                   "Each question is answered on its own.")
if repo:
    changes = Path("data") / repo / "changes.md"
    if changes.exists():
        with st.expander("Recent changes"):
            st.markdown(changes.read_text(encoding="utf-8"))

    history = st.session_state.setdefault("history", {}).setdefault(repo, [])
else:
    history = []


def show(reply):
    if not reply["found"]:
        st.info("I couldn't find this in the repository.")
    for claim in reply["claims"]:
        icon = "✅" if claim["verified"] else "⚠️ **Assumption:**"
        links = " · ".join(
            f"[{c['label']}]({c['link']})" if c["link"] else c["label"]
            for c in claim["citations"])
        st.markdown(f"{icon} {claim['text']}" + (f"  \n{links}" if links else ""))
    if reply["missing"]:
        st.caption(f"Not determined: {reply['missing']}")
    with st.expander("Retrieved sources"):
        for s in reply["sources"]:
            label = f"{s['path']}:{s['start']}-{s['end']}"
            source = f"[{label}]({s['link']})" if s["link"] else label
            st.markdown(f"{source} {s['symbol']}")


for question, reply in history:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        show(reply)

if repo:
    if question := st.chat_input("Ask about this codebase"):
        st.chat_message("user").write(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Reading the code..."):
                    reply = ask(repo, question, language)
            except Exception as error:
                st.error(f"Request failed: {error}")
            else:
                history.append((question, reply))
                show(reply)

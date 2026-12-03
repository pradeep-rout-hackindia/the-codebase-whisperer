"""Create, review, and export GitHub action drafts without executing them."""
import json
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import actions
from ui_theme import apply_theme

load_dotenv()
st.set_page_config(page_title="GitHub action drafts")
apply_theme()
st.title("GitHub action drafts")

try:
    target = actions.target_repo()
except ValueError as error:
    st.warning(str(error))
    st.stop()
st.info(
    "This page creates and exports drafts only. It does not write to GitHub or "
    "change any repository files.")

repos = []
for meta_file in sorted(Path("data").glob("*/meta.json")):
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    if meta.get("source_type", "github") != "local":
        repos.append(meta_file.parent.name)
if not repos:
    st.warning("No GitHub repository indexed yet. Local folders can be used for chat and onboarding.")
    st.stop()
active_repo = st.session_state.get("active_repository")
index = repos.index(active_repo) if active_repo in repos else 0
repo = st.selectbox("Use code from", repos, index=index, key="actions_repository")
st.session_state["active_repository"] = repo
kind = st.radio("Action", ["Issue", "Pull request"], horizontal=True)
request = st.text_area("What should it be about?")

if st.button("Create draft", disabled=not request.strip()):
    st.session_state.pop("draft", None)
    try:
        with st.spinner("Drafting..."):
            make = actions.draft_issue if kind == "Issue" else actions.draft_change
            st.session_state.draft = make(repo, request)
            st.session_state.number = st.session_state.get("number", 0) + 1
    except Exception as error:
        st.error(str(error))

if draft := st.session_state.get("draft"):
    number = st.session_state.number
    st.subheader(f"Review the {draft['kind']} draft")
    edited = {**draft,
              "title": st.text_input("Title", draft["title"], key=f"title{number}"),
              "body": st.text_area("Body", draft["body"], height=300, key=f"body{number}")}
    if draft["kind"] == "pull request":
        st.caption(f"Change to {draft['path']} (not tested by this tool)")
        st.code(actions.diff(draft), language="diff")
    plan = actions.make_plan(edited)
    with st.expander("GitHub plan preview (not executed)"):
        st.json(plan)
    st.download_button(
        "Download plan JSON", json.dumps(plan, indent=2),
        file_name=f"{draft['kind'].replace(' ', '-')}-plan.json",
        mime="application/json")
    if st.button("Discard draft"):
        del st.session_state.draft
        st.rerun()

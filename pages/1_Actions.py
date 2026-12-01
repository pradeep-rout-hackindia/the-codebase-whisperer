"""Draft, review, approve and run GitHub actions."""
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import actions
from ui_theme import apply_theme

load_dotenv()
st.set_page_config(page_title="GitHub actions")
apply_theme()
st.title("GitHub actions")

try:
    target = actions.target_repo()
except ValueError as error:
    st.warning(str(error))
    st.stop()
st.info(f"Changes go only to **{target['owner']}/{target['repo']}**, and only after you approve.")
if not os.getenv("GITHUB_MCP_TOKEN"):
    st.caption(
        "A password-masked GitHub token is requested only when you run an approved action.")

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

if message := st.session_state.pop("done", None):
    st.success("Completed.")
    for output in message:
        st.code(f"{output['tool']}: {output['result']}", wrap_lines=True)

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
    with st.expander("Exact MCP tool calls"):
        st.json(plan)
    # The key includes the fingerprint, so any edit clears the approval.
    code = actions.fingerprint(plan)
    approved = st.checkbox("I have reviewed this and approve it", key=f"ok{code}")
    left, right = st.columns(2)
    token = None
    configured_token = bool(os.getenv("GITHUB_MCP_TOKEN"))
    if not configured_token:
        with left.form(f"run-github-action-{number}", clear_on_submit=True):
            token = st.text_input(
                "GitHub API token",
                type="password",
                help=("Used only to run this approved action. It is not saved. "
                      "Use a fine-grained token for the configured target repository."),
            )
            run_clicked = st.form_submit_button(
                "Run on GitHub", type="primary", disabled=not approved)
    else:
        run_clicked = left.button(
            "Run on GitHub", type="primary", disabled=not approved)
    if run_clicked:
        token = token.strip() if token else None
        if not configured_token and not token:
            st.error("Enter a GitHub API token to run this approved action.")
        else:
            del st.session_state.draft  # a draft can only be submitted once
            try:
                with st.spinner("Calling GitHub..."):
                    st.session_state.done = actions.execute(
                        plan, code, token=token)
            except Exception as error:
                st.error(str(error))
            else:
                st.rerun()
    if right.button("Reject"):
        del st.session_state.draft
        st.rerun()

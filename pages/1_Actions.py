"""Draft, review, approve and run GitHub actions."""
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import actions

load_dotenv()
st.set_page_config(page_title="GitHub actions")
st.title("GitHub actions")

try:
    target = actions.target_repo()
except ValueError as error:
    st.warning(str(error))
    st.stop()
st.info(f"Changes go only to **{target['owner']}/{target['repo']}**, and only after you approve.")

repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
if not repos:
    st.warning("No repository indexed yet.")
    st.stop()
repo = st.selectbox("Use code from", repos)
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
    if left.button("Run on GitHub", type="primary", disabled=not approved):
        del st.session_state.draft  # a draft can only be submitted once
        try:
            with st.spinner("Calling GitHub..."):
                st.session_state.done = actions.execute(plan, code)
        except Exception as error:
            st.error(str(error))
        else:
            st.rerun()
    if right.button("Reject"):
        del st.session_state.draft
        st.rerun()

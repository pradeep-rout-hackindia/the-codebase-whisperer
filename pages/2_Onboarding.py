"""Personalised onboarding guide."""
import json
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from onboard import build_guide
from repository import repository_label
from ui_theme import apply_theme

load_dotenv()
st.set_page_config(page_title="Onboarding guide")
apply_theme()
st.title("Onboarding guide")

repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
if not repos:
    st.warning("No repository indexed yet. Connect one from the main page.")
    st.stop()

active_repo = st.session_state.get("active_repository")
index = repos.index(active_repo) if active_repo in repos else 0
labels = {
    name: repository_label(
        name, json.loads((Path("data") / name / "meta.json").read_text(encoding="utf-8")))
    for name in repos
}
repo = st.selectbox("Repository", repos, index=index,
                    format_func=lambda name: labels[name], key="onboarding_repository")
st.session_state["active_repository"] = repo
level = st.selectbox("Your experience", ["New to programming", "Some experience", "Experienced developer"], index=1)
interest = st.selectbox("What do you want to do?", ["Fix bugs", "Add features", "Improve documentation", "Write tests"])
language = st.selectbox("Language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])

if st.button("Create my guide", type="primary"):
    try:
        with st.spinner("Studying the repository. This can take a minute..."):
            st.session_state.guide = (repo, build_guide(repo, level, interest, language))
    except Exception as error:
        st.error(f"Could not create the guide: {error}")

if (saved := st.session_state.get("guide")) and saved[0] == repo:
    st.download_button("Download guide", saved[1], f"onboarding_{saved[0]}.md")
    st.markdown(saved[1])

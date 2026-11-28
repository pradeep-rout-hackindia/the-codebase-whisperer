"""Personalised onboarding guide."""
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from onboard import build_guide

load_dotenv()
st.set_page_config(page_title="Onboarding guide")
st.title("Onboarding guide")

repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
if not repos:
    st.warning("No repository indexed yet.")
    st.stop()

repo = st.selectbox("Repository", repos)
level = st.selectbox("Your experience", ["New to programming", "Some experience", "Experienced developer"], index=1)
interest = st.selectbox("What do you want to do?", ["Fix bugs", "Add features", "Improve documentation", "Write tests"])
language = st.selectbox("Language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])

if st.button("Create my guide", type="primary"):
    try:
        with st.spinner("Studying the repository. This can take a minute..."):
            st.session_state.guide = (repo, build_guide(repo, level, interest, language))
    except Exception as error:
        st.error(f"Could not create the guide: {error}")

if saved := st.session_state.get("guide"):
    st.download_button("Download guide", saved[1], f"onboarding_{saved[0]}.md")
    st.markdown(saved[1])

"""Web chat.  Run with:  streamlit run app.py"""
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from answer import ask

load_dotenv()
st.set_page_config(page_title="Codebase Whisperer")
st.title("Codebase Whisperer")

repos = sorted(p.parent.name for p in Path("data").glob("*/meta.json"))
if not repos:
    st.warning("No repository indexed yet. Run: python ingest.py <GitHub URL>")
    st.stop()

repo = st.sidebar.selectbox("Repository", repos)
language = st.sidebar.selectbox("Answer language", ["English", "Hindi", "Tamil", "Telugu", "Bengali"])
st.sidebar.caption("✅ Verified: the quoted code exists at the cited lines.\n\n"
                   "⚠️ Assumption: no matching quote was found.\n\n"
                   "Each question is answered on its own.")
changes = Path("data") / repo / "changes.md"
if changes.exists():
    with st.expander("Recent changes"):
        st.markdown(changes.read_text(encoding="utf-8"))

history = st.session_state.setdefault("history", {}).setdefault(repo, [])


def show(reply):
    if not reply["found"]:
        st.info("I couldn't find this in the repository.")
    for claim in reply["claims"]:
        icon = "✅" if claim["verified"] else "⚠️ **Assumption:**"
        links = " · ".join(f"[{c['label']}]({c['link']})" for c in claim["citations"])
        st.markdown(f"{icon} {claim['text']}" + (f"  \n{links}" if links else ""))
    if reply["missing"]:
        st.caption(f"Not determined: {reply['missing']}")
    with st.expander("Retrieved sources"):
        for s in reply["sources"]:
            st.markdown(f"[{s['path']}:{s['start']}-{s['end']}]({s['link']}) {s['symbol']}")


for question, reply in history:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        show(reply)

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

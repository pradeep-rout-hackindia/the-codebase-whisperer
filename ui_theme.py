"""Shared visual theme for the Streamlit pages."""
from pathlib import Path

import streamlit as st


_LOGO_PATH = Path(__file__).parent / "assets" / "logo.svg"

_CSS = """
<style>
:root {
  --cw-bg: #0B1220;
  --cw-sidebar: #0F1726;
  --cw-raised: #162236;
  --cw-border: #223149;
  --cw-input-border: #2B3B55;
  --cw-text: #E8EEF8;
  --cw-secondary: #A7B5CA;
  --cw-muted: #8291A8;
  --cw-accent: #6EA8FE;
  --cw-on-accent: #081321;
  --cw-success: #5FD39A;
  --cw-warning: #F0BE69;
  --cw-error: #FF858A;
  --cw-info: #79B8FF;
  --cw-ui: Inter, "Segoe UI", ui-sans-serif, system-ui, sans-serif;
  --cw-mono: "JetBrains Mono", "Cascadia Code", Consolas, ui-monospace, monospace;
}

html, body, .stApp, button, input, textarea,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"] {
  font-family: var(--cw-ui);
}
code, pre, kbd, samp {
  font-family: var(--cw-mono) !important;
}
.stApp, [data-testid="stAppViewContainer"] {
  background: var(--cw-bg);
  color: var(--cw-text);
}
[data-testid="stMainBlockContainer"] {
  max-width: 820px;
  padding-top: 1.6rem;
  padding-bottom: 3rem;
}
[data-testid="stSidebar"] {
  background: var(--cw-sidebar);
  border-right: 1px solid var(--cw-border);
}
[data-testid="stSidebar"] > div:first-child {
  background: var(--cw-sidebar);
}
[data-testid="stSidebar"] [data-testid="stPopover"] button {
  background: transparent;
  border: 1px solid var(--cw-border);
  border-radius: 10px;
  color: var(--cw-secondary);
  justify-content: space-between;
  min-height: 44px;
  min-width: 160px;
}
[data-testid="stSidebar"] [data-testid="stPopover"] button:hover {
  background: var(--cw-raised);
  border-color: var(--cw-input-border);
}
[data-testid="stSidebarNav"] {
  padding-bottom: .65rem;
  border-bottom: 1px solid var(--cw-border);
}
[data-testid="stSidebarNav"] a {
  border-radius: 10px;
  color: var(--cw-secondary);
  min-height: 44px;
}
[data-testid="stSidebarNav"] a[aria-current="page"] {
  color: var(--cw-accent);
  background: rgba(110, 168, 254, .10);
  font-weight: 650;
}

.cw-section-label, [data-testid="stSidebar"] h3 {
  color: var(--cw-muted) !important;
  font-size: .68rem !important;
  font-weight: 700 !important;
  letter-spacing: .12em !important;
  margin: .8rem 0 .45rem !important;
  text-transform: uppercase;
}
.cw-muted-note {
  color: var(--cw-muted);
  font-size: .78rem;
  line-height: 1.5;
}
.cw-muted-note code {
  color: var(--cw-secondary);
}

[data-testid="stExpander"], [data-testid="stPopover"] {
  border-color: var(--cw-border) !important;
  border-radius: 10px !important;
}
[data-testid="stExpander"] summary {
  min-height: 44px;
}
[data-testid="stPopover"] button,
[data-testid="stCheckbox"] label {
  min-height: 44px;
}
[data-testid="stExpander"] summary:hover {
  color: var(--cw-accent);
}
[data-testid="stForm"] {
  border-color: var(--cw-border);
}

.st-key-repository-health-card {
  background: var(--cw-sidebar);
  border: 1px solid var(--cw-border);
  border-radius: 14px;
  margin: .6rem 0 .9rem;
  padding: .8rem;
}
.cw-repo-card-header {
  align-items: flex-start;
  display: flex;
  gap: .55rem;
  justify-content: space-between;
}
.cw-repo-title {
  color: var(--cw-text);
  font-family: var(--cw-mono);
  font-size: .93rem;
  font-weight: 700;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.cw-repo-source, .cw-repo-meta {
  color: var(--cw-muted);
  font-size: .74rem;
  margin-top: .2rem;
}
.cw-repo-name, .cw-mono {
  font-family: var(--cw-mono) !important;
  overflow-wrap: anywhere;
}
.cw-status-pill {
  align-items: center;
  border: 1px solid currentColor;
  border-radius: 999px;
  display: inline-flex;
  font-size: .69rem;
  font-weight: 650;
  gap: .4rem;
  line-height: 1.3;
  padding: .27rem .58rem;
  white-space: nowrap;
}
.cw-status-pill::before {
  background: currentColor;
  border-radius: 50%;
  content: "";
  height: 6px;
  width: 6px;
}
.cw-status-success { color: var(--cw-success); background: rgba(95, 211, 154, .08); }
.cw-status-warning { color: var(--cw-warning); background: rgba(240, 190, 105, .08); }
.cw-status-error { color: var(--cw-error); background: rgba(255, 133, 138, .08); }
.cw-status-info { color: var(--cw-info); background: rgba(133, 189, 242, .08); }
.cw-status-muted { color: var(--cw-muted); background: rgba(154, 163, 178, .07); }
.cw-stat-grid {
  display: grid;
  gap: .55rem;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin: .8rem 0 .65rem;
}
.cw-stat-tile {
  background: var(--cw-raised);
  border: 1px solid var(--cw-border);
  border-radius: 10px;
  padding: .62rem .7rem;
}
.cw-stat-value {
  color: var(--cw-text);
  font-size: 1.12rem;
  font-weight: 700;
}
.cw-stat-label {
  color: var(--cw-muted);
  font-size: .68rem;
  margin-top: .12rem;
}
.cw-language-line {
  color: var(--cw-secondary);
  font-size: .73rem;
  line-height: 1.45;
  margin: .2rem 0 .65rem;
  overflow-wrap: anywhere;
}

button, [role="button"] {
  transition: background-color .14s ease, border-color .14s ease, color .14s ease;
}
[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button,
[data-testid="stDownloadButton"] button {
  border-radius: 10px;
  min-height: 44px;
}
[data-testid="stButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {
  background: var(--cw-accent);
  border-color: var(--cw-accent);
  color: var(--cw-on-accent);
  font-weight: 700;
}
[data-testid="stButton"] button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
  background: #8AB8FF;
  border-color: #8AB8FF;
}
.st-key-start-new-chat button {
  background: var(--cw-accent) !important;
  border-color: var(--cw-accent) !important;
  color: var(--cw-on-accent) !important;
  font-weight: 750 !important;
}
.st-key-start-new-chat button:hover {
  background: #8AB8FF !important;
}
.st-key-main_repository [data-baseweb="select"] > div {
  background: var(--cw-raised);
  border-color: var(--cw-input-border);
  border-radius: 10px;
  min-height: 44px;
}
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
  border-color: var(--cw-input-border);
  border-radius: 10px;
  min-height: 44px;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
  border-color: var(--cw-accent);
  box-shadow: 0 0 0 1px var(--cw-accent);
}
button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible,
[tabindex]:focus-visible {
  outline: 2px solid var(--cw-accent) !important;
  outline-offset: 2px !important;
}

[data-testid="stRadio"] [role="radiogroup"] {
  background: var(--cw-raised);
  border: 1px solid var(--cw-border);
  border-radius: 10px;
  gap: .2rem;
  padding: .22rem;
}
[data-testid="stRadio"] label {
  border-radius: 8px;
  min-height: 44px;
  padding: .45rem .65rem;
}
[data-testid="stRadio"] label:has(input:checked) {
  background: rgba(110, 168, 254, .14);
  color: var(--cw-accent);
}
.cw-empty-state {
  margin: 0 auto;
  max-width: 820px;
  padding: 1.5rem 0 1rem;
}
.cw-eyebrow {
  color: var(--cw-accent);
  font-family: var(--cw-mono);
  font-size: .73rem;
  font-weight: 650;
  letter-spacing: .12em;
  margin: 0 0 .8rem;
}
.cw-empty-heading {
  color: var(--cw-text);
  font-size: clamp(2rem, 5vw, 2.8rem);
  font-weight: 680;
  letter-spacing: -.045em;
  line-height: 1.12;
  margin: 0 0 .7rem;
  overflow-wrap: anywhere;
}
.cw-empty-support {
  color: var(--cw-secondary);
  font-size: .94rem;
  line-height: 1.65;
  margin-bottom: 1.5rem;
}
.cw-steps {
  display: grid;
  gap: .7rem;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 1.35rem 0 2rem;
}
.cw-step-card {
  background: var(--cw-sidebar);
  border: 1px solid var(--cw-border);
  border-radius: 14px;
  min-height: 110px;
  padding: .9rem;
}
.cw-step-number {
  color: var(--cw-accent);
  font-family: var(--cw-mono);
  font-size: .7rem;
  margin-bottom: .5rem;
}
.cw-step-title {
  color: var(--cw-text);
  font-size: .88rem;
  font-weight: 700;
}
.cw-step-description {
  color: var(--cw-muted);
  font-size: .75rem;
  line-height: 1.45;
  margin-top: .3rem;
}
.cw-chat-heading {
  color: var(--cw-secondary);
  font-family: var(--cw-mono);
  font-size: .72rem;
  letter-spacing: .1em;
  margin: -.9rem 0 1rem;
  text-transform: uppercase;
}

[class*="st-key-suggest-"] button {
  background: var(--cw-sidebar);
  border: 1px solid var(--cw-border);
  border-radius: 14px;
  color: var(--cw-text);
  justify-content: flex-start;
  min-height: 66px;
  padding: .7rem .85rem;
  text-align: left;
  white-space: normal;
}
[class*="st-key-suggest-"] button:hover {
  background: var(--cw-raised);
  border-color: var(--cw-accent);
  color: var(--cw-accent);
}

[data-testid="stChatInput"] {
  margin: 1rem auto 0;
  max-width: 820px;
}
[data-testid="stChatInput"] textarea {
  background: var(--cw-sidebar);
  border: 1px solid var(--cw-input-border);
  border-radius: 18px;
  min-height: 54px;
  padding: .9rem 3.2rem .9rem 1rem;
}
[data-testid="stChatInput"] button {
  color: var(--cw-accent);
  min-height: 44px;
  min-width: 44px;
}
.cw-composer-meta {
  color: var(--cw-muted);
  font-size: .72rem;
  margin: 1.2rem auto -.65rem;
  max-width: 780px;
}

[data-testid="stChatMessage"] {
  border: 0;
  line-height: 1.7;
  padding: .45rem 0;
}
.cw-question-label, .cw-analysis-label, .cw-flow-heading, .cw-block-title {
  color: var(--cw-muted);
  font-size: .7rem;
  font-weight: 650;
  letter-spacing: .09em;
  margin: .65rem 0 .5rem;
  text-transform: uppercase;
}
.cw-question-label { text-align: right; }
.cw-user-bubble {
  background: var(--cw-raised);
  border-radius: 14px;
  color: var(--cw-text);
  line-height: 1.6;
  margin-left: auto;
  max-width: 92%;
  overflow-wrap: anywhere;
  padding: .8rem 1rem;
  width: fit-content;
}
.cw-analysis-label { margin-top: 1.35rem; }
.cw-answer-summary {
  color: var(--cw-text);
  font-size: 1.22rem;
  font-weight: 520;
  line-height: 1.5;
  margin: .2rem 0 1rem;
}
.cw-flow-strip {
  align-items: center;
  display: flex;
  flex-wrap: wrap;
  gap: .42rem;
  margin: .8rem 0 1.3rem;
}
.cw-flow-label, .cw-answer-footer {
  color: var(--cw-muted);
  font-size: .75rem;
}
.cw-flow-label { margin-right: .3rem; }
.cw-flow-arrow { color: var(--cw-muted); }
.cw-flow-heading { margin-top: 1.25rem; }
.cw-evidence-legend {
  color: var(--cw-muted);
  font-size: .72rem;
  margin: .85rem 0 .25rem;
}
.cw-evidence-legend span { color: var(--cw-muted); margin-right: .25rem; }
.cw-answer-step {
  align-items: flex-start;
  border-radius: 12px;
  display: grid;
  gap: .7rem;
  grid-template-columns: 1.6rem minmax(0, 1fr) minmax(11rem, auto);
  margin: .25rem 0;
  padding: .75rem .45rem;
}
.cw-answer-step:hover { background: rgba(255, 255, 255, .025); }
.cw-step-number {
  color: var(--cw-muted);
  font-family: var(--cw-mono);
  font-size: .82rem;
  padding-top: .05rem;
  text-align: center;
}
.cw-step-text { line-height: 1.55; }
.cw-step-references {
  display: flex;
  flex-wrap: wrap;
  gap: .3rem;
  justify-content: flex-end;
}
.cw-no-reference { color: var(--cw-muted); font-size: .72rem; }
.cw-inference-marker {
  color: var(--cw-warning);
  display: inline-block;
  font-size: .72rem;
  font-weight: 650;
  margin-left: .5rem;
}
.cw-not-established {
  background: rgba(255, 255, 255, .025);
  border-radius: 12px;
  margin: 1rem 0;
  padding: .85rem 1rem;
}
.cw-not-established { border: 1px solid var(--cw-border); }
.cw-not-established .cw-block-title { margin-top: 0; }
.cw-not-established ul { margin: 0; padding-left: 1.2rem; }
.cw-not-established li { margin: .25rem 0; }
.cw-answer-footer {
  border-top: 1px solid var(--cw-border);
  line-height: 1.6;
  margin: 1.2rem 0 .8rem;
  padding-top: .75rem;
}
.cw-answer-footer code {
  background: transparent !important;
  border: 0 !important;
  color: var(--cw-text) !important;
  padding: 0 !important;
}
[data-testid="stChatMessage"] code {
  background: rgba(110, 168, 254, .10);
  border: 1px solid rgba(110, 168, 254, .14);
  border-radius: 5px;
  color: #AFCFFF;
  padding: .08rem .28rem;
}
.cw-source-ref {
  background: var(--cw-raised);
  border-radius: 999px;
  color: var(--cw-secondary);
  display: inline-block;
  font-family: var(--cw-mono);
  font-size: .69rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
  padding: .18rem .45rem;
  text-decoration: none !important;
}
.cw-source-ref[href] { color: var(--cw-accent); }
.cw-source-ref[href]:hover { color: var(--cw-text); }
.cw-repositories-heading {
  align-items: center;
  color: var(--cw-text);
  display: flex;
  font-size: .8rem;
  font-weight: 650;
  gap: .55rem;
  margin: 1.3rem 0 .7rem;
}
.cw-repository-count {
  align-items: center;
  background: var(--cw-raised);
  border: 1px solid var(--cw-border);
  border-radius: 999px;
  color: var(--cw-secondary);
  display: inline-flex;
  font-size: .7rem;
  height: 1.4rem;
  justify-content: center;
  min-width: 1.4rem;
  padding: 0 .35rem;
}
.cw-repository-name { color: var(--cw-text); font-weight: 650; }
.cw-repository-details {
  color: var(--cw-muted);
  font-family: var(--cw-mono);
  font-size: .7rem;
  line-height: 1.5;
  margin-top: .2rem;
}
[class*="st-key-remove-repository-"] button {
  border-color: transparent !important;
  border-radius: 9px !important;
  color: var(--cw-muted) !important;
  font-size: 1.35rem !important;
  line-height: 1 !important;
  min-height: 40px !important;
  min-width: 40px !important;
  padding: 0 !important;
}
[class*="st-key-remove-repository-"] button:hover {
  background: rgba(255, 133, 138, .10) !important;
  color: var(--cw-error) !important;
}
[class*="st-key-repository-card-"] {
  animation: cw-repository-enter .18s ease-out both;
}
@keyframes cw-repository-enter {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}
[data-testid="stExpander"] [data-testid="stMarkdownContainer"] a {
  overflow-wrap: anywhere;
}
code {
  overflow-wrap: anywhere;
}
pre {
  background: var(--cw-raised) !important;
  border: 1px solid var(--cw-border);
  border-radius: 12px;
}

@media (max-width: 760px) {
  [data-testid="stMainBlockContainer"] {
    padding-left: 1rem;
    padding-right: 1rem;
    padding-top: 1rem;
    padding-bottom: 11rem;
  }
  .cw-steps {
    grid-template-columns: 1fr;
  }
  .cw-empty-state {
    padding-top: .6rem;
  }
  .cw-repo-card-header {
    flex-wrap: wrap;
  }
  .cw-answer-step {
    grid-template-columns: 1.5rem minmax(0, 1fr);
  }
  .cw-step-references {
    grid-column: 2;
    justify-content: flex-start;
  }
}
</style>
"""


def apply_theme():
    st.markdown(_CSS, unsafe_allow_html=True)
    st.logo(str(_LOGO_PATH), size="large")

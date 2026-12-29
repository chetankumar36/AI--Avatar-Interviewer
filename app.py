import base64
import time
from html import escape

import streamlit as st
import streamlit.components.v1 as components

from utils import (
    authenticate_account,
    create_account,
    initialize_auth_db,
    read_resume,
    get_key,
    validate_email,
    validate_password,
)
from ai_helpers import make_questions, score_interview
from avatar import get_minutes_left, create_interviewer, get_conversation_text


st.set_page_config(
    page_title="AI Interviewer",
    layout="wide",
    initial_sidebar_state="collapsed",
)


INTERVIEW_CSS = """
<style>
:root {
  --primary-color:#2563EB; --background-color:#F8FAFC;
  --secondary-background-color:#FFFFFF; --text-color:#0F172A;
  --font:Inter,"Segoe UI",Arial,sans-serif;
}
body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:#F8FAFC !important; color:#0F172A !important;
  font-family:Inter,"Segoe UI",Arial,sans-serif !important;
}
[data-testid="stAppViewContainer"] button, [data-testid="stAppViewContainer"] input,
[data-testid="stAppViewContainer"] textarea {
  font-family:Inter,"Segoe UI",Arial,sans-serif !important;
}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {
  display:none !important;
}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
  display:none !important;
}
[data-testid="stMainBlockContainer"] {
  max-width:1120px !important; padding:1.5rem 2rem 4rem !important;
}
.topbar-brand { display:flex; align-items:center; gap:10px; color:#0F172A; font-size:16px; font-weight:800; }
.topbar-mark { display:grid; place-items:center; width:36px; height:36px; border-radius:11px; background:#2563EB; color:#fff; font-size:12px; }
.dashboard-account { color:#475569; font-size:13px; font-weight:650; padding-top:10px; }
.workflow-progress { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin:20px 0 30px; }
.workflow-progress span { height:5px; border-radius:99px; background:#DBEAFE; }
.workflow-progress span.done { background:#2563EB; }
.workflow-heading { margin:0 0 24px; }
.workflow-eyebrow { color:#2563EB; font-size:11px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; }
.workflow-heading h1 { margin:8px 0; color:#0F172A; font-size:clamp(28px,4vw,40px); line-height:1.15; letter-spacing:-1.1px; }
.workflow-heading p { max-width:760px; margin:0; color:#64748B; font-size:15px; line-height:1.65; }
.conversation-message { display:flex; align-items:flex-start; gap:12px; margin:16px 0; }
.conversation-message.candidate { justify-content:flex-end; }
.conversation-avatar { flex:0 0 46px; width:46px; height:46px; border-radius:50%; overflow:hidden; box-shadow:0 3px 12px rgba(15,23,42,.12); }
.conversation-avatar img { display:block; width:100%; height:100%; }
.candidate-avatar { display:grid; place-items:center; background:#DBEAFE; color:#1D4ED8; font-size:15px; font-weight:800; }
.conversation-bubble { max-width:calc(100% - 58px); padding:14px 17px; border:1px solid #E2E8F0; border-radius:5px 16px 16px 16px; background:#FFFFFF; box-shadow:0 5px 18px rgba(15,23,42,.045); }
.candidate .conversation-bubble { border-color:#BFDBFE; border-radius:16px 5px 16px 16px; background:#EFF6FF; }
.conversation-meta { display:flex; align-items:center; gap:9px; margin-bottom:5px; }
.conversation-name { color:#0F172A; font-size:13px; font-weight:800; }
.conversation-role { color:#64748B; font-size:10px; font-weight:750; letter-spacing:.08em; text-transform:uppercase; }
.conversation-text { color:#334155; font-size:14px; line-height:1.65; overflow-wrap:anywhere; }
.typing-dots { display:inline-flex; gap:4px; margin-left:5px; vertical-align:middle; }
.typing-dots i { width:5px; height:5px; border-radius:50%; background:#2563EB; animation:typing-bounce 1s infinite ease-in-out; }
.typing-dots i:nth-child(2) { animation-delay:.15s; }
.typing-dots i:nth-child(3) { animation-delay:.3s; }
@keyframes typing-bounce { 0%,60%,100% { transform:translateY(0); opacity:.45; } 30% { transform:translateY(-4px); opacity:1; } }
[data-testid="stForm"] { border:1px solid #E2E8F0; border-radius:16px; background:#FFFFFF; padding:18px; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
  border:1px solid #CBD5E1 !important; border-radius:10px !important;
  background:#FFFFFF !important; color:#0F172A !important;
}
[data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus {
  border-color:#2563EB !important; box-shadow:0 0 0 1px #2563EB !important;
}
[data-testid="stFileUploaderDropzone"] { border:1px dashed #93C5FD; border-radius:13px; background:#F8FBFF; }
[data-testid="stFileUploaderDropzone"] button { border-radius:8px; }
.stButton > button, [data-testid="stFormSubmitButton"] button, .stLinkButton > a {
  min-height:44px; border-radius:10px !important; font-weight:750 !important;
  transition:transform .15s ease, box-shadow .15s ease;
}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {
  border:1px solid #2563EB !important; background:#2563EB !important; color:#FFFFFF !important;
}
.stButton > button[kind="secondary"], [data-testid="stFormSubmitButton"] button[kind="secondary"],
.stLinkButton > a {
  border:1px solid #BFDBFE !important; background:#FFFFFF !important; color:#1D4ED8 !important;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover, .stLinkButton > a:hover {
  transform:translateY(-1px); box-shadow:0 8px 22px rgba(37,99,235,.14);
}
[data-testid="stVerticalBlockBorderWrapper"] {
  border:1px solid #E2E8F0 !important; border-radius:16px !important; background:#FFFFFF !important;
  box-shadow:0 6px 22px rgba(15,23,42,.035);
}
[data-testid="stMetric"] { min-height:112px; padding:18px; border:1px solid #E2E8F0; border-radius:15px; background:#FFFFFF; }
[data-testid="stMetricLabel"] { color:#64748B; }
[data-testid="stMetricValue"] { color:#1D4ED8; font-size:34px; font-weight:800; }
[data-testid="stExpander"] { overflow:hidden; border:1px solid #E2E8F0; border-radius:13px; background:#FFFFFF; }
[data-testid="stExpander"] summary { color:#0F172A; font-weight:750; }
[data-testid="stProgress"] > div > div { background:#2563EB; }
[data-testid="stAlert"] { border-radius:12px; }
.workflow-card-title { margin:0 0 6px; color:#0F172A; font-size:18px; font-weight:800; }
.workflow-card-copy { margin:0 0 14px; color:#64748B; font-size:13px; line-height:1.6; }
.question-label { margin:0 0 10px; color:#0F172A; font-size:16px; font-weight:750; line-height:1.5; }
.score-section-label { margin:22px 0 10px; color:#0F172A; font-size:20px; font-weight:800; }
@media(max-width:680px) {
  [data-testid="stMainBlockContainer"] { padding:1rem 1rem 3rem !important; }
  .dashboard-account { font-size:11px; }
  .conversation-avatar { flex-basis:38px; width:38px; height:38px; }
  .conversation-bubble { max-width:calc(100% - 48px); padding:12px 13px; }
  [data-testid="stMetric"] { min-height:96px; padding:14px; }
  [data-testid="stMetricValue"] { font-size:28px; }
}
</style>
"""

PRIYA_AVATAR_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96">
<defs>
  <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#DBEAFE"/><stop offset="1" stop-color="#BFDBFE"/></linearGradient>
  <linearGradient id="skin" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#F3C7A5"/><stop offset="1" stop-color="#DFA47E"/></linearGradient>
  <linearGradient id="shirt" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#3B82F6"/><stop offset="1" stop-color="#1D4ED8"/></linearGradient>
</defs>
<circle cx="48" cy="48" r="48" fill="url(#bg)"/>
<path d="M16 96c2-20 13-29 28-31h8c16 2 27 11 29 31" fill="url(#shirt)"/>
<path d="M25 42c-3-18 6-31 23-32 19 0 27 14 24 34l-3 24H29z" fill="#20263A"/>
<ellipse cx="48" cy="44" rx="20" ry="25" fill="url(#skin)"/>
<path d="M28 39c0-20 8-29 21-29 13 0 22 9 22 26-7-2-12-8-15-14-6 7-16 12-28 13z" fill="#20263A"/>
<path d="M38 43c2-2 5-2 7 0M52 43c2-2 5-2 7 0" fill="none" stroke="#48352D" stroke-linecap="round" stroke-width="1.8"/>
<ellipse cx="41" cy="47" rx="1.8" ry="2.1" fill="#253044"/><ellipse cx="57" cy="47" rx="1.8" ry="2.1" fill="#253044"/>
<path d="M47 48l-2 8 4 1M42 61c4 3 9 3 13-1" fill="none" stroke="#A65F55" stroke-linecap="round" stroke-width="1.7"/>
<path d="M31 38c2 22-1 35-8 43M67 36c-1 21 3 34 9 44" fill="none" stroke="#20263A" stroke-linecap="round" stroke-width="7"/>
<circle cx="28" cy="56" r="2" fill="#F8FAFC"/><circle cx="68" cy="56" r="2" fill="#F8FAFC"/>
</svg>"""
PRIYA_AVATAR = "data:image/svg+xml;base64," + base64.b64encode(
    PRIYA_AVATAR_SVG.encode("utf-8")
).decode("ascii")

AUTH_CSS = """
<style>
body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:#F8FAFC !important; color:#0F172A !important;
}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {
  display:none !important;
}
[data-testid="stMainBlockContainer"] {
  max-width:500px !important; padding:2.5rem 1.25rem 3rem !important;
}
.auth-brand { display:flex; align-items:center; gap:10px; margin:0 0 24px; color:#0F172A; font-size:18px; font-weight:800; }
.auth-brand-mark { display:grid; place-items:center; width:38px; height:38px; border-radius:12px; background:#2563EB; color:#fff; font-size:13px; }
.auth-brand-home { margin-left:auto; color:#475569 !important; font-size:13px; font-weight:650; text-decoration:none !important; }
.auth-intro { margin-bottom:22px; }
.auth-intro h1 { margin:0 0 8px; color:#0F172A; font-size:32px; letter-spacing:-.7px; }
.auth-intro p { margin:0; color:#64748B; font-size:14px; line-height:1.6; }
[data-testid="stVerticalBlockBorderWrapper"] {
  border:1px solid #E2E8F0 !important; border-radius:18px !important;
  background:#FFFFFF !important; box-shadow:0 16px 42px rgba(15,23,42,.07);
}
[data-testid="stTextInput"] label { color:#334155 !important; font-weight:650 !important; }
[data-testid="stTextInput"] input {
  min-height:46px; border:1px solid #CBD5E1 !important; border-radius:10px !important;
  background:#FFFFFF !important; color:#0F172A !important;
}
[data-testid="stTextInput"] input:focus {
  border-color:#2563EB !important; box-shadow:0 0 0 1px #2563EB !important;
}
[data-testid="stForm"] { border:0 !important; padding:0 !important; background:transparent !important; }
[data-testid="stFormSubmitButton"] button, .stButton > button {
  min-height:46px; border-radius:10px !important; font-weight:750 !important;
}
[data-testid="stFormSubmitButton"] button[kind="primary"], .stButton > button[kind="primary"] {
  border:1px solid #2563EB !important; background:#2563EB !important; color:#FFFFFF !important;
}
[data-testid="stAlert"] { border-radius:10px; }
.auth-links { margin:18px 0 0; color:#64748B; font-size:14px; text-align:center; line-height:2; }
.auth-links a { color:#2563EB; font-weight:700; text-decoration:none; }
.auth-demo-title { margin:0 0 4px; color:#0F172A; font-size:16px; font-weight:800; }
.auth-demo-copy { margin:0 0 12px; color:#64748B; font-size:13px; line-height:1.55; }
.auth-demo-link {
  display:flex; align-items:center; justify-content:center; min-height:46px;
  border:1px solid #2563EB; border-radius:10px; background:#FFFFFF;
  color:#2563EB !important; font-weight:750; text-decoration:none !important;
}
.auth-demo-link:hover { background:#EFF6FF; }
@media(max-width:520px) {
  [data-testid="stMainBlockContainer"] { padding:1.5rem 1rem 2rem !important; }
  .auth-intro h1 { font-size:28px; }
}
</style>
"""


LANDING_CSS = """
<style>
.landing-page { width: 100%; color: #0F172A; }
.landing-page a { text-decoration: none; }
.landing-page .landing-nav {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 0 24px 0; border-bottom: 1px solid #E2E8F0;
}
.landing-page .landing-brand {
  color: #0F172A; font-size: 20px; font-weight: 800;
}
.landing-page .landing-brand-mark {
  display: inline-grid; place-items: center; width: 34px; height: 34px;
  margin-right: 8px; border-radius: 10px; background: #2563EB;
  color: #FFFFFF; font-size: 17px;
}
.landing-page .landing-links {
  display: flex; align-items: center; gap: 22px;
}
.landing-page .landing-links a {
  color: #475569; font-size: 15px; font-weight: 600;
}
.landing-page .landing-links a:hover { color: #2563EB; }
.landing-page .landing-dashboard {
  padding: 10px 16px; border-radius: 10px;
  background: #2563EB; color: #FFFFFF !important;
}
.landing-page .landing-hero {
  display: grid; grid-template-columns: 1.08fr 0.92fr;
  align-items: center; gap: 48px; padding: 64px 0 48px 0;
}
.landing-page .landing-eyebrow {
  color: #2563EB; font-size: 14px; font-weight: 800;
  letter-spacing: 0.08em; text-transform: uppercase;
}
.landing-page h1 {
  color: #0F172A; margin: 12px 0 18px 0;
  font-size: clamp(42px, 6vw, 64px); line-height: 1.04;
}
.landing-page .landing-description {
  max-width: 620px; color: #64748B;
  font-size: 18px; line-height: 1.75;
}
.landing-page .landing-actions {
  display: flex; gap: 12px; align-items: center; margin-top: 28px;
}
.landing-page .landing-primary,
.landing-page .landing-secondary {
  display: inline-block; padding: 12px 18px; border-radius: 10px;
  font-weight: 750; border: 1px solid #2563EB;
}
.landing-page .landing-primary { background: #2563EB; color: #FFFFFF; }
.landing-page .landing-secondary { background: #FFFFFF; color: #2563EB; }
.landing-page .landing-preview {
  border: 1px solid #DBEAFE; border-radius: 22px; padding: 18px;
  background: #EFF6FF; box-shadow: 0 20px 45px rgba(30,58,138,0.12);
}
.landing-page .preview-window {
  border-radius: 16px; background: #FFFFFF; overflow: hidden;
  border: 1px solid #E2E8F0;
}
.landing-page .preview-top {
  display: flex; gap: 6px; padding: 12px; border-bottom: 1px solid #E2E8F0;
}
.landing-page .preview-dot { width: 8px; height: 8px; border-radius: 50%; background: #CBD5E1; }
.landing-page .preview-content {
  display: grid; grid-template-columns: 1.3fr 0.7fr; min-height: 250px;
}
.landing-page .preview-avatar {
  display: grid; place-items: center; background: #1E3A8A;
  color: #FFFFFF; font-size: 64px;
}
.landing-page .preview-chat { padding: 18px; }
.landing-page .preview-bubble {
  margin-bottom: 12px; padding: 10px 12px; border-radius: 12px;
  background: #EFF6FF; color: #334155; font-size: 12px;
}
.landing-page .preview-bubble.user { background: #2563EB; color: #FFFFFF; margin-left: 30px; }
.landing-page .landing-highlights {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
  padding: 18px 0 52px 0;
}
.landing-page .highlight {
  padding: 16px; border: 1px solid #E2E8F0; border-radius: 14px;
  background: #FFFFFF;
}
.landing-page .highlight strong { display: block; color: #0F172A; margin-bottom: 5px; }
.landing-page .highlight span { color: #64748B; font-size: 13px; }
.landing-page .landing-section { padding: 58px 0; border-top: 1px solid #F1F5F9; }
.landing-page .section-heading { max-width: 760px; margin: 0 auto 34px auto; text-align: center; }
.landing-page .section-heading h2 {
  color: #0F172A; margin: 0 0 12px 0; font-size: clamp(30px, 4vw, 42px);
}
.landing-page .section-heading p { color: #64748B; line-height: 1.7; }
.landing-page .feature-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px;
}
.landing-page .feature-card,
.landing-page .mode-card,
.landing-page .score-preview,
.landing-page .step {
  border: 1px solid #E2E8F0; border-radius: 16px;
  background: #FFFFFF; box-shadow: 0 8px 24px rgba(15,23,42,0.04);
}
.landing-page .feature-card { min-height: 190px; padding: 22px; }
.landing-page .feature-icon {
  display: grid; place-items: center; width: 42px; height: 42px;
  border-radius: 12px; background: #EFF6FF; color: #2563EB; margin-bottom: 16px;
  font-weight: 800;
}
.landing-page .feature-card h3 { color: #0F172A; margin: 0 0 8px 0; }
.landing-page .feature-card p { color: #64748B; line-height: 1.65; margin: 0; }
.landing-page .steps-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
}
.landing-page .step { padding: 20px; }
.landing-page .step-number {
  display: grid; place-items: center; width: 38px; height: 38px;
  border-radius: 50%; background: #2563EB; color: #FFFFFF;
  font-weight: 800; margin-bottom: 14px;
}
.landing-page .step h3 { color: #0F172A; font-size: 17px; }
.landing-page .step p { color: #64748B; line-height: 1.6; }
.landing-page .mode-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 18px; }
.landing-page .mode-card { padding: 28px; }
.landing-page .mode-card h3 { color: #0F172A; font-size: 24px; }
.landing-page .mode-card ul { color: #64748B; line-height: 2; padding-left: 20px; }
.landing-page .mode-card p { color: #2563EB; font-weight: 750; }
.landing-page .score-preview { max-width: 760px; margin: 0 auto; padding: 24px; }
.landing-page .score-metrics {
  display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin-bottom: 18px;
}
.landing-page .score-metric {
  border-radius: 14px; background: #EFF6FF; padding: 18px; color: #1E3A8A;
}
.landing-page .score-metric strong { display: block; font-size: 30px; color: #2563EB; }
.landing-page .score-row { display: flex; justify-content: space-between; padding: 10px 0; color: #475569; border-bottom: 1px solid #E2E8F0; }
.landing-page .landing-example { color: #64748B; font-size: 12px; text-align: center; margin-top: 10px; }
.landing-page .landing-final {
  margin: 58px 0; padding: 44px 24px; text-align: center;
  background: #EFF6FF; border-radius: 20px;
}
.landing-page .landing-final h2 { color: #0F172A; margin: 0 0 10px 0; }
.landing-page .landing-final p { color: #64748B; margin: 0 0 22px 0; }
.landing-page .landing-footer {
  display: grid; grid-template-columns: 1.5fr 1fr; gap: 30px;
  padding: 34px 0 20px 0; border-top: 1px solid #E2E8F0;
}
.landing-page .landing-footer p { color: #64748B; max-width: 460px; line-height: 1.6; }
.landing-page .footer-links { display: flex; justify-content: flex-end; gap: 18px; }
.landing-page .footer-links a { color: #475569; font-weight: 600; }
.landing-page .copyright { grid-column: 1 / -1; color: #94A3B8; font-size: 13px; }
.landing-page .landing-nav-mobile { display: none; }
@media (max-width: 900px) {
  .landing-page .landing-hero { grid-template-columns: 1fr; }
  .landing-page .feature-grid { grid-template-columns: repeat(2, 1fr); }
  .landing-page .landing-highlights { grid-template-columns: repeat(2, 1fr); }
  .landing-page .steps-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 620px) {
  .landing-page .landing-nav { align-items: flex-start; }
  .landing-page .landing-links { display: none; }
  .landing-page .landing-nav-mobile { display: block; }
  .landing-page .landing-hero { padding-top: 42px; gap: 28px; }
  .landing-page h1 { font-size: 42px; }
  .landing-page .landing-actions { flex-direction: column; align-items: stretch; }
  .landing-page .landing-primary, .landing-page .landing-secondary { text-align: center; }
  .landing-page .preview-content { grid-template-columns: 1fr; }
  .landing-page .preview-avatar { min-height: 170px; }
  .landing-page .landing-highlights,
  .landing-page .feature-grid,
  .landing-page .steps-grid,
  .landing-page .mode-grid,
  .landing-page .score-metrics,
  .landing-page .landing-footer { grid-template-columns: 1fr; }
  .landing-page .footer-links { justify-content: flex-start; flex-wrap: wrap; }
}
</style>
"""


def begin_interview_session(access_mode, user=None):
    # Reset interview data without carrying details between account and demo sessions.
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state.authenticated = access_mode == "account"
    st.session_state.auth_user = user if access_mode == "account" else None
    st.session_state.access_mode = access_mode
    st.session_state.page = "interview"
    st.session_state.step = "name"
    st.session_state.chat = []
    st.session_state.minutes_left = None
    st.session_state.minutes_checked = False


def go_to_interview():
    # Legacy landing controls must not bypass authentication.
    if has_interview_access():
        begin_interview_session(
            st.session_state.access_mode,
            st.session_state.auth_user,
        )
    else:
        st.session_state.page = "login"
        st.session_state.auth_notice = "Please log in or choose Try Demo to start an interview."
    st.rerun()


def has_interview_access():
    if st.session_state.get("access_mode") == "demo":
        return True
    user = st.session_state.get("auth_user")
    return (
        st.session_state.get("authenticated") is True
        and st.session_state.get("access_mode") == "account"
        and isinstance(user, dict)
        and isinstance(user.get("id"), int)
    )


def end_access_session():
    # Remove account identity and interview data from this browser session.
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state.page = "landing"
    st.rerun()


def show_auth_brand():
    st.markdown(
        '<div class="auth-brand"><span class="auth-brand-mark">AI</span>'
        '<span>AI Interviewer</span>'
        '<a class="auth-brand-home" href="?page=landing">Back to home</a></div>',
        unsafe_allow_html=True,
    )


def show_login_page():
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    show_auth_brand()
    with st.container(border=True):
        st.markdown(
            '<div class="auth-intro"><h1>Welcome back</h1>'
            '<p>Sign in to continue your interview practice.</p></div>',
            unsafe_allow_html=True,
        )
        notice = st.session_state.pop("auth_notice", None)
        if notice:
            st.info(notice)
        with st.form("login_form", clear_on_submit=True):
            email = st.text_input("Email address", placeholder="you@example.com", max_chars=254)
            password = st.text_input("Password", type="password", max_chars=128)
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if submitted:
            if not validate_email(email):
                st.error("Enter a valid email address.")
            else:
                user, error = authenticate_account(email, password)
                if error:
                    st.error(error)
                else:
                    begin_interview_session("account", user)
                    st.rerun()
        st.markdown(
            '<div class="auth-links">New here? <a href="?page=signup">Create an account</a>'
            '<br><a href="?page=landing">Return to landing page</a></div>',
            unsafe_allow_html=True,
        )
        st.caption("Forgot your password? Secure email recovery is not configured yet.")
    st.markdown(
        '<div class="auth-demo-title">Just exploring?</div>'
        '<div class="auth-demo-copy">Try the full interview experience without creating an account.</div>'
        '<a class="auth-demo-link" href="?page=demo">Try Demo</a>',
        unsafe_allow_html=True,
    )


def show_signup_page():
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    show_auth_brand()
    with st.container(border=True):
        st.markdown(
            '<div class="auth-intro"><h1>Create your account</h1>'
            '<p>Save your practice access and start building interview confidence.</p></div>',
            unsafe_allow_html=True,
        )
        with st.form("signup_form", clear_on_submit=True):
            name = st.text_input("Your name", placeholder="Full name", max_chars=80)
            email = st.text_input("Email address", placeholder="you@example.com", max_chars=254)
            password = st.text_input("Password", type="password", max_chars=128)
            confirm_password = st.text_input("Confirm password", type="password", max_chars=128)
            st.caption("Use at least 12 characters. Passwords are stored as salted hashes.")
            submitted = st.form_submit_button(
                "Create account",
                type="primary",
                use_container_width=True,
            )
        if submitted:
            password_error = validate_password(password)
            if not name.strip():
                st.error("Enter your name.")
            elif not validate_email(email):
                st.error("Enter a valid email address.")
            elif password_error:
                st.error(password_error)
            elif password != confirm_password:
                st.error("The passwords do not match.")
            else:
                created, message = create_account(name, email, password)
                if not created:
                    st.error(message)
                else:
                    user, error = authenticate_account(email, password)
                    if error:
                        st.session_state.auth_notice = (
                            "Your account was created. Please log in to continue."
                        )
                        st.session_state.page = "login"
                    else:
                        begin_interview_session("account", user)
                    st.rerun()
        st.markdown(
            '<div class="auth-links">Already have an account? '
            '<a href="?page=login">Log in</a><br>'
            '<a href="?page=landing">Return to landing page</a></div>',
            unsafe_allow_html=True,
        )
    st.markdown(
        '<div class="auth-demo-title">Want to explore first?</div>'
        '<div class="auth-demo-copy">The demo includes the interview workflow and scorecard.</div>'
        '<a class="auth-demo-link" href="?page=demo">Try Demo</a>',
        unsafe_allow_html=True,
    )


def show_landing_highlights():
    # Show the four short value highlights below the landing hero.
    st.markdown(
        """
        <div class="landing-page">
        <div class="landing-highlights">
          <div class="highlight"><strong>AI-Powered Interviews</strong><span>Personalised practice for your target role.</span></div>
          <div class="highlight"><strong>Resume-Based Questions</strong><span>Questions based on your experience.</span></div>
          <div class="highlight"><strong>Video &amp; Text Modes</strong><span>Practise by speaking or typing.</span></div>
          <div class="highlight"><strong>Instant AI Feedback</strong><span>Understand strengths and missing skills.</span></div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_landing_features():
    # Display the six requested product feature cards.
    cards = [
        ("01", "AI-Powered Interviewer", "Experience an interactive interview with an AI interviewer that asks questions based on your selected job role and resume."),
        ("02", "Resume Analysis", "Upload your PDF resume and let AI understand your skills, projects, education, and experience."),
        ("03", "Personalized Questions", "Get three interview questions tailored to your target role and the projects or experience mentioned in your resume."),
        ("04", "Video Interview", "Practice speaking with a realistic AI video interviewer powered by Beyond Presence."),
        ("05", "Text Interview", "Prefer typing? Complete the same personalized interview using the text-based interview mode."),
        ("06", "AI Scorecard", "Receive an interview score, question-by-question feedback, missing skills, resume-fit percentage, and a recommended project to build next."),
    ]
    st.markdown(
        '<div class="landing-page"><div id="features" class="landing-section">'
        '<div class="section-heading"><h2>Everything You Need to Prepare for Your Next Interview</h2>'
        '<p>Practice smarter with personalized AI interview tools designed to help you understand your strengths and improve your weaknesses.</p></div>'
        '<div class="feature-grid">',
        unsafe_allow_html=True,
    )
    cards_html = "".join(
        '<div class="feature-card"><div class="feature-icon">' + icon + '</div>'
        '<h3>' + title + '</h3><p>' + description + '</p></div>'
        for icon, title, description in cards
    )
    st.markdown(cards_html + "</div></div>", unsafe_allow_html=True)


def show_landing_how_it_works():
    # Display the four-step interview journey.
    st.markdown(
        """
        <div class="landing-page">
        <div id="how-it-works" class="landing-section">
          <div class="section-heading">
            <h2>Your Interview Journey in Four Simple Steps</h2>
          </div>
          <div class="steps-grid">
            <div class="step"><div class="step-number">1</div><h3>Upload Your Resume</h3><p>Enter your name and target job role, then upload your resume in PDF format.</p></div>
            <div class="step"><div class="step-number">2</div><h3>AI Understands Your Profile</h3><p>AI analyzes your resume and prepares three personalized interview questions.</p></div>
            <div class="step"><div class="step-number">3</div><h3>Attend Your Interview</h3><p>Choose between a realistic AI video interview or a convenient text interview.</p></div>
            <div class="step"><div class="step-number">4</div><h3>Get Your Scorecard</h3><p>Receive your interview score, detailed feedback, missing skills, and a project recommendation.</p></div>
          </div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_landing_modes():
    # Explain both modes without bypassing the existing resume and choice workflow.
    st.markdown(
        """
        <div class="landing-page">
        <div class="landing-section">
          <div class="section-heading"><h2>Choose How You Want to Practice</h2></div>
          <div class="mode-grid">
            <div class="mode-card">
              <h3>Video Interview</h3>
              <ul><li>Realistic AI video interviewer</li><li>Spoken interview questions</li><li>Voice-based answers</li><li>Interactive interview experience</li></ul>
            </div>
            <div class="mode-card">
              <h3>Text Interview</h3>
              <ul><li>Three personalized questions</li><li>Type your answers</li><li>No camera or microphone required</li><li>Receive AI-generated feedback</li></ul>
            </div>
          </div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    mode_left, mode_right = st.columns(2)
    with mode_left:
        if st.button("Start Video Interview", key="landing_start_video", use_container_width=True):
            go_to_interview()
    with mode_right:
        if st.button("Start Text Interview", key="landing_start_text", use_container_width=True):
            go_to_interview()


def show_landing_score_preview():
    # Show clearly labelled illustrative scorecard content.
    st.markdown(
        """
        <div class="landing-page">
        <div class="landing-section">
          <div class="section-heading">
            <h2>Understand Your Performance. Improve Every Day.</h2>
            <p>At the end of your interview, receive a personalized scorecard that highlights your performance and shows you what to improve.</p>
          </div>
          <div class="score-preview">
            <div class="score-metrics">
              <div class="score-metric">Interview Score<strong>72/100</strong></div>
              <div class="score-metric">Resume Fit<strong>65%</strong></div>
            </div>
            <div class="score-row"><span>Question-by-question feedback</span><strong>7/10 · 5/10 · 8/10</strong></div>
            <div class="score-row"><span>Skills Missing From Your Resume</span><strong>Docker · SQL · Cloud</strong></div>
            <div class="score-row"><span>Recommended Project</span><strong>Build a real-world portfolio project</strong></div>
            <div class="landing-example">Illustrative preview only. Your actual results depend on your interview answers.</div>
          </div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_landing_footer():
    # Show the requested brand, navigation, and final project note.
    st.markdown(
        """
        <div class="landing-page">
        <div id="about" class="landing-footer">
          <div>
            <div class="landing-brand"><span class="landing-brand-mark">AI</span>AI Interviewer</div>
            <p>An AI-powered interview practice platform designed to help students and job seekers prepare for their dream careers.</p>
          </div>
          <div class="footer-links">
            <a href="#top">Home</a>
            <a href="#features">Features</a>
            <a href="#how-it-works">How It Works</a>
            <a href="#about">About</a>
          </div>
          <div class="copyright">Built as a Final Year Project.<br>Copyright 2026 AI Interviewer</div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


PREMIUM_LANDING_HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root { --blue:#2563EB; --navy:#0F172A; --blue-dark:#1E40AF; --blue-soft:#EFF6FF; --gray:#64748B; --line:#E2E8F0; --soft:#F8FAFC; }
    * { box-sizing:border-box; }
    html { scroll-behavior:smooth; }
    body { margin:0; background:#fff; color:var(--navy); font-family:Inter,"Segoe UI",Arial,sans-serif; -webkit-font-smoothing:antialiased; }
    a { color:inherit; text-decoration:none; }
    .container { width:min(1180px, calc(100% - 48px)); margin:auto; }
    .landing-root { width:100%; color:var(--navy); background:#fff; font-family:Inter,"Segoe UI",Arial,sans-serif; -webkit-font-smoothing:antialiased; }
    .nav { position:sticky; top:0; z-index:20; height:72px; background:rgba(255,255,255,.96); border-bottom:1px solid var(--line); backdrop-filter:blur(12px); }
    .nav-inner { height:72px; display:flex; align-items:center; justify-content:space-between; }
    .brand { display:flex; align-items:center; gap:10px; color:var(--navy); font-size:18px; font-weight:800; letter-spacing:-.4px; }
    .brand-mark { width:36px; height:36px; display:grid; place-items:center; border-radius:10px; background:var(--blue); color:#fff; font-size:13px; }
    .nav-links { display:flex; align-items:center; gap:28px; color:#475569; font-size:14px; font-weight:700; }
    .nav-links a:hover { color:var(--blue); }
    .nav-button { min-height:42px; display:inline-flex; align-items:center; border:0; border-radius:9px; padding:0 16px; background:var(--blue); color:#fff; font-family:inherit; font-weight:800; cursor:pointer; box-shadow:0 8px 20px rgba(37,99,235,.16); }
    .mobile-menu { display:none; }
    .menu-button { display:none; border:1px solid var(--line); border-radius:9px; background:#fff; width:42px; height:42px; font-size:20px; }
    .hero { border-bottom:1px solid #EEF2F7; background:linear-gradient(180deg,#fff 0%,#FBFDFF 100%); }
    .hero-inner { min-height:650px; display:grid; grid-template-columns:.92fr 1.08fr; align-items:center; gap:54px; padding:54px 0 66px; }
    .eyebrow { display:inline-flex; height:32px; align-items:center; border:1px solid #DBEAFE; border-radius:999px; padding:0 11px; background:#F8FBFF; color:#3B628E; font-size:11px; font-weight:800; letter-spacing:.09em; }
    h1 { margin:20px 0 20px; max-width:620px; font-size:62px; line-height:1.02; letter-spacing:-3.5px; }
    h1 span { color:var(--blue); }
    .hero-copy { max-width:590px; margin:0; color:var(--gray); font-size:17px; line-height:1.75; }
    .hero-actions { display:flex; gap:12px; margin-top:28px; }
    .button { min-height:48px; display:inline-flex; align-items:center; justify-content:center; gap:8px; border:0; border-radius:9px; padding:0 18px; font-family:inherit; font-size:14px; font-weight:800; cursor:pointer; transition:.18s ease; }
    .button-primary { background:var(--blue); color:#fff; box-shadow:0 10px 24px rgba(37,99,235,.18); }
    .button-primary:hover { background:var(--blue-dark); transform:translateY(-2px); }
    .button-secondary { border:1px solid var(--line); background:#fff; color:var(--navy); }
    .hero-values { display:flex; flex-wrap:wrap; gap:18px; margin-top:18px; color:#64748B; font-size:12px; font-weight:700; }
    .hero-values span { display:flex; align-items:center; gap:7px; }
    .hero-values i { width:6px; height:6px; border-radius:50%; background:var(--blue); }
    .mock-shell { position:relative; }
    .browser { overflow:hidden; border:1px solid #D5DFEC; border-radius:16px; background:#fff; box-shadow:0 28px 70px rgba(15,23,42,.14); }
    .browser-bar { height:52px; display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid var(--line); padding:0 16px; background:#FBFDFF; }
    .window-dots { display:flex; gap:5px; }
    .window-dots i { width:7px; height:7px; border-radius:50%; background:#CBD5E1; }
    .browser-title { display:flex; align-items:center; gap:9px; font-size:12px; font-weight:800; }
    .timer { border:1px solid #DBEAFE; border-radius:6px; background:#EFF6FF; padding:6px 8px; color:#475569; font-size:10px; font-weight:800; }
    .video-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; padding:12px; background:#F8FAFC; }
    .video-panel { height:220px; position:relative; overflow:hidden; border:1px solid var(--line); border-radius:10px; background:#CBD5E1; }
    .video-ai { background:linear-gradient(145deg,#1E293B,#0F172A); }
    .avatar { position:absolute; width:72px; height:72px; left:50%; top:48px; transform:translateX(-50%); border-radius:50%; background:#DBEAFE; box-shadow:0 35px 0 18px #334155; }
    .avatar:before { content:""; position:absolute; width:46px; height:35px; left:13px; top:-12px; border-radius:50% 50% 20% 20%; background:#93C5FD; }
    .candidate { background:linear-gradient(145deg,#E2E8F0,#94A3B8); }
    .candidate:before { content:""; position:absolute; width:62px; height:62px; left:50%; top:58px; transform:translateX(-50%); border-radius:50%; background:#CBD5E1; }
    .candidate:after { content:""; position:absolute; width:150px; height:100px; left:50%; bottom:-58px; transform:translateX(-50%); border-radius:50% 50% 0 0; background:#64748B; }
    .video-label { position:absolute; left:10px; bottom:9px; z-index:2; border-radius:5px; background:rgba(15,23,42,.74); padding:5px 7px; color:#fff; font-size:9px; font-weight:800; }
    .question-card { margin:0 12px 10px; border:1px solid var(--line); border-radius:9px; padding:12px 14px; }
    .question-card small { color:var(--blue); font-size:9px; font-weight:800; }
    .question-card p { margin:6px 0 0; font-size:11px; font-weight:700; }
    .mode-row { display:flex; justify-content:space-between; align-items:center; padding:0 12px 12px; }
    .live { color:#64748B; font-size:9px; font-weight:800; }
    .live i { display:inline-block; width:7px; height:7px; margin-right:5px; border-radius:50%; background:#22C55E; }
    .mode-tags { display:flex; gap:5px; }
    .mode-tags span { border:1px solid var(--line); border-radius:6px; background:#F8FAFC; padding:5px 7px; font-size:9px; font-weight:800; }
    .mode-tags .active { border-color:#BFDBFE; background:#EFF6FF; color:var(--blue); }
    .score-float { position:absolute; right:-24px; bottom:-38px; width:150px; border:1px solid #D5DFEC; border-radius:12px; background:#fff; padding:12px; box-shadow:0 18px 40px rgba(15,23,42,.12); }
    .score-float span { color:var(--gray); font-size:9px; font-weight:800; }
    .score-float strong { display:block; margin-top:4px; font-size:20px; }
    .value-strip { border-top:1px solid var(--line); border-bottom:1px solid var(--line); }
    .values { min-height:92px; display:grid; grid-template-columns:repeat(4,1fr); align-items:center; }
    .value { min-height:38px; display:flex; align-items:center; justify-content:center; gap:9px; border-right:1px solid var(--line); font-size:12px; font-weight:800; }
    .value:last-child { border-right:0; }
    .value i { width:28px; height:28px; display:grid; place-items:center; border-radius:8px; background:var(--blue-soft); color:var(--blue); font-style:normal; }
    section { scroll-margin-top:72px; }
    .section { padding:92px 0; }
    .section-soft { background:var(--soft); }
    .section-head { max-width:720px; margin:0 auto 44px; text-align:center; }
    .section-head h2 { margin:0 0 12px; font-size:42px; line-height:1.12; letter-spacing:-2px; }
    .section-head p { margin:0; color:var(--gray); font-size:16px; line-height:1.7; }
    .problem-grid,.feature-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; }
    .card { border:1px solid var(--line); border-radius:14px; background:#fff; padding:24px; transition:.22s ease; }
    .card:hover { transform:translateY(-5px); border-color:#CBD5E1; box-shadow:0 16px 36px rgba(15,23,42,.07); }
    .icon { width:42px; height:42px; display:grid; place-items:center; margin-bottom:18px; border-radius:10px; background:var(--blue-soft); color:var(--blue); font-size:18px; font-weight:800; }
    .card h3 { margin:0 0 8px; font-size:17px; }
    .card p { margin:0; color:var(--gray); font-size:14px; line-height:1.65; }
    .process { display:grid; grid-template-columns:repeat(4,1fr); position:relative; gap:16px; }
    .process:before { content:""; position:absolute; top:31px; left:12.5%; right:12.5%; height:1px; background:#BFDBFE; }
    .step { position:relative; z-index:2; text-align:center; }
    .step-num { width:62px; height:62px; display:grid; place-items:center; margin:0 auto 18px; border:8px solid #fff; border-radius:50%; background:var(--blue); color:#fff; font-size:12px; font-weight:800; box-shadow:0 0 0 1px #DBEAFE; }
    .step h3 { margin:0 0 8px; font-size:16px; }
    .step p { margin:0; color:var(--gray); font-size:13px; line-height:1.65; }
    .score-layout { display:grid; grid-template-columns:.78fr 1.22fr; align-items:center; gap:70px; }
    .score-copy h2 { margin:0 0 16px; font-size:42px; line-height:1.12; letter-spacing:-2px; }
    .score-copy p { color:var(--gray); line-height:1.72; }
    .check-list { list-style:none; margin:22px 0 28px; padding:0; }
    .check-list li { display:flex; align-items:center; gap:9px; margin:10px 0; font-size:13px; font-weight:700; }
    .check { width:20px; height:20px; display:grid; place-items:center; border-radius:50%; background:#DBEAFE; color:var(--blue); font-size:11px; }
    .dashboard { border:1px solid #D5DFEC; border-radius:16px; background:#fff; padding:18px; box-shadow:0 24px 60px rgba(15,23,42,.10); }
    .demo { display:inline-flex; margin-bottom:10px; border-radius:5px; background:#EFF6FF; color:var(--blue); padding:5px 8px; font-size:9px; font-weight:800; }
    .dashboard-head { display:flex; align-items:flex-end; justify-content:space-between; border-bottom:1px solid var(--line); padding:4px 0 14px; }
    .dashboard-head h3 { margin:0; font-size:15px; }
    .ring { width:58px; height:58px; display:grid; place-items:center; border-radius:50%; background:conic-gradient(var(--blue) 72%,#E8EDF5 0); }
    .ring span { width:46px; height:46px; display:grid; place-items:center; border-radius:50%; background:#fff; font-size:12px; font-weight:800; }
    .metrics { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin:12px 0; }
    .metric { border:1px solid var(--line); border-radius:8px; padding:9px; }
    .metric span { display:block; color:var(--gray); font-size:8px; }
    .metric strong { display:block; margin-top:4px; font-size:11px; }
    .feedback { border:1px solid var(--line); border-radius:8px; padding:11px; }
    .feedback h4,.skills h4,.project h4 { margin:0 0 7px; font-size:10px; }
    .feedback p { margin:0; color:var(--gray); font-size:9px; line-height:1.55; }
    .dashboard-bottom { display:grid; grid-template-columns:.78fr 1.22fr; gap:9px; margin-top:9px; }
    .skills,.project { border:1px solid var(--line); border-radius:8px; padding:11px; }
    .tags { display:flex; flex-wrap:wrap; gap:5px; }
    .tags span { border-radius:5px; background:#EFF6FF; color:#1D4ED8; padding:5px 7px; font-size:8px; font-weight:800; }
    .project { border-color:#DBEAFE; background:#F8FBFF; }
    .project strong { display:block; font-size:9px; }
    .project p { margin:5px 0 0; color:var(--gray); font-size:8px; line-height:1.5; }
    .comparison { max-width:900px; display:grid; grid-template-columns:1fr 1fr; gap:18px; margin:auto; }
    .comparison-card { border:1px solid var(--line); border-radius:14px; background:#fff; padding:26px; }
    .comparison-card.ai { border-color:#BFDBFE; box-shadow:0 16px 40px rgba(37,99,235,.08); }
    .comparison-card h3 { margin:0 0 16px; font-size:17px; }
    .comparison-card ul { list-style:none; margin:0; padding:0; }
    .comparison-card li { padding:9px 0 9px 18px; position:relative; border-bottom:1px solid #EDF1F5; color:var(--gray); font-size:13px; }
    .comparison-card li:before { content:""; position:absolute; left:0; top:15px; width:7px; height:7px; border-radius:50%; background:#94A3B8; }
    .comparison-card.ai li:before { background:var(--blue); }
    .cta { padding:82px 0 92px; }
    .cta-box { min-height:310px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; border-radius:18px; background:#1D4ED8; color:#fff; padding:44px 24px; }
    .cta-box h2 { max-width:760px; margin:0 0 12px; font-size:44px; line-height:1.1; letter-spacing:-2px; }
    .cta-box p { max-width:650px; margin:0 0 22px; color:#DBEAFE; line-height:1.7; }
    .cta-box .button-primary { background:#fff; color:#1D4ED8; }
    footer { border-top:1px solid var(--line); background:#FBFDFF; }
    .footer-main { display:grid; grid-template-columns:1.2fr 1fr; align-items:center; gap:32px; padding:34px 0; }
    .footer-brand p { margin:8px 0 0; color:var(--gray); font-size:12px; }
    .footer-links { display:flex; flex-wrap:wrap; justify-content:flex-end; gap:14px 24px; color:#475569; font-size:13px; font-weight:700; }
    .footer-links a:hover { color:var(--blue); }
    .footer-bottom { min-height:58px; display:flex; align-items:center; border-top:1px solid var(--line); color:#94A3B8; font-size:11px; }
    .reveal { opacity:1; transform:none; }
    @media(max-width:980px) {
      .container { width:min(100% - 36px,900px); }
      .nav-links { gap:16px; font-size:12px; }
      .hero-inner { grid-template-columns:1fr; }
      h1 { max-width:760px; font-size:56px; }
      .mock-shell { max-width:680px; width:100%; margin:auto; }
      .values { grid-template-columns:repeat(2,1fr); padding:12px 0; }
      .value { justify-content:flex-start; padding-left:16px; }
      .value:nth-child(2) { border-right:0; }
      .problem-grid,.feature-grid { grid-template-columns:repeat(2,1fr); }
      .process { grid-template-columns:repeat(2,1fr); row-gap:38px; }
      .process:before { display:none; }
      .score-layout { grid-template-columns:1fr; gap:40px; }
    }
    @media(max-width:700px) {
      .container { width:calc(100% - 32px); }
      .nav { height:auto; }
      .nav-inner { height:auto; min-height:64px; flex-wrap:wrap; padding:10px 0 8px; gap:8px; }
      .nav-links { order:3; width:100%; flex-wrap:wrap; gap:4px 16px; padding-top:5px; }
      .nav-links a { font-size:11px; }
      .nav-button { min-height:36px; margin-left:auto; padding:0 11px; font-size:11px; }
      .hero-inner { min-height:auto; gap:32px; padding:38px 0 52px; }
      h1 { font-size:42px; letter-spacing:-2px; }
      .hero-copy { font-size:15px; }
      .hero-actions { flex-direction:column; }
      .button { width:100%; }
      .mock-shell { width:calc(100% - 8px); }
      .video-grid { grid-template-columns:1fr 1fr; }
      .video-panel { height:170px; }
      .score-float { right:-8px; bottom:-46px; }
      .values { grid-template-columns:1fr; }
      .value { border-right:0; border-bottom:1px solid var(--line); min-height:48px; }
      .value:last-child { border-bottom:0; }
      .section { padding:72px 0; }
      .section-head h2,.score-copy h2,.cta-box h2 { font-size:34px; }
      .problem-grid,.feature-grid,.process,.comparison,.dashboard-bottom,.metrics { grid-template-columns:1fr; }
      .process { gap:30px; }
      .comparison-card { padding:22px; }
      .footer-main { grid-template-columns:1fr; align-items:start; gap:20px; }
      .footer-links { justify-content:flex-start; }
    }
  </style>
</head>
<body>
  <header class="nav">
    <div class="container nav-inner">
      <a class="brand" href="#home"><span class="brand-mark">AI</span>AI Interviewer</a>
      <nav class="nav-links" id="navLinks">
        <a href="#home">Home</a>
        <a href="#how">How It Works</a>
        <a href="#features">Features</a>
        <a href="#why">Why AI Interviewer</a>
        <a href="?page=login">Log In</a>
        <a href="?page=signup">Sign Up</a>
      </nav>
      <a class="nav-button" href="?page=demo">Try Demo</a>
    </div>
  </header>

  <main>
    <section class="hero" id="home">
      <div class="container hero-inner">
        <div>
          <div class="eyebrow">AI-POWERED INTERVIEW PRACTICE</div>
          <h1>Turn Your Resume Into Your <span>Next Career Opportunity.</span></h1>
          <p class="hero-copy">Practice for your dream job with personalized AI interviews. Discover your strengths, improve your answers, identify missing skills, and receive a clear roadmap to become job-ready.</p>
          <div class="hero-actions">
            <a class="button button-primary" href="?page=signup">Create Your Account →</a>
            <a class="button button-secondary" href="?page=demo">Try Demo</a>
          </div>
          <div class="hero-values"><span><i></i>5-Minute Interview</span><span><i></i>Video &amp; Text Modes</span><span><i></i>Personalized AI Feedback</span></div>
        </div>
        <div class="mock-shell">
          <div class="browser">
            <div class="browser-bar"><div class="browser-title"><span class="window-dots"><i></i><i></i><i></i></span> AI Interview Session</div><div class="timer">04:32 remaining</div></div>
            <div class="video-grid">
              <div class="video-panel video-ai"><div class="avatar"></div><span class="video-label">AI Interviewer</span></div>
              <div class="video-panel candidate"><span class="video-label">Candidate</span></div>
            </div>
            <div class="question-card"><small>QUESTION 2 OF 3</small><p>Tell me about a challenging project you've worked on.</p></div>
            <div class="mode-row"><span class="live"><i></i>Interview in progress</span><div class="mode-tags"><span class="active">Video</span><span>Text</span></div></div>
          </div>
          <div class="score-float"><span>Overall score</span><strong>72/100</strong></div>
        </div>
      </div>
    </section>

    <div class="value-strip"><div class="container values">
      <div class="value"><i>R</i>Resume-Based Personalization</div>
      <div class="value"><i>V</i>AI Video Interviews</div>
      <div class="value"><i>T</i>Text Interview Mode</div>
      <div class="value"><i>F</i>Detailed Performance Feedback</div>
    </div></div>

    <section class="section" id="why">
      <div class="container">
        <div class="section-head"><h2>Interview Preparation Should Be More Than Just Practice.</h2><p>Build real speaking confidence, understand your skill gaps, and know exactly what to improve next.</p></div>
        <div class="problem-grid">
          <article class="card"><div class="icon">01</div><h3>Limited Real Interview Experience</h3><p>Reading questions is not the same as answering them aloud or explaining your projects under interview conditions.</p></article>
          <article class="card"><div class="icon">02</div><h3>Difficulty Identifying Missing Skills</h3><p>It is difficult to compare your resume with the practical requirements of a target role without a structured review.</p></article>
          <article class="card"><div class="icon">03</div><h3>No Clear Direction for Improvement</h3><p>Generic feedback does not always explain which answers to improve or which project would build useful skills next.</p></article>
        </div>
      </div>
    </section>

    <section class="section section-soft" id="how">
      <div class="container">
        <div class="section-head"><h2>Your Journey From Resume to Interview-Ready.</h2><p>A simple four-step preparation process based on your profile and target role.</p></div>
        <div class="process">
          <article class="step reveal"><div class="step-num">01</div><h3>Share Your Profile</h3><p>Enter your name, target job role, and upload your PDF resume.</p></article>
          <article class="step reveal"><div class="step-num">02</div><h3>AI Analyzes Your Resume</h3><p>AI understands your skills, experience, projects, and target role.</p></article>
          <article class="step reveal"><div class="step-num">03</div><h3>Attend Your Interview</h3><p>Complete a personalized interview through video or text.</p></article>
          <article class="step reveal"><div class="step-num">04</div><h3>Receive Your Scorecard</h3><p>Get answer feedback, missing skills, resume fit, and a project recommendation.</p></article>
        </div>
      </div>
    </section>

    <section class="section" id="features">
      <div class="container">
        <div class="section-head"><h2>Everything You Need to Become Interview-Ready.</h2><p>Personalized tools for practicing answers, understanding your resume, and improving your profile.</p></div>
        <div class="feature-grid">
          <article class="card"><div class="icon">AI</div><h3>AI-Powered Interviewer</h3><p>Practice with an interviewer that uses your role and resume to ask relevant questions.</p></article>
          <article class="card"><div class="icon">R</div><h3>Resume Analysis</h3><p>Upload a PDF resume and let AI understand your projects, experience, skills, and education.</p></article>
          <article class="card"><div class="icon">3</div><h3>Personalized Interview Questions</h3><p>Receive three questions tailored to the role and the experience written on your resume.</p></article>
          <article class="card"><div class="icon">V</div><h3>Video Interview with AI Avatar</h3><p>Practice speaking with a realistic AI video interviewer powered by Beyond Presence.</p></article>
          <article class="card"><div class="icon">T</div><h3>Text-Based Interview</h3><p>Type focused answers to the same personalized questions without a microphone or camera.</p></article>
          <article class="card"><div class="icon">S</div><h3>Intelligent AI Scorecard</h3><p>Get answer scores, feedback, resume fit, missing skills, and a recommended project.</p></article>
        </div>
      </div>
    </section>

    <section class="section section-soft" id="scorecard">
      <div class="container score-layout">
        <div class="score-copy reveal">
          <h2>Every Answer Becomes an Opportunity to Improve.</h2>
          <p>Get more than an interview score. Understand what you did well, where you need improvement, which skills are missing, and what you should build next.</p>
          <ul class="check-list"><li><span class="check">✓</span>Overall interview and resume-fit scores</li><li><span class="check">✓</span>Question-by-question answer feedback</li><li><span class="check">✓</span>Missing resume skills</li><li><span class="check">✓</span>Practical next-project recommendation</li></ul>
          <a class="button button-primary" href="?page=signup">Create Your Account →</a>
        </div>
        <div class="dashboard reveal">
          <span class="demo">ILLUSTRATIVE DEMO DATA</span>
          <div class="dashboard-head"><h3>Interview Performance</h3><div class="ring"><span>72</span></div></div>
          <div class="metrics"><div class="metric"><span>Interview Score</span><strong>72/100</strong></div><div class="metric"><span>Resume Fit</span><strong>65%</strong></div><div class="metric"><span>Answer Average</span><strong>7/10</strong></div></div>
          <div class="feedback"><h4>Question-by-Question Feedback</h4><p>Good explanation of the project. Add measurable results and explain your individual contribution more clearly.</p></div>
          <div class="dashboard-bottom"><div class="skills"><h4>Skills Missing</h4><div class="tags"><span>Docker</span><span>SQL</span><span>System Design</span></div></div><div class="project"><h4>Recommended Next Project</h4><strong>Build a Role-Based Task Dashboard</strong><p>A realistic 2–4 week project covering authentication, database queries, and deployment.</p></div></div>
        </div>
      </div>
    </section>

    <section class="section" id="comparison">
      <div class="container">
        <div class="section-head"><h2>A Structured Alternative to Traditional Preparation.</h2></div>
        <div class="comparison">
          <article class="comparison-card"><h3>Traditional Preparation</h3><ul><li>Generic questions</li><li>Limited personalized feedback</li><li>Difficult to identify weaknesses</li><li>No structured improvement plan</li></ul></article>
          <article class="comparison-card ai"><h3>AI Interviewer</h3><ul><li>Resume-based questions</li><li>Video and text interview options</li><li>Personalized answer feedback</li><li>Missing-skill identification</li><li>Practical project recommendation</li></ul></article>
        </div>
      </div>
    </section>

    <section class="cta">
      <div class="container"><div class="cta-box"><h2>Your Next Opportunity Starts With Better Preparation.</h2><p>Take your first AI-powered interview, discover your skill gaps, and build the confidence to take the next step in your career.</p><a class="button button-primary" href="?page=signup">Create Your Account →</a> <a class="button button-secondary" href="?page=demo">Try Demo</a></div></div>
    </section>
  </main>

  <footer>
    <div class="container footer-main"><div class="footer-brand"><a class="brand" href="#home"><span class="brand-mark">AI</span>AI Interviewer</a><p>An AI-powered interview practice platform for students and job seekers.</p></div><nav class="footer-links"><a href="#home">Home</a><a href="#features">Features</a><a href="#how">How It Works</a><a href="#why">Why AI Interviewer</a></nav></div>
    <div class="container footer-bottom">© 2026 AI Interviewer. Built as a Final Year Project.</div>
  </footer>
</body>
</html>
"""


def show_landing_page():
    # Render the landing markup in the page itself so browser links can navigate normally.
    css = PREMIUM_LANDING_HTML.split("<style>", 1)[1].split("</style>", 1)[0]
    landing_body = PREMIUM_LANDING_HTML.split("<body>", 1)[1].split("</body>", 1)[0]
    landing_body = landing_body.split("<script>", 1)[0]
    st.markdown(
        """
        <style>
        [data-testid="stMainBlockContainer"], .block-container {
            max-width: none !important;
            padding: 0 !important;
        }
        [data-testid="stHeader"], [data-testid="stToolbar"],
        [data-testid="stDecoration"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.html("<style>" + css + "</style><div class='landing-root'>" + landing_body + "</div>")


def initialize_session():
    # Route public pages, then require a valid account or explicit demo mode for interviews.
    initialize_auth_db()
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None
    if "access_mode" not in st.session_state:
        st.session_state.access_mode = None
    if "page" not in st.session_state:
        st.session_state.page = "landing"
    requested_page = st.query_params.get("page")
    if requested_page == "demo":
        begin_interview_session("demo")
    elif requested_page == "interview":
        if has_interview_access():
            st.session_state.page = "interview"
            st.session_state.step = "name"
            st.session_state.chat = []
            st.session_state.priya_seen_messages = []
        else:
            st.session_state.page = "login"
            st.session_state.auth_notice = "Please log in or choose Try Demo to start an interview."
    elif requested_page in ("login", "signup", "landing"):
        st.session_state.page = requested_page
    if requested_page:
        st.query_params.clear()
    if "step" not in st.session_state:
        st.session_state.step = "name"
        st.session_state.chat = []
    if "chat" not in st.session_state:
        st.session_state.chat = []
    if "minutes_left" not in st.session_state:
        st.session_state.minutes_left = None
    if "minutes_checked" not in st.session_state:
        st.session_state.minutes_checked = False
    if st.session_state.page == "interview" and not has_interview_access():
        st.session_state.page = "login"
        st.session_state.auth_notice = "Please log in or choose Try Demo to start an interview."
    if st.session_state.page == "interview" and not st.session_state.minutes_checked:
        st.session_state.minutes_checked = True
        with st.spinner("Checking free avatar minutes..."):
            try:
                get_key("BEY_API_KEY")
                st.session_state.minutes_left = get_minutes_left()
            except Exception:
                st.session_state.minutes_left = None


def show_dashboard_topbar():
    # Keep account and interview controls in a compact header instead of a sidebar.
    with st.container(border=True):
        brand_column, account_column = st.columns([3, 2])
        with brand_column:
            st.markdown(
                '<div class="topbar-brand"><span class="topbar-mark">AI</span>'
                '<span>AI Interviewer</span></div>',
                unsafe_allow_html=True,
            )
        with account_column:
            if st.session_state.access_mode == "demo":
                st.markdown(
                    '<div class="dashboard-account">Demo access · No account required</div>',
                    unsafe_allow_html=True,
                )
            else:
                user_name = escape(st.session_state.auth_user["name"])
                st.markdown(
                    '<div class="dashboard-account">Signed in as ' + user_name + '</div>',
                    unsafe_allow_html=True,
                )
        start_column, exit_column = st.columns(2)
        with start_column:
            if st.button(
                "Start over",
                key="dashboard_start_over",
                disabled=st.session_state.step == "name",
                use_container_width=True,
            ):
                reset_session()
        with exit_column:
            exit_label = "Exit demo" if st.session_state.access_mode == "demo" else "Log out"
            if st.button(
                exit_label,
                key="dashboard_exit",
                use_container_width=True,
            ):
                end_access_session()


def reset_session():
    # Clear interview data while retaining the current account or demo access mode.
    access_mode = st.session_state.access_mode
    user = st.session_state.auth_user
    begin_interview_session(access_mode, user)
    st.rerun()


def show_minutes_line():
    # Show a number, unknown, or a yellow warning based on remaining avatar minutes.
    minutes = st.session_state.get("minutes_left")
    if isinstance(minutes, int):
        st.write("Free avatar minutes left this month: " + str(minutes))
        if minutes < 2:
            st.warning("The free avatar minutes for this month are used up. You can still practise in Text mode.")
    else:
        st.write("Free avatar minutes left this month: unknown")


def show_chat():
    # Render candidate and Priya messages with consistent, labeled conversation cards.
    for index, message in enumerate(st.session_state.chat):
        if message["who"] == "assistant":
            message_id = message.get("id", "history-" + str(index))
            show_priya_message(message["text"], message_id)
        else:
            show_candidate_message(message["text"])


def conversation_card(speaker, text, typing=False):
    # Build escaped conversation markup so user-entered text is always rendered as text.
    safe_text = escape(str(text)).replace("\n", "<br>")
    if speaker == "priya":
        avatar = (
            '<div class="conversation-avatar"><img src="' + PRIYA_AVATAR
            + '" alt="Priya, AI interviewer"></div>'
        )
        if typing:
            bubble_text = (
                '<div class="conversation-text">Priya is typing'
                '<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span></div>'
            )
        else:
            bubble_text = '<div class="conversation-text">' + safe_text + '</div>'
        return (
            '<div class="conversation-message priya">' + avatar
            + '<div class="conversation-bubble"><div class="conversation-meta">'
            '<span class="conversation-name">Priya</span>'
            '<span class="conversation-role">AI interviewer</span></div>'
            + bubble_text + '</div></div>'
        )
    initial = escape((st.session_state.get("name") or "Y")[0].upper())
    return (
        '<div class="conversation-message candidate">'
        '<div class="conversation-bubble"><div class="conversation-meta">'
        '<span class="conversation-name">You</span>'
        '<span class="conversation-role">Candidate</span></div>'
        '<div class="conversation-text">' + safe_text + '</div></div>'
        '<div class="conversation-avatar candidate-avatar">' + initial + '</div></div>'
    )


def show_priya_message(text, message_id):
    # Show one brief animated typing indicator for each new Priya message.
    seen_messages = st.session_state.get("priya_seen_messages", [])
    if message_id not in seen_messages:
        placeholder = st.empty()
        placeholder.markdown(
            conversation_card("priya", "", typing=True),
            unsafe_allow_html=True,
        )
        time.sleep(1.4)
        placeholder.empty()
        st.session_state.priya_seen_messages = seen_messages + [message_id]
    st.markdown(conversation_card("priya", text), unsafe_allow_html=True)


def show_candidate_message(text):
    st.markdown(conversation_card("candidate", text), unsafe_allow_html=True)


def show_workflow_header(stage, title, description):
    # Show consistent branding, progress, and a short introduction on each interview screen.
    steps = ["Profile", "Resume", "Interview", "Scorecard"]
    progress = "".join(
        '<span class="' + ("done" if index <= stage else "") + '"></span>'
        for index in range(1, 5)
    )
    st.markdown(
        '<div class="workflow-progress" aria-label="Step ' + str(stage) + ' of 4">' + progress + '</div>'
        '<div class="workflow-heading"><div class="workflow-eyebrow">Step '
        + str(stage) + ' of 4 · ' + escape(steps[stage - 1]) + '</div><h1>'
        + escape(title) + '</h1><p>' + escape(description) + '</p></div>',
        unsafe_allow_html=True,
    )


def show_name_screen():
    # Collect the candidate's name and move to the role screen.
    show_workflow_header(
        1,
        "Let's get to know you.",
        "Start your private practice session. It takes about five minutes and your progress stays in this browser session.",
    )
    show_minutes_line()
    show_chat()
    prompt = "Hi! What's your name?"
    show_priya_message(prompt, "name-greeting")
    with st.form("name_form", clear_on_submit=True):
        submitted = st.text_input("Your name", placeholder="Type your name and press Enter", label_visibility="collapsed")
        name_submitted = st.form_submit_button("Continue", use_container_width=True)
    if name_submitted:
        if not submitted.strip():
            st.error("Please type your name so I know what to call you.")
            return
        name = submitted.strip()[:40]
        st.session_state.name = name
        st.session_state.chat.append({
            "who": "assistant",
            "text": prompt,
            "id": "name-greeting",
        })
        st.session_state.chat.append({"who": "user", "text": name})
        st.session_state.step = "role"
        st.rerun()


def show_role_screen():
    # Collect the role and move to resume upload.
    show_workflow_header(
        1,
        "What role are you targeting?",
        "Your target role helps tailor interview questions and feedback to the opportunity you have in mind.",
    )
    show_chat()
    prompt = "Nice to meet you, " + st.session_state.name + "! Which role are you applying for?"
    show_priya_message(prompt, "role-greeting")
    st.caption("For example: AI Engineer, Software Developer")
    with st.form("role_form", clear_on_submit=True):
        submitted = st.text_input("Target role", placeholder="Type the role, for example AI Engineer", label_visibility="collapsed")
        role_submitted = st.form_submit_button("Continue", use_container_width=True)
    if role_submitted:
        if not submitted.strip():
            st.error("Please type the role you are applying for.")
            return
        role = submitted.strip()[:60]
        st.session_state.role = role
        st.session_state.chat.append({
            "who": "assistant",
            "text": prompt,
            "id": "role-greeting",
        })
        st.session_state.chat.append({"who": "user", "text": role})
        st.session_state.step = "resume"
        st.rerun()


def show_resume_screen():
    # Let the candidate upload a PDF and prepare questions.
    show_workflow_header(
        2,
        "Add your resume.",
        "We'll use the text in your PDF to create three questions grounded in your experience.",
    )
    show_chat()
    prompt = "Great. Please upload your resume as a PDF."
    show_priya_message(prompt, "resume-prompt")
    with st.container(border=True):
        st.markdown('<div class="workflow-card-title">Resume document</div><div class="workflow-card-copy">PDF only · maximum 5 MB</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader("Upload your resume (PDF only, up to 5 MB)", type=["pdf"], label_visibility="collapsed")
        st.caption("Your resume text is sent to an AI service to write your questions. This app does not store it anywhere.")
        continue_button = st.button("Continue to questions", type="primary", disabled=uploaded is None, use_container_width=True)
    if continue_button:
        try:
            with st.spinner("Reading your resume..."):
                resume_text = read_resume(uploaded)
        except Exception as error:
            st.error(str(error))
            return
        st.session_state.resume_text = resume_text
        try:
            with st.spinner("Writing your interview questions..."):
                questions = make_questions(st.session_state.role, resume_text)
        except Exception as error:
            st.error(str(error))
            if st.button("Try again"):
                st.rerun()
            return
        st.session_state.questions = questions
        st.session_state.chat.append({
            "who": "assistant",
            "text": prompt,
            "id": "resume-prompt",
        })
        st.session_state.chat.append({
            "who": "assistant",
            "text": "Your 3 questions are ready, " + st.session_state.name + ".",
            "id": "questions-ready",
        })
        st.session_state.step = "choose"
        st.rerun()


def show_choose_screen():
    # Offer video and text modes and create the avatar only when requested.
    show_workflow_header(
        3,
        "Choose your interview format.",
        "Both options use your three resume-based questions and lead to the same AI scorecard.",
    )
    show_chat()
    show_priya_message(
        "How would you like to take the interview?",
        "choose-prompt",
    )
    left, right = st.columns(2)
    minutes = st.session_state.get("minutes_left")
    video_disabled = isinstance(minutes, int) and minutes < 2
    with left:
        with st.container(border=True):
            st.markdown('<div class="workflow-card-title">Video interview</div><div class="workflow-card-copy">Meet your AI interviewer, hear each question, and answer out loud. Microphone access is required.</div>', unsafe_allow_html=True)
        if st.button("Start video interview", type="primary", use_container_width=True, disabled=video_disabled):
            try:
                with st.spinner("Getting your video interviewer ready..."):
                    agent_id = create_interviewer(
                        st.session_state.name,
                        st.session_state.role,
                        st.session_state.questions,
                    )
            except Exception as error:
                st.error(str(error))
            else:
                st.session_state.agent_id = agent_id
                st.session_state.mode = "video"
                st.session_state.step = "video"
                st.rerun()
        st.caption("Uses up to 2 free avatar minutes. Allow your microphone when the browser asks.")
        if video_disabled:
            st.warning("The free avatar minutes for this month are used up. You can still practise in Text mode.")
    with right:
        with st.container(border=True):
            st.markdown('<div class="workflow-card-title">Text interview</div><div class="workflow-card-copy">Answer each personalized question by typing. No camera or microphone is needed.</div>', unsafe_allow_html=True)
        if st.button("Use text mode", use_container_width=True):
            st.session_state.mode = "text"
            st.session_state.step = "text"
            st.rerun()
        st.caption("Same 3 questions, but you type your answers.")


def show_video_screen():
    # Embed the Beyond Presence interviewer and provide a direct fallback link.
    show_workflow_header(
        3,
        "Your interview, " + st.session_state.name + ".",
        "Allow your microphone when asked. Answer each short question and the interviewer will move on automatically.",
    )
    agent_id = st.session_state.agent_id
    embed_html = (
        '<iframe src="https://bey.chat/' + agent_id + '" '
        'allow="camera; microphone; fullscreen" allowfullscreen '
        'style="width:100%; height:600px; border:none; border-radius:12px;"></iframe>'
    )
    with st.container(border=True):
        st.markdown('<div class="workflow-card-title">Live interview</div><div class="workflow-card-copy">Three questions · about 90 seconds · maximum two minutes</div>', unsafe_allow_html=True)
        components.html(embed_html, height=620)
    st.link_button("Video not showing? Open it in a new tab", "https://bey.chat/" + agent_id)
    if st.button("I finished the interview", type="primary", use_container_width=True):
        st.session_state.step = "scoring"
        st.rerun()


def show_text_screen():
    # Show three text boxes and accept answers even if only some are filled.
    show_workflow_header(
        3,
        "Text interview · " + st.session_state.role,
        "Take your time. A few clear sentences are enough, and you can leave any question blank.",
    )
    answers = []
    for index, question in enumerate(st.session_state.questions):
        with st.container(border=True):
            st.markdown(
                '<div class="workflow-eyebrow">Question ' + str(index + 1)
                + ' of 3</div><div class="question-label">' + escape(question) + '</div>',
                unsafe_allow_html=True,
            )
            answers.append(st.text_area(
                "Answer " + str(index + 1),
                height=145,
                placeholder="Type your answer here...",
                label_visibility="collapsed",
            ))
    if st.button("Submit my answers", type="primary", use_container_width=True):
        if not any(answer.strip() for answer in answers):
            st.error("Please answer at least one question before submitting.")
            return
        st.session_state.answers = [answer.strip() for answer in answers]
        st.session_state.step = "scoring"
        st.rerun()


def show_scoring_screen():
    # Fetch video transcript if needed, then score one time and show retries.
    show_workflow_header(
        4,
        "Putting your interview together.",
        "We're reviewing your answers and resume to prepare your personalized feedback.",
    )
    conversation = ""
    if st.session_state.mode == "video":
        try:
            with st.spinner("Collecting what was said in your interview..."):
                conversation = get_conversation_text(st.session_state.agent_id)
            st.session_state.conversation_text = conversation
        except Exception as error:
            st.error(str(error))
            left, right = st.columns(2)
            if str(error).startswith("I didn't hear"):
                with left:
                    if st.button("Try the video interview again", use_container_width=True):
                        st.session_state.step = "choose"
                        st.rerun()
                with right:
                    if st.button("Use text mode", use_container_width=True):
                        st.session_state.mode = "text"
                        st.session_state.step = "text"
                        st.rerun()
            else:
                with left:
                    if st.button("Try again", use_container_width=True):
                        st.rerun()
                with right:
                    if st.button("Use text mode", use_container_width=True):
                        st.session_state.mode = "text"
                        st.session_state.step = "text"
                        st.rerun()
            return
    else:
        lines = []
        for index, answer in enumerate(st.session_state.answers):
            question = st.session_state.questions[index]
            lines.append("Question " + str(index + 1) + ": " + question)
            lines.append("Answer " + str(index + 1) + ": " + answer)
        conversation = "\n".join(lines)
        st.session_state.conversation_text = conversation
    try:
        with st.spinner("Scoring your answers..."):
            result = score_interview(
                st.session_state.role,
                st.session_state.resume_text,
                st.session_state.questions,
                conversation,
            )
        st.session_state.result = result
        st.session_state.step = "scorecard"
        st.rerun()
    except Exception as error:
        st.error(str(error))
        if st.button("Try again", use_container_width=True):
            st.rerun()


def show_scorecard_screen():
    # Render the saved scorecard and offer a complete restart.
    result = st.session_state.result
    show_workflow_header(
        4,
        "Your interview scorecard.",
        st.session_state.name + " · " + st.session_state.role + " · Your results are saved for this browser session.",
    )
    left, right = st.columns(2)
    with left:
        st.metric("Interview score", str(result["interview_score"]) + " / 100")
    with right:
        st.metric("Resume fit for this role", str(result["resume_fit_percent"]) + "%")
    st.caption("Overall interview score")
    st.progress(result["interview_score"])
    st.markdown('<div class="score-section-label">Answer-by-answer feedback</div>', unsafe_allow_html=True)
    for index, answer in enumerate(result["answers"]):
        title = "Q" + str(index + 1) + ": " + answer["question"] + " · " + str(answer["score"]) + "/10"
        with st.expander(title):
            st.write("What you said:")
            st.write(answer["summary"])
            st.write("What was missing:")
            if answer["missing"]:
                for missing in answer["missing"]:
                    st.write("- " + missing)
            else:
                st.write("Nothing important was missing.")
    skills_column, project_column = st.columns(2)
    with skills_column:
        with st.container(border=True):
            st.markdown('<div class="workflow-card-title">Skills missing from your resume</div><div class="workflow-card-copy">Skills to consider strengthening for this role</div>', unsafe_allow_html=True)
            for skill in result["missing_skills"]:
                st.write("- " + skill)
    with project_column:
        with st.container(border=True):
            st.markdown('<div class="workflow-card-title">One project to add to your resume</div><div class="workflow-card-copy">A practical next step based on the skills identified</div>', unsafe_allow_html=True)
            st.write(result["project_idea"])
    if st.button("Start a new interview", type="primary", use_container_width=True):
        reset_session()


initialize_session()


# Show public authentication/landing pages, then the original protected interview screens.
if st.session_state.page == "landing":
    show_landing_page()
elif st.session_state.page == "login":
    show_login_page()
elif st.session_state.page == "signup":
    show_signup_page()
else:
    st.markdown(INTERVIEW_CSS, unsafe_allow_html=True)
    show_dashboard_topbar()
    if st.session_state.step == "name":
        show_name_screen()
    elif st.session_state.step == "role":
        show_role_screen()
    elif st.session_state.step == "resume":
        show_resume_screen()
    elif st.session_state.step == "choose":
        show_choose_screen()
    elif st.session_state.step == "video":
        show_video_screen()
    elif st.session_state.step == "text":
        show_text_screen()
    elif st.session_state.step == "scoring":
        show_scoring_screen()
    elif st.session_state.step == "scorecard":
        show_scorecard_screen()

from pathlib import Path

import streamlit as st

from authentication.auth import is_authenticated, logout_user
from database.operations import get_profile, list_cover_letters, list_resumes
from database.schema import initialize_database
from modules.auth_page import render_auth_page
from modules.cover_letter_builder import render_cover_letter_builder
from modules.resume_builder import render_resume_builder


st.set_page_config(
    page_title="CareerCraft AI",
    page_icon=":material/description:",
    layout="wide",
    initial_sidebar_state="expanded",
)

styles_path = Path(__file__).parent / "assets" / "styles.css"
st.markdown(f"<style>{styles_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

initialize_database()

if "page" not in st.session_state:
    st.session_state["page"] = "login"

with st.sidebar:
    st.markdown('<div class="sidebar-brand"><span>CC</span><div><strong>CareerCraft AI</strong><small>Career document studio</small></div></div>', unsafe_allow_html=True)

    if is_authenticated():
        active_page = st.session_state.get("page", "home")
        st.caption(f"Signed in as {st.session_state.get('user_name', '')}")
        st.markdown('<div class="sidebar-section">Workspace</div>', unsafe_allow_html=True)
        if st.button(
            "Home",
            icon=":material/home:",
            type="primary" if active_page in ("home", "account") else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "home"
            st.rerun()
        st.markdown('<div class="sidebar-section">Documents</div>', unsafe_allow_html=True)
        if st.button(
            "Resume Builder",
            icon=":material/description:",
            type="primary" if active_page == "resume_builder" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "resume_builder"
            st.rerun()
        if st.button(
            "Cover Letter Builder",
            icon=":material/mail:",
            type="primary" if active_page == "cover_letter_builder" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "cover_letter_builder"
            st.rerun()
        st.markdown('<div class="sidebar-section">Account</div>', unsafe_allow_html=True)
        if st.button(
            "My Profile",
            icon=":material/person:",
            type="primary" if active_page == "profile" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "profile"
            st.rerun()
        if st.button(
            "Settings",
            icon=":material/settings:",
            type="primary" if active_page == "settings" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "settings"
            st.rerun()
        st.divider()
        if st.button("Logout", icon=":material/logout:", width="stretch"):
            logout_user()
            st.session_state["page"] = "login"
            st.rerun()
    else:
        active_page = st.session_state.get("page", "login")
        if st.button(
            "Login",
            icon=":material/login:",
            type="primary" if active_page == "login" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "login"
            st.rerun()
        if st.button(
            "Register",
            icon=":material/person_add:",
            type="primary" if active_page == "register" else "secondary",
            width="stretch",
        ):
            st.session_state["page"] = "register"
            st.rerun()

if is_authenticated():
    if st.session_state["page"] == "resume_builder":
        render_resume_builder()
    elif st.session_state["page"] == "cover_letter_builder":
        render_cover_letter_builder()
    elif st.session_state["page"] == "profile":
        from modules.profile_page import render_profile_page

        render_profile_page()
    elif st.session_state["page"] == "settings":
        from modules.settings_page import render_settings_page

        render_settings_page()
    else:
        user_id = st.session_state["user_id"]
        saved_resumes = list_resumes(user_id)
        saved_letters = list_cover_letters(user_id)
        profile = get_profile(user_id)
        profile_fields = [
            profile["phone"] if profile else None,
            profile["location"] if profile else None,
            profile["linkedin_url"] if profile else None,
            profile["portfolio_url"] if profile else None,
        ]
        filled_profile_fields = sum(1 for value in profile_fields if value)

        st.markdown(
            f'<div class="app-welcome"><span class="welcome-eyebrow">Career document studio</span>'
            f'<h1>Welcome, {st.session_state.get("user_name", "Professional")}</h1>'
            '<p>Create polished resumes and tailored cover letters, then save and export them anytime.</p></div>',
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3, gap="medium")
        with m1:
            st.metric("Saved resumes", len(saved_resumes), border=True)
        with m2:
            st.metric("Saved cover letters", len(saved_letters), border=True)
        with m3:
            st.metric("Profile details", f"{filled_profile_fields}/4", border=True)

        resume_card, letter_card = st.columns(2, gap="large")
        with resume_card:
            st.markdown('<article class="welcome-card"><span>Resume</span><h2>Build a stronger resume</h2><p>Use your experience, projects and skills to create a professional document.</p></article>', unsafe_allow_html=True)
            if st.button("Open Resume Builder", icon=":material/description:", width="stretch", type="primary"):
                st.session_state["page"] = "resume_builder"
                st.rerun()
        with letter_card:
            st.markdown('<article class="welcome-card"><span>Cover letter</span><h2>Tailor every application</h2><p>Create a focused letter for the role and company you are applying to.</p></article>', unsafe_allow_html=True)
            if st.button("Open Cover Letter Builder", icon=":material/mail:", width="stretch"):
                st.session_state["page"] = "cover_letter_builder"
                st.rerun()
else:
    render_auth_page()

import streamlit as st

from authentication.auth import logout_user


def render_settings_page():
    st.markdown('<div class="app-page-heading"><span>Account</span><h1>Settings</h1><p>Review supported account preferences and session controls.</p></div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.subheader("Account")
        st.markdown(f"**Name:** {st.session_state.get('user_name', '')}")
        st.markdown(f"**Email:** {st.session_state.get('user_email', '')}")

    with st.container(border=True):
        st.subheader("Document workspace")
        st.caption("Resume and cover-letter data is stored in your account workspace and isolated by user.")

    with st.container(border=True):
        st.subheader("Session")
        if st.button("Log out", type="primary", width="stretch"):
            logout_user()
            st.session_state["page"] = "login"
            st.rerun()
